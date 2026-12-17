"""Documented LTX cleanup and FLUX 3.1 Video legacy API profiles."""
import mimetypes
from math import isfinite

from .client import SeedanceAPIError
from .h3_comfy import slots
from .kling_v4 import probe_video
from .media import video_to_bytes
from .nov21_models import audio_bytes, choice, image_bytes, text

LTX = "ltx-subtitle-watermark-remove"
FLUX = "flux-3.1-video"
MAX_REFERENCES = 8
MODES = ["auto", "text", "frame", "reference"]
RESOLUTIONS = ["720p", "1080p", "2K", "4K"]
QUALITIES = ["high", "low"]
RATIOS = ["api_default", "21:9", "16:9", "4:3", "1:1", "3:4", "9:16", "2:1", "9:21"]


def ltx_request(kwargs, strict=False):
    if strict and kwargs.get("video1") is None:
        raise SeedanceAPIError("LTX cleanup requires exactly one source video")
    slots(kwargs, "video", 1)
    return {"model": LTX, "metadata": {}}


def video_media(video, index):
    try:
        data, ext = video_to_bytes(video)
    except (OSError, ValueError, TypeError) as exc:
        raise SeedanceAPIError(f"Cannot read source video{index}") from exc
    ext = ext.lower()
    if not data or not ext.isalnum():
        raise SeedanceAPIError(f"Invalid source video{index}")
    filename = f"video{index}.{ext}"
    mime = {"mp4": "video/mp4", "mov": "video/quicktime"}.get(ext)
    return ext, ("video_url", filename, mime or mimetypes.guess_type(filename)[0] or "video/mp4", data)


VOLC_MODES = ["standard", "high_precision"]
VOLC_TYPES = ["subtitle", "text"]
VOLC_ENCODING = ["size", "quality"]
VOLC_MAX_BYTES = 500_000_000


def volc_request(kwargs, strict=False):
    if strict and kwargs.get("video1") is None:
        raise SeedanceAPIError("Volc subtitle erase requires one video")
    slots(kwargs, "video", 1)
    meta = {"mode": choice(kwargs, "mode", VOLC_MODES)}
    if meta["mode"] == "high_precision":
        meta["erase_type"] = choice(kwargs, "erase_type", VOLC_TYPES)
        meta["encode_mode"] = choice(kwargs, "encode_mode", VOLC_ENCODING)
    return {"model": "volc-subtitle-erase", "metadata": meta}


def volc_prepare(kwargs):
    body = volc_request(kwargs, strict=True)
    ext, media = video_media(kwargs["video1"], 1)
    if ext not in ("mp4", "mov", "m4v", "webm") or len(media[3]) > VOLC_MAX_BYTES:
        raise SeedanceAPIError("Volc requires MP4, MOV, M4V or WEBM up to 500 MB")
    return body, [media]


def ltx_prepare(kwargs):
    body = ltx_request(kwargs, strict=True)
    ext, media = video_media(kwargs["video1"], 1)
    if ext not in ("mp4", "mov"):
        raise SeedanceAPIError("LTX cleanup node accepts MP4 or MOV source video")
    try:
        duration = probe_video(media[3], ext)["duration"]
    except Exception as exc:
        raise SeedanceAPIError("Cannot read LTX source video duration") from exc
    if not isfinite(duration) or not 5 <= duration <= 20:
        raise SeedanceAPIError("LTX source video must be 5–20 seconds")
    return body, [media]


def flux_request(kwargs, strict=False):
    prompt = text(kwargs, "prompt", maximum=10000, required=strict).strip()
    seconds = kwargs.get("seconds", 5)
    if type(seconds) is not int or not 5 <= seconds <= 20:
        raise SeedanceAPIError("FLUX 3.1 duration must be 5–20 whole seconds")
    selected = choice(kwargs, "generation_type", MODES)
    meta = {
        "resolution": choice(kwargs, "resolution", RESOLUTIONS),
        "quality": choice(kwargs, "quality", QUALITIES),
    }
    ratio = choice(kwargs, "ratio", RATIOS)
    if ratio != "api_default":
        meta["ratio"] = ratio
    refs = {kind: slots(kwargs, kind, MAX_REFERENCES) for kind in ("image", "video", "audio")}
    count = sum(len(values) for values in refs.values())
    if count > MAX_REFERENCES:
        raise SeedanceAPIError("FLUX 3.1 accepts up to eight images, videos and audio inputs combined")
    if selected != "auto":
        meta["generation_type"] = selected
    if strict:
        if selected == "text" and count:
            raise SeedanceAPIError("Text mode does not use reference inputs")
        if selected == "frame" and (count != 1 or not refs["image"]):
            raise SeedanceAPIError("Frame mode needs exactly one start image, without end frame or other references")
        if selected == "reference" and not count:
            raise SeedanceAPIError("Reference mode needs at least one image, video or audio input")
    # Audio is always generated; omit its switch and the cache-only seed.
    return {"model": FLUX, "prompt": prompt, "seconds": str(seconds), "metadata": meta}, refs


def flux_prepare(kwargs):
    body, refs = flux_request(kwargs, strict=True)
    media = [("images", f"image{i}.png", "image/png", image_bytes(value, f"image{i}"))
             for i, value in refs["image"]]
    media.extend(video_media(video, i)[1] for i, video in refs["video"])
    media.extend(("audio_urls", f"audio{i}.wav", "audio/wav", audio_bytes(audio))
                 for i, audio in refs["audio"])
    return body, media
