"""Documented contracts for Hunyuan 3D 3.6 and Seed Audio 1.5."""

from io import BytesIO
from urllib.parse import urlsplit

from .client import SeedanceAPIError
from .h3_comfy import slots
from .media import video_to_bytes
from .nov21_models import audio_bytes, boolean, choice, image_bytes, public_url, text


H3D = ["hunyuan3d-v3.6-text-to-3d", "hunyuan3d-v3.6-image-to-3d"]
VIEWS = ["left", "right", "back", "top", "bottom", "left_front", "right_front"]
STYLES = ["api_default", "qinghuaci", "china_style", "sculpture", "cartoon", "cyberpunk"]
TEXTURES = ["4k", "2k", "8k"]
TEXTURE_FORMATS = ["jpeg", "png", "webp"]
SA = "dola-seed-audio-1.5"
AUDIO_FORMATS = ["wav", "mp3", "pcm", "ogg_opus"]
RATES = ["44100", "8000", "16000", "24000", "32000", "48000"]
VOICES = [SA + "-video-voice-over", "doubao-seed-audio-1.5-video-voice-over"]
LANGUAGES = "zh en ja ko de fr pt-BR th id vi ms fil it ru nl pl tr sv es-ES es-MX ar pt-PT fi da no cs hu el ro hi".split()
ENHANCEMENTS = ["off", "low", "medium", "high"]


def integer(kwargs, key, minimum, maximum, default):
    value = kwargs.get(key, default)
    if type(value) is not int or not minimum <= value <= maximum:
        raise SeedanceAPIError(f"{key} must be an integer from {minimum} to {maximum}")
    return value


def hunyuan(kwargs):
    model = choice(kwargs, "model", H3D)
    image_mode = model == H3D[1]
    prompt = text(kwargs, "prompt", maximum=1024, required=not image_mode).strip()
    refs = slots(kwargs, "image", 8)
    if image_mode:
        if not refs or [i for i, _ in refs] != list(range(1, len(refs) + 1)):
            raise SeedanceAPIError("Connect 1–8 images consecutively starting with image1 (front)")
    elif refs:
        raise SeedanceAPIError("Text-to-3D does not accept images")
    kind = choice(kwargs, "generate_type", ["Normal", "Geometry"])
    body = {"model": model, "generate_type": kind,
            "face_count": integer(kwargs, "face_count", 1000, 2000000, 2000000),
            "face_strict_mode": boolean(kwargs, "face_strict_mode")}
    if prompt:
        body["prompt"] = prompt
    if kind == "Normal":
        body.update(enable_pbr=boolean(kwargs, "enable_pbr"),
                    texture_resolution=choice(kwargs, "texture_resolution", TEXTURES),
                    texture_format=choice(kwargs, "texture_format", TEXTURE_FORMATS),
                    seamless_texture=boolean(kwargs, "seamless_texture"))
    if image_mode:
        raw = text(kwargs, "views").strip()
        if raw:
            views = [v.strip() for v in raw.split(",")]
            if len(views) != len(refs) - 1 or len(set(views)) != len(views) or not set(views) <= set(VIEWS):
                raise SeedanceAPIError("views must name each extra view once (front is image1)")
            body["views"] = ",".join(views)
        body["bake_lighting"] = boolean(kwargs, "bake_lighting")
        if len(refs) > 1:
            ao = kwargs.get("ao_strength", 0.0)
            if type(ao) not in (int, float) or not 0 <= ao <= 1:
                raise SeedanceAPIError("ao_strength must be between 0 and 1")
            body["ao_strength"] = ao
    else:
        style = choice(kwargs, "style", STYLES)
        if style != "api_default":
            body["style"] = style
    media = []
    for i, image in refs:
        data = image_bytes(image, f"image{i}", 10_000_000 if i == 1 else None)
        if i == 1 and not all(128 <= side <= 5000 for side in image.shape[1:3]):
            raise SeedanceAPIError("Front image sides must be 128–5000 px")
        media.append(("images", f"hunyuan_front.png" if i == 1 else f"hunyuan_view{i}.png", "image/png", data))
    return body, media


def url(value, field):
    if value and (not public_url(value) or urlsplit(value).fragment):
        raise SeedanceAPIError(f"{field} requires a public HTTP(S) URL")
    return value


def video_file(value, dubbing):
    import av

    data, ext = video_to_bytes(value)
    ext = ext.lower()
    if ext not in ("mp4", "mov") or len(data) > 200_000_000:
        raise SeedanceAPIError("Video must be MP4/MOV and at most 200 MB")
    with av.open(BytesIO(data)) as media:
        clips = media.streams.video
        seconds = float(media.duration / av.time_base) if media.duration is not None else None
        if not clips or seconds is None or not 4 <= seconds <= 360:
            raise SeedanceAPIError("Video must be 4 seconds to 6 minutes")
        s = clips[0]
        w, h, fps = s.width, s.height, float(s.average_rate or 0)
        if not h or not 0.4 <= w / h <= 2.5 or not 407696 <= w * h <= 2086876 or not 12 <= fps <= 60:
            raise SeedanceAPIError("Unsupported video dimensions or frame rate: use 480p–1080p, 12–60 fps")
        if dubbing and not media.streams.audio:
            raise SeedanceAPIError("Dubbing requires a source video with audible Chinese or English speech")
    return ("video_url", "seed_audio_source." + ext, "video/quicktime" if ext == "mov" else "video/mp4", data)


def audio_file(index, audio, separation):
    data = audio_bytes(audio, 90_000_000 if separation else 15_000_000, 360 if separation else 30)
    duration = audio["waveform"].shape[-1] / audio["sample_rate"]
    if duration < 2:
        raise SeedanceAPIError("Reference audio needs at least 2 seconds")
    return ("audio_urls", f"seed_audio_ref{index}.wav", "audio/wav", data)


def seed_audio(mode, kwargs):
    modes = {"generate": SA, "separation": SA + "-separation", "dubbing": SA + "-video-dubbing"}
    model = choice(kwargs, "model", VOICES) if mode == "voice" else modes[mode]
    body = {"model": model, "metadata": {}}
    meta = body["metadata"]
    if mode != "dubbing":
        body["prompt"] = text(kwargs, "prompt", maximum=5000 if mode != "separation" else None, required=True).strip()
    media = []
    if mode in ("voice", "dubbing"):
        address = url(text(kwargs, "video_url").strip(), "video_url")
        source = kwargs.get("video")
        if bool(address) == (source is not None):
            raise SeedanceAPIError("Connect one source VIDEO or enter one public video_url")
        if address:
            meta["video_url"] = address
        else:
            media.append(video_file(source, mode == "dubbing"))
    if mode == "dubbing":
        meta["target_language"] = choice({"target_language": "en", **kwargs}, "target_language", LANGUAGES)
        meta["dialogue_enhancement"] = choice(kwargs, "dialogue_enhancement", ENHANCEMENTS)
        subtitle = url(text(kwargs, "custom_subtitle_url").strip(), "custom_subtitle_url")
        if subtitle:
            meta["custom_subtitle_url"] = subtitle
        return body, media

    fmt = choice(kwargs, "format", AUDIO_FORMATS[:2] if mode == "separation" else AUDIO_FORMATS)
    rate = choice(kwargs, "sample_rate", RATES)
    if fmt == "ogg_opus" and rate != "48000":
        raise SeedanceAPIError("ogg_opus requires 48000 Hz")
    meta.update(format=fmt, sample_rate=rate)
    if mode != "separation":
        for field, lo, hi in (("speech_rate", -50, 100), ("loudness_rate", -50, 100), ("pitch_rate", -12, 12)):
            meta[field] = integer(kwargs, field, lo, hi, 0)
    audios = slots(kwargs, "audio", 1 if mode == "separation" else 6)
    image = kwargs.get("reference_image")
    if mode == "separation" and len(audios) != 1:
        raise SeedanceAPIError("Connect a single source AUDIO for separation")
    if image is not None:
        if mode != "generate" or audios:
            raise SeedanceAPIError("Only audio generation accepts a single image instead of audio references")
        data = image_bytes(image, "reference_image", 9_999_999)
        h, w = image.shape[1:3]
        if not 300 <= min(w, h) <= max(w, h) <= 6000 or not .4 <= w / h <= 2.5:
            raise SeedanceAPIError("Reference image sides must be 300–6000 px and aspect ratio 0.4–2.5")
        media.append(("images", "seed_audio_image.png", "image/png", data))
    media.extend(audio_file(i, a, mode == "separation") for i, a in audios)
    return body, media


def content(final):
    data = final.get("data") or {}
    return (data.get("data") or {}).get("content") or {}
