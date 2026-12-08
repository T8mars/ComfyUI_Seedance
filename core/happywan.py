"""HappyWan request and ordered local media validation from the Seedance API docs."""
from math import isfinite

from .client import SeedanceAPIError
from .h3_comfy import slots
from .kling_v4 import probe_video
from .media import video_to_bytes
from .nov21_models import audio_bytes, boolean, choice, image_bytes, text


MODELS = [f"happywan{region}-{tier}-{mode}" for region in ("", "-global")
          for tier in ("standard", "prime") for mode in ("t2v", "i2v", "r2v")]
CAPS = {"image": 50, "video": 10, "audio": 10}
RESOLUTIONS = ["720p", "480p", "1080p"]
RATIOS = ["adaptive", "16:9", "9:16", "4:3", "3:4", "1:1", "21:9"]
DURATIONS = ["fixed", "auto"]
TASKS = ["reference", "edit", "extend"]


def request(kwargs, strict=False):
    model = choice(kwargs, "model", MODELS)
    mode = model.rsplit("-", 1)[1]
    prime = "-prime-" in model
    prompt = text(kwargs, "prompt", 20000, required=strict).strip()
    ratio = choice(kwargs, "ratio", RATIOS)
    duration = choice(kwargs, "duration_mode", DURATIONS)
    task = choice(kwargs, "reference_task_type", TASKS if prime else TASKS[:2]) if mode == "r2v" else None
    refs = {family: slots(kwargs, family, cap) for family, cap in CAPS.items()}
    image, video, audio = (refs[kind] for kind in CAPS)
    if strict:
        if mode == "t2v" and (image or video or audio):
            raise SeedanceAPIError("HappyWan t2v does not take reference media")
        if mode == "i2v" and ([i for i,_ in image] not in ([1], [1,2]) or video or audio):
            raise SeedanceAPIError("HappyWan i2v needs image1, optionally image2, and no reference video/audio")
        if mode == "r2v" and not (image or video or audio):
            raise SeedanceAPIError("HappyWan r2v needs at least one image, video, or audio reference")
        if task in {"edit", "extend"} and not video:
            raise SeedanceAPIError(f"HappyWan {task} requires a source video")
    if task in {"edit", "extend"}:
        ratio = "adaptive"
    meta = {"resolution": choice(kwargs, "resolution", RESOLUTIONS), "ratio": ratio,
            "generate_audio": boolean({"generate_audio": kwargs.get("generate_audio", True)}, "generate_audio")}
    body = {"model": model, "prompt": prompt, "metadata": meta}
    if task is not None:
        meta["reference_task_type"] = task
    if task == "edit" or duration == "auto" and prime:
        meta["duration"] = -1
    elif duration == "auto":
        raise SeedanceAPIError("Automatic duration requires a Prime model, or Standard in edit mode")
    else:
        seconds = kwargs.get("seconds", 5)
        if type(seconds) is not int or not 2 <= seconds <= 45:
            raise SeedanceAPIError("HappyWan duration must be 2–45 whole seconds")
        # The legacy video endpoint uses its existing string seconds field.
        body["seconds"] = str(seconds)
    return body, refs


def check_durations(kind, durations):
    if any(not isfinite(t) or not 2 <= t <= 45 for t in durations):
        raise SeedanceAPIError(f"Each HappyWan reference {kind} must be 2–45 seconds")
    if sum(durations) > 45:
        raise SeedanceAPIError(f"Total HappyWan reference {kind} duration must not exceed 45 seconds")


def prepare(kwargs):
    body, refs = request(kwargs, strict=True)
    # The 30 MB per-image constraint in the published contract is for i2v.
    maximum = 30 * 1_000_000 if body["model"].endswith("-i2v") else None
    media = [("images", f"image{index}.png", "image/png", image_bytes(pic, f"image{index}", maximum))
             for index, pic in refs["image"]]
    vd, ad = [], []
    for index, source in refs["video"]:
        data, ext = video_to_bytes(source)
        if ext not in {"mp4", "mov"} or len(data) > 100 * 1_000_000:
            raise SeedanceAPIError(f"video{index} must be MP4/MOV and no larger than 100 MB")
        try:
            info = probe_video(data, ext, include_fps=True)
        except Exception as exc:
            raise SeedanceAPIError(f"Could not read HappyWan reference video{index}") from exc
        if not isfinite(info["fps"]) or not 24 <= info["fps"] <= 60:
            raise SeedanceAPIError(f"video{index} must be 24–60 fps")
        vd.append(info["duration"])
        media.append(("video_url", f"video{index}.{ext}", "video/mp4" if ext == "mp4" else "video/quicktime", data))
    check_durations("video", vd)
    for index, source in refs["audio"]:
        data = audio_bytes(source, maximum=15 * 1_000_000)
        ad.append(source["waveform"].shape[-1] / source["sample_rate"])
        media.append(("audio_urls", f"audio{index}.wav", "audio/wav", data))
    check_durations("audio", ad)
    return body, media
