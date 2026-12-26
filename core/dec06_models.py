"""Dec 6 media contracts from api.seedance.nz/docs/llms.txt."""
from math import isfinite
import mimetypes
import re

from .client import SeedanceAPIError
from .h3_comfy import slots
from .kling_v4 import probe_video
from .media import video_to_bytes
from .nov21_models import audio_bytes, boolean, choice, image_bytes, text

RMBG = "comfyui-rmbg3-background-removal"
BEN3 = "comfyui-ben3-background-removal"
FLASH = "comfyui-flashvsr-plus-2k"
RELAY = "comfyui-relayvsr-x2"
ALPHA_LIMITS_MP = {RMBG: 50, BEN3: 64}
RELAY_DURATION_LIMITS = {(1920, 1080): {24: 26, 30: 21}, (1280, 720): {24: 60, 30: 48}}
KANDINSKY = "comfyui-kandinsky-imagesr-2"
KREA2 = "comfyui-moss-krea2"
GUANLAN = "comfyui-moss-guanlan"
KREA2_RATIOS = ["3:4", "1:1", "4:3", "16:9", "9:16"]
KREA2_RES = ["1k", "2k", "4k"]
ALIYUN = "aliyun-video-superres"
MOSS = "comfyui-moss-portrait"
MOSS_RATIOS = ["3:4", "1:1", "2:3", "3:2", "4:3", "9:16", "16:9", "21:9"]
WONDER = "comfyui-wonder-3.5"
UPSCALERS = (KANDINSKY, WONDER)
FLUX = "flux-3.1-image"
RECRAFT = "recraft-v2"
MAI = "mai-transcribe-2.5"
CHAT = ("qwen/qwen4-35b-a3b", "minimax/minimax-m4", "zhenzhen/muse-spark-open")
VIVIX = ["vivix-w1.2-global" + tier for tier in ("", "-auto", "-fast", "-ultrafast")]
PIXVERSE = ["pixverse-v6-max" + region + "-" + mode for region in ("", "-global") for mode in ("t2v", "i2v")]
VIVIX_MODES = ["auto", "text", "frame", "reference"]
VIVIX_RES = ["720p", "1080p", "1440p"]
VIVIX_RATIOS = ["16:9", "9:16", "1:1", "4:3", "3:4"]
VIVIX_CAPS = {"image": 8, "video": 4, "audio": 4}
PIX_RES = ["720p", "360p", "540p", "1080p"]
PIX_RATIOS = ["16:9", "4:3", "1:1", "3:4", "9:16", "2:3", "3:2", "21:9"]
FLUX_RES = ["1K", "1.5K", "2K", "2.5K", "3.5K", "4K"]
FLUX_RATIOS = ["1:1", "21:9", "2:1", "16:9", "3:2", "7:5", "4:3", "5:4", "4:5",
                "3:4", "5:7", "2:3", "9:16", "1:2", "9:21"]
RECRAFT_RATIOS = ["1:1", "2:1", "1:2", "3:2", "2:3", "4:3", "3:4", "5:4", "4:5", "16:9", "9:16"]
MAI_FORMATS = ["json", "verbose_json"]
MAI_TIMESTAMPS = ["none", "segment", "word", "segment+word"]


def number(options, field, low, high, default):
    value = options.get(field, default)
    if type(value) is not int or not low <= value <= high:
        raise SeedanceAPIError(f"{field} must be an integer in {low}..{high}")
    return value


def image_request(kind, kwargs, strict=False):
    data = {"model": kind}
    cap = 10 if kind == FLUX else 1 if kind in (*ALPHA_LIMITS_MP, *UPSCALERS) else 0
    images = slots(kwargs, "image", cap)
    if kind in (MOSS, KREA2, GUANLAN):
        data["prompt"] = text(kwargs, "prompt", 4000, required=strict).strip()
        ratios = MOSS_RATIOS if kind == MOSS else KREA2_RATIOS
        data["metadata"] = {"ratio": choice(kwargs, "ratio", ratios)}
        if kind in (KREA2, GUANLAN):
            data["metadata"]["resolution"] = choice(kwargs, "resolution", KREA2_RES)
    if kind in (FLUX, RECRAFT):
        data["prompt"] = text(kwargs, "prompt", 10000, required=strict).strip()
    if kind == RECRAFT:
        data["aspect_ratio"] = choice(kwargs, "aspect_ratio", RECRAFT_RATIOS)
    if kind == FLUX:
        for field, supported in (("aspect_ratio", FLUX_RATIOS), ("resolution", FLUX_RES),
                                 ("quality", ["high", "low"]), ("output_format", ["jpeg", "png"])):
            selected = choice(kwargs, field, ["api_default", *supported])
            if selected != "api_default":
                data[field] = selected
        seed = number(kwargs, "seed", -1, 2**53 - 1, -1)
        if seed != -1:
            data["seed"] = seed
    if kind in (*ALPHA_LIMITS_MP, *UPSCALERS):
        if strict and len(images) != 1:
            raise SeedanceAPIError("Connect exactly one image")
        if kind == RMBG:
            prompt = text(kwargs, "prompt", 300).strip()
            if prompt:
                data["prompt"] = prompt
        elif kind in UPSCALERS:
            data["metadata"] = {"resolution": choice(kwargs, "resolution", ["2k", "4k"])}
    return data, images


def encode_images(kind, images, body):
    result = []
    for index, image in images:
        shape = getattr(image, "shape", ())
        if len(shape) == 4:
            height, width = shape[1:3]
            limit = ALPHA_LIMITS_MP.get(kind)
            if limit and (min(height, width) < 256 or height * width > limit * 1_000_000):
                raise SeedanceAPIError(f"{kind} requires both sides >=256px and at most {limit} MP")
            if kind == KANDINSKY:
                cap = {"2k": 2048, "4k": 4096}[body["metadata"]["resolution"]]
                if max(height, width) >= cap:
                    raise SeedanceAPIError(f"Input long edge must be below {cap}px for the selected resolution")
            if kind == WONDER:
                if shape[0] != 1 or shape[-1] != 3:
                    raise SeedanceAPIError("Wonder requires one RGB image without an alpha channel")
                if (min(height, width) < 64 or max(height, width) > 8192 or height * width > 32_000_000
                        or max(height, width) > 10 * min(height, width)):
                    raise SeedanceAPIError("Wonder requires 64–8192 px per edge, at most 32 MP and 10:1")
        data = image_bytes(image, f"image{index}", maximum=20 * 1024 * 1024 if kind == WONDER else None)
        result.append((index, data))
    return result


def video_request(family, kwargs, strict=False):
    if family in {"flash", "relay", "aliyun"}:
        src = kwargs.get("video1")
        metadata = {}
        model = {"flash": FLASH, "relay": RELAY, "aliyun": ALIYUN}[family]
        if family == "aliyun":
            slots(kwargs, "video", 1)
            metadata["bitrate"] = number(kwargs, "bitrate", 1, 20, 10)
        if family == "relay":
            detail = kwargs.get("detail", 0.75)
            if type(detail) not in (int, float) or not 0.5 <= detail <= 1:
                raise SeedanceAPIError("RelayVSR detail must be a number in 0.5..1.0")
            metadata["detail"] = detail
        if strict and src is None:
            raise SeedanceAPIError("Connect one MP4 or MOV video")
        return {"model": model, "metadata": metadata}, {
            "image": [], "video": [(1, src)] if src is not None else [], "audio": []}
    pix = family == "pixverse"
    data = {"model": choice(kwargs, "model", PIXVERSE if pix else VIVIX),
            "prompt": text(kwargs, "prompt", required=strict).strip(),
            # The legacy API uses its existing string seconds field.
            "seconds": str(number(kwargs, "seconds", 1 if pix else 5, 15, 5)),
            "metadata": {"resolution": choice(kwargs, "resolution", PIX_RES if pix else VIVIX_RES)}}
    meta = data["metadata"]
    limits = {"image": 1, "video": 0, "audio": 0} if pix else VIVIX_CAPS
    refs = {family: slots(kwargs, family, cap) for family, cap in limits.items()}
    images, has_av = refs["image"], bool(refs["video"] or refs["audio"])
    if pix:
        meta["generate_audio"] = boolean({"generate_audio": kwargs.get("generate_audio", True)}, "generate_audio")
        mode = "frame" if data["model"].endswith("-i2v") else "text"
        if mode == "text":
            meta["ratio"] = choice(kwargs, "ratio", PIX_RATIOS)
    else:
        meta["ratio"] = choice(kwargs, "ratio", VIVIX_RATIOS)
        meta["peMode"] = choice(kwargs, "pe_mode", ["standard", "enhanced"])
        seed = number(kwargs, "seed", -1, 2147483647, -1)
        if seed != -1:
            meta["seed"] = seed
        mode = choice(kwargs, "generation_type", VIVIX_MODES)
        if mode != "auto":
            meta["generation_type"] = mode
        else:
            mode = "reference" if has_av or len(images) >= 3 else "frame" if images else "text"
    if strict:
        if mode == "text" and (images or has_av):
            raise SeedanceAPIError("Text mode does not accept image, video or audio inputs")
        if mode == "frame" and (has_av or [index for index, _ in images] not in ([1], [1, 2])):
            raise SeedanceAPIError("Frame mode requires image1 first, with no video or audio")
        if mode == "reference" and not (images or has_av):
            raise SeedanceAPIError("Reference mode needs at least one image, video or audio")
    return data, refs


def validate_relay_source(data, ext):
    if ext not in {"mp4", "mov"}:
        raise SeedanceAPIError("RelayVSR needs MP4 or MOV")
    try:
        source = probe_video(data, ext, include_fps=True)
    except Exception as exc:
        raise SeedanceAPIError("RelayVSR could not read the video stream; use a valid MP4 or MOV") from exc
    size = tuple(sorted((source["width"], source["height"]), reverse=True))
    duration, fps = source["duration"], source["fps"]
    if not (isfinite(duration) and 0 < duration <= 60 and 0 < size[1] <= size[0] <= 1920
            and isfinite(fps) and 0 < fps <= 30):
        raise SeedanceAPIError("RelayVSR needs a video <=60s, <=30 fps, with long edge <=1920px")
    # Apply only the exact limits stated in the API table. Other profiles are decided by the server.
    limit = RELAY_DURATION_LIMITS.get(size, {}).get(fps, 60)
    if duration > limit:
        raise SeedanceAPIError(f"RelayVSR {size[0]}x{size[1]} at {fps:g} fps supports at most {limit}s")


def prepare_video(family, kwargs):
    body, refs = video_request(family, kwargs, strict=True)
    media = [("images", f"image{index}.png", "image/png", image_bytes(image, f"image{index}"))
             for index, image in refs["image"]]
    for index, video in refs["video"]:
        data, ext = video_to_bytes(video)
        if family == "aliyun":
            if ext not in {"mp4", "mov"} or len(data) > 1024 * 1000 * 1000:
                raise SeedanceAPIError("Aliyun requires one MP4/MOV up to 1024 MB")
            source = probe_video(data, ext)
            w, h = source["width"], source["height"]
            if min(w, h) < 360 or w * h > 3584000:
                raise SeedanceAPIError("Aliyun requires a short edge >=360 px and at most 3,584,000 pixels")
        if family == "relay":
            validate_relay_source(data, ext)
        if family == "flash":
            if ext not in {"mp4", "mov"}:
                raise SeedanceAPIError("FlashVSR+ needs MP4 or MOV")
            source = probe_video(data, ext)
            duration = source["duration"]
            if not isfinite(duration) or not 0 < duration <= 60 or max(source["width"], source["height"]) >= 2560:
                raise SeedanceAPIError("FlashVSR+ needs video <=60s with the long edge below 2560px")
        filename = f"video{index}.{ext}"
        media.append(("video_url", filename, mimetypes.guess_type(filename)[0] or "video/mp4", data))
    media.extend(("audio_urls", f"audio{index}.wav", "audio/wav", audio_bytes(audio))
                 for index, audio in refs["audio"])
    return body, media


def mai_fields(kwargs):
    fmt = choice(kwargs, "response_format", MAI_FORMATS)
    language = text(kwargs, "language").strip().lower()
    if language and not re.fullmatch(r"[a-z]{2}", language):
        raise SeedanceAPIError("language must be a two-letter ISO-639-1 code or blank")
    stamps = choice(kwargs, "timestamps", MAI_TIMESTAMPS)
    diarize = boolean(kwargs, "diarize")
    if fmt != "verbose_json" and (stamps != "none" or diarize):
        raise SeedanceAPIError("Timestamps and diarization require verbose_json")
    extra = [("language", language)] if language else []
    if stamps != "none":
        extra.extend(("timestamp_granularities[]", stamp) for stamp in stamps.split("+"))
    if diarize:
        extra.append(("diarize", "true"))
    return fmt, extra
