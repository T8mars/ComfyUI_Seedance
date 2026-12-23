"""Gateway contracts for MiniMax H3 multi-reference video models."""

import re
from typing import NamedTuple

from .client import SeedanceAPIError
from .h3_comfy import MIB, slots
from .nov21_models import audio_bytes, boolean, choice, image_bytes, text


class Profile(NamedTuple):
    model: str
    images: int
    resolutions: tuple
    image_required: bool = False


PROFILES = {
    "turbo": Profile("minimax-h3-comfyui-turbo-1mp", 6, ("672p", "736p", "768p")),
    "ref": Profile("minimax-h3-comfyui-ref-768p", 9, ("480p", "672p", "736p", "768p")),
    "wuxia": Profile("minimax-h3-comfyui-wuxia-1440p", 9, ("480p", "768p", "1088p", "1440p"), True),
}
RATIOS = ("16:9", "9:16", "1:1", "4:3", "3:4", "3:2", "2:3")
RESOLUTION_DEFAULT = "768p"
SECONDS = tuple(str(i) for i in range(3, 16))
MAX_AUDIO = 3
MAX_FILE_BYTES = 10 * MIB


TUDOU = "minimax-h3-turbo/se-tudou-drama"
TUDOU_RES = ["480p", "608p", "672p", "704p", "768p", "1088p"]
TUDOU_RATIOS = ["16:9", "9:16", "1:1", "4:3", "3:4", "21:9"]


def validate_tags(prompt, images, audios):
    for family, refs in (("Picture", images), ("Audio", audios)):
        tags = re.findall(r"<" + family + r"\s+([0-9]+)>", prompt, re.IGNORECASE)
        allowed = {str(i) for i in range(1, len(refs) + 1)}
        if any(tag.lstrip("0") not in allowed for tag in tags):
            raise SeedanceAPIError(f"<{family} n> has no matching reference | 引用编号超过实际素材数量")


def tudou_request(kwargs, strict=False):
    prompt = text(kwargs, "prompt", required=strict).strip()
    if len(prompt.encode("utf-8")) > 10000:
        raise SeedanceAPIError("Prompt exceeds 10000 UTF-8 bytes")
    seconds, seed = kwargs.get("seconds", 5), kwargs.get("seed", -1)
    if type(seconds) is not int or not 3 <= seconds <= 15:
        raise SeedanceAPIError("seconds must be an integer in 3..15")
    if type(seed) is not int or not -1 <= seed <= 2147483647:
        raise SeedanceAPIError("Expected seed -1 (omit) or 0..2147483647")
    images, audios = slots(kwargs, "image", 9), slots(kwargs, "audio", 3)
    if kwargs.get("video_url") or kwargs.get("video_urls") or slots(kwargs, "video", 0):
        raise SeedanceAPIError("Tudou Drama does not accept video references")
    if strict:
        validate_tags(prompt, images, audios)
    meta = {"ratio": choice(kwargs, "ratio", TUDOU_RATIOS), "resolution": choice(kwargs, "resolution", TUDOU_RES)}
    if seed >= 0:
        meta["seed"] = seed
    return {"model": TUDOU, "prompt": prompt, "seconds": str(seconds), "metadata": meta}, images, audios


def prepare_tudou(kwargs):
    body, images, audios = tudou_request(kwargs, strict=True)
    media = []
    size = 0
    for index, image in images:
        data = image_bytes(image, f"image{index}", 20 * MIB)
        size += len(data)
        if size > 80 * MIB:
            raise SeedanceAPIError("Images exceed 80 MiB combined")
        media.append(("images", f"image{index}.png", "image/png", data))
    duration = size = 0
    for index, audio in audios:
        data = audio_bytes(audio, 10 * MIB)
        size += len(data)
        duration += audio["waveform"].shape[-1] / audio["sample_rate"]
        if size > 10 * MIB or duration > 15:
            raise SeedanceAPIError("Combined audio exceeds 10 MiB or 15 seconds")
        media.append(("audio_urls", f"audio{index}.wav", "audio/wav", data))
    return body, media


def plan(kind, kwargs, strict=False):
    profile = PROFILES[kind]
    prompt = text(kwargs, "prompt", required=strict).strip()
    resolution = choice({"resolution": RESOLUTION_DEFAULT, **kwargs}, "resolution", profile.resolutions)
    ratio = choice(kwargs, "ratio", RATIOS)
    seconds = choice({"seconds": "5", **kwargs}, "seconds", SECONDS)
    images = slots(kwargs, "image", profile.images)
    audios = slots(kwargs, "audio", MAX_AUDIO)
    if kwargs.get("video_urls") or kwargs.get("video_url") or slots(kwargs, "video", 0):
        raise SeedanceAPIError("H3 multi-reference models do not accept reference video")
    if strict:
        if profile.image_required and not images:
            raise SeedanceAPIError("Wuxia requires at least one reference image | 武戏至少需要一张参考图")
        validate_tags(prompt, images, audios)
    metadata = {"ratio": ratio, "resolution": resolution}
    if profile.image_required:
        metadata["wuxia"] = boolean(kwargs, "wuxia")
    return {"model": profile.model, "prompt": prompt, "seconds": seconds, "metadata": metadata}, images, audios


def prepare(kind, kwargs):
    body, images, audios = plan(kind, kwargs, strict=True)
    # Encode every reference before any uploads start.
    media = [
        ("images", f"image{index}.png", "image/png", image_bytes(image, f"image{index}", MAX_FILE_BYTES))
        for index, image in images
    ]
    media.extend(("audio_urls", f"audio{index}.wav", "audio/wav", audio_bytes(audio, MAX_FILE_BYTES))
                 for index, audio in audios)
    return body, media
