"""Seedance Discount profiles from the vendor console's per-model API reference."""
from math import isfinite

from .client import SeedanceAPIError
from .h3_comfy import slots
from .kling_v4 import probe_video
from .ltx_flux31 import video_media
from .nov21_models import audio_bytes, choice, image_bytes, text

MODELS = {v: [f"seedance-{v}-discount-{m}" for m in ("t2v", "i2v", "multi")] for v in ("2.0", "2.5")}
MODELS["2.6"] = ["seedance-2.6-discount-t2v", "seedance-2.6-discount-i2v"]
LIMITS = {"2.0": {"image": 9, "video": 3, "audio": 3}, "2.5": {"image": 30, "video": 10, "audio": 10}}
LIMITS["2.6"] = {"image": 2, "video": 0, "audio": 0}
TOTAL = {"2.6": 2, "2.0": 12, "2.5": 50}
MAX_SECONDS = {"2.6": 30, "2.0": 15, "2.5": 30}
RESOLUTIONS = ["480p", "720p"]
RESOLUTIONS_26 = ["720p", "1080p", "2k", "4k"]
RATIOS = ["16:9", "4:3", "1:1", "3:4", "9:16", "21:9"]


def request(version, kwargs, strict=False):
    model = choice(kwargs, "model", MODELS[version])
    mode = model.rsplit("-", 1)[-1]
    prompt = text(kwargs, "prompt", maximum=7000, required=strict).strip()
    resolution = choice(kwargs, "resolution", RESOLUTIONS_26 if version == "2.6" else RESOLUTIONS)
    ratio = kwargs.get("ratio", "16:9")
    if mode == "i2v":
        # The ratio widget is inactive in image mode; API output follows the first frame.
        ratio = "adaptive"
    elif ratio not in RATIOS:
        raise SeedanceAPIError("Discount text and multi require a supported output ratio")
    refs = {}
    for family, cap in LIMITS[version].items():
        limit = cap if mode == "multi" else (2 if mode == "i2v" and family == "image" else 0)
        refs[family] = slots(kwargs, family, limit)
    count = sum(len(items) for items in refs.values())
    if count > TOTAL[version]:
        raise SeedanceAPIError(f"Seedance {version} Discount allows at most {TOTAL[version]} combined references")
    seconds = kwargs.get("seconds", 5)
    maximum = 20 if version == "2.5" and refs["video"] else MAX_SECONDS[version]
    if type(seconds) is not int or not 4 <= seconds <= maximum:
        raise SeedanceAPIError(f"Seedance {version} Discount needs 4–{maximum} whole seconds, not automatic duration")
    if strict:
        if mode == "i2v" and (not refs["image"] or refs["image"][0][0] != 1):
            raise SeedanceAPIError("Discount I2V requires image1 (the first frame)")
        if mode == "multi" and not count:
            raise SeedanceAPIError("Discount Multi requires at least one reference image, video or audio")
    return {"model": model, "prompt": prompt, "seconds": str(seconds),
            "metadata": {"resolution": resolution, "ratio": ratio}}, refs


def prepare(version, kwargs):
    body, refs = request(version, kwargs, strict=True)
    media = [("images", f"image{i}.png", "image/png", image_bytes(value, f"image{i}"))
             for i, value in refs["image"]]
    if body["model"].endswith("-i2v") and len(refs["image"]) == 2:
        (h1,w1), (h2,w2) = (value.shape[1:3] for _,value in refs["image"])
        if h1*w2 != h2*w1:
            raise SeedanceAPIError("Discount I2V first and last frames must have the same aspect ratio")
    max_length = MAX_SECONDS[version]
    video_length = 0.0
    for i, value in refs["video"]:
        ext, item = video_media(value, i)
        if ext not in ("mp4", "mov"):
            raise SeedanceAPIError("Discount reference videos must be MP4 or MOV")
        try:
            length = probe_video(item[3], ext)["duration"]
        except Exception as exc:
            raise SeedanceAPIError(f"Cannot read reference video{i} duration") from exc
        if not isfinite(length) or not 2 <= length <= max_length:
            raise SeedanceAPIError(f"Each Discount reference video must be 2–{max_length} seconds")
        video_length += length
        media.append(item)
    if video_length > max_length + 1e-6:
        raise SeedanceAPIError(f"Combined Discount reference video length cannot exceed {max_length} seconds")
    audio_length = 0.0
    for i, value in refs["audio"]:
        wav = audio_bytes(value)
        if version == "2.5":
            length = value["waveform"].shape[-1] / value["sample_rate"]
            if not 2 <= length <= 30:
                raise SeedanceAPIError("Each Seedance 2.5 Discount reference audio must be 2–30 seconds")
            audio_length += length
        media.append(("audio_urls", f"audio{i}.wav", "audio/wav", wav))
    if version == "2.5" and video_length + audio_length > 30 + 1e-6:
        raise SeedanceAPIError("Seedance 2.5 Discount reference video + audio cannot exceed 30 seconds total")
    return body, media
