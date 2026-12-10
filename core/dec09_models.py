"""MiniMax H3 fast replacement and Nano Banana 3 decomposition API contracts."""
from math import isfinite
from urllib.parse import urlsplit

from .client import SeedanceAPIError
from .h3_comfy import MIB, slots
from .kling_v4 import probe_video
from .media import video_to_bytes
from .nov21_models import image_bytes, text

FAST = "minimax-h3-comfyui-charswap-fast-token"
LAYERS = "zhenzhen-image-nb-3-layer-decomposition"
LAYERS_LOWPRICE = "zhenzhen-image-nb-3-layer-decomposition-lowprice"
SECONDS = [str(n) for n in range(5, 16)]
RESOLUTIONS = ["1K", "2K", "4K"]
RATIOS = ["auto", "1:1", "1:4", "1:8", "2:3", "3:2", "3:4", "4:1", "4:3",
          "4:5", "5:4", "8:1", "9:16", "16:9", "21:9"]


def fast_request(kwargs, strict=False):
    seconds = kwargs.get("seconds", "5")
    if seconds not in SECONDS:
        raise SeedanceAPIError("Fast replacement seconds must be an integer string from 5 to 15")
    if strict:
        for family in ("image", "video"):
            if len(slots(kwargs, family, 1)) != 1:
                raise SeedanceAPIError(f"Fast replacement requires exactly one {family} input")
    # Aspect ratio follows the clip. No prompt, audio reference, frames or native seed.
    return {"model": FAST, "seconds": seconds, "metadata": {}}


def fast_prepare(kwargs):
    body = fast_request(kwargs, strict=True)
    pic = image_bytes(kwargs["image1"], "image1", 10 * MIB)
    video, ext = video_to_bytes(kwargs["video1"])
    if ext.lower() != "mp4" or video[4:8] != b"ftyp" or len(video) > 50 * MIB:
        raise SeedanceAPIError("Fast replacement needs an MP4 source of up to 50 MiB")
    try:
        length = probe_video(video, "mp4")["duration"]
    except Exception as exc:
        raise SeedanceAPIError("Cannot read the source MP4 video stream") from exc
    if not isfinite(length) or length < int(body["seconds"]):
        raise SeedanceAPIError("Requested duration cannot exceed the source MP4 duration")
    return body, [
        ("images", "character.png", "image/png", pic),
        ("video_url", "source.mp4", "video/mp4", video),
    ]


def layers_request(kwargs, *, lowprice=False):
    prompt = text(kwargs, "prompt", 10000).strip()
    resolution = text(kwargs, "resolution", default="2K").upper()
    if resolution not in RESOLUTIONS:
        raise SeedanceAPIError("NB 3 decomposition resolution must be 1K, 2K or 4K")
    ratio = kwargs.get("aspect_ratio", "auto")
    if ratio not in RATIOS:
        raise SeedanceAPIError("Unsupported NB 3 decomposition aspect ratio")
    parts = text(kwargs, "layer_descriptions")
    descriptions = [line.strip() for line in parts.splitlines() if line.strip()]
    meta = {"resolution": resolution, "aspect_ratio": ratio}
    if descriptions:
        if not 3 <= len(descriptions) <= 6 or any(len(s) > 500 for s in descriptions):
            raise SeedanceAPIError("Provide 3–6 layer descriptions (bottom to top, background first), each ≤500 characters")
        meta["layers"] = descriptions
    else:
        count = kwargs.get("num_layers", 4)
        if type(count) is not int or not 3 <= count <= 6:
            raise SeedanceAPIError("NB 3 decomposes into 3–6 layers, including the background")
        meta["num_layers"] = count
    body = {"model": LAYERS_LOWPRICE if lowprice else LAYERS, "metadata": meta}
    if not lowprice:
        seed = kwargs.get("seed", -1)
        if type(seed) is not int or seed < -1:
            raise SeedanceAPIError("Layer seed must be a nonnegative integer or -1 to omit")
        if seed != -1:
            body["seed"] = seed
    if prompt:
        body["prompt"] = prompt
    return body


def image_url(url, *, https=False):
    if isinstance(url, str) and url:
        parsed = urlsplit(url)
        if parsed.scheme in (("https",) if https else ("http", "https")) and parsed.hostname and not parsed.username and not parsed.password:
            return url
    raise SeedanceAPIError("Expected a public HTTPS image URL" if https else "Invalid layer URL in NB 3 result")


def layer_results(response):
    """Use the documented full list, never fall back to the single background URL."""
    data = response.get("data") if isinstance(response, dict) else None
    if not isinstance(data, dict):
        raise SeedanceAPIError("NB 3 task returned no layer content")
    nested = data.get("data")
    contents = (nested.get("content") if isinstance(nested, dict) else None, data.get("content"))
    content = next((value for value in contents if isinstance(value, dict) and "image_urls" in value), None)
    if content is None or not isinstance(content["image_urls"], list) or not 3 <= len(content["image_urls"]) <= 6:
        raise SeedanceAPIError("NB 3 task did not return its full ordered list of 3–6 layers")
    urls = [image_url(url) for url in content["image_urls"]]
    layers = content.get("layers")
    if layers is None:
        return urls, []
    if (not isinstance(layers, list) or len(layers) != len(urls) or
            any(not isinstance(layer, dict) or type(layer.get("zindex")) is not int for layer in layers)):
        raise SeedanceAPIError("NB 3 returned invalid layer metadata")
    layers = sorted(layers, key=lambda layer: layer["zindex"])
    if any(layer["zindex"] != index or layer.get("url") != urls[index] for index, layer in enumerate(layers)):
        raise SeedanceAPIError("NB 3 layer metadata disagrees with image_urls order")
    return urls, layers
