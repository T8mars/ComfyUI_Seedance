"""Dec 15 contracts: PixVerse V7, Kling 4.5 Preview, Zhenzhen Ideogram and Miaoshou video segmentation."""
import re
from math import isfinite

from .client import SeedanceAPIError
from .h3_comfy import slots, MIB
from .kling_v4 import probe_video
from .ltx_flux31 import video_media
from .nov21_models import audio_bytes, boolean, choice, image_bytes, public_url, text

MIAOSHOU = "comfyui-miaoshou-segment-video"
PIX = "pixverse-v7"
PIX_MODES = ["auto", "text", "frame", "reference"]
PIX_LIMITS = {"image": 30, "video": 5, "audio": 5}
PIX_RES = ["720p", "480p", "1080p", "2k"]
PIX_RATIOS = ["api_default", "auto", "16:9", "4:3", "3:2", "21:9", "1:1", "9:16", "3:4", "2:3"]
KLING = [f"kling-v4.5-preview-{m}" for m in ("t2v", "i2v", "draft-to-video")]
KLING_GENERATION_TYPES = ["frame", "reference"]
KLING_MAX_REFERENCES = 9
KLING_RES = ["1080p", "480p"]
KLING_RATIOS = ["api_default", "21:9", "16:9", "4:3", "1:1", "3:4", "9:16", "adaptive"]
IDEOGRAM = "zhenzhen-ideogram-4.6"
IDEOGRAM_RES = ["1k", "2k", "4k"]
IDEOGRAM_RATIOS = ["3:4", "1:1", "2:3", "3:2", "4:3", "9:16", "16:9", "21:9"]


def seconds(kwargs, maximum, minimum=3):
    value = kwargs.get("seconds", 5)
    if type(value) is not int or not minimum <= value <= maximum:
        raise SeedanceAPIError(f"Duration must be a whole number from {minimum} to {maximum} seconds")
    return str(value)


def pix_request(kwargs, strict=False):
    mode = choice(kwargs, "generation_type", PIX_MODES)
    refs = {kind: slots(kwargs, kind, cap) for kind, cap in PIX_LIMITS.items()}
    counts = {kind: len(items) for kind, items in refs.items()}
    total = sum(counts.values())
    effective = mode
    if mode == "auto":
        effective = "reference" if counts["video"] or counts["audio"] or counts["image"] > 1 else "frame" if counts["image"] else "text"
    prompt = text(kwargs, "prompt", 5000, required=strict and effective != "frame").strip()
    if strict:
        if effective == "text" and total:
            raise SeedanceAPIError("PixVerse text mode does not use reference media")
        if effective == "frame" and (counts["image"] != 1 or total != 1 or refs["image"][0][0] != 1):
            raise SeedanceAPIError("PixVerse frame mode requires image1 only, without video/audio")
        if effective == "reference" and not (counts["image"] or counts["video"]):
            raise SeedanceAPIError("PixVerse reference mode requires an image or video; audio alone is not supported")
    ratio = choice(kwargs, "ratio", PIX_RATIOS)
    meta = {"resolution": choice(kwargs, "resolution", PIX_RES),
            "generate_audio": boolean(kwargs, "generate_audio"), "nsfw_check": boolean(kwargs, "nsfw_check")}
    if effective != "frame" and ratio != "api_default":
        if strict and ratio == "auto" and effective != "reference":
            raise SeedanceAPIError("PixVerse ratio=auto is for reference mode")
        meta["ratio"] = ratio
    if mode != "auto":
        meta["generation_type"] = mode
    body = {"model": PIX, "seconds": seconds(kwargs, 60), "metadata": meta}
    if prompt:
        body["prompt"] = prompt
    return body, refs


def pix_prepare(kwargs):
    body, refs = pix_request(kwargs, strict=True)
    media = []
    for i, value in refs["image"]:
        label = f"image{i}"
        data = image_bytes(value, label, 10 * MIB)
        if max(value.shape[1:3]) > 4096:
            raise SeedanceAPIError(f"{label} longest edge must be <=4096")
        media.append(("images", label + ".png", "image/png", data))
    video_length = 0.0
    for i, value in refs["video"]:
        ext, media_item = video_media(value, i)
        if ext not in {"mp4", "mov"} or len(media_item[3]) > 50 * MIB:
            raise SeedanceAPIError("PixVerse requires MP4/MOV videos of at most 50 MB")
        try:
            info = probe_video(media_item[3], ext)
        except Exception as exc:
            raise SeedanceAPIError("Cannot read PixVerse reference video") from exc
        length = info["duration"]
        if not isfinite(length) or length < 3 or max(info["width"],info["height"]) > 1920:
            raise SeedanceAPIError("PixVerse videos need at least 3 seconds and edges no longer than 1920")
        video_length += length
        media.append(media_item)
    audio_length = 0.0
    for i, value in refs["audio"]:
        encoded = audio_bytes(value, 15 * MIB)
        length = value["waveform"].shape[-1] / value["sample_rate"]
        if length < 3:
            raise SeedanceAPIError("PixVerse reference audio must be at least 3 seconds")
        audio_length += length
        media.append(("audio_urls", f"audio{i}.wav", "audio/wav", encoded))
    if max(video_length, audio_length) > 30.000001:
        raise SeedanceAPIError("PixVerse video and audio each allow at most 30 seconds of total references")
    return body, media


def kling_request(kwargs, strict=False):
    model = choice(kwargs, "model", KLING)
    i2v = model == KLING[1]
    mode = choice(kwargs, "generation_type", KLING_GENERATION_TYPES) if i2v else None
    reference = mode == "reference"
    # Converted combo inputs may not be resolved until the strict execution pass.
    limit = KLING_MAX_REFERENCES if reference else 2 if i2v else 0
    if not strict and ("model" not in kwargs or (i2v and "generation_type" not in kwargs)):
        limit = KLING_MAX_REFERENCES
    refs = slots(kwargs, "image", limit)
    ident = text(kwargs, "draft_task_id").strip()
    if model == KLING[2]:
        if (strict and not ident) or (ident and ("://" in ident or any(c.isspace() for c in ident))):
            raise SeedanceAPIError("Provide the completed Kling 4.5 480p draft task ID, not a URL")
        return {"model": model, "metadata": {"draft_task_id": ident}}, refs
    if ident and (strict or "model" in kwargs):
        raise SeedanceAPIError("draft_task_id is only valid for draft-to-video")
    prompt = text(kwargs, "prompt", required=strict).strip()
    eng = sum(ord(c) < 128 for c in prompt)
    if eng * 22000 + (len(prompt) - eng) * 52000 > 52000 * 22000:
        raise SeedanceAPIError("Kling 4.5 prompt exceeds the documented mixed-language limit")
    if strict and i2v:
        if not refs or refs[0][0] != 1:
            raise SeedanceAPIError("Connect image1 as the first reference" if reference else "Connect image1 as the first frame")
        if reference:
            if any(index != pos for pos, (index, _) in enumerate(refs, 1)):
                raise SeedanceAPIError("Connect image1 through image9 in order without gaps")
            for match in re.finditer(r"(?:图|(?<![a-zA-Z0-9_])Image)\s*([0-9]+)(?![a-zA-Z0-9_])", prompt, re.I):
                number = match.group(1).lstrip("0")
                if not number or len(number) > 1 or int(number) > len(refs):
                    raise SeedanceAPIError(f"Prompt image index must be 1–{len(refs)}")
    # The old watermark widget remains in the saved layout, not in the request.
    meta = {"resolution": choice(kwargs, "resolution", KLING_RES)}
    if i2v:
        meta["generation_type"] = mode
    if not i2v or reference:
        ratio = choice(kwargs, "ratio", KLING_RATIOS)
        if ratio not in ("api_default", "adaptive"):
            meta["ratio"] = ratio
    body = {"model": model, "prompt": prompt, "seconds": seconds(kwargs, 45, minimum=4), "metadata": meta}
    return body, refs


def kling_prepare(kwargs):
    body, refs = kling_request(kwargs, strict=True)
    media = []
    for i, value in refs:
        filename = f"image{i}.png"
        shape = getattr(value, "shape", ())
        if len(shape) == 4 and shape[1] * shape[2] > 32_000_000:
            raise SeedanceAPIError(f"image{i}: Kling 4.5 supports up to 32 million pixels per image")
        data = image_bytes(value, filename, 30 * MIB)
        media.append(("images", filename, "image/png", data))
    return body, media


def ideogram_request(kwargs, strict=False):
    refs = slots(kwargs, "image", 6)
    return {"model": IDEOGRAM, "prompt": text(kwargs, "prompt", required=strict).strip(), "metadata":{
        "ratio": choice(kwargs, "ratio", IDEOGRAM_RATIOS), "resolution": choice(kwargs, "resolution", IDEOGRAM_RES)}}, refs


def segment_request(kwargs, strict=False):
    slots(kwargs, "video", 1)
    if strict and kwargs.get("video1") is None:
        raise SeedanceAPIError("Miaoshou requires one MP4 or MOV video")
    return {"model": MIAOSHOU, "metadata": {}}


def segment_prepare(kwargs):
    body = segment_request(kwargs, strict=True)
    ext, media = video_media(kwargs["video1"], 1)
    if ext not in ("mp4", "mov"):
        raise SeedanceAPIError("Miaoshou accepts only MP4 or MOV video")
    try:
        duration = probe_video(media[3], ext)["duration"]
    except Exception as exc:
        raise SeedanceAPIError("Cannot read Miaoshou source video duration") from exc
    if not isfinite(duration) or not 0 < duration <= 120:
        raise SeedanceAPIError("Miaoshou video duration must be positive and at most 120 seconds")
    return body, [media]


def segment_urls(response):
    # The task may be wrapped by the gateway. result_url is just a preview of clip 1.
    task = response
    for _ in range(3):
        if not isinstance(task, dict):
            break
        content = task.get("content")
        if isinstance(content, dict) and "video_urls" in content:
            urls = content["video_urls"]
            if not isinstance(urls, list) or not urls or not all(public_url(u) for u in urls):
                raise SeedanceAPIError("Invalid Miaoshou video_urls; expected a non-empty list of clip URLs")
            return urls
        task = task.get("data")
    raise SeedanceAPIError("Miaoshou response is missing content.video_urls; cannot verify all clips")
