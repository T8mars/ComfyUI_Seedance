"""Input and output contracts for the hosted ComfyUI studio workflows."""

from io import BytesIO
from math import isfinite
import wave

import torch

from .client import SeedanceAPIError
from .dec06_models import number
from .h3_comfy import slots
from .media import video_to_bytes
from .nov21_models import boolean, choice, image_bytes, text
from .seedance26 import _encode_references

MIB = 1024 * 1024
MB = 1000 * 1000
TRYON = "comfyui-qwen-2511-tryon"
CARD = "comfyui-character-card"
ANIME = "comfyui-anime-to-photo"
INPAINT = "comfyui-flux-2-klein-inpaint"
INDEX = "comfyui-indextts2"
VOX = "comfyui-voxcpm2"
LOW25 = "seedance-2.5-lowprice"
AVATAR = "comfyui-h3-selflift-avatar"
SCENE = "comfyui-h3-selflift-scene"
DUAL = "comfyui-h3-selflift-dual"
MV = "comfyui-h3-selflift-mv"
AUDIO = "comfyui-h3-audio"
CONTINUE = "comfyui-h3-continue"
PERSON = "comfyui-h3-person-swap"
SWAP = "comfyui-h3-character-swap"
DANCE = "comfyui-wan-animate-dance"
MOTION = "comfyui-wan-animate-motion"
DEPTH = "comfyui-depthcrafter"

RATIOS = ["16:9", "9:16", "1:1", "3:4", "4:3", "2:3", "3:2", "21:9"]
PIXELS = ["0.5MP", "1MP", "1.5MP", "2MP"]
SCENE_RES = ["480p", "640p", "720p", "832p", "1024p"]
# Count only numbered inputs; previous_video is a separate, non-numbered context.
CAPS = {
    LOW25: (30, 0, 10), AVATAR: (1, 0, 1), SCENE: (2, 0, 1), AUDIO: (9, 0, 1),
    CONTINUE: (9, 3, 3), PERSON: (9, 1, 0), SWAP: (2, 1, 0), DUAL: (1, 0, 0),
    MV: (3, 0, 1), DANCE: (1, 1, 0), MOTION: (2, 1, 0), DEPTH: (0, 1, 0),
}
VOICE_COUNTS = {INDEX: 2, VOX: 1}
IMAGE_COUNTS = {TRYON: 2, CARD: 6, ANIME: 1, INPAINT: 1}


def socket_hint(model, family, i):
    if family == "audio":
        if model in VOICE_COUNTS:
            return ("音色" if i == 1 else "情绪") + "参考，3–8 秒，16–48 kHz，单声道或双声道。"
        if model == LOW25:
            return "音频参考"
        if model in (SCENE, AUDIO):
            return "驱动音频，按起止时间截取。"
        return "5 秒音频，自动转为 48 kHz 双声道 PCM WAV。"
    if family == "video":
        return {DEPTH: "16:9、24 fps、1–12 秒，最高 1280×720。",
                CONTINUE: "参考视频，640×360、24 fps、5 秒，有音轨。不是上一段视频。",
                PERSON: "原视频，640×360、24 fps，有音轨，与所选时长一致。",
                DANCE: "512×512、24 fps、49 帧 MP4。"}.get(model, "单人动作 MP4，不超过 50 MB。")
    if model == TRYON:
        return "人物照，3:4 竖图。" if i == 1 else "服装参考图，长宽比不超过 2。"
    if model in (SWAP, MOTION):
        return "角色图" if i == 1 else "可选的正脸特写"
    if model == SCENE:
        return "人像" if i == 1 else "可选的场景图"
    if model in (DANCE, ANIME, INPAINT):
        return "1024×1024 RGB"
    if model == CARD:
        return "同一角色的图片，最多 6 张。"
    if model == LOW25:
        return "图片参考，不是首尾帧。"
    return "640×360 不透明图片"


def required_inputs(model):
    if model in VOICE_COUNTS:
        return [f"audio{i}" for i in range(1, VOICE_COUNTS[model] + 1)]
    if model in IMAGE_COUNTS:
        return {TRYON: ["image1", "image2"], INPAINT: ["image1", "mask"]}.get(model, ["image1"])
    if model == LOW25:
        return []
    names = [] if model == DEPTH else ["image1"]
    if model == MV:
        names += ["image2", "image3"]
    if model in (AVATAR, SCENE, AUDIO, MV):
        names.append("audio1")
    if model in (SWAP, PERSON, MOTION, DANCE, DEPTH):
        names.append("video1")
    return names


def require(model, options):
    for name in required_inputs(model):
        if options.get(name) is None:
            raise SeedanceAPIError(f"{model}: connect {name}")


def image_plan(model, options, strict=False):
    if strict:
        require(model, options)
    body = {"model": model}
    if model in (TRYON, INPAINT):
        prompt = text(options, "prompt", 300, required=strict and model == INPAINT).strip()
        if prompt:
            body["prompt"] = prompt
    return body, slots(options, "image", IMAGE_COUNTS[model])


def inpaint_png(image, mask):
    from PIL import Image

    if not isinstance(mask, torch.Tensor) or tuple(mask.shape) not in ((1024, 1024), (1, 1024, 1024)):
        raise SeedanceAPIError("Connect a 1024×1024 MASK; white pixels are repainted")
    if not torch.isfinite(mask).all() or not torch.isfinite(image).all():
        raise SeedanceAPIError("Image and mask must be finite")
    repaint = mask.reshape(1024, 1024).cpu() >= .5
    if not repaint.any() or repaint.all():
        raise SeedanceAPIError("Draw a mask that includes both the replacement and the retained area")
    pixels = (image[0, :, :, :3].detach().cpu().clamp(0, 1) * 255).round().byte().numpy()
    png = Image.fromarray(pixels)
    png.putalpha(Image.fromarray((~repaint).byte().mul(255).numpy()))
    buf = BytesIO()
    png.save(buf, format="PNG")
    return buf.getvalue()


def encode_image(model, index, image, mask=None):
    if not isinstance(image, torch.Tensor) or image.ndim != 4 or image.shape[0] != 1 or image.shape[3] not in (3, 4):
        raise SeedanceAPIError(f"image{index}: expected one RGB or RGBA image")
    _, h, w, channels = image.shape
    if model == TRYON:
        if not 256 <= min(h, w) <= max(h, w) <= 2048 or channels != 3:
            raise SeedanceAPIError("Try-on requires RGB images, 256–2048 pixels per side")
        if index == 1 and abs(w * 4 - h * 3) > h * 3 * .01:
            raise SeedanceAPIError("image1: expected a 3:4 portrait (±1%)")
        if index == 2 and max(h, w) > 2 * min(h, w):
            raise SeedanceAPIError("image2: garment aspect ratio must be between 1:2 and 2:1")
    elif model == CARD:
        if min(h, w) < 256 or max(h, w) > 4096 or w * h > 4194304:
            raise SeedanceAPIError("Character card: 256–4096 per side, up to 4,194,304 pixels per image")
    elif model in (ANIME, DANCE, INPAINT):
        if (w, h) != (1024, 1024) or (model == ANIME and channels != 3):
            raise SeedanceAPIError("Expected one 1024×1024 RGB image")
        if model == INPAINT:
            return inpaint_png(image, mask)
    elif model not in (SWAP, MOTION, SCENE) and (w, h) != (640, 360):
        raise SeedanceAPIError(f"image{index} must be 640×360")
    if channels == 4:
        if model == SCENE:
            alpha = image[..., 3:4]
            image = image[..., :3] * alpha + (1 - alpha)
        elif not torch.all(image[..., 3] == 1):
            raise SeedanceAPIError(f"image{index} must be opaque")
    limit = 30 * MIB if model == SCENE else 20 * (MB if model in (*IMAGE_COUNTS, SWAP, MOTION, DANCE) else MIB)
    return image_bytes(image, f"image{index}", limit)


def voice_plan(model, options, strict=False):
    if strict:
        require(model, options)
    slots(options, "audio", VOICE_COUNTS[model])
    return {"model": model, "prompt": text(options, "prompt", 48, required=strict).strip()}


def encode_wav(model, audio, metadata):
    """Write PCM16 explicitly. Do not rely on the installed torchaudio backend's default format."""
    rate = audio.get("sample_rate") if isinstance(audio, dict) else None
    data = audio.get("waveform") if isinstance(audio, dict) else None
    if (type(rate) is not int or rate <= 0 or not isinstance(data, torch.Tensor) or data.ndim != 3
            or data.shape[0] != 1 or data.shape[1] < 1 or data.shape[2] < 1 or not torch.isfinite(data).all()):
        raise SeedanceAPIError("Connect one finite AUDIO clip")
    count, samples = data.shape[1:]
    duration = samples / rate
    limit = 2 * MIB
    if model in VOICE_COUNTS:
        if count > 2 or not 16000 <= rate <= 48000 or not 3 <= duration <= 8:
            raise SeedanceAPIError("Voice reference: 3–8 seconds, 16–48 kHz, mono or stereo")
    else:
        if model in (SCENE, AUDIO):
            if duration < metadata["end_time"]:
                raise SeedanceAPIError("Audio is shorter than the requested end_time")
            limit = 50 * MIB if model == SCENE else 12 * MIB
        elif samples != rate * 5:
            raise SeedanceAPIError("A 5-second audio clip is required")
        if model != SCENE:
            if count > 2 or duration > 60:
                raise SeedanceAPIError("H3 accepts up to 60 seconds of mono or stereo source audio")
            if rate != 48000:
                from math import gcd
                from scipy.signal import resample_poly
                factor = gcd(rate, 48000)
                data = torch.from_numpy(resample_poly(data.detach().float().cpu().numpy(),
                                                      48000 // factor, rate // factor, axis=-1))
                rate = 48000
            if count == 1:
                data = data.expand(-1, 2, -1)
    if data.numel() * 2 + 44 > limit:
        raise SeedanceAPIError(f"Reference WAV exceeds {limit // MIB} MiB")
    pcm = (data[0].detach().cpu().float().clamp(-1, 1) * 32767).round().short()
    stream = BytesIO()
    with wave.open(stream, "wb") as wav:
        wav.setnchannels(pcm.shape[0])
        wav.setframerate(rate)
        wav.setsampwidth(2)
        wav.writeframes(pcm.t().contiguous().numpy().astype("<i2", copy=False).tobytes())
    return stream.getvalue()


def video_plan(model, options, strict=False):
    if strict:
        require(model, options)
    refs = {name: slots(options, name, max_count) for name, max_count in zip(("image", "video", "audio"), CAPS[model])}
    meta = {}
    body = {"model": model, "metadata": meta}
    if model not in (SWAP, MOTION, DANCE, DEPTH):
        body["prompt"] = text(options, "prompt", None if model == LOW25 else 5000, required=strict).strip()
    if model == LOW25:
        body["seconds"] = str(number(options, "seconds", 4, 30, 5))
        meta.update(resolution=choice(options, "resolution", ["720p"]), ratio=choice(options, "ratio", RATIOS[:2]))
    if model in (SCENE, AUDIO):
        scene = model == SCENE
        resolution = choice(options, "resolution", SCENE_RES if scene else ["1MP", "0.5MP", "1.5MP", "2MP"])
        start = number(options, "start_time", 0, 59, 0)
        end = number(options, "end_time", 1, 60, 5)
        maximum = 5 if resolution == "1024p" else 14 if scene else 15
        if (strict or {"start_time", "end_time", "resolution"} <= options.keys()) and not 1 <= end-start <= maximum:
            raise SeedanceAPIError(f"Choose a clip lasting 1–{maximum} seconds")
        meta.update(resolution=resolution, ratio=choice(options, "ratio", RATIOS), start_time=start, end_time=end)
        if not scene:
            meta["lip_sync"] = boolean(options, "lip_sync")
    if model in (CONTINUE, PERSON):
        context = boolean(options, "context_enabled")
        previous = options.get("previous_video")
        if strict and context != (previous is not None):
            raise SeedanceAPIError("Connect previous_video only when context_enabled is on")
        res = choice(options, "resolution", PIXELS)
        seconds = number(options, "duration_seconds", 5, 15, 5)
        if seconds not in (5, 10, 15):
            raise SeedanceAPIError("duration_seconds must be 5, 10 or 15")
        meta.update(context_enabled=context, resolution=res, duration_seconds=seconds)
        if model == CONTINUE:
            if strict and (seconds != 5 or res != "0.5MP") and (len(refs["image"]) > 1 or refs["audio"] or refs["video"]):
                raise SeedanceAPIError("Additional references require 0.5MP and 5 seconds")
            meta.update(action_enabled=boolean(options, "action_enabled"),
                        ratio=choice(options, "ratio", ["9:16", "16:9", *RATIOS[2:]]))
        else:
            if res in PIXELS[2:] and seconds != 5:
                raise SeedanceAPIError("1.5MP and 2MP person swap only support 5 seconds")
            meta["source_compression"] = choice(options, "source_compression", ["0.5MP", "0.25MP"])
    if model in (AUDIO, CONTINUE, PERSON) and boolean(options, "enhance_prompt"):
        body["enhance_prompt"] = True
    if model in (SWAP, MOTION):
        if model == SWAP:
            resolution = number(options, "reference_resolution", 320, 640, 400)
            for key in ("jitter_model", "jitter_prompt", "landscape", "motion_restore"):
                meta[key] = boolean(options, key)
        else:
            resolution = number(options, "reference_resolution", 320, 640, 640)
            if resolution not in (320, 480, 640):
                raise SeedanceAPIError("Wan reference_resolution must be 320, 480 or 640")
        cap = 1080 if model == MOTION and resolution in (320, 480) else 720
        if not strict and model == MOTION and "reference_resolution" not in options:
            cap = 1080
        skip = options.get("skip_first_frames", 0)
        if type(skip) is not int or skip < 0:
            raise SeedanceAPIError("skip_first_frames must be a nonnegative integer")
        meta.update(reference_resolution=resolution, skip_first_frames=skip,
                    frame_load_cap=number(options, "frame_load_cap", 24, cap, 120))
    return body, refs


def video_part(model, source, metadata, label):
    import av

    data, ext = video_to_bytes(source)
    if ext not in (("mp4", "mov") if model == DEPTH else ("mp4",)):
        raise SeedanceAPIError(f"{label}: expected MP4" + (" or MOV" if model == DEPTH else ""))
    if model in (MOTION, SWAP) and len(data) > 50 * MB:
        raise SeedanceAPIError("Motion source exceeds 50 MB")
    if model in (PERSON, CONTINUE) and len(data) > 40 * MIB:
        raise SeedanceAPIError("H3 source exceeds 40 MiB")
    with av.open(BytesIO(data)) as container:
        if not container.streams.video:
            raise SeedanceAPIError(f"{label}: missing video stream")
        stream = container.streams.video[0]
        w, h = stream.width, stream.height
        fps = float(stream.average_rate or 0)
        duration = (float(stream.duration * stream.time_base) if stream.duration is not None
                    else (container.duration or 0) / av.time_base)
        if not isfinite(duration) or duration <= 0:
            raise SeedanceAPIError(f"{label}: unknown duration")
        if model in (SWAP, MOTION):
            if metadata["frame_load_cap"] + metadata["skip_first_frames"] > round(duration * 24):
                raise SeedanceAPIError("Requested frames exceed the selected video's available length at 24 fps")
        elif abs(fps - 24) > .001:
            raise SeedanceAPIError(f"{label}: expected 24 fps")
        elif model == DEPTH:
            if w*9 != h*16 or w > 1280 or not 1 <= duration <= 12:
                raise SeedanceAPIError("DepthCrafter: 16:9, at most 1280×720, 1–12 seconds")
        elif model == DANCE:
            if (w, h) != (512, 512) or sum(1 for _ in container.decode(video=0)) != 49:
                raise SeedanceAPIError("Dance requires a 512×512 MP4 with exactly 49 frames")
        elif not container.streams.audio:
            raise SeedanceAPIError(f"{label} must include an audio track")
        elif label == "previous_video":
            if min(w, h) < 320 or max(w, h) > 1120 or w*h > 550000 or not 4 <= duration <= 5.4:
                raise SeedanceAPIError("previous_video: 4–5.4 s, each side 320–1120, at most 550,000 pixels")
        else:
            seconds = 5 if model == CONTINUE else metadata["duration_seconds"]
            if (w, h) != (640, 360) or abs(duration - seconds) > .001:
                raise SeedanceAPIError(f"{label} must be 640×360 and {seconds} seconds")
    return "video_url", f"{label}.{ext}", "video/mp4" if ext == "mp4" else "video/quicktime", data


def prepare_video(model, options):
    body, refs = video_plan(model, options, True)
    if model == LOW25:
        return body, _encode_references(refs, check_duration=False, combined_limit=False)
    metadata = body["metadata"]
    media = [("images", f"image{i}.png", "image/png", encode_image(model, i, value))
             for i, value in refs["image"]]
    videos = [(f"video{i}", value) for i, value in refs["video"]]
    if metadata.get("context_enabled"):
        # Continue consumes context first. Person swap consumes the driving video first.
        videos.insert(0 if model == CONTINUE else 1, ("previous_video", options["previous_video"]))
    media.extend(video_part(model, value, metadata, name) for name, value in videos)
    media.extend(("audio_url", f"audio{i}.wav", "audio/wav", encode_wav(model, value, metadata))
                 for i, value in refs["audio"])
    return body, media
