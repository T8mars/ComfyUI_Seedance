"""Gateway contracts for the three MiniMax H3 multi-reference video models."""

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
        for family, refs in (("Picture", images), ("Audio", audios)):
            tags = re.findall(r"<" + family + r"\s+([0-9]+)>", prompt, re.IGNORECASE)
            allowed = {str(i) for i in range(1, len(refs) + 1)}
            if any(tag.lstrip("0") not in allowed for tag in tags):
                raise SeedanceAPIError(f"<{family} n> has no matching reference | 引用编号超过实际素材数量")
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
