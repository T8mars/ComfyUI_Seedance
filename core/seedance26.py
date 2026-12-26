"""Seedance 2.6 and MAGI-2 per-task: legacy video requests with ordered references."""

from math import isfinite

from .client import SeedanceAPIError
from .h3_comfy import slots
from .kling_v4 import probe_video
from .ltx_flux31 import video_media
from .nov21_models import audio_bytes, boolean, choice, image_bytes, text

MODELS = [f"seedance-2.6-{tier}-{mode}" for tier in ("flash", "standard", "global-standard", "global-flash")
          for mode in ("t2v", "i2v", "multi")]
LOWPRICE = "seedance-2.6-lowprice"
FLASH_LOWPRICE = "seedance-2.6-flash-lowprice"
LOWPRICE_MODELS = [LOWPRICE, FLASH_LOWPRICE]
LOWPRICE_RESOLUTIONS = ["720p", "1080p"]
MAGI = "magi-2-per-task"
LIMITS = {"image": 30, "video": 10, "audio": 10}
FLASH_LIMITS = {"image": 10, "video": 5, "audio": 5}
MAGI_LIMITS = {"image": 10, "video": 5, "audio": 3}
RATIOS = ["16:9", "9:16", "1:1", "4:3", "3:4", "21:9"]
RESOLUTIONS = ["720p", "1080p", "4k", "native1080p", "native4k", "480p"]
TASK_TYPES = ["auto", "reference", "extend", "edit"]


def request(kwargs, strict=False, *, magi=False):
    model = choice(kwargs, "model", [MAGI] if magi else MODELS)
    mode = "reference" if magi else model.rsplit("-", 1)[-1]
    flash = "-flash-" in model
    overseas = "-global-" in model
    limits = MAGI_LIMITS if magi else FLASH_LIMITS if flash else LIMITS
    if mode in ("i2v", "t2v"):
        limits = {"image": 2 if mode == "i2v" else 0, "video": 0, "audio": 0}
    refs = {family: slots(kwargs, family, cap) for family, cap in limits.items()}
    if strict:
        if mode == "i2v" and kwargs.get("image1") is None:
            raise SeedanceAPIError("I2V requires image1 as the first frame")
        if mode == "multi" and not any(refs.values()):
            raise SeedanceAPIError("Multi requires at least one reference")
    prompt = text(kwargs, "prompt", maximum=15000 if magi else None, required=strict).strip()
    if magi:
        allowed = ["1080p"]
    elif flash and overseas:
        allowed = ["720p", "480p", "native1080p"]
    elif flash:
        allowed = ["720p", "1080p", "480p"]
    else:
        allowed = [value for value in RESOLUTIONS if value != "480p"]
    resolution = choice(kwargs, "resolution", allowed)
    if not overseas:
        # Domestic standard accepts the native names as aliases, not additional output tiers.
        resolution = resolution.removeprefix("native")
    meta = {"resolution": resolution}
    body = {"model": model, "prompt": prompt, "metadata": meta}
    task = None
    if mode == "multi":
        task = choice(kwargs, "omni_reference_task_type", TASK_TYPES if overseas else TASK_TYPES[:-1])
        if strict and task in ("extend", "edit") and not refs["video"]:
            raise SeedanceAPIError(f"{task} requires a reference video")
        meta["omni_reference_task_type"] = task
    if mode == "i2v" or task in ("extend", "edit"):
        meta["ratio"] = "adaptive"
    else:
        meta["ratio"] = choice(kwargs, "ratio", RATIOS if magi else RATIOS + ["adaptive"])
    if overseas and (task == "edit" or boolean(kwargs, "auto_duration")):
        meta["duration"] = -1
    else:
        seconds = kwargs.get("seconds", 5)
        if type(seconds) is not int or not 4 <= seconds <= 30:
            raise SeedanceAPIError("seconds must be an integer from 4 to 30")
        body["seconds"] = str(seconds)
    if not magi:
        meta["generate_audio"] = boolean(kwargs, "generate_audio") if "generate_audio" in kwargs else True
    if overseas:
        seed = kwargs.get("seed", 0)
        if type(seed) is not int or not 0 <= seed <= 2147483647:
            raise SeedanceAPIError("Expected an integer seed from 0 to 2147483647")
        meta.update(seed=seed, return_last_frame=boolean(kwargs, "return_last_frame"))
    return body, refs


def lowprice_request(kwargs, strict=False):
    """LowPrice accepts references, not i2v keyframes or Standard content blocks."""
    model = choice(kwargs, "model", LOWPRICE_MODELS)
    prompt = text(kwargs, "prompt", maximum=15000, required=strict).strip()
    seconds = kwargs.get("seconds", 5)
    if type(seconds) is not int or not 4 <= seconds <= 30:
        raise SeedanceAPIError("seconds must be an integer from 4 to 30")
    metadata = {"resolution": choice(kwargs, "resolution", LOWPRICE_RESOLUTIONS),
                "ratio": choice(kwargs, "ratio", RATIOS)}
    limits = FLASH_LIMITS if model == FLASH_LOWPRICE else LIMITS
    refs = {family: slots(kwargs, family, cap) for family, cap in limits.items()}
    return {"model": model, "prompt": prompt, "seconds": str(seconds), "metadata": metadata}, refs


def prepare_lowprice(kwargs):
    body, refs = lowprice_request(kwargs, strict=True)
    # Only the original LowPrice contract specifies per-clip and per-family duration limits.
    return body, _encode_references(refs, check_duration=body["model"] == LOWPRICE, combined_limit=False)


def prepare(kwargs, *, magi=False):
    body, refs = request(kwargs, strict=True, magi=magi)
    return body, _encode_references(refs, check_duration=not magi,
                                    combined_limit=not magi and "-flash-" not in body["model"])


def _encode_references(refs, *, check_duration, combined_limit):
    media = [("images", f"image{i}.png", "image/png", image_bytes(value, f"image{i}"))
             for i, value in refs["image"]]
    durations = {"video": 0.0, "audio": 0.0}
    for i, value in refs["video"]:
        ext, item = video_media(value, i)
        if check_duration:
            try:
                length = probe_video(item[3], ext)["duration"]
            except Exception as exc:
                raise SeedanceAPIError(f"Cannot read video{i} duration") from exc
            _add_duration(durations, "video", length)
        media.append(item)
    for i, value in refs["audio"]:
        wav = audio_bytes(value)
        if check_duration:
            _add_duration(durations, "audio", value["waveform"].shape[-1] / value["sample_rate"])
        media.append(("audio_urls", f"audio{i}.wav", "audio/wav", wav))
    if combined_limit and sum(durations.values()) > 30 + 1e-6:
        raise SeedanceAPIError("Standard reference video and audio together cannot exceed 30 seconds")
    return media


def _add_duration(durations, family, length):
    if not isfinite(length) or not 2 <= length <= 30:
        raise SeedanceAPIError(f"Each reference {family} must be 2–30 seconds")
    durations[family] += length
    if durations[family] > 30 + 1e-6:
        raise SeedanceAPIError(f"Reference {family} total cannot exceed 30 seconds")
