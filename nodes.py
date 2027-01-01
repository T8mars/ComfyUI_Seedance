"""
ComfyUI nodes for Seedance, FLUX 3 Video, HappyHorse, Wan, Kling, Hailuo, MiniMax, Vidu,
FlashVSR/VOSR2/Zhenzhen Upscaler, Seedream image generation/layer decomposition, Dola Seedream,
Qwen, Zhenzhen Image G/NB, MiniMax H3 Context IR prompt enhancement,
Zhenzhen Video G/GK/V3.1, Hunyuan 3D, GK v2 image tools, Doubao Seed Audio,
and Whisper transcription APIs
(api.seedance.nz).

Seedance video nodes expose the 18 Seedance 2.0 variants by task type and a
dedicated twelve-model Seedance 2.5 Standard/Flash node.
FLUX 3 Video, HappyHorse, Wan, Kling, Hailuo, MiniMax, Vidu, FlashVSR, VOSR2, and Zhenzhen Upscaler use dedicated video
nodes, Seedream and Dola Seedream share one image node with a model-family
selector, Qwen and Zhenzhen Image G/NB use dedicated image nodes, Zhenzhen Video models
use dedicated video nodes, Hunyuan returns native ComfyUI GLB files, GK v2
provides segmentation and region editing, Doubao Seed Audio uses its own audio node, and
Whisper transcription uses a synchronous audio node.

Execution flow per node: upload media -> build payload -> submit -> poll ->
download result, with a ComfyUI progress bar driven by the API's progress
field and skip_error support for batch workflows.
"""

import copy
import json
import math
import mimetypes
import re
from functools import wraps
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import torch

from .core.config import get_config, validate_api_key, DEFAULT_BASE_URL
from .core.client import (
    SeedanceAPIError,
    download_audio,
    download_file,
    download_glb,
    download_image,
    download_image_with_mask,
    download_image_with_path,
    download_video,
    download_video_with_path,
    extract_audio_url,
    extract_audio_urls,
    extract_context_ir_text,
    extract_3d_url,
    extract_image_url,
    extract_image_operation_result,
    extract_image_urls,
    extract_midjourney_results,
    extract_music_results,
    suno_download_artifacts,
    extract_region_edit_url,
    extract_legacy_video_url,
    extract_minimax_h3_v2_video_url,
    extract_video_url,
    poll_audio_task,
    poll_context_ir_task,
    poll_3d_task,
    poll_image_task,
    poll_legacy_video_task,
    poll_motion_video_task,
    poll_midjourney_task,
    poll_minimax_h3_v2_task,
    poll_music_task,
    poll_task,
    submit_audio_task,
    submit_context_ir_task,
    submit_3d_task,
    submit_image_task,
    submit_legacy_video_task,
    submit_midjourney_action,
    submit_minimax_h3_v2_task,
    submit_music_action,
    submit_task,
    transcribe_audio,
    upload_media,
)
from .core.geometry import file3d_from_path, placeholder_file3d
from .core import kling_v4, preview_models, flux3_variants, hitem_meshy, image_models_26, image_artifacts, gif_export, flash_video, tripo, tripo_artifacts, seedream55, h3_turbo, h3_comfy, seedance25_flash, doubao_tts, llm
from .core import image_nov19, qwen_audio31, dec02_models, dec06_models, dec09_models, happywan, tripo35, ltx_flux31, seedance_discount, dec15_models, seedance26
from .core import dec24_models as dec24, studio_models as studio, jan01_models as jan
from .core import h3_token, magi2, nov21_models, seed_tts30, ideogram46, h3_multiref
from .core.media import (
    audio_to_mp3_bytes,
    audio_to_wav_bytes,
    image_to_png_bytes,
    mask_to_midjourney_png_bytes,
    make_silent_audio,
    make_error_image,
    make_error_video,
    video_to_bytes,
)
from .core.runtime import current_progress_callback, progress_is_suppressed

try:
    import comfy.utils
    COMFYUI_AVAILABLE = True
except ImportError:
    COMFYUI_AVAILABLE = False


class _ConcurrentProgressBar:
    def __init__(self, total: int, callback):
        self.total = max(1, int(total))
        self.callback = callback

    def update_absolute(self, value, total=None, preview=None):
        effective_total = max(1, int(total or self.total))
        self.callback(float(value), float(effective_total))


def _make_progress_bar(total: int):
    progress_callback = current_progress_callback()
    if progress_callback is not None:
        return _ConcurrentProgressBar(total, progress_callback)
    if not COMFYUI_AVAILABLE or progress_is_suppressed():
        return None
    return comfy.utils.ProgressBar(total)


# ---------------------------------------------------------------------------
# Model catalog
# ---------------------------------------------------------------------------

_TIERS = ("standard", "fast", "mini")


def _models_for(task_type: str) -> List[str]:
    cn = [f"seedance-2.0-{tier}-{task_type}" for tier in _TIERS]
    global_ = [f"seedance-2.0-global-{tier}-{task_type}" for tier in _TIERS]
    return cn + global_


T2V_MODELS = _models_for("t2v")
I2V_MODELS = _models_for("i2v")
MULTI_MODELS = _models_for("multi")

SEEDANCE25_T2V_MODELS = [
    "seedance-2.5-standard-t2v",
    "seedance-2.5-global-standard-t2v",
    "seedance-2.5-flash-t2v",
    "seedance-2.5-global-flash-t2v",
]
SEEDANCE25_I2V_MODELS = [
    "seedance-2.5-standard-i2v",
    "seedance-2.5-global-standard-i2v",
    "seedance-2.5-flash-i2v",
    "seedance-2.5-global-flash-i2v",
]
SEEDANCE25_MULTI_MODELS = [
    "seedance-2.5-standard-multi",
    "seedance-2.5-global-standard-multi",
    "seedance-2.5-flash-multi",
    "seedance-2.5-global-flash-multi",
]
SEEDANCE25_MODELS = [
    SEEDANCE25_T2V_MODELS[0],
    SEEDANCE25_I2V_MODELS[0],
    SEEDANCE25_MULTI_MODELS[0],
    SEEDANCE25_T2V_MODELS[1],
    SEEDANCE25_I2V_MODELS[1],
    SEEDANCE25_MULTI_MODELS[1],
    *seedance25_flash.MODELS,
]
SEEDANCE25_SECONDS = ["-1"] + [str(value) for value in range(4, 31)]
SEEDANCE25_RESOLUTIONS = ["480p", "720p", "1080p", "2k", "4k", "native1080p"]
MAX_SEEDANCE25_MULTI_IMAGES = 30
MAX_SEEDANCE25_MULTI_VIDEOS = 10
MAX_SEEDANCE25_MULTI_AUDIOS = 10

RESOLUTIONS = ["480p", "720p", "1080p", "2k", "4k", "native1080p", "native4k"]
STANDARD_ONLY_RESOLUTIONS = {"native1080p", "native4k"}
SECONDS = ["-1"] + [str(s) for s in range(4, 16)]
RATIOS = ["adaptive", "16:9", "4:3", "1:1", "3:4", "9:16", "21:9"]

PROMPT_MAX_LENGTH = 20480

MAX_MULTI_IMAGES = 9
MAX_MULTI_VIDEOS = 3
MAX_MULTI_AUDIOS = 3

SEEDREAM_T2I_MODEL = "seedream-v5-pro-t2i"
SEEDREAM_I2I_MODEL = "seedream-v5-pro-i2i"
SEEDREAM_LAYER_DECOMPOSITION_MODEL = "seedream-v5-pro-layer-decomposition"
DOLA_SEEDREAM_T2I_MODEL = "dola-seedream-5.0-pro-t2i"
DOLA_SEEDREAM_I2I_MODEL = "dola-seedream-5.0-pro-i2i"
DOLA_SEEDREAM_LAYER_DECOMPOSITION_MODEL = "dola-seedream-5.0-pro-layer-decomposition"
SEEDREAM_FLASH_T2I_MODEL = "seedream-v5-flash-t2i"
SEEDREAM_FLASH_I2I_MODEL = "seedream-v5-flash-i2i"
SEEDREAM_FLASH_LAYER_DECOMPOSITION_MODEL = "seedream-v5-flash-layer-decomposition"
DOLA_SEEDREAM_FLASH_T2I_MODEL = "dola-seedream-5.0-flash-t2i"
DOLA_SEEDREAM_FLASH_I2I_MODEL = "dola-seedream-5.0-flash-i2i"
DOLA_SEEDREAM_FLASH_LAYER_DECOMPOSITION_MODEL = "dola-seedream-5.0-flash-layer-decomposition"
SEEDREAM_LAYER_DECOMPOSITION_MODELS = [
    SEEDREAM_LAYER_DECOMPOSITION_MODEL,
    DOLA_SEEDREAM_LAYER_DECOMPOSITION_MODEL,
    SEEDREAM_FLASH_LAYER_DECOMPOSITION_MODEL,
    DOLA_SEEDREAM_FLASH_LAYER_DECOMPOSITION_MODEL,
]
SEEDREAM_FAMILY_DOMESTIC = "seedream-v5-pro (domestic)"
SEEDREAM_FAMILY_DOLA = "dola-seedream-5.0-pro (overseas)"
SEEDREAM_FLASH_FAMILY_DOMESTIC = "seedream-v5-flash (domestic)"
SEEDREAM_FLASH_FAMILY_DOLA = "dola-seedream-5.0-flash (overseas)"
SEEDREAM_MODEL_FAMILIES = [
    SEEDREAM_FAMILY_DOMESTIC,
    SEEDREAM_FAMILY_DOLA,
    SEEDREAM_FLASH_FAMILY_DOMESTIC,
    SEEDREAM_FLASH_FAMILY_DOLA,
]
SEEDREAM_MODEL_PAIRS = {
    SEEDREAM_FAMILY_DOMESTIC: (SEEDREAM_T2I_MODEL, SEEDREAM_I2I_MODEL),
    SEEDREAM_FAMILY_DOLA: (DOLA_SEEDREAM_T2I_MODEL, DOLA_SEEDREAM_I2I_MODEL),
    SEEDREAM_FLASH_FAMILY_DOMESTIC: (SEEDREAM_FLASH_T2I_MODEL, SEEDREAM_FLASH_I2I_MODEL),
    SEEDREAM_FLASH_FAMILY_DOLA: (DOLA_SEEDREAM_FLASH_T2I_MODEL, DOLA_SEEDREAM_FLASH_I2I_MODEL),
}
SEEDREAM_PRO_RESOLUTIONS = ["1k", "2k", "custom"]
SEEDREAM_FLASH_RESOLUTIONS = ["1k", "1.5k", "2k", "custom"]
SEEDREAM_RESOLUTIONS = SEEDREAM_FLASH_RESOLUTIONS
SEEDREAM_LAYER_RESOLUTIONS = ["auto", "1k", "1.5k", "2k"]
SEEDREAM_OUTPUT_FORMATS = ["png", "jpeg"]
SEEDREAM_PROMPT_MIN_LENGTH = 5
SEEDREAM_PRO_PROMPT_MAX_LENGTH = 2000
SEEDREAM_FLASH_PROMPT_MAX_LENGTH = 5000
SEEDREAM_LAYER_PROMPT_MAX_LENGTH = 2000
SEEDREAM_FLASH_FAMILIES = {
    SEEDREAM_FLASH_FAMILY_DOMESTIC,
    SEEDREAM_FLASH_FAMILY_DOLA,
}
MAX_SEEDREAM_IMAGES = 10
MAX_SEEDREAM_PRO_SOURCE_BYTES = 10 * 1024 * 1024
MAX_SEEDREAM_FLASH_SOURCE_BYTES = 30 * 1024 * 1024
MAX_SEEDREAM_LAYER_SOURCE_BYTES = 30 * 1024 * 1024
ZHENZHEN_IMAGE_G2_T2I_MODEL = "zhenzhen-image-g2-t2i"
ZHENZHEN_IMAGE_G2_I2I_MODEL = "zhenzhen-image-g2-i2i"
ZHENZHEN_IMAGE_G_V2_LOWPRICE_MODEL = "zhenzhen-image-g-v2-lowprice"
ZHENZHEN_IMAGE_G2_MODELS = [
    ZHENZHEN_IMAGE_G_V2_LOWPRICE_MODEL,
    ZHENZHEN_IMAGE_G2_T2I_MODEL,
    ZHENZHEN_IMAGE_G2_I2I_MODEL,
]
ZHENZHEN_IMAGE_G2_RESOLUTIONS = ["1k"]
ZHENZHEN_IMAGE_G_V2_LOWPRICE_RESOLUTIONS = ["1k", "2k", "4k"]
ZHENZHEN_IMAGE_G_V2_LOWPRICE_SIZES = [
    "1:1",
    "2:3",
    "3:2",
    "3:4",
    "4:3",
    "4:5",
    "5:4",
    "9:16",
    "16:9",
    "21:9",
    "custom",
]
ZHENZHEN_IMAGE_G2_PROMPT_MAX_LENGTH = 20000
ZHENZHEN_IMAGE_G_V2_LOWPRICE_PROMPT_MIN_LENGTH = 5
ZHENZHEN_IMAGE_G_V2_LOWPRICE_PROMPT_MAX_LENGTH = 5000
MAX_ZHENZHEN_IMAGE_G2_IMAGES = 10
MAX_ZHENZHEN_IMAGE_G_V2_LOWPRICE_IMAGES = 16
ZHENZHEN_IMAGE_G25_LOWPRICE_MODEL = "zhenzhen-image-g-v2.5-lowprice"
ZHENZHEN_IMAGE_G25_FLARE_MODEL = "zhenzhen-image-g-v2.5-flare"
ZHENZHEN_IMAGE_G25_SUNBURST_MODEL = "zhenzhen-image-g-v2.5-sunburst"
ZHENZHEN_IMAGE_G25_OFFICIAL_MODELS = [
    ZHENZHEN_IMAGE_G25_FLARE_MODEL,
    ZHENZHEN_IMAGE_G25_SUNBURST_MODEL,
]
ZHENZHEN_IMAGE_G25_RESOLUTIONS = ["1k", "2k", "4k"]
ZHENZHEN_IMAGE_G25_LOWPRICE_SIZES = [
    "auto", "1:1", "1:3", "3:1", "16:9", "9:16", "4:3", "3:4",
    "3:2", "2:3", "5:4", "4:5", "2:1", "1:2", "21:9", "9:21",
]
ZHENZHEN_IMAGE_G25_OFFICIAL_SIZES = [
    "preserve_reference", "auto", "1:1", "3:2", "2:3", "4:3", "3:4",
    "5:4", "4:5", "16:9", "9:16", "2:1", "1:2", "21:9", "9:21",
    "3:1", "1:3", "custom",
]
ZHENZHEN_IMAGE_G25_QUALITIES = [
    "auto", "low", "medium", "high", "xhigh", "max",
]
ZHENZHEN_IMAGE_G25_OUTPUT_FORMATS = ["png", "jpeg", "webp"]
ZHENZHEN_IMAGE_G25_BACKGROUNDS = ["auto", "transparent", "opaque"]
ZHENZHEN_IMAGE_G25_MODERATION_LEVELS = ["low", "auto"]
ZHENZHEN_IMAGE_G25_PROMPT_MAX_LENGTH = 5000
MAX_ZHENZHEN_IMAGE_G25_LOWPRICE_IMAGES = 15
MAX_ZHENZHEN_IMAGE_G25_OFFICIAL_IMAGES = 16
ZHENZHEN_IMAGE_G25_MIN_CUSTOM_PIXELS = 655360
ZHENZHEN_IMAGE_G25_MAX_CUSTOM_PIXELS = 8294400
QWEN_IMAGE_30_T2I_MODEL = "qwen-image-3.0-t2i"
QWEN_IMAGE_GLOBAL_21_MODEL = "qwen-image-global-2.1"
QWEN_IMAGE_GLOBAL_21_RESOLUTIONS = ["1k", "2k", "4k"]
QWEN_IMAGE_GLOBAL_21_RATIOS = ["1:1", "2:3", "3:2", "3:4", "4:3", "9:16", "16:9", "21:9"]
MAX_QWEN_IMAGE_GLOBAL_21_IMAGES = 10
ANIMATE_MOTION_TRANSFER_MODEL = "animate-motion-transfer"
ANIMATE_MOTION_RESOLUTIONS = ["480p", "720p", "1080p"]
ANIMATE_MOTION_POSE_METHODS = ["vitpose", "sdpose", "wuwupose"]
ANIMATE_MOTION_RATIOS = ["adaptive", "1:1", "2:3", "3:2", "3:4", "4:3", "9:16", "16:9", "21:9", "custom"]
QWEN_IMAGE_30_I2I_MODEL = "qwen-image-3.0-i2i"
QWEN_IMAGE_30_PRO_T2I_MODEL = "qwen-image-3.0-pro-t2i"
QWEN_IMAGE_30_PRO_I2I_MODEL = "qwen-image-3.0-pro-i2i"
QWEN_IMAGE_30_GLOBAL_T2I_MODEL = "qwen-image-3.0-global-t2i"
QWEN_IMAGE_30_GLOBAL_I2I_MODEL = "qwen-image-3.0-global-i2i"
QWEN_IMAGE_30_GLOBAL_PRO_T2I_MODEL = "qwen-image-3.0-global-pro-t2i"
QWEN_IMAGE_30_GLOBAL_PRO_I2I_MODEL = "qwen-image-3.0-global-pro-i2i"
QWEN_IMAGE_30_T2I_MODELS = [
    QWEN_IMAGE_30_T2I_MODEL,
    QWEN_IMAGE_30_PRO_T2I_MODEL,
    QWEN_IMAGE_30_GLOBAL_T2I_MODEL,
    QWEN_IMAGE_30_GLOBAL_PRO_T2I_MODEL,
]
QWEN_IMAGE_30_I2I_MODELS = [
    QWEN_IMAGE_30_I2I_MODEL,
    QWEN_IMAGE_30_PRO_I2I_MODEL,
    QWEN_IMAGE_30_GLOBAL_I2I_MODEL,
    QWEN_IMAGE_30_GLOBAL_PRO_I2I_MODEL,
]
QWEN_IMAGE_30_MODELS = [
    QWEN_IMAGE_30_T2I_MODEL,
    QWEN_IMAGE_30_I2I_MODEL,
    QWEN_IMAGE_30_PRO_T2I_MODEL,
    QWEN_IMAGE_30_PRO_I2I_MODEL,
    QWEN_IMAGE_30_GLOBAL_T2I_MODEL,
    QWEN_IMAGE_30_GLOBAL_I2I_MODEL,
    QWEN_IMAGE_30_GLOBAL_PRO_T2I_MODEL,
    QWEN_IMAGE_30_GLOBAL_PRO_I2I_MODEL,
]
QWEN_IMAGE_30_SIZING_MODES = ["auto", "ratio", "custom_size"]
QWEN_IMAGE_30_RESOLUTIONS = ["1k", "2k"]
QWEN_IMAGE_30_RATIOS = [
    "1:1", "2:3", "3:2", "3:4", "4:3", "4:5", "5:4", "9:16", "16:9", "21:9",
]
QWEN_IMAGE_30_PROMPT_MIN_LENGTH = 5
QWEN_IMAGE_30_PROMPT_MAX_LENGTH = 2000
MAX_QWEN_IMAGE_30_IMAGES = 3
ZHENZHEN_IMAGE_GK_V15_MODEL = "zhenzhen-image-gk-v15"
ZHENZHEN_IMAGE_GK_V15_EDIT_MODEL = "zhenzhen-image-gk-v15-edit"
ZHENZHEN_IMAGE_GK_V15_MODELS = [
    ZHENZHEN_IMAGE_GK_V15_MODEL,
    ZHENZHEN_IMAGE_GK_V15_EDIT_MODEL,
]
ZHENZHEN_IMAGE_GK_V15_SIZES = ["1:1", "16:9", "9:16", "3:2", "2:3"]
ZHENZHEN_IMAGE_GK_V15_PROMPT_MAX_LENGTH = 20000
MAX_ZHENZHEN_IMAGE_GK_V15_EDIT_IMAGES = 5
ZHENZHEN_IMAGE_GK_V2_MODEL = "zhenzhen-image-gk-v2"
ZHENZHEN_IMAGE_GK_V2_EDIT_MODEL = "zhenzhen-image-gk-v2-edit"
ZHENZHEN_IMAGE_GK_V2_SEGMENT_MODEL = "zhenzhen-image-gk-v2-segment"
ZHENZHEN_IMAGE_GK_V2_REGION_EDIT_MODEL = "zhenzhen-image-gk-v2-region-edit"
ZHENZHEN_IMAGE_GK_V2_REGION_SELECTION_MODES = [
    "object_indices", "boxes", "selection_regions",
]
ZHENZHEN_IMAGE_GK_V2_SIZES = [
    "1:1", "2:3", "3:2", "3:4", "4:3", "9:16", "16:9",
]
ZHENZHEN_IMAGE_GK_V2_EDIT_ASPECT_RATIOS = [
    "auto",
    "16:9",
    "19.5:9",
    "1:1",
    "1:2",
    "20:9",
    "2:1",
    "2:3",
    "3:2",
    "3:4",
    "4:3",
    "9:16",
    "9:19.5",
    "9:20",
]
ZHENZHEN_IMAGE_GK_V2_EDIT_RESOLUTIONS = ["1k", "2k"]
ZHENZHEN_IMAGE_GK_V2_PROMPT_MAX_LENGTH = 20000
MAX_ZHENZHEN_IMAGE_GK_V2_EDIT_IMAGES = 3
WAN27_GLOBAL_T2I_MODEL = "wan-2.7-global-t2i"
WAN27_GLOBAL_I2I_MODEL = "wan-2.7-global-i2i"
WAN27_GLOBAL_I2I_PRO_MODEL = "wan-2.7-global-i2i-pro"
WAN27_GLOBAL_IMAGE_MODELS = [
    WAN27_GLOBAL_T2I_MODEL,
    WAN27_GLOBAL_I2I_MODEL,
    WAN27_GLOBAL_I2I_PRO_MODEL,
]
WAN27_GLOBAL_I2I_MODELS = [WAN27_GLOBAL_I2I_MODEL, WAN27_GLOBAL_I2I_PRO_MODEL]
WAN27_GLOBAL_T2I_PROMPT_MAX_LENGTH = 5000
WAN27_GLOBAL_I2I_PROMPT_MAX_LENGTH = 2048
MAX_WAN27_GLOBAL_IMAGES = 9
ZHENZHEN_IMAGE_NB_FLASH_MODEL = "zhenzhen-image-nb-flash"
ZHENZHEN_IMAGE_NB_2_MODEL = "zhenzhen-image-nb-2"
ZHENZHEN_IMAGE_NB_2_LITE_MODEL = "zhenzhen-image-nb-2-lite"
ZHENZHEN_IMAGE_NB_PRO_MODEL = "zhenzhen-image-nb-pro"
ZHENZHEN_IMAGE_NB_MODELS = [
    ZHENZHEN_IMAGE_NB_FLASH_MODEL,
    ZHENZHEN_IMAGE_NB_2_MODEL,
    ZHENZHEN_IMAGE_NB_2_LITE_MODEL,
    ZHENZHEN_IMAGE_NB_PRO_MODEL,
]
ZHENZHEN_IMAGE_NB_STANDARD_SIZES = [
    "1:1", "2:3", "3:2", "3:4", "4:3", "4:5", "5:4", "9:16", "16:9", "21:9",
]
ZHENZHEN_IMAGE_NB_EXTREME_SIZES = [
    "1:1", "1:4", "1:8", "2:3", "3:2", "3:4", "4:1",
    "4:3", "4:5", "5:4", "8:1", "9:16", "16:9", "21:9",
]
ZHENZHEN_IMAGE_NB_SIZES = ["auto", *ZHENZHEN_IMAGE_NB_EXTREME_SIZES]
ZHENZHEN_IMAGE_NB_RESOLUTIONS = ["0.5k", "1k", "2k", "4k"]
ZHENZHEN_IMAGE_NB_MODEL_RESOLUTIONS = {
    ZHENZHEN_IMAGE_NB_FLASH_MODEL: ("1k",),
    ZHENZHEN_IMAGE_NB_2_MODEL: ("0.5k", "1k", "2k", "4k"),
    ZHENZHEN_IMAGE_NB_2_LITE_MODEL: ("1k",),
    ZHENZHEN_IMAGE_NB_PRO_MODEL: ("1k", "2k", "4k"),
}
ZHENZHEN_IMAGE_NB_MODEL_SIZES = {
    ZHENZHEN_IMAGE_NB_FLASH_MODEL: ("auto", *ZHENZHEN_IMAGE_NB_STANDARD_SIZES),
    ZHENZHEN_IMAGE_NB_2_MODEL: tuple(ZHENZHEN_IMAGE_NB_EXTREME_SIZES),
    ZHENZHEN_IMAGE_NB_2_LITE_MODEL: tuple(ZHENZHEN_IMAGE_NB_EXTREME_SIZES),
    ZHENZHEN_IMAGE_NB_PRO_MODEL: tuple(ZHENZHEN_IMAGE_NB_STANDARD_SIZES),
}
ZHENZHEN_IMAGE_NB_MODEL_N_RANGE = {
    ZHENZHEN_IMAGE_NB_FLASH_MODEL: (1, 1),
    ZHENZHEN_IMAGE_NB_2_MODEL: (1, 1),
    ZHENZHEN_IMAGE_NB_2_LITE_MODEL: (1, 4),
    ZHENZHEN_IMAGE_NB_PRO_MODEL: (1, 1),
}
MAX_ZHENZHEN_IMAGE_NB_IMAGES = 14
ZHENZHEN_IMAGE_NB_FLASH_PROMPT_MAX_LENGTH = 1000
ZHENZHEN_IMAGE_NB_21_MODEL = "zhenzhen-image-nb-2.1"
ZHENZHEN_IMAGE_NB_21_RESOLUTIONS = ["1k", "2k", "4k"]
ZHENZHEN_IMAGE_NB_21_SIZES = ["auto", *ZHENZHEN_IMAGE_NB_STANDARD_SIZES]
MAX_ZHENZHEN_IMAGE_NB_21_IMAGES = 14
ZHENZHEN_IMAGE_NB_LOWPRICE_MODELS = [
    "zhenzhen-image-nb-pro-lowprice", "zhenzhen-image-nb-2.1-lowprice",
]
ZHENZHEN_IMAGE_NB_LOWPRICE_SIZES = [*ZHENZHEN_IMAGE_NB_21_SIZES, "1:4", "4:1", "1:8", "8:1"]
MAI_IMAGE_MODELS = ["mai-image-2-6", "mai-image-2-6-flash"]
MAI_IMAGE_RESOLUTIONS = ["1k", "2k"]
MAI_IMAGE_SIZES = [
    "auto", "1:1", "2:3", "3:2", "3:4", "4:3", "4:5", "5:4",
    "9:16", "16:9", "21:9", "1:4", "4:1", "custom_ratio", "custom_pixels",
]
MAX_MAI_IMAGES = 5
MAI_MAX_PIXELS = 2359296
MOSS_IMAGE_MODEL = "moss-image"
MOSS_IMAGE_JC_MODEL = "moss-image-jc"
MOSS_IMAGE_JC_RESOLUTIONS = ["1k", "2k", "4k"]
MOSS_IMAGE_RATIOS = ["1:1", "2:3", "3:2", "3:4", "4:3", "9:16", "16:9", "21:9"]

ZHENZHEN_VIDEO_G_OMNI_FLASH_MODEL = "zhenzhen-video-g-omni-flash"
ZHENZHEN_VIDEO_G_OMNI_FLASH_LOWPRICE_MODEL = "zhenzhen-video-g-omni-flash-lowprice"
ZHENZHEN_VIDEO_G_OMNI_11_FLASH_LOWPRICE_MODEL = (
    "zhenzhen-video-g-omni-1.1-flash-lowprice"
)
ZHENZHEN_VIDEO_GK_V15_MODEL = "zhenzhen-video-gk-v15"
ZHENZHEN_VIDEO_V31_FAST_MODEL = "zhenzhen-video-v31-fast"
ZHENZHEN_VIDEO_V31_QUALITY_MODEL = "zhenzhen-video-v31-quality"
ZHENZHEN_VIDEO_V31_LITE_MODEL = "zhenzhen-video-v31-lite"
ZHENZHEN_VIDEO_V31_MODELS = [
    ZHENZHEN_VIDEO_V31_FAST_MODEL,
    ZHENZHEN_VIDEO_V31_QUALITY_MODEL,
    ZHENZHEN_VIDEO_V31_LITE_MODEL,
]
ZHENZHEN_VIDEO_RESOLUTIONS = ["720p", "1080p"]
ZHENZHEN_VIDEO_SECONDS = [str(s) for s in range(4, 16)]
ZHENZHEN_VIDEO_GK_SECONDS = [str(s) for s in range(6, 31)]
MAX_ZHENZHEN_VIDEO_IMAGES = 2
ZHENZHEN_VIDEO_G_OMNI_FLASH_LOWPRICE_MODES = [
    "text", "frame", "reference_images", "reference_video",
]
ZHENZHEN_VIDEO_G_OMNI_FLASH_LOWPRICE_SECONDS = ["4", "6", "8", "10"]
ZHENZHEN_VIDEO_G_OMNI_FLASH_LOWPRICE_RESOLUTIONS = ["720p", "1080p", "4k"]
ZHENZHEN_VIDEO_G_OMNI_FLASH_LOWPRICE_RATIOS = ["16:9", "9:16"]

HUNYUAN3D_TEXT_MODEL = "hunyuan3d-v3.1-text-to-3d"
HUNYUAN3D_IMAGE_MODEL = "hunyuan3d-v3.1-image-to-3d"
HUNYUAN3D_MODELS = [HUNYUAN3D_TEXT_MODEL, HUNYUAN3D_IMAGE_MODEL]
HUNYUAN3D_GENERATE_TYPES = ["Normal", "Geometry", "Sketch"]
HUNYUAN3D_IMAGE_VIEWS = [
    "front", "left", "right", "back", "top", "bottom", "front-left", "front-right",
]
ZHENZHEN_VIDEO_V31_RESOLUTIONS = ["720p", "1080p", "4k"]
ZHENZHEN_VIDEO_V31_RATIOS = ["16:9", "9:16"]
ZHENZHEN_VIDEO_V31_SECONDS = ["8"]
MAX_ZHENZHEN_VIDEO_V31_IMAGES = 3

HAPPYHORSE_T2V_MODEL = "happyhorse-1.1-t2v"
HAPPYHORSE_I2V_MODEL = "happyhorse-1.1-i2v"
HAPPYHORSE_R2V_MODEL = "happyhorse-1.1-r2v"
HAPPYHORSE_MODELS = [HAPPYHORSE_T2V_MODEL, HAPPYHORSE_I2V_MODEL, HAPPYHORSE_R2V_MODEL]
HAPPYHORSE_RESOLUTIONS = ["720p", "1080p"]
HAPPYHORSE_SECONDS = [str(s) for s in range(3, 16)]
MAX_HAPPYHORSE_R2V_IMAGES = 9

WAN27_SPICY_I2V_MODEL = "wan-2.7-spicy-i2v"
WAN27_SPICY_RESOLUTIONS = ["720p", "1080p"]
WAN27_SPICY_SECONDS = [str(s) for s in range(2, 16)]

WAN30_I2V_MODEL = "wan-3.0-i2v"
WAN30_R2V_MODEL = "wan-3.0-r2v"
WAN30_GLOBAL_I2V_MODEL = "wan-3.0-global-i2v"
WAN30_GLOBAL_R2V_MODEL = "wan-3.0-global-r2v"
WAN30_PRIME_I2V_MODEL = "wan-3.0-prime-i2v"
WAN30_PRIME_R2V_MODEL = "wan-3.0-prime-r2v"
WAN30_GLOBAL_PRIME_I2V_MODEL = "wan-3.0-global-prime-i2v"
WAN30_GLOBAL_PRIME_R2V_MODEL = "wan-3.0-global-prime-r2v"
WAN30_I2V_MODELS = [
    WAN30_I2V_MODEL,
    WAN30_GLOBAL_I2V_MODEL,
    WAN30_PRIME_I2V_MODEL,
    WAN30_GLOBAL_PRIME_I2V_MODEL,
]
WAN30_R2V_MODELS = [
    WAN30_R2V_MODEL,
    WAN30_GLOBAL_R2V_MODEL,
    WAN30_PRIME_R2V_MODEL,
    WAN30_GLOBAL_PRIME_R2V_MODEL,
]
WAN30_GLOBAL_MODELS = [
    WAN30_GLOBAL_I2V_MODEL,
    WAN30_GLOBAL_R2V_MODEL,
    WAN30_GLOBAL_PRIME_I2V_MODEL,
    WAN30_GLOBAL_PRIME_R2V_MODEL,
]
WAN30_THINKING_MODELS = [WAN30_GLOBAL_I2V_MODEL, WAN30_GLOBAL_R2V_MODEL]
WAN30_MODELS = [
    WAN30_I2V_MODEL,
    WAN30_R2V_MODEL,
    WAN30_GLOBAL_I2V_MODEL,
    WAN30_GLOBAL_R2V_MODEL,
    WAN30_PRIME_I2V_MODEL,
    WAN30_PRIME_R2V_MODEL,
    WAN30_GLOBAL_PRIME_I2V_MODEL,
    WAN30_GLOBAL_PRIME_R2V_MODEL,
]
WAN30_SECONDS = ["auto", *[str(s) for s in range(2, 31)]]
WAN30_RESOLUTIONS = ["480P", "720P", "1080P"]
WAN30_RATIOS = ["adaptive", "16:9", "4:3", "1:1", "3:4", "9:16"]
WAN30_PROMPT_MAX_LENGTH = 20000
MAX_WAN30_IMAGES = 10
MAX_WAN30_VIDEOS = 5
MAX_WAN30_AUDIOS = 5

KLING_T2V_MODELS = [
    "kling-v3.0-std-t2v",
    "kling-v3.0-pro-t2v",
    "kling-v3-turbo-std-t2v",
    "kling-v3-turbo-pro-t2v",
    "kling-v3-4k-t2v",
    "kling-o3-std-t2v",
    "kling-o3-pro-t2v",
    "kling-o3-4k-t2v",
]
KLING_I2V_MODELS = [
    "kling-v3.0-std-i2v",
    "kling-v3.0-pro-i2v",
    "kling-v3-turbo-std-i2v",
    "kling-v3-turbo-pro-i2v",
    "kling-v3-4k-i2v",
    "kling-o3-std-i2v",
    "kling-o3-pro-i2v",
    "kling-o3-4k-i2v",
]
KLING_R2V_MODELS = [
    "kling-o3-std-r2v",
    "kling-o3-pro-r2v",
    "kling-o3-4k-r2v",
]
KLING_VIDEO_MODELS = KLING_T2V_MODELS + KLING_I2V_MODELS + KLING_R2V_MODELS
KLING_EDIT_MODELS = [
    "kling-o3-std-edit",
    "kling-o3-pro-edit",
]
KLING_SECONDS = ["5", "10"]
MAX_KLING_REFERENCE_IMAGES = 4

HAILUO23_T2V_MODELS = [
    "hailuo-2.3-t2v-standard",
    "hailuo-2.3-t2v-pro",
]
HAILUO23_I2V_MODELS = [
    "hailuo-2.3-i2v-standard",
    "hailuo-2.3-i2v-pro",
    "hailuo-2.3-fast-i2v",
    "hailuo-2.3-fast-pro-i2v",
]
HAILUO23_MODELS = HAILUO23_T2V_MODELS + HAILUO23_I2V_MODELS
HAILUO23_SECONDS = ["6", "10"]
HAILUO23_RESOLUTIONS = ["768p", "1080p"]
HAILUO23_PROMPT_MAX_LENGTH = 2000
HAILUO23_MIN_IMAGE_SHORT_EDGE = 301
HAILUO23_MIN_ASPECT_RATIO = 2 / 5
HAILUO23_MAX_ASPECT_RATIO = 5 / 2

HAILUO_H3_T2V_MODEL = "hailuo-h3-t2v"
HAILUO_H3_I2V_MODEL = "hailuo-h3-i2v"
HAILUO_H3_MULTI_MODEL = "hailuo-h3-multi"
HAILUO_H3_GLOBAL_T2V_MODEL = "hailuo-h3-global-t2v"
HAILUO_H3_GLOBAL_I2V_MODEL = "hailuo-h3-global-i2v"
HAILUO_H3_GLOBAL_MULTI_MODEL = "hailuo-h3-global-multi"
HAILUO_H3_T2V_MODELS = [
    HAILUO_H3_T2V_MODEL,
    HAILUO_H3_GLOBAL_T2V_MODEL,
]
HAILUO_H3_I2V_MODELS = [
    HAILUO_H3_I2V_MODEL,
    HAILUO_H3_GLOBAL_I2V_MODEL,
]
HAILUO_H3_MULTI_MODELS = [
    HAILUO_H3_MULTI_MODEL,
    HAILUO_H3_GLOBAL_MULTI_MODEL,
]
HAILUO_H3_MODELS = [
    HAILUO_H3_T2V_MODEL,
    HAILUO_H3_I2V_MODEL,
    HAILUO_H3_MULTI_MODEL,
    HAILUO_H3_GLOBAL_T2V_MODEL,
    HAILUO_H3_GLOBAL_I2V_MODEL,
    HAILUO_H3_GLOBAL_MULTI_MODEL,
]
HAILUO_H3_SECONDS = [str(s) for s in range(5, 16)]
HAILUO_H3_RESOLUTIONS = ["768P", "2K"]
MAX_HAILUO_H3_IMAGES = 9
MAX_HAILUO_H3_VIDEOS = 3
MAX_HAILUO_H3_AUDIOS = 3

HAILUO_H3_MAX_T2V_MODEL = "hailuo-h3-max-t2v"
HAILUO_H3_MAX_I2V_MODEL = "hailuo-h3-max-i2v"
HAILUO_H3_MAX_TURBO_T2V_MODEL = "hailuo-h3-max-turbo-t2v"
HAILUO_H3_MAX_TURBO_I2V_MODEL = "hailuo-h3-max-turbo-i2v"
HAILUO_H3_MAX_T2V_MODELS = [
    HAILUO_H3_MAX_T2V_MODEL,
    HAILUO_H3_MAX_TURBO_T2V_MODEL,
]
HAILUO_H3_MAX_I2V_MODELS = [
    HAILUO_H3_MAX_I2V_MODEL,
    HAILUO_H3_MAX_TURBO_I2V_MODEL,
]
HAILUO_H3_MAX_TURBO_MODELS = [
    HAILUO_H3_MAX_TURBO_T2V_MODEL,
    HAILUO_H3_MAX_TURBO_I2V_MODEL,
]
HAILUO_H3_MAX_MODELS = [
    HAILUO_H3_MAX_T2V_MODEL,
    HAILUO_H3_MAX_I2V_MODEL,
    HAILUO_H3_MAX_TURBO_T2V_MODEL,
    HAILUO_H3_MAX_TURBO_I2V_MODEL,
]
HAILUO_H3_MAX_SECONDS = [str(value) for value in range(5, 16)]
HAILUO_H3_MAX_STANDARD_RESOLUTIONS = ["480P", "768P"]
HAILUO_H3_MAX_TURBO_RESOLUTIONS = ["480p", "768p"]
HAILUO_H3_MAX_RESOLUTIONS = [
    *HAILUO_H3_MAX_STANDARD_RESOLUTIONS,
    *HAILUO_H3_MAX_TURBO_RESOLUTIONS,
]
HAILUO_H3_MAX_RATIOS = ["21:9", "16:9", "4:3", "1:1", "3:4", "9:16"]

MINIMAX_H3_V2_MODEL = "MiniMax-H3"
MINIMAX_H3_V2_RESOLUTIONS = ["480P", "768P"]
MINIMAX_H3_V2_FIXED_RATIOS = [
    "16:9", "1:1", "2:3", "3:2", "3:4", "4:3", "9:16", "21:9",
]
MINIMAX_H3_V2_RATIOS = [
    *MINIMAX_H3_V2_FIXED_RATIOS, "adaptive", "auto", "api_default",
]
MINIMAX_H3_V2_AUDIO_MODES = [
    "api_default", "lock_source", "remix_source", "reference_only", "native",
]
MINIMAX_H3_V2_PROMPT_MAX_LENGTH = 10000
MAX_MINIMAX_H3_V2_IMAGES = 9
MAX_MINIMAX_H3_V2_VIDEOS = 3
MAX_MINIMAX_H3_V2_AUDIOS = 3

MINMAX_H3_CONTEXT_IR_TEXT_MODEL = "minmax-h3-context-ir-text"
MINMAX_H3_CONTEXT_IR_IMAGE_MODEL = "minmax-h3-context-ir-image"
MINMAX_H3_CONTEXT_IR_MULTIMODAL_MODEL = "minmax-h3-context-ir-multimodal"
MINMAX_H3_CONTEXT_IR_MODELS = [
    MINMAX_H3_CONTEXT_IR_TEXT_MODEL,
    MINMAX_H3_CONTEXT_IR_IMAGE_MODEL,
    MINMAX_H3_CONTEXT_IR_MULTIMODAL_MODEL,
]
MINMAX_H3_CONTEXT_IR_SECONDS = [str(value) for value in range(4, 16)]
MINMAX_H3_CONTEXT_IR_TEXT_RATIOS = ["21:9", "16:9", "4:3", "1:1", "3:4", "9:16"]
MINMAX_H3_CONTEXT_IR_RATIOS = ["api_default", "adaptive", *MINMAX_H3_CONTEXT_IR_TEXT_RATIOS]
MINMAX_H3_CONTEXT_IR_PROMPT_MAX_LENGTH = 7000
MAX_MINMAX_H3_CONTEXT_IR_IMAGES = 9
MAX_MINMAX_H3_CONTEXT_IR_VIDEOS = 3
MAX_MINMAX_H3_CONTEXT_IR_AUDIOS = 3

FLUX3_T2V_MODELS = [
    "flux-3-video-t2v",
    "flux-3-video-global-t2v",
]
FLUX3_I2V_MODELS = [
    "flux-3-video-i2v",
    "flux-3-video-global-i2v",
]
FLUX3_V2V_MODELS = [
    "flux-3-video-v2v",
    "flux-3-video-global-v2v",
]
FLUX3_DRAFT_ENHANCE_MODELS = [
    "flux-3-video-draft-enhance",
    "flux-3-video-global-draft-enhance",
]
FLUX3_VIDEO_MODELS = [
    FLUX3_T2V_MODELS[0],
    FLUX3_I2V_MODELS[0],
    FLUX3_V2V_MODELS[0],
    FLUX3_DRAFT_ENHANCE_MODELS[0],
    FLUX3_T2V_MODELS[1],
    FLUX3_I2V_MODELS[1],
    FLUX3_V2V_MODELS[1],
    FLUX3_DRAFT_ENHANCE_MODELS[1],
]
FLUX3_SECONDS = [str(value) for value in range(5, 21)]
FLUX3_RESOLUTIONS = ["hd", "fhd"]
FLUX3_RATIOS = ["auto", "21:9", "2:1", "16:9", "4:3", "1:1", "3:4", "9:16"]
FLUX3_AUDIO_MODES = ["api_default", "enabled", "disabled"]
FLUX3_SAFETY_TOLERANCES = ["api_default", "0", "1", "2", "3", "4"]
MAX_FLUX3_IMAGES = 10

MINIMAX_H3_OW_T2V_MODEL = "minimax-h3-ow-t2v"
MINIMAX_H3_OW_R2V_MODEL = "minimax-h3-ow-r2v"
MINIMAX_H3_OW_I2V_MODEL = "minimax-h3-ow-i2v"
MINIMAX_H3_OW_MODELS = [
    MINIMAX_H3_OW_T2V_MODEL,
    MINIMAX_H3_OW_R2V_MODEL,
    MINIMAX_H3_OW_I2V_MODEL,
]
MINIMAX_H3_OW_FAST_I2V_MODEL = "minimax-h3-ow-i2v-fast"
MINIMAX_H3_OW_FAST_R2V_MODEL = "minimax-h3-ow-r2v-fast"
MINIMAX_H3_OW_FAST_FL2VA_AUDIO_MODEL = "minimax-h3-ow-fl2va-audio-drive-fast"
MINIMAX_H3_OW_FAST_REF2VA_AUDIO_MODEL = "minimax-h3-ow-ref2va-audio-drive-fast"
MINIMAX_H3_OW_FAST_T2V_MODEL = "minimax-h3-ow-t2v-fast"
MINIMAX_H3_OW_FAST_AUDIO_MODELS = [
    MINIMAX_H3_OW_FAST_FL2VA_AUDIO_MODEL,
    MINIMAX_H3_OW_FAST_REF2VA_AUDIO_MODEL,
]
MINIMAX_H3_OW_FAST_MODELS = [
    MINIMAX_H3_OW_FAST_I2V_MODEL,
    MINIMAX_H3_OW_FAST_R2V_MODEL,
    MINIMAX_H3_OW_FAST_FL2VA_AUDIO_MODEL,
    MINIMAX_H3_OW_FAST_REF2VA_AUDIO_MODEL,
    MINIMAX_H3_OW_FAST_T2V_MODEL,
]
MINIMAX_H3_OW_SECONDS = ["5", "10", "15"]
MINIMAX_H3_OW_RESOLUTIONS = ["480p", "720p"]
MINIMAX_H3_OW_RATIOS = [
    "1:1", "2:3", "3:2", "3:4", "4:3", "9:16", "16:9", "21:9",
]
MAX_MINIMAX_H3_OW_FAST_IMAGES = 9

VIDU_T2V_MODELS = [
    "vidu-q3-pro-t2v",
    "vidu-q3-turbo-t2v",
    "vidu-q3-pro-fast-t2v",
]
VIDU_I2V_MODELS = [
    "vidu-q3-pro-i2v",
    "vidu-q3-turbo-i2v",
    "vidu-q3-pro-fast-i2v",
]
VIDU_START_END_MODELS = [
    "vidu-q3-pro-start-end",
    "vidu-q3-turbo-start-end",
    "vidu-q3-pro-fast-start-end",
]
VIDU_R2V_MODELS = [
    "vidu-q3-r2v",
    "vidu-q3-mix-r2v",
    "vidu-q3-ad-r2v",
    "vidu-q3-drama-r2v",
]
VIDU_VIDEO_MODELS = VIDU_T2V_MODELS + VIDU_I2V_MODELS + VIDU_START_END_MODELS + VIDU_R2V_MODELS
VIDU_SHORT_PLAY_MODELS = [
    "vidu-q3-drama-short-play",
    "vidu-q3-ad-short-play",
]
VIDU_SECONDS = [str(s) for s in range(4, 16)]
VIDU_RESOLUTIONS = ["default", "720p", "1080p"]
MAX_VIDU_REFERENCE_IMAGES = 9
VIDU_Q4_MODELS = [
    "vidu-q4-preview-i2v", "vidu-q4-preview-r2v",
    "vidu-q4-preview-global-i2v", "vidu-q4-preview-global-r2v",
]
VIDU_Q4_SECONDS = [str(seconds) for seconds in range(3, 17)]
VIDU_Q4_RESOLUTIONS = ["540p", "720p", "1080p", "2k", "4k"]
VIDU_Q4_RATIOS = ["16:9", "9:16", "1:1", "4:3", "3:4"]
MAX_VIDU_Q4_IMAGES = 15
MAX_VIDU_Q4_AUDIOS = 3
FLUX3_IMAGE_MODEL = "flux-3-image"
FLUX3_IMAGE_RESOLUTIONS = ["768sq", "1k", "1.5k", "2k", "4k"]
FLUX3_IMAGE_RATIOS = [
    "auto", "1:1", "16:9", "9:16", "4:3", "3:4", "3:2", "2:3",
    "5:4", "4:5", "2:1", "1:2", "21:9", "9:21", "5:7", "7:5",
]
MAX_FLUX3_IMAGE_REFERENCES = 10
VIDU_SHORT_PLAY_DURATIONS = [str(s) for s in range(8, 13)]
VIDU_SHORT_PLAY_ASPECT_RATIOS = ["9:16", "16:9"]
VIDU_SHORT_PLAY_ASSET_TYPES = ["character", "scene", "prop"]
MAX_VIDU_SHORT_PLAY_ASSETS = 14

ZHENZHEN_UPSCALER_MODEL = "zhenzhen-upscaler"
ZHENZHEN_UPSCALER_RESOLUTIONS = ["720p", "1080p", "2k", "4k"]
FLASHVSR_VIDEO_UPSCALE_MODEL = "FlashVSR_video_upscale"
VOSR2_IMAGE_UPSCALE_MODEL = "vosr2-image-upscale"
VOSR2_VIDEO_UPSCALE_MODEL = "vosr2-video-upscale"
TOPAZ_VIDEO_UPSCALE_MODEL = "Topaz-Upscale-LowPirce"
TOPAZ_VIDEO_RESOLUTIONS = ["720p", "1080p", "2K", "4K"]
TOPAZ_VIDEO_QUALITIES = ["Ultra", "Max", "High", "Medium", "Low"]
# Backward-compatible import alias; existing workflows use the stable node key below.
FASHVSR_VIDEO_UPSCALE_MODEL = FLASHVSR_VIDEO_UPSCALE_MODEL

DOUBAO_SEED_AUDIO_MODEL = "doubao-seed-audio-1.0"
DOUBAO_AUDIO_FORMATS = ["wav", "mp3", "pcm", "ogg_opus"]
DOUBAO_SAMPLE_RATES = ["8000", "16000", "24000", "32000", "44100"]
DOUBAO_PROMPT_MIN_LENGTH = 5
DOUBAO_PROMPT_MAX_LENGTH = 2048
MAX_DOUBAO_REFERENCE_AUDIOS = 3
DOUBAO_VOICE_CLONE_MODEL = "doubao-voice-clone"
DOUBAO_ICL_MODEL = "doubao-seed-icl-2.0"
DOUBAO_VOICE_MODELS = [DOUBAO_VOICE_CLONE_MODEL, DOUBAO_ICL_MODEL]
DOUBAO_CLONE_LANGUAGES = ["api_default", *[str(i) for i in range(18)], "19", "20", "21"]
DOUBAO_ICL_VOICE_MODELS = ["api_default", "seed-tts-2.0-standard", "seed-tts-2.0-expressive"]
DOUBAO_ICL_SAMPLE_RATES = ["8000", "16000", "22050", "24000", "32000", "44100", "48000"]
DOUBAO_ICL_LANGUAGES = [
    "api_default", "zh-cn", "en", "ja", "es-mx", "id", "pt-br", "pt", "ko", "de",
    "fr", "th", "vi", "ru", "fil", "ms", "ar",
]
DOUBAO_OPTIONAL_BOOLEAN = ["api_default", "enabled", "disabled"]
DOUBAO_CLONE_BOOLEAN_FIELDS = ["enable_audio_denoise", "disable_volume_normalization"]
DOUBAO_ICL_BOOLEAN_FIELDS = [
    "enable_subtitle", "disable_markdown_filter", "disable_emoji_filter", "enable_latex_tn",
    "aigc_watermark", "disable_default_bit_rate", "tone_fidelity", "aigc_metadata_enable",
]
DOUBAO_ICL_METADATA_STRINGS = [
    "section_id", "aigc_metadata_content_producer", "aigc_metadata_produce_id",
    "aigc_metadata_content_propagator", "aigc_metadata_propagate_id",
]
QWEN3_TTS_FLASH_MODEL = "qwen3-tts-flash"
QWEN3_TTS_INSTRUCT_FLASH_MODEL = "qwen3-tts-instruct-flash"
QWEN3_TTS_MODELS = [QWEN3_TTS_FLASH_MODEL, QWEN3_TTS_INSTRUCT_FLASH_MODEL]
QWEN3_TTS_LANGUAGE_TYPES = [
    "Chinese", "English", "Japanese", "Korean", "German",
    "French", "Russian", "Portuguese", "Spanish", "Italian",
]
MINIMAX_MUSIC_MODEL = "minimax-music-2.6"
MINIMAX_SPEECH_HD_MODEL = "minimax-speech-2.8-hd"
MINIMAX_SPEECH_TURBO_MODEL = "minimax-speech-2.8-turbo"
MINIMAX_VOICE_CLONE_MODEL = "minimax-voice-clone"
MINIMAX_AUDIO_MODELS = [
    MINIMAX_MUSIC_MODEL,
    MINIMAX_SPEECH_HD_MODEL,
    MINIMAX_SPEECH_TURBO_MODEL,
    MINIMAX_VOICE_CLONE_MODEL,
]
MINIMAX_SPEECH_MODELS = [MINIMAX_SPEECH_HD_MODEL, MINIMAX_SPEECH_TURBO_MODEL]
MINIMAX_AUDIO_FORMATS = ["mp3", "wav", "flac"]
MINIMAX_SAMPLE_RATES = ["16000", "24000", "32000", "44100"]
MINIMAX_BITRATES = ["32000", "64000", "128000", "256000"]
MINIMAX_LANGUAGE_BOOSTS = [
    "auto", "Chinese", "Chinese,Yue", "English", "Japanese", "Korean",
    "French", "German", "Spanish", "Portuguese", "Russian",
]
MUREKA_BGM_MODELS = ["mureka-v8-bgm", "mureka-v9-bgm"]
WHISPER_TRANSCRIPTION_MODEL = "whisper-1"
WHISPER_RESPONSE_FORMATS = ["json", "verbose_json", "srt", "text", "vtt"]

SUNO_DOWNLOAD_FORMATS = ["mp3", "m4a", "wav", "mp3+m4a", "mp3+wav", "m4a+wav", "mp3+m4a+wav"]
SUNO_V6_VERSIONS = ["v6", "v6-wild", "v6-mini", "v6.1", "v6.1-wild"]
SUNO_VERSIONS = SUNO_V6_VERSIONS + [
    "v3.5", "v4", "v4.5", "v4.5+", "v4.5-all", "v5", "v5.5",
]
SUNO_INSPO_VERSIONS = SUNO_V6_VERSIONS + [
    "v4", "v4.5", "v4.5+", "v4.5-all", "v5", "v5.5",
]
SUNO_REPLACE_VERSIONS = SUNO_V6_VERSIONS + ["v4", "v4.5+", "v5", "v5.5"]
SUNO_V5_VERSIONS = SUNO_V6_VERSIONS + ["v5", "v5.5"]
MAX_SUNO_REFERENCE_AUDIOS = 24
MAX_SUNO_INSPO_AUDIOS = 4
SUNO_UPLOAD_MIN_SECONDS = 6.0

SUNO_ACTION_SPECS: Dict[str, Dict[str, Any]] = {
    "suno-generation": {
        "action": "",
        "sync": False,
        "reference_type": "none",
        "required_fields": ("version", "prompt"),
        "allowed_fields": (
            "version",
            "prompt",
            "custom",
            "instrumental",
            "title",
            "style",
            "vocal_gender",
        ),
        "allowed_versions": tuple(SUNO_VERSIONS),
        "default_version": None,
        "result_family": "audio",
    },
    "suno-create-model": {
        "action": "create-model",
        "sync": False,
        "reference_type": "model_audios",
        "required_fields": ("name", "audio_urls"),
        "allowed_fields": ("name", "audio_urls"),
        "allowed_versions": (),
        "default_version": None,
        "result_family": "model",
    },
    "suno-upload-cover": {
        "action": "upload-cover",
        "sync": False,
        "reference_type": "url",
        "required_fields": ("audio_url",),
        "allowed_fields": (
            "audio_url",
            "version",
            "custom_model_id",
            "custom",
            "instrumental",
            "gpt_description",
            "prompt",
            "tags",
            "title",
            "negative_tags",
            "style_weight",
            "weirdness",
            "audio_weight",
            "auto_lyrics",
            "vocal_gender",
            "persona_id",
            "duration_s",
            "variety",
            "max_mode",
            "audio_format",
        ),
        "allowed_versions": tuple(SUNO_V6_VERSIONS),
        "default_version": "v6",
        "result_family": "audio",
    },
    "suno-upload-extend": {
        "action": "upload-extend",
        "sync": False,
        "reference_type": "url",
        "required_fields": ("audio_url", "continue_at"),
        "allowed_fields": (
            "audio_url",
            "continue_at",
            "version",
            "custom_model_id",
            "prompt",
            "tags",
            "title",
            "negative_tags",
            "style_weight",
            "weirdness",
            "audio_weight",
            "auto_lyrics",
            "vocal_gender",
            "persona_id",
            "duration_s",
            "variety",
            "max_mode",
            "audio_format",
        ),
        "allowed_versions": tuple(SUNO_V6_VERSIONS),
        "default_version": "v6",
        "result_family": "audio",
    },
    "suno-lyrics": {
        "action": "lyrics",
        "sync": False,
        "reference_type": "none",
        "required_fields": ("prompt",),
        "allowed_fields": ("prompt",),
        "allowed_versions": (),
        "default_version": None,
        "result_family": "text",
    },
    "suno-upload": {
        "action": "upload",
        "sync": False,
        "reference_type": "url",
        "required_fields": ("audioFilePath",),
        "allowed_fields": ("audioFilePath",),
        "allowed_versions": (),
        "default_version": None,
        "result_family": "audio",
    },
    "suno-extend": {
        "action": "extend",
        "sync": False,
        "reference_type": "task_audio",
        "required_fields": ("task_id", "continue_at"),
        "allowed_fields": ("task_id", "audio_index", "continue_at", "version"),
        "allowed_versions": tuple(SUNO_VERSIONS),
        "default_version": "v5.5",
        "result_family": "audio",
    },
    "suno-cover-song": {
        "action": "cover-song",
        "sync": False,
        "reference_type": "task_audio",
        "required_fields": ("task_id", "prompt"),
        "allowed_fields": ("task_id", "audio_index", "prompt", "version"),
        "allowed_versions": tuple(SUNO_VERSIONS),
        "default_version": "v5.5",
        "result_family": "audio",
    },
    "suno-inspo": {
        "action": "inspo",
        "sync": False,
        "reference_type": "url",
        "required_fields": ("audio_urls",),
        "allowed_fields": ("audio_urls", "version"),
        "allowed_versions": tuple(SUNO_INSPO_VERSIONS),
        "default_version": "v5.5",
        "result_family": "audio",
    },
    "suno-mashup": {
        "action": "mashup",
        "sync": False,
        "reference_type": "mashup",
        "required_fields": ("task_ids", "prompt"),
        "allowed_fields": ("task_ids", "prompt", "version"),
        "allowed_versions": tuple(SUNO_VERSIONS),
        "default_version": "v5.5",
        "result_family": "audio",
    },
    "suno-upsample-tags": {
        "action": "upsample-tags",
        "sync": True,
        "reference_type": "none",
        "required_fields": ("tags",),
        "allowed_fields": ("tags",),
        "allowed_versions": (),
        "default_version": None,
        "result_family": "text",
    },
    "suno-sounds": {
        "action": "sounds",
        "sync": False,
        "reference_type": "none",
        "required_fields": ("prompt",),
        "allowed_fields": ("prompt", "version"),
        "allowed_versions": tuple(SUNO_V5_VERSIONS),
        "default_version": "v5.5",
        "result_family": "audio",
    },
    "suno-create-voice": {
        "action": "create-voice",
        "sync": False,
        "reference_type": "url",
        "required_fields": ("audio_url",),
        "allowed_fields": ("audio_url",),
        "allowed_versions": (),
        "default_version": None,
        "result_family": "text",
    },
    "suno-stems": {
        "action": "stems",
        "sync": False,
        "reference_type": "task_audio",
        "required_fields": ("task_id",),
        "allowed_fields": ("task_id", "audio_index"),
        "allowed_versions": (),
        "default_version": None,
        "result_family": "audio",
    },
    "suno-stems-all": {
        "action": "stems-all",
        "sync": False,
        "reference_type": "task_audio",
        "required_fields": ("task_id",),
        "allowed_fields": ("task_id", "audio_index"),
        "allowed_versions": (),
        "default_version": None,
        "result_family": "audio",
    },
    "suno-wav": {
        "action": "wav",
        "sync": False,
        "reference_type": "task_audio",
        "required_fields": ("task_id",),
        "allowed_fields": ("task_id", "audio_index"),
        "allowed_versions": (),
        "default_version": None,
        "result_family": "audio",
    },
    "suno-generate-mp4": {
        "action": "generate-mp4",
        "sync": False,
        "reference_type": "task_audio",
        "required_fields": ("task_id",),
        "allowed_fields": ("task_id", "audio_index"),
        "allowed_versions": (),
        "default_version": None,
        "result_family": "video",
    },
    "suno-concat": {
        "action": "concat",
        "sync": False,
        "reference_type": "task_audio",
        "required_fields": ("task_id",),
        "allowed_fields": ("task_id", "audio_index"),
        "allowed_versions": (),
        "default_version": None,
        "result_family": "audio",
    },
    "suno-crop": {
        "action": "crop",
        "sync": False,
        "reference_type": "task_audio",
        "required_fields": ("task_id", "start_s", "end_s"),
        "allowed_fields": ("task_id", "audio_index", "start_s", "end_s"),
        "allowed_versions": (),
        "default_version": None,
        "result_family": "audio",
    },
    "suno-fade-in": {
        "action": "fade-in",
        "sync": False,
        "reference_type": "task_audio",
        "required_fields": ("task_id", "duration_s"),
        "allowed_fields": ("task_id", "audio_index", "duration_s"),
        "allowed_versions": (),
        "default_version": None,
        "result_family": "audio",
    },
    "suno-fade-out": {
        "action": "fade-out",
        "sync": False,
        "reference_type": "task_audio",
        "required_fields": ("task_id", "duration_s"),
        "allowed_fields": ("task_id", "audio_index", "duration_s"),
        "allowed_versions": (),
        "default_version": None,
        "result_family": "audio",
    },
    "suno-remove-section": {
        "action": "remove-section",
        "sync": False,
        "reference_type": "task_audio",
        "required_fields": ("task_id", "start_s", "end_s"),
        "allowed_fields": ("task_id", "audio_index", "start_s", "end_s"),
        "allowed_versions": (),
        "default_version": None,
        "result_family": "audio",
    },
    "suno-replace-music": {
        "action": "replace-music",
        "sync": False,
        "reference_type": "task_audio",
        "required_fields": ("task_id", "start_s", "end_s"),
        "allowed_fields": (
            "task_id",
            "audio_index",
            "start_s",
            "end_s",
            "version",
        ),
        "allowed_versions": tuple(SUNO_REPLACE_VERSIONS),
        "default_version": "v5.5",
        "result_family": "audio",
    },
    "suno-adjust-speed": {
        "action": "adjust-speed",
        "sync": False,
        "reference_type": "task_audio",
        "required_fields": ("task_id", "speed"),
        "allowed_fields": ("task_id", "audio_index", "speed"),
        "allowed_versions": (),
        "default_version": None,
        "result_family": "audio",
    },
    "suno-remaster": {
        "action": "remaster",
        "sync": False,
        "reference_type": "task_audio",
        "required_fields": ("task_id",),
        "allowed_fields": ("task_id", "audio_index"),
        "allowed_versions": (),
        "default_version": None,
        "result_family": "audio",
    },
    "suno-midi": {
        "action": "midi",
        "sync": False,
        "reference_type": "task_audio",
        "required_fields": ("task_id",),
        "allowed_fields": ("task_id", "audio_index"),
        "allowed_versions": (),
        "default_version": None,
        "result_family": "file",
    },
    "suno-bpm": {
        "action": "bpm",
        "sync": False,
        "reference_type": "task_audio",
        "required_fields": ("task_id",),
        "allowed_fields": ("task_id", "audio_index"),
        "allowed_versions": (),
        "default_version": None,
        "result_family": "text",
    },
    "suno-aligned-lyrics": {
        "action": "aligned-lyrics",
        "sync": False,
        "reference_type": "task_audio",
        "required_fields": ("task_id",),
        "allowed_fields": ("task_id", "audio_index"),
        "allowed_versions": (),
        "default_version": None,
        "result_family": "text",
    },
    "suno-persona": {
        "action": "persona",
        "sync": False,
        "reference_type": "task_audio",
        "required_fields": ("task_id", "name"),
        "allowed_fields": ("task_id", "audio_index", "name"),
        "allowed_versions": (),
        "default_version": None,
        "result_family": "text",
    },
    "suno-vox": {
        "action": "vox",
        "sync": False,
        "reference_type": "task_audio",
        "required_fields": ("task_id",),
        "allowed_fields": ("task_id", "audio_index"),
        "allowed_versions": (),
        "default_version": None,
        "result_family": "audio",
    },
    "suno-sample": {
        "action": "sample",
        "sync": False,
        "reference_type": "task_audio",
        "required_fields": ("task_id", "start_s", "end_s", "prompt"),
        "allowed_fields": (
            "task_id",
            "audio_index",
            "prompt",
            "start_s",
            "end_s",
            "version",
        ),
        "allowed_versions": tuple(SUNO_VERSIONS),
        "default_version": "v5.5",
        "result_family": "audio",
    },
    "suno-add-vocals": {
        "action": "add-vocals",
        "sync": False,
        "reference_type": "task_audio",
        "required_fields": ("task_id", "prompt"),
        "allowed_fields": ("task_id", "audio_index", "prompt", "version"),
        "allowed_versions": tuple(SUNO_V5_VERSIONS),
        "default_version": "v5.5",
        "result_family": "audio",
    },
    "suno-add-instrumental": {
        "action": "add-instrumental",
        "sync": False,
        "reference_type": "task_audio",
        "required_fields": ("task_id", "prompt"),
        "allowed_fields": ("task_id", "audio_index", "prompt", "version"),
        "allowed_versions": tuple(SUNO_V5_VERSIONS),
        "default_version": "v5.5",
        "result_family": "audio",
    },
    "suno-add-stem": {
        "action": "add-stem",
        "sync": False,
        "reference_type": "task_audio",
        "required_fields": ("task_id", "prompt"),
        "allowed_fields": ("task_id", "audio_index", "prompt", "version"),
        "allowed_versions": tuple(SUNO_V6_VERSIONS + ["v5.5"]),
        "default_version": "v5.5",
        "result_family": "audio",
    },
    "suno-download": {
        "action": "download",
        "sync": False,
        "reference_type": "task_audio",
        "required_fields": ("task_id", "formats"),
        "allowed_fields": ("task_id", "audio_index", "formats"),
        "allowed_versions": (),
        "default_version": None,
        "result_family": "audio",
    },
}
SUNO_OPERATIONS = list(SUNO_ACTION_SPECS)

FLOWMUSIC_MODEL = "flowmusic"
FLOWMUSIC_VERSIONS = ["default", "lyria-3.5"]
FLOWMUSIC_FORMATS = ["mp3", "wav"]
FLOWMUSIC_VIDEO_PRESETS = ["simple", "modern", "player"]
FLOWMUSIC_ACTION_SPECS: Dict[str, Dict[str, Any]] = {
    "flowmusic-generation": {
        "action": "",
        "allowed_fields": (
            "version", "sound_prompt", "lyrics", "title", "bpm", "length", "seed",
        ),
        "required_fields": (),
        "result_family": "audio",
    },
    "flowmusic-lyrics": {
        "action": "lyrics",
        "allowed_fields": ("prompt",),
        "required_fields": ("prompt",),
        "result_family": "text",
    },
    "flowmusic-upload-audio": {
        "action": "upload-audio",
        "allowed_fields": ("audio_url",),
        "required_fields": ("audio_url",),
        "result_family": "audio",
    },
    "flowmusic-extend": {
        "action": "extend",
        "allowed_fields": (
            "version", "clip_id", "extend_from_s", "extend_s", "instruction", "title", "seed",
        ),
        "required_fields": ("clip_id", "extend_from_s", "extend_s", "instruction"),
        "result_family": "audio",
    },
    "flowmusic-replace": {
        "action": "replace",
        "allowed_fields": (
            "version", "clip_id", "start_s", "end_s", "instruction", "title", "seed",
        ),
        "required_fields": ("clip_id", "start_s", "end_s", "instruction"),
        "result_family": "audio",
    },
    "flowmusic-cover": {
        "action": "cover",
        "allowed_fields": (
            "version", "clip_id", "instruction", "strength", "title", "seed",
        ),
        "required_fields": ("clip_id", "instruction", "strength"),
        "result_family": "audio",
    },
    "flowmusic-stems": {
        "action": "stems",
        "allowed_fields": ("clip_id",),
        "required_fields": ("clip_id",),
        "result_family": "file",
    },
    "flowmusic-download-audio": {
        "action": "download-audio",
        "allowed_fields": ("clip_id", "format"),
        "required_fields": ("clip_id", "format"),
        "result_family": "audio",
    },
    "flowmusic-video-clip": {
        "action": "video-clip",
        "allowed_fields": ("clip_id", "preset"),
        "required_fields": ("clip_id", "preset"),
        "result_family": "video",
    },
}
FLOWMUSIC_OPERATIONS = list(FLOWMUSIC_ACTION_SPECS)

MIDJOURNEY_SPEEDS = ["relax", "fast", "turbo", "unset"]
MIDJOURNEY_NIJI8 = "niji 8"
MIDJOURNEY_LEGACY_NIJI_CHOICES = {"niji 7": "7", "niji 6": "6"}
MIDJOURNEY_VERSIONS = [
    "8.2", "9", "8.1", "7", MIDJOURNEY_NIJI8, *MIDJOURNEY_LEGACY_NIJI_CHOICES,
    "8", "6.1", "6", "5.2", "5.1", "5", "unset",
]
MIDJOURNEY_DIMENSIONS = ["SQUARE", "PORTRAIT", "LANDSCAPE", "unset"]
MIDJOURNEY_QUALITIES = ["1", "0.25", "0.5", "2", "unset"]
MIDJOURNEY_DIRECTIONS = ["right", "left", "up", "down", "unset"]
MIDJOURNEY_SIZES = [
    "1:1",
    "16:9",
    "9:16",
    "4:3",
    "3:4",
    "3:2",
    "2:3",
    "21:9",
    "custom",
]
MIDJOURNEY_MODAL_MODES = ["region", "outpaint"]
MIDJOURNEY_VIDEO_TYPES = [
    "vid_1.1_i2v_480",
    "vid_1.1_i2v_720",
    "vid_1.1_i2v_start_end_480",
    "vid_1.1_i2v_start_end_720",
]
MIDJOURNEY_ANIMATE_MODES = ["manual", "auto"]
MIDJOURNEY_MOTIONS = ["low", "high"]
MIDJOURNEY_BATCH_SIZES = [1, 2, 4]
MAX_MIDJOURNEY_IMAGES = 4

MIDJOURNEY_STRUCTURED_FIELDS = (
    "size",
    "quality",
    "style",
    "version",
    "seed",
    "negative_prompt",
    "stylize",
    "chaos",
    "weird",
    "tile",
    "niji",
    "iw",
    "cw",
    "sw",
    "cref",
    "sref",
    "personalize",
    "dref",
    "dw",
    "repeat",
    "raw",
    "draft",
    "hd",
    "stop",
    "extra",
)

MIDJOURNEY_ACTION_SPECS: Dict[str, Dict[str, Any]] = {
    "midjourney-imagine": {
        "action": "imagine",
        "execution_mode": "async",
        "required_fields": ("prompt",),
        "required_one_of": (),
        "allowed_fields": (
            "prompt",
            "image_urls",
            "speed",
            "metadata",
            *MIDJOURNEY_STRUCTURED_FIELDS,
            "thinking",
        ),
        "result_family": "image",
    },
    "midjourney-blend": {
        "action": "blend",
        "execution_mode": "async",
        "required_fields": ("image_urls",),
        "required_one_of": (),
        "allowed_fields": (
            "image_urls",
            "dimensions",
            "size",
            "speed",
            "metadata",
        ),
        "result_family": "image",
    },
    "midjourney-describe": {
        "action": "describe",
        "execution_mode": "sync_or_async",
        "required_fields": ("image_urls",),
        "required_one_of": (),
        "allowed_fields": ("image_urls", "speed", "metadata"),
        "result_family": "text",
    },
    "midjourney-edits": {
        "action": "edits",
        "execution_mode": "async",
        "required_fields": ("prompt", "image_urls"),
        "required_one_of": (),
        "allowed_fields": (
            "prompt",
            "image_urls",
            "speed",
            "metadata",
            *MIDJOURNEY_STRUCTURED_FIELDS,
        ),
        "result_family": "image",
    },
    "midjourney-upscale": {
        "action": "upscale",
        "execution_mode": "async",
        "required_fields": ("task_id",),
        "required_one_of": (("index", "custom_id"),),
        "allowed_fields": (
            "task_id",
            "index",
            "custom_id",
            "speed",
            "metadata",
        ),
        "result_family": "image",
    },
    "midjourney-variation": {
        "action": "variation",
        "execution_mode": "async",
        "required_fields": ("task_id",),
        "required_one_of": (("index", "custom_id"),),
        "allowed_fields": (
            "task_id",
            "index",
            "custom_id",
            "speed",
            "metadata",
        ),
        "result_family": "image",
    },
    "midjourney-high-variation": {
        "action": "high-variation",
        "execution_mode": "async",
        "required_fields": ("task_id",),
        "required_one_of": (("index", "custom_id"),),
        "allowed_fields": (
            "task_id",
            "index",
            "custom_id",
            "speed",
            "metadata",
        ),
        "result_family": "image",
    },
    "midjourney-low-variation": {
        "action": "low-variation",
        "execution_mode": "async",
        "required_fields": ("task_id",),
        "required_one_of": (("index", "custom_id"),),
        "allowed_fields": (
            "task_id",
            "index",
            "custom_id",
            "speed",
            "metadata",
        ),
        "result_family": "image",
    },
    "midjourney-reroll": {
        "action": "reroll",
        "execution_mode": "async",
        "required_fields": ("task_id",),
        "required_one_of": (),
        "allowed_fields": ("task_id", "custom_id", "speed", "metadata"),
        "result_family": "image",
    },
    "midjourney-zoom": {
        "action": "zoom",
        "execution_mode": "async",
        "required_fields": ("task_id",),
        "required_one_of": (),
        "allowed_fields": (
            "task_id",
            "index",
            "custom_id",
            "zoom_ratio",
            "speed",
            "metadata",
        ),
        "result_family": "image",
    },
    "midjourney-pan": {
        "action": "pan",
        "execution_mode": "async",
        "required_fields": ("task_id",),
        "required_one_of": (("direction", "custom_id"),),
        "allowed_fields": (
            "task_id",
            "index",
            "direction",
            "custom_id",
            "speed",
            "metadata",
        ),
        "result_family": "image",
    },
    "midjourney-inpaint": {
        "action": "inpaint",
        "execution_mode": "modal_stage",
        "required_fields": ("task_id",),
        "required_one_of": (),
        "allowed_fields": (
            "task_id",
            "index",
            "custom_id",
            "speed",
            "metadata",
        ),
        "result_family": "modal",
    },
    "midjourney-modal": {
        "action": "modal",
        "execution_mode": "async",
        "required_fields": ("task_id",),
        "required_one_of": (),
        "allowed_fields": (
            "task_id",
            "prompt",
            "mask_url",
            "speed",
            "metadata",
        ),
        "result_family": "image",
    },
    "midjourney-video": {
        "action": "video",
        "execution_mode": "async",
        "required_fields": (),
        "required_one_of": (("image_urls", "task_id"),),
        "allowed_fields": (
            "prompt",
            "image_urls",
            "task_id",
            "index",
            "video_type",
            "animate_mode",
            "motion",
            "batch_size",
            "end_url",
        ),
        "result_family": "video",
    },
    "midjourney-remix-strong": {
        "action": "remix-strong",
        "execution_mode": "async",
        "required_fields": ("task_id", "index"),
        "required_one_of": (),
        "allowed_fields": (
            "task_id",
            "index",
            "prompt",
            "speed",
        ),
        "result_family": "image",
    },
    "midjourney-remix-subtle": {
        "action": "remix-subtle",
        "execution_mode": "async",
        "required_fields": ("task_id", "index"),
        "required_one_of": (),
        "allowed_fields": (
            "task_id",
            "index",
            "prompt",
            "speed",
        ),
        "result_family": "image",
    },
}
MIDJOURNEY_OPERATIONS = list(MIDJOURNEY_ACTION_SPECS)
MIDJOURNEY_OPERATION_LABELS = {
    "midjourney-imagine": "midjourney-imagine｜文生图 / 参考图生成",
    "midjourney-blend": "midjourney-blend｜2-4 张图片融合",
    "midjourney-describe": "midjourney-describe｜图片反推提示词",
    "midjourney-edits": "midjourney-edits｜图片编辑",
    "midjourney-upscale": "midjourney-upscale｜指定图片放大",
    "midjourney-variation": "midjourney-variation｜生成图片变体",
    "midjourney-high-variation": "midjourney-high-variation｜大幅变体",
    "midjourney-low-variation": "midjourney-low-variation｜轻微变体",
    "midjourney-reroll": "midjourney-reroll｜重新生成整组",
    "midjourney-zoom": "midjourney-zoom｜缩放扩图",
    "midjourney-pan": "midjourney-pan｜平移扩图",
    "midjourney-inpaint": "midjourney-inpaint｜进入局部重绘",
    "midjourney-modal": "midjourney-modal｜提交局部重绘",
    "midjourney-video": "midjourney-video｜图生视频 / 首尾帧",
    "midjourney-remix-strong": "midjourney-remix-strong｜强重塑",
    "midjourney-remix-subtle": "midjourney-remix-subtle｜弱重塑",
}
MIDJOURNEY_OPERATION_CHOICES = [
    *MIDJOURNEY_OPERATION_LABELS.values(),
    *MIDJOURNEY_OPERATIONS,
]
MIDJOURNEY_OPERATION_BY_LABEL = {
    label: operation
    for operation, label in MIDJOURNEY_OPERATION_LABELS.items()
}


def _normalize_midjourney_operation(value: Any) -> str:
    operation = str(value or "").strip()
    return MIDJOURNEY_OPERATION_BY_LABEL.get(operation, operation)


def _is_standard_tier(model: str) -> bool:
    return "-standard-" in model


def _validate_common(model: str, resolution: str, prompt: Optional[str]):
    """Shared widget-level validation. Returns error string or True."""
    if resolution in STANDARD_ONLY_RESOLUTIONS and not _is_standard_tier(model):
        return (
            f"resolution '{resolution}' is only supported by Standard tier models; "
            f"'{model}' is not Standard. Use 480p/720p/1080p/2k/4k instead. | "
            f"native1080p/native4k 仅 Standard 档模型支持，请换用其他分辨率或 Standard 模型。"
        )
    if prompt is not None and len(prompt) > PROMPT_MAX_LENGTH:
        return f"prompt exceeds {PROMPT_MAX_LENGTH} characters ({len(prompt)})"
    return True


# ---------------------------------------------------------------------------
# Shared widget definitions
# ---------------------------------------------------------------------------

def _model_input(models: List[str]) -> tuple:
    return (models, {
        "default": models[0],
        "tooltip": (
            "standard/fast/mini = quality tiers; 'global-' models "
            "run on overseas infrastructure. | standard/fast/mini 为档位，"
            "带 global- 的为海外版通道。"
        ),
    })


def _prompt_input(required: bool) -> tuple:
    tooltip = (
        "Text prompt, up to 20480 chars. In multimodal mode you can reference "
        "materials as @Image 1 / @Video 1 / @Audio 1. | 文本提示词，多模态可用 "
        "@Image 1、@Video 1 指代第几个素材。"
    )
    return ("STRING", {"multiline": True, "default": "", "tooltip": tooltip})


def _common_widgets() -> Dict[str, tuple]:
    return {
        "seconds": (SECONDS, {
            "default": "5",
            "tooltip": "Video duration in seconds; -1 lets the model decide. | 视频时长（秒），-1 表示模型智能选择。",
        }),
        "resolution": (RESOLUTIONS, {
            "default": "720p",
            "tooltip": (
                "1080p/2k/4k are upscaled output tiers; native1080p/native4k "
                "are Standard-tier only. | 1080p/2k/4k 为超分输出档，native 档"
                "仅 Standard 模型支持。"
            ),
        }),
        "ratio": (RATIOS, {
            "default": "adaptive",
            "tooltip": "Aspect ratio; adaptive follows the input material. | 画面比例，adaptive 为自适应。",
        }),
    }


def _optional_widgets() -> Dict[str, tuple]:
    return {
        "generate_audio": ("BOOLEAN", {
            "default": True,
            "tooltip": "Generate voice-over / sound effects. | 是否生成配音与音效。",
        }),
        "seed": ("INT", {
            "default": -1, "min": -1, "max": 2147483647, "step": 1,
            "tooltip": "-1 = random seed. | -1 表示随机种子。",
        }),
        "api_config": ("SEEDANCE_CONFIG", {
            "tooltip": "Connect a 'Seedance API Config' node; falls back to SEEDANCE_API_KEY env var.",
        }),
        "skip_error": ("BOOLEAN", {
            "default": False,
            "tooltip": (
                "On failure return a placeholder error video instead of stopping the "
                "workflow. | 失败时输出占位错误视频而不中断工作流。"
            ),
        }),
    }


# ---------------------------------------------------------------------------
# Config node
# ---------------------------------------------------------------------------

class SeedanceConfig:
    """Outputs API connection config for Seedance generation nodes."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "base_url": ("STRING", {"default": DEFAULT_BASE_URL}),
                "api_key": ("STRING", {
                    "default": "",
                    "tooltip": f"Create at {DEFAULT_BASE_URL}/console -> API tokens. | 在控制台「API 令牌」页面创建。",
                }),
            },
        }

    RETURN_TYPES = ("SEEDANCE_CONFIG",)
    RETURN_NAMES = ("api_config",)
    CATEGORY = "Seedance"
    FUNCTION = "build"

    def build(self, base_url: str, api_key: str):
        return ([{
            "base_url": base_url.strip(),
            "api_key": validate_api_key(api_key),
        }],)


# ---------------------------------------------------------------------------
# Generation node base
# ---------------------------------------------------------------------------

class SeedanceVideoNodeBase:
    """Shared execute flow: upload -> submit -> poll -> download."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("VIDEO", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("video", "video_url", "task_id", "response")

    # progress bar segments (0-100)
    PROGRESS_UPLOAD_END = 15
    PROGRESS_SUBMIT_END = 20
    PROGRESS_POLL_END = 95

    @property
    def _log_prefix(self) -> str:
        return f"Seedance_{self.__class__.__name__}"

    # ---- subclass hooks ----

    def collect_media(self, kwargs: Dict, config: Dict, progress_cb) -> Dict[str, Any]:
        """Upload node media inputs, return payload fragments (images/content)."""
        return {}

    def build_payload(self, kwargs: Dict, media: Dict[str, Any]) -> Dict[str, Any]:
        raise NotImplementedError

    # ---- shared helpers ----

    def _base_payload(self, kwargs: Dict) -> Dict[str, Any]:
        metadata: Dict[str, Any] = {
            "resolution": kwargs["resolution"],
            "ratio": kwargs["ratio"],
            "generate_audio": bool(kwargs.get("generate_audio", True)),
        }
        seed = kwargs.get("seed", -1)
        if seed is not None and int(seed) >= 0:
            metadata["seed"] = int(seed)
        return {
            "model": kwargs["model"],
            "seconds": str(kwargs["seconds"]),
            "metadata": metadata,
        }

    def _update_progress(self, pbar, value: float):
        if pbar is not None:
            try:
                pbar.update_absolute(int(value), 100)
            except Exception:
                pass

    def _make_error_result(self, error_msg: str) -> Dict:
        video = make_error_video(error_msg)
        response_str = json.dumps({"error": error_msg}, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": ["", response_str]},
            "result": (video, "", "", response_str),
        }

    def _make_success_result(
        self,
        video,
        video_url: str,
        task_id: str,
        final_response: Dict[str, Any],
    ) -> Dict:
        response_str = json.dumps(final_response, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": [video_url, response_str]},
            "result": (video, video_url, task_id, response_str),
        }

    # ---- main flow ----

    def execute(self, **kwargs):
        skip_error = bool(kwargs.pop("skip_error", False))
        try:
            return self._execute_inner(**kwargs)
        except Exception as e:
            if skip_error:
                err_msg = f"{self._log_prefix}: {e}"
                print(f"[{self._log_prefix}] skip_error=True, returning placeholder: {e}")
                return self._make_error_result(err_msg)
            raise

    def _execute_inner(self, **kwargs):
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)

        # Stage 1: upload reference media
        try:
            media = self.collect_media(
                kwargs, config,
                lambda frac: self._update_progress(pbar, frac * self.PROGRESS_UPLOAD_END),
            )
        except SeedanceAPIError:
            raise
        except Exception as e:
            raise RuntimeError(f"[{self._log_prefix}] Media upload failed: {e}") from e
        self._update_progress(pbar, self.PROGRESS_UPLOAD_END)

        # Stage 2: build payload and submit
        payload = self.build_payload(kwargs, media)
        task_id = submit_task(payload, config, logger_prefix=self._log_prefix)
        self._update_progress(pbar, self.PROGRESS_SUBMIT_END)

        # Stage 3: poll until terminal status, mapping API progress 0-100
        # into the poll segment of the progress bar
        poll_span = self.PROGRESS_POLL_END - self.PROGRESS_SUBMIT_END

        def on_progress(p: int):
            self._update_progress(pbar, self.PROGRESS_SUBMIT_END + p / 100.0 * poll_span)

        final_response = poll_task(
            task_id, config, on_progress=on_progress, logger_prefix=self._log_prefix
        )
        self._update_progress(pbar, self.PROGRESS_POLL_END)

        # Stage 4: download result video
        video_url = extract_video_url(final_response)
        video = download_video(video_url, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 100)

        return self._make_success_result(
            video,
            video_url,
            task_id,
            final_response,
        )


# ---------------------------------------------------------------------------
# Motion Video
# ---------------------------------------------------------------------------

MOTION_VIDEO_MODELS = ["zhenzhen/motion-video", "zhenzhen/motion-video-pro"]
MOTION_VIDEO_TEMPLATES = [
    "api_default", "hype-kinetic", "cyber-glitch", "blueprint-tech", "synthwave",
    "swiss-minimal", "code-cinema", "data-story", "chalk-hand", "voxel-world",
    "cinematic-trailer",
]


def _motion_string_list(value, field):
    if not isinstance(value, str):
        raise SeedanceAPIError(f"{field} must be text containing a JSON string array or one item per line")
    text = value.strip()
    if not text:
        return []
    if text.startswith("["):
        try:
            items = json.loads(text)
        except ValueError as exc:
            raise SeedanceAPIError(f"{field} contains invalid JSON") from exc
    else:
        items = text.splitlines()
    if not isinstance(items, list) or any(not isinstance(item, str) or not item.strip() for item in items):
        raise SeedanceAPIError(f"{field} must contain non-empty strings")
    return [item.strip() for item in items]


def _motion_http_url(value):
    try:
        parsed = urlparse(value)
        return (parsed.scheme in {"http", "https"} and bool(parsed.hostname)
                and parsed.username is None and parsed.password is None
                and not any(char.isspace() for char in value))
    except ValueError:
        return False


class ZhenzhenMotionVideo(SeedanceVideoNodeBase):
    """Canvas 2D video generation and completed-task revision through the legacy route."""

    RETURN_TYPES = ("VIDEO",) + ("STRING",) * 9
    RETURN_NAMES = (
        "video", "video_url", "task_id", "response", "cover_url", "preview_url",
        "html_preview_url", "subtitle_url", "storyboard", "fallback_scenes",
    )

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": (MOTION_VIDEO_MODELS, {"default": MOTION_VIDEO_MODELS[0]}),
                "operation": (["generate", "revise"], {"default": "generate"}),
                "prompt": ("STRING", {"default": "", "multiline": True}),
                "duration": ([15, 30, 45, 60], {"default": 15}),
                "ratio": (["16:9", "9:16", "1:1"], {"default": "16:9"}),
                "resolution": (["720p", "1080p"], {"default": "720p"}),
                "template_id": (MOTION_VIDEO_TEMPLATES, {"default": "api_default"}),
                "title": ("STRING", {"default": ""}),
                "subtitle": ("STRING", {"default": ""}),
                "keywords": ("STRING", {"default": "", "multiline": True,
                    "tooltip": "One keyword per line, or a JSON string array | 每行一个关键词，或 JSON 字符串数组"}),
                "signature": ("STRING", {"default": ""}),
                "language": ("STRING", {"default": "zh-CN"}),
                "music": (["api_default", "auto"], {"default": "auto"}),
                "assets": ("STRING", {"default": "", "multiline": True,
                    "tooltip": "Up to 4 persistent public HTTP(S) image URLs, one per line or JSON array; no local files | 最多4个持久图片直链，不接受本地文件"}),
                "revise_from": ("STRING", {"default": "",
                    "tooltip": "Your completed Motion Video task ID | 自己已完成的动效视频任务ID"}),
                "revision_instruction": ("STRING", {"default": "", "multiline": True}),
            },
            "optional": {
                "api_config": ("SEEDANCE_CONFIG",),
                "skip_error": ("BOOLEAN", {"default": False}),
            },
        }

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            required = cls.INPUT_TYPES()["required"]
            for name in ("model", "operation", "duration", "ratio", "resolution", "template_id", "music"):
                spec = required[name]
                value = kwargs.get(name, spec[1]["default"])
                invalid_duration = name == "duration" and (
                    not isinstance(value, int) or isinstance(value, bool)
                )
                if value not in spec[0] or invalid_duration:
                    return f"Unsupported Motion Video {name}"
            for name in ("prompt", "title", "subtitle", "signature", "language", "revise_from", "revision_instruction"):
                if name in kwargs and not isinstance(kwargs[name], str):
                    return f"Motion Video {name} must be text"
            _motion_string_list(kwargs.get("keywords", ""), "keywords")
            assets = _motion_string_list(kwargs.get("assets", ""), "assets")
            if len(assets) > 4 or any(not _motion_http_url(url) for url in assets):
                return "assets requires at most 4 persistent public HTTP(S) image URLs | 最多4个持久图片直链"
            if strict:
                if not kwargs.get("prompt", "").strip():
                    return "Motion Video prompt is required | 动效视频必须填写提示词"
                if kwargs.get("operation", "generate") == "revise":
                    if not kwargs.get("revise_from", "").strip() or not kwargs.get("revision_instruction", "").strip():
                        return "Revision requires revise_from and revision_instruction | 修订必须提供原任务ID和修改说明"
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    def build_payload(self, kwargs, media=None):
        valid = self.VALIDATE_INPUTS(strict=True, **kwargs)
        if valid is not True:
            raise SeedanceAPIError(valid)
        required = self.INPUT_TYPES()["required"]
        payload = {
            name: kwargs.get(name, required[name][1]["default"])
            for name in ("model", "duration", "ratio", "resolution")
        }
        payload["prompt"] = kwargs["prompt"].strip()
        motion = {}
        for name in ("template_id", "title", "subtitle", "signature", "language", "music"):
            value = kwargs.get(name, required[name][1]["default"]).strip()
            if value and not (name in {"template_id", "music"} and value == "api_default"):
                motion[name] = value
        for name in ("keywords", "assets"):
            values = _motion_string_list(kwargs.get(name, ""), name)
            if values:
                motion[name] = values
        if kwargs.get("operation", "generate") == "revise":
            for name in ("revise_from", "revision_instruction"):
                motion[name] = kwargs[name].strip()
        if motion:
            payload["motion"] = motion
        return payload

    @staticmethod
    def _content(final):
        current = final
        for _ in range(4):
            if not isinstance(current, dict):
                break
            content = current.get("content")
            if isinstance(content, dict) and content.get("video_url"):
                url = content["video_url"]
                if isinstance(url, str) and _motion_http_url(url):
                    normalized = dict(content)
                    for name in ZhenzhenMotionVideo.RETURN_NAMES[4:]:
                        if name not in normalized and name in current:
                            normalized[name] = current[name]
                    return normalized
            current = current.get("data")
        raise SeedanceAPIError("Motion Video completed without content.video_url | 成片响应缺少视频直链")

    def _make_error_result(self, error_msg):
        result = super()._make_error_result(error_msg)
        result["result"] += ("",) * 6
        return result

    def _execute_inner(self, **kwargs):
        payload = self.build_payload(kwargs)
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)
        task_id = submit_legacy_video_task(payload, config, logger_prefix=self._log_prefix)
        self._update_progress(pbar, self.PROGRESS_SUBMIT_END)
        poll_span = self.PROGRESS_POLL_END - self.PROGRESS_SUBMIT_END
        final = poll_motion_video_task(
            task_id, config, logger_prefix=self._log_prefix,
            on_progress=lambda value: self._update_progress(
                pbar, self.PROGRESS_SUBMIT_END + value / 100.0 * poll_span,
            ),
        )
        self._update_progress(pbar, self.PROGRESS_POLL_END)
        content = self._content(final)
        fallback = content.get("fallback_scenes")
        if fallback:
            print(f"[{self._log_prefix}] WARNING: upstream used fallback scenes; inspect fallback_scenes output.")
        video = download_video(content["video_url"], logger_prefix=self._log_prefix)
        result = self._make_success_result(video, content["video_url"], task_id, final)
        extras = []
        for name in self.RETURN_NAMES[4:]:
            value = content.get(name)
            if value is None:
                value = ""
            elif not isinstance(value, str):
                value = json.dumps(value, ensure_ascii=False)
            extras.append(value)
        result["result"] += tuple(extras)
        self._update_progress(pbar, 100)
        return result


# ---------------------------------------------------------------------------
# Text to Video
# ---------------------------------------------------------------------------

class SeedanceTextToVideo(SeedanceVideoNodeBase):
    """Text-to-video across all 6 -t2v models."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": _model_input(T2V_MODELS),
                "prompt": _prompt_input(required=True),
                **_common_widgets(),
            },
            "optional": _optional_widgets(),
        }

    @classmethod
    def VALIDATE_INPUTS(cls, model=None, resolution=None, prompt=None, strict=False, **kwargs):
        if model and resolution:
            result = _validate_common(model, resolution, prompt)
            if result is not True:
                return result
        if strict and not str(prompt or "").strip():
            return "prompt is required for text-to-video | 文生视频必须填写提示词"
        return True

    def build_payload(self, kwargs, media):
        prompt = str(kwargs.get("prompt") or "").strip()
        if not prompt:
            raise SeedanceAPIError("prompt is required for text-to-video | 文生视频必须填写提示词")
        payload = self._base_payload(kwargs)
        payload["prompt"] = prompt
        return payload


# ---------------------------------------------------------------------------
# Image to Video
# ---------------------------------------------------------------------------

class SeedanceImageToVideo(SeedanceVideoNodeBase):
    """Image-to-video: first frame (required) + last frame (optional)."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "first_image": ("IMAGE", {
                    "tooltip": "First frame reference image (required). | 首帧参考图（必填）。",
                }),
                "model": _model_input(I2V_MODELS),
                "prompt": _prompt_input(required=False),
                **_common_widgets(),
            },
            "optional": {
                "last_image": ("IMAGE", {
                    "tooltip": "Optional last frame reference image. | 尾帧参考图（可选）。",
                }),
                **_optional_widgets(),
            },
        }

    @classmethod
    def VALIDATE_INPUTS(cls, model=None, resolution=None, prompt=None, **kwargs):
        if model and resolution:
            result = _validate_common(model, resolution, prompt)
            if result is not True:
                return result
        return True

    def collect_media(self, kwargs, config, progress_cb):
        first_image = kwargs.get("first_image")
        if first_image is None:
            raise SeedanceAPIError("first_image is required | 图生视频必须连接首帧图")

        jobs = [("first_frame.png", first_image)]
        last_image = kwargs.get("last_image")
        if last_image is not None:
            jobs.append(("last_frame.png", last_image))

        urls = []
        for i, (filename, tensor) in enumerate(jobs):
            url = upload_media(
                image_to_png_bytes(tensor), filename, "image/png",
                config, logger_prefix=self._log_prefix,
            )
            urls.append(url)
            progress_cb((i + 1) / len(jobs))
        return {"images": urls}

    def build_payload(self, kwargs, media):
        payload = self._base_payload(kwargs)
        payload["images"] = media["images"]
        prompt = str(kwargs.get("prompt") or "").strip()
        if prompt:
            payload["prompt"] = prompt
        return payload


# ---------------------------------------------------------------------------
# Seedance 2.5 Standard video
# ---------------------------------------------------------------------------

class Seedance25Video(SeedanceVideoNodeBase):
    """Seedance 2.5 Standard/Flash t2v/i2v/multi across both regions."""

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {}
        for index in range(1, MAX_SEEDANCE25_MULTI_IMAGES + 1):
            optional[f"image{index}"] = ("IMAGE", {
                "tooltip": (
                    f"Image {index}. I2V uses image1 as the first frame and image2 "
                    "as the optional last frame; Standard Multi accepts 30 images, Flash Multi 10. | "
                    f"图片 {index}；I2V 使用 image1 首帧和可选 image2 尾帧，"
                    "Standard Multi 最多 30 图，Flash Multi 最多 10 图。"
                ),
            })
        for index in range(1, MAX_SEEDANCE25_MULTI_VIDEOS + 1):
            optional[f"video{index}"] = ("VIDEO", {
                "tooltip": (
                    f"Multi reference video {index}; Standard up to 10, Flash up to 5. Each clip must "
                    "be 2-30 seconds and combined reference media must not exceed 30 "
                    f"seconds. | Multi 参考视频 {index}，Standard 最多 10 个，Flash 最多 5 个；单段需为 2-30 秒，"
                    "参考音视频总时长不能超过 30 秒。"
                ),
            })
        for index in range(1, MAX_SEEDANCE25_MULTI_AUDIOS + 1):
            optional[f"audio{index}"] = ("AUDIO", {
                "tooltip": (
                    f"Multi reference audio {index}; Standard up to 10, Flash up to 5. Each clip must "
                    "be 2-30 seconds and combined reference media must not exceed 30 "
                    f"seconds. | Multi 参考音频 {index}，Standard 最多 10 段，Flash 最多 5 段；单段需为 2-30 秒，"
                    "参考音视频总时长不能超过 30 秒。"
                ),
            })
        optional.update(_optional_widgets())
        optional["draft"] = ("BOOLEAN", {"default": False, "tooltip": "Create a 480p draft; connect task_id within 7 days | 生成480p样片；7天内将task_id连接草稿转成片节点"})
        optional["omni_reference_task_type"] = (["auto", "reference", "edit", "extend"], {"default": "auto",
            "tooltip": "Multi only. Edit requires a video, adaptive ratio and automatic duration; auto omits this field."})

        return {
            "required": {
                "model": (SEEDANCE25_MODELS, {
                    "default": SEEDANCE25_T2V_MODELS[0],
                    "tooltip": (
                        "Seedance 2.5 Standard/Flash domestic/global model and task type. | "
                        "Seedance 2.5 Standard/Flash 国内/海外线路及生成模式。"
                    ),
                }),
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": (
                        "Required for T2V and Multi; optional for I2V. Multi can use "
                        "@Image 1, @Video 1, and @Audio 1. | T2V 与 Multi 必填，"
                        "I2V 可选；Multi 可用 @Image 1、@Video 1、@Audio 1 指代素材。"
                    ),
                }),
                "seconds": (SEEDANCE25_SECONDS, {
                    "default": "4",
                    "tooltip": (
                        "4 to 30 seconds; -1 lets the model choose the duration. | "
                        "支持 4 到 30 秒；-1 表示由模型智能选择时长。"
                    ),
                }),
                "resolution": (SEEDANCE25_RESOLUTIONS, {
                    "default": "480p",
                    "tooltip": (
                        "Standard supports all listed tiers including native1080p; Flash supports only 480p/720p. | "
                        "Standard 支持所列档位及 native1080p；Flash 仅支持 480p/720p。"
                    ),
                }),
                "ratio": (RATIOS, {
                    "default": "adaptive",
                    "tooltip": "Output aspect ratio. | 输出画面比例。",
                }),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        model=None,
        prompt=None,
        seconds=None,
        resolution=None,
        ratio=None,
        strict=False,
        **kwargs,
    ):
        if model not in (None, *SEEDANCE25_MODELS):
            return f"unsupported Seedance 2.5 model: {model}"
        if seconds is not None and str(seconds) not in SEEDANCE25_SECONDS:
            return "Seedance 2.5 seconds must be -1 or 4 to 30 | Seedance 2.5 时长必须为 -1 或 4 到 30 秒"
        if resolution is not None and resolution not in SEEDANCE25_RESOLUTIONS:
            return f"unsupported Seedance 2.5 resolution: {resolution}"
        if ratio is not None and ratio not in RATIOS:
            return f"unsupported ratio: {ratio}"
        if kwargs.get("omni_reference_task_type", "auto") not in ("auto", "reference", "edit", "extend"):
            return "Unsupported omni_reference_task_type"
        if model in seedance25_flash.MODELS:
            try:
                seedance25_flash.validate({**kwargs, "model": model,
                    "resolution": resolution or "480p", "ratio": ratio or "adaptive"}, strict=strict and not kwargs.get("_uploaded_media", False))
            except SeedanceAPIError as error:
                return str(error)
        prompt_text = str(prompt or "")
        if len(prompt_text) > PROMPT_MAX_LENGTH:
            return f"prompt exceeds {PROMPT_MAX_LENGTH} characters ({len(prompt_text)})"
        if (
            strict
            and model in (*SEEDANCE25_T2V_MODELS, *SEEDANCE25_MULTI_MODELS)
            and not prompt_text.strip()
        ):
            return "prompt is required for Seedance 2.5 T2V and Multi | Seedance 2.5 文生与多模态必须填写提示词"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Seedance_2_5_video"

    def _gather_slots(
        self,
        kwargs: Dict[str, Any],
        base_name: str,
        count: int,
    ) -> List[Tuple[int, Any]]:
        slots = [
            (index, kwargs.get(f"{base_name}{index}"))
            for index in range(1, count + 1)
            if kwargs.get(f"{base_name}{index}") is not None
        ]
        connected = [index for index, _value in slots]
        if connected and connected != list(range(1, len(connected) + 1)):
            print(
                f"[{self._log_prefix}] WARNING: {base_name} slots {connected} have gaps; "
                f"they will be compacted to {base_name} order 1..{len(connected)}."
            )
        return slots

    def collect_media(self, kwargs, config, progress_cb):
        model = kwargs.get("model")
        if model not in SEEDANCE25_MODELS:
            raise SeedanceAPIError(f"unsupported Seedance 2.5 model: {model}")
        if model in seedance25_flash.MODELS:
            encoded = seedance25_flash.encode_media(kwargs)
            images, content = [], []
            for done, (family, index, data, extension, mime) in enumerate(encoded, 1):
                url = upload_media(data, f"seedance25_flash_{family}{index}.{extension}", mime, config, logger_prefix=self._log_prefix)
                if family == "image":
                    images.append(url)
                content.append({"type": family + "_url", family + "_url": {"url": url}})
                progress_cb(done / len(encoded))
            progress_cb(1.0)
            return {"images": images} if model.endswith("-i2v") else {"content": content}
        if model in SEEDANCE25_T2V_MODELS:
            progress_cb(1.0)
            return {}

        image_limit = (
            2 if model in SEEDANCE25_I2V_MODELS
            else MAX_SEEDANCE25_MULTI_IMAGES
        )
        image_slots = self._gather_slots(kwargs, "image", image_limit)
        video_slots = (
            self._gather_slots(kwargs, "video", MAX_SEEDANCE25_MULTI_VIDEOS)
            if model in SEEDANCE25_MULTI_MODELS
            else []
        )
        audio_slots = (
            self._gather_slots(kwargs, "audio", MAX_SEEDANCE25_MULTI_AUDIOS)
            if model in SEEDANCE25_MULTI_MODELS
            else []
        )

        if model in SEEDANCE25_I2V_MODELS and kwargs.get("image1") is None:
            raise SeedanceAPIError(
                "image1 is required for Seedance 2.5 I2V | "
                "Seedance 2.5 图生视频必须连接 image1 首帧"
            )
        if model in SEEDANCE25_MULTI_MODELS and not (
            image_slots or video_slots or audio_slots
        ):
            raise SeedanceAPIError(
                "Seedance 2.5 Multi requires at least one image, video, or audio | "
                "Seedance 2.5 Multi 至少需要 1 个图片、视频或音频素材"
            )

        video_mime = {
            "mp4": "video/mp4",
            "avi": "video/x-msvideo",
            "mov": "video/quicktime",
            "mkv": "video/x-matroska",
        }
        total = len(image_slots) + len(video_slots) + len(audio_slots)
        completed = 0
        image_urls: List[str] = []
        content: List[Dict[str, Any]] = []

        for slot, image in image_slots:
            url = upload_media(
                image_to_png_bytes(image),
                f"seedance25_image_{slot}.png",
                "image/png",
                config,
                logger_prefix=self._log_prefix,
            )
            image_urls.append(url)
            if model in SEEDANCE25_MULTI_MODELS:
                content.append({"type": "image_url", "image_url": {"url": url}})
            completed += 1
            progress_cb(completed / total)

        for slot, video in video_slots:
            video_bytes, extension = video_to_bytes(video)
            url = upload_media(
                video_bytes,
                f"seedance25_video_{slot}.{extension}",
                video_mime.get(extension, "video/mp4"),
                config,
                logger_prefix=self._log_prefix,
            )
            content.append({"type": "video_url", "video_url": {"url": url}})
            completed += 1
            progress_cb(completed / total)

        for slot, audio in audio_slots:
            url = upload_media(
                audio_to_wav_bytes(audio),
                f"seedance25_audio_{slot}.wav",
                "audio/wav",
                config,
                logger_prefix=self._log_prefix,
            )
            content.append({"type": "audio_url", "audio_url": {"url": url}})
            completed += 1
            progress_cb(completed / total)

        if model in SEEDANCE25_I2V_MODELS:
            return {"images": image_urls}
        return {"content": content}

    def build_payload(self, kwargs, media):
        model = kwargs["model"]
        prompt = str(kwargs.get("prompt") or "").strip()
        draft = kwargs.get("draft", False)
        if not isinstance(draft, bool):
            raise SeedanceAPIError("draft must be boolean")
        validation = self.VALIDATE_INPUTS(
            model=model,
            prompt=prompt,
            seconds=kwargs.get("seconds"),
            resolution=kwargs.get("resolution"),
            ratio=kwargs.get("ratio"),
            draft=draft,
            omni_reference_task_type=kwargs.get("omni_reference_task_type", "auto"),
            _uploaded_media=True,
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        metadata: Dict[str, Any] = {
            "resolution": "480p" if draft else kwargs["resolution"],
            "ratio": str(kwargs.get("ratio") or "adaptive"),
            "generate_audio": bool(kwargs.get("generate_audio", True)),
        }
        if draft:
            metadata["draft"] = True
        seed = kwargs.get("seed", -1)
        if seed is not None and int(seed) >= 0:
            metadata["seed"] = int(seed)

        payload: Dict[str, Any] = {"model": model, "metadata": metadata}
        seconds = str(kwargs["seconds"])
        if seconds == "-1":
            metadata["duration"] = -1
        else:
            payload["seconds"] = seconds

        if model in SEEDANCE25_T2V_MODELS:
            payload["prompt"] = prompt
            return payload

        if model in SEEDANCE25_I2V_MODELS:
            images = media.get("images") or []
            if not images:
                raise SeedanceAPIError(
                    "image1 is required for Seedance 2.5 I2V | "
                    "Seedance 2.5 图生视频必须连接 image1 首帧"
                )
            if model in seedance25_flash.MODELS and len(images) > 2:
                raise SeedanceAPIError("Flash I2V accepts at most two frames")
            payload["images"] = images[:2]
            if prompt:
                payload["prompt"] = prompt
            return payload

        content = media.get("content") or []
        if not content:
            raise SeedanceAPIError(
                "Seedance 2.5 Multi requires at least one image, video, or audio | "
                "Seedance 2.5 Multi 至少需要 1 个图片、视频或音频素材"
            )
        payload["prompt"] = prompt
        metadata["content"] = content
        if model in seedance25_flash.MODELS:
            for family, limit in seedance25_flash.LIMITS.items():
                if sum(item.get("type") == family + "_url" for item in content) > limit:
                    raise SeedanceAPIError(f"Flash Multi accepts at most {limit} {family} inputs")
        task_type = kwargs.get("omni_reference_task_type", "auto")
        if task_type != "auto":
            if task_type in ("edit", "extend") and not any(item.get("type") == "video_url" for item in content):
                raise SeedanceAPIError("Video edit/extend requires a reference video")
            if task_type in ("edit", "extend") and metadata["ratio"] != "adaptive":
                raise SeedanceAPIError("Video edit/extend requires ratio=adaptive")
            if task_type == "edit" and seconds != "-1":
                raise SeedanceAPIError("Video edit requires automatic duration (-1)")
            metadata["omni_reference_task_type"] = task_type
        return payload


# ---------------------------------------------------------------------------
# Seedance 2.5 draft to native 1080p
# ---------------------------------------------------------------------------

class Seedance25DraftToVideo(SeedanceVideoNodeBase):
    MODELS = ["seedance-2.5-standard-draft-to-video", "seedance-2.5-global-standard-draft-to-video"]

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "model": (cls.MODELS, {"default": cls.MODELS[0]}),
            "draft_task_id": ("STRING", {"default": "", "tooltip": "Completed draft task_id from same region/account, within 7 days; not a video URL | 同区域、同账号7天内已完成样片的task_id，不是视频链接"}),
            "output_format": (["mp4", "mov"], {"default": "mp4"}),
            "return_last_frame": ("BOOLEAN", {"default": False}),
        }, "optional": {"api_config": ("SEEDANCE_CONFIG",), "skip_error": ("BOOLEAN", {"default": False})}}

    @classmethod
    def VALIDATE_INPUTS(cls, model=None, draft_task_id=None, output_format=None, return_last_frame=None, strict=False, **kwargs):
        if model not in (None, *cls.MODELS):
            return "Unsupported Seedance 2.5 draft-to-video model"
        if output_format not in (None, "mp4", "mov"):
            return "output_format must be mp4 or mov"
        if return_last_frame is not None and not isinstance(return_last_frame, bool):
            return "return_last_frame must be boolean"
        if draft_task_id is not None and not isinstance(draft_task_id, str):
            return "draft_task_id must be text"
        if strict and not (draft_task_id or "").strip():
            return "Connect a completed draft task_id | 必须连接已完成样片的task_id"
        if isinstance(draft_task_id, str) and ("://" in draft_task_id or any(char.isspace() for char in draft_task_id.strip())):
            return "draft_task_id must be a task identifier, not a URL"
        return True

    def build_payload(self, kwargs, media=None):
        valid = self.VALIDATE_INPUTS(strict=True, **kwargs)
        if valid is not True:
            raise SeedanceAPIError(valid)
        return {"model": kwargs.get("model", self.MODELS[0]), "metadata": {
            "draft_task_id": kwargs["draft_task_id"].strip(), "output_format": kwargs.get("output_format", "mp4"),
            "return_last_frame": kwargs.get("return_last_frame", False),
        }}

    def _execute_inner(self, **kwargs):
        payload = self.build_payload(kwargs)
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        task = submit_task(payload, config, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 20)
        final = poll_task(task, config, logger_prefix=self._log_prefix,
                          on_progress=lambda value: self._update_progress(pbar, 20 + value * .75))
        url = extract_video_url(final)
        video, _path = download_video_with_path(url, logger_prefix=self._log_prefix, file_extension=payload["metadata"]["output_format"])
        self._update_progress(pbar, 100)
        return self._make_success_result(video, url, task, final)


# ---------------------------------------------------------------------------
# HappyHorse 1.1 video
# ---------------------------------------------------------------------------

class HappyHorseVideo(SeedanceVideoNodeBase):
    """HappyHorse 1.1 t2v/i2v/r2v via /v1/videos."""

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {
            "first_image": ("IMAGE", {
                "tooltip": (
                    "Required for happyhorse-1.1-i2v, and image 1 / 图1 for "
                    "happyhorse-1.1-r2v. | i2v 必填；r2v 中作为图1。"
                ),
            })
        }
        for i in range(2, MAX_HAPPYHORSE_R2V_IMAGES + 1):
            optional[f"reference_image{i}"] = ("IMAGE", {
                "tooltip": (
                    f"Optional r2v reference image {i}; prompt can mention 图{i}. "
                    f"Gaps are compacted to connected order. | r2v 可选参考图 {i}，"
                    f"提示词可写图{i}；跳号会按连接顺序压缩。"
                ),
            })
        optional["api_config"] = ("SEEDANCE_CONFIG", {
            "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
        })
        optional["skip_error"] = ("BOOLEAN", {
            "default": False,
            "tooltip": "On failure return a placeholder error video instead of stopping the workflow. | 失败时输出占位错误视频。",
        })

        return {
            "required": {
                "model": (HAPPYHORSE_MODELS, {
                    "default": HAPPYHORSE_T2V_MODEL,
                    "tooltip": (
                        "HappyHorse 1.1 task type. t2v uses prompt only; i2v uses first_image; "
                        "r2v uses 1-9 reference images. | t2v 只用提示词；i2v 使用首帧图；"
                        "r2v 使用 1-9 张参考图。"
                    ),
                }),
                "prompt": _prompt_input(required=False),
                "seconds": (HAPPYHORSE_SECONDS, {
                    "default": "4",
                    "tooltip": "HappyHorse supports 3-15 seconds and does not support -1. | 支持 3-15 秒，不支持 -1。",
                }),
                "resolution": (HAPPYHORSE_RESOLUTIONS, {
                    "default": "720p",
                    "tooltip": "HappyHorse supports 720p or 1080p. | HappyHorse 支持 720p 或 1080p。",
                }),
                "ratio": (RATIOS, {
                    "default": "adaptive",
                    "tooltip": "Aspect ratio forwarded as metadata.ratio for upstream aspectRatio mapping. | 画幅会通过 metadata.ratio 映射给上游 aspectRatio。",
                }),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(cls, model=None, prompt=None, seconds=None, resolution=None, strict=False, **kwargs):
        if model not in (None, *HAPPYHORSE_MODELS):
            return f"unsupported HappyHorse model: {model}"
        if resolution is not None and resolution not in HAPPYHORSE_RESOLUTIONS:
            return "HappyHorse resolution must be 720p or 1080p | HappyHorse 分辨率只能是 720p 或 1080p"
        if seconds is not None and str(seconds) not in HAPPYHORSE_SECONDS:
            return "HappyHorse seconds must be 3-15 and cannot be -1 | HappyHorse 时长必须是 3-15 秒，不能用 -1"
        if prompt is not None and len(str(prompt)) > PROMPT_MAX_LENGTH:
            return f"prompt exceeds {PROMPT_MAX_LENGTH} characters ({len(str(prompt))})"
        if strict and model == HAPPYHORSE_T2V_MODEL and not str(prompt or "").strip():
            return "prompt is required for HappyHorse text-to-video | HappyHorse 文生视频必须填写提示词"
        return True

    @property
    def _log_prefix(self) -> str:
        return "HappyHorse_1_1_video"

    def _gather_r2v_images(self, kwargs: Dict[str, Any]) -> List[Tuple[int, Any]]:
        slots = []
        first_image = kwargs.get("first_image")
        if first_image is not None:
            slots.append((1, first_image))
        for i in range(2, MAX_HAPPYHORSE_R2V_IMAGES + 1):
            value = kwargs.get(f"reference_image{i}")
            if value is not None:
                slots.append((i, value))

        connected = [i for i, _ in slots]
        if connected and connected != list(range(1, len(connected) + 1)):
            print(
                f"[{self._log_prefix}] WARNING: r2v image slots {connected} have gaps; "
                f"they will be compacted to imageUrls order 1..{len(connected)}."
            )
        return slots

    def collect_media(self, kwargs, config, progress_cb):
        model = kwargs.get("model")
        if model == HAPPYHORSE_T2V_MODEL:
            return {}

        if model == HAPPYHORSE_I2V_MODEL:
            image_slots = [(1, kwargs.get("first_image"))] if kwargs.get("first_image") is not None else []
            required_message = (
                "first_image is required for happyhorse-1.1-i2v | "
                "happyhorse-1.1-i2v 必须连接首帧图"
            )
        else:
            image_slots = self._gather_r2v_images(kwargs)
            required_message = (
                "at least one reference image is required for happyhorse-1.1-r2v | "
                "happyhorse-1.1-r2v 至少需要 1 张参考图"
            )

        if not image_slots:
            raise SeedanceAPIError(
                required_message
            )

        urls = []
        for done, (slot, image) in enumerate(image_slots, start=1):
            url = upload_media(
                image_to_png_bytes(image),
                f"happyhorse_reference_{slot}.png",
                "image/png",
                config,
                logger_prefix=self._log_prefix,
            )
            urls.append(url)
            progress_cb(done / len(image_slots))
        return {"images": urls}

    def build_payload(self, kwargs, media):
        model = kwargs["model"]
        prompt = str(kwargs.get("prompt") or "").strip()
        payload: Dict[str, Any] = {
            "model": model,
            "seconds": str(kwargs["seconds"]),
            "metadata": {
                "resolution": kwargs["resolution"],
                "ratio": kwargs["ratio"],
            },
        }

        if model == HAPPYHORSE_T2V_MODEL:
            if not prompt:
                raise SeedanceAPIError(
                    "prompt is required for happyhorse-1.1-t2v | HappyHorse 文生视频必须填写提示词"
                )
            payload["prompt"] = prompt
            return payload

        images = media.get("images") or []
        if not images:
            raise SeedanceAPIError(
                "reference image is required for HappyHorse image/reference-to-video | "
                "HappyHorse 图生视频/参考图生视频必须连接参考图"
            )
        payload["images"] = images[:1] if model == HAPPYHORSE_I2V_MODEL else images[:MAX_HAPPYHORSE_R2V_IMAGES]
        if prompt:
            payload["prompt"] = prompt
        return payload


# ---------------------------------------------------------------------------
# Wan 2.7 Spicy image-to-video
# ---------------------------------------------------------------------------

class Wan27SpicyImageToVideo(SeedanceVideoNodeBase):
    """Wan 2.7 Spicy i2v via /v1/videos."""

    @classmethod
    def INPUT_TYPES(cls):
        optional = {
            "api_config": ("SEEDANCE_CONFIG", {
                "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
            }),
            "skip_error": ("BOOLEAN", {
                "default": False,
                "tooltip": "On failure return a placeholder error video instead of stopping the workflow. | 失败时输出占位错误视频。",
            }),
        }

        return {
            "required": {
                "first_image": ("IMAGE", {
                    "tooltip": "Required first frame image; sent as images[0]. | 必填首帧图，作为 images[0] 提交。",
                }),
                "prompt": _prompt_input(required=False),
                "seconds": (WAN27_SPICY_SECONDS, {
                    "default": "2",
                    "tooltip": "Wan 2.7 Spicy supports 2-15 seconds. | Wan 2.7 Spicy 支持 2-15 秒。",
                }),
                "resolution": (WAN27_SPICY_RESOLUTIONS, {
                    "default": "720p",
                    "tooltip": "Wan 2.7 Spicy supports 720p or 1080p. | Wan 2.7 Spicy 支持 720p 或 1080p。",
                }),
                "negative_prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": "Optional negative prompt forwarded to metadata. | 可选反向提示词，透传到 metadata。",
                }),
                "audio_url": ("STRING", {
                    "default": "",
                    "tooltip": "Optional public audio URL forwarded to metadata.audio_url. | 可选公网音频 URL，透传到 metadata.audio_url。",
                }),
                "prompt_extend": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "Optional prompt expansion flag forwarded to metadata.prompt_extend. | 可选提示词扩展开关，透传到 metadata.prompt_extend。",
                }),
                "seed": ("INT", {
                    "default": -1,
                    "min": -1,
                    "max": 2147483647,
                    "step": 1,
                    "tooltip": "-1 = random seed; non-negative values are forwarded to metadata.seed. | -1 表示随机种子，非负整数透传到 metadata.seed。",
                }),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        prompt=None,
        seconds=None,
        resolution=None,
        negative_prompt=None,
        audio_url=None,
        seed=None,
        **kwargs,
    ):
        if seconds is not None and str(seconds) not in WAN27_SPICY_SECONDS:
            return "Wan 2.7 Spicy seconds must be 2-15 | Wan 2.7 Spicy 时长必须是 2-15 秒"
        if resolution is not None and resolution not in WAN27_SPICY_RESOLUTIONS:
            return "Wan 2.7 Spicy resolution must be 720p or 1080p | Wan 2.7 Spicy 分辨率只能是 720p 或 1080p"
        if prompt is not None and len(str(prompt)) > PROMPT_MAX_LENGTH:
            return f"prompt exceeds {PROMPT_MAX_LENGTH} characters ({len(str(prompt))})"
        if negative_prompt is not None and len(str(negative_prompt)) > PROMPT_MAX_LENGTH:
            return f"negative_prompt exceeds {PROMPT_MAX_LENGTH} characters ({len(str(negative_prompt))})"
        audio_url_text = str(audio_url or "").strip()
        if audio_url_text and not audio_url_text.startswith(("http://", "https://")):
            return "audio_url must be an http(s) URL | audio_url 必须是 http(s) URL"
        if seed is not None:
            try:
                seed_value = int(seed)
            except (TypeError, ValueError):
                return "seed must be an integer | seed 必须是整数"
            if not -1 <= seed_value <= 2147483647:
                return "seed must be -1 to 2147483647 | seed 必须在 -1 到 2147483647 之间"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Wan_2_7_spicy_i2v"

    def collect_media(self, kwargs, config, progress_cb):
        first_image = kwargs.get("first_image")
        if first_image is None:
            raise SeedanceAPIError("first_image is required for wan-2.7-spicy-i2v | Wan 2.7 Spicy 必须连接首帧图")

        url = upload_media(
            image_to_png_bytes(first_image),
            "wan27_spicy_first_frame.png",
            "image/png",
            config,
            logger_prefix=self._log_prefix,
        )
        progress_cb(1.0)
        return {"images": [url]}

    def build_payload(self, kwargs, media):
        images = media.get("images") or []
        if not images:
            raise SeedanceAPIError("first_image is required for wan-2.7-spicy-i2v | Wan 2.7 Spicy 必须连接首帧图")

        metadata: Dict[str, Any] = {"resolution": kwargs["resolution"]}
        negative_prompt = str(kwargs.get("negative_prompt") or "").strip()
        if negative_prompt:
            metadata["negative_prompt"] = negative_prompt

        audio_url = str(kwargs.get("audio_url") or "").strip()
        if audio_url:
            metadata["audio_url"] = audio_url

        if bool(kwargs.get("prompt_extend", False)):
            metadata["prompt_extend"] = True

        seed = kwargs.get("seed", -1)
        if seed is not None and int(seed) >= 0:
            metadata["seed"] = int(seed)

        payload: Dict[str, Any] = {
            "model": WAN27_SPICY_I2V_MODEL,
            "seconds": str(kwargs["seconds"]),
            "metadata": metadata,
            "images": images[:1],
        }

        prompt = str(kwargs.get("prompt") or "").strip()
        if prompt:
            payload["prompt"] = prompt
        return payload


# ---------------------------------------------------------------------------
# Wan 3.0 image/reference-to-video
# ---------------------------------------------------------------------------

class Wan30Video(SeedanceVideoNodeBase):
    """Wan 3.0 standard/Prime domestic/global I2V and R2V via /v1/videos."""

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {}
        for index in range(1, MAX_WAN30_IMAGES + 1):
            optional[f"image{index}"] = ("IMAGE", {
                "tooltip": (
                    f"Wan 3.0 image {index}. I2V uses image1 as the required first frame "
                    f"and image2 as the optional last frame; R2V accepts up to 10 images. | "
                    f"Wan 3.0 图片 {index}；I2V 使用 image1 必填首帧、image2 可选尾帧；"
                    "R2V 最多支持 10 张参考图。"
                ),
            })
        for index in range(1, MAX_WAN30_VIDEOS + 1):
            optional[f"video{index}"] = ("VIDEO", {
                "tooltip": (
                    f"Wan 3.0 R2V reference video {index}, up to 5 videos. | "
                    f"Wan 3.0 R2V 参考视频 {index}，最多 5 个。"
                ),
            })
        for index in range(1, MAX_WAN30_AUDIOS + 1):
            optional[f"audio{index}"] = ("AUDIO", {
                "tooltip": (
                    f"Wan 3.0 R2V reference audio {index}, up to 5 audios. | "
                    f"Wan 3.0 R2V 参考音频 {index}，最多 5 个。"
                ),
            })
        optional["api_config"] = ("SEEDANCE_CONFIG", {
            "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
        })
        optional["skip_error"] = ("BOOLEAN", {
            "default": False,
            "tooltip": "On failure return a placeholder error video instead of stopping the workflow. | 失败时输出占位错误视频。",
        })

        return {
            "required": {
                "model": (WAN30_MODELS, {
                    "default": WAN30_I2V_MODEL,
                    "tooltip": (
                        "Wan 3.0 standard/Prime domestic/global image-to-video or multimodal "
                        "reference-to-video. | Wan 3.0 标准版/Prime 国内/海外图生视频或多模态参考生视频。"
                    ),
                }),
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": (
                        "Up to 20000 characters. Required for R2V and optional for I2V. "
                        "R2V can refer to Image 1, Video 1, and Audio 1 in upload order. | "
                        "最多 20000 字符；R2V 必填、I2V 可选。R2V 可按上传顺序引用 Image 1、"
                        "Video 1、Audio 1。"
                    ),
                }),
                "seconds": (WAN30_SECONDS, {
                    "default": "2",
                    "tooltip": "Output duration: auto or 2 to 30 seconds. | 输出时长：智能时长或 2 到 30 秒。",
                }),
                "resolution": (WAN30_RESOLUTIONS, {
                    "default": "480P",
                    "tooltip": "Wan 3.0 output resolution: 480P, 720P, or 1080P. | Wan 3.0 输出分辨率。",
                }),
                "ratio": (WAN30_RATIOS, {
                    "default": "adaptive",
                    "tooltip": "Documented Wan 3.0 output aspect ratio. | 文档支持的 Wan 3.0 输出画幅。",
                }),
                "generate_audio": ("BOOLEAN", {
                    "default": True,
                    "tooltip": "Generate an output audio track. | 生成输出音轨。",
                }),
                "enable_thinking": ("BOOLEAN", {
                    "default": False,
                    "tooltip": (
                        "Standard overseas models only; Prime models do not support this field. "
                        "Document or webpage references automatically enable it for standard Global R2V. | "
                        "仅标准海外模型使用，Prime 不支持；标准 Global R2V 传文档或网页时会自动开启。"
                    ),
                }),
                "file_url": ("STRING", {
                    "default": "",
                    "tooltip": (
                        "R2V optional public document URL, mutually exclusive with link_url. | "
                        "R2V 可选公网文档 URL，与 link_url 互斥。"
                    ),
                }),
                "link_url": ("STRING", {
                    "default": "",
                    "tooltip": (
                        "R2V optional public webpage URL, mutually exclusive with file_url. | "
                        "R2V 可选公网网页 URL，与 file_url 互斥。"
                    ),
                }),
                "seed": ("INT", {
                    "default": 0,
                    "min": 0,
                    "max": 2147483647,
                    "step": 1,
                    "tooltip": "Wan 3.0 random seed, 0 to 2147483647. | Wan 3.0 随机种子。",
                }),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        model=None,
        prompt=None,
        seconds=None,
        resolution=None,
        ratio=None,
        file_url=None,
        link_url=None,
        seed=None,
        strict=False,
        **kwargs,
    ):
        if model not in (None, *WAN30_MODELS):
            return f"unsupported Wan 3.0 model: {model}"
        if seconds is not None and str(seconds) not in WAN30_SECONDS:
            return "Wan 3.0 seconds must be auto or 2 to 30 | Wan 3.0 时长必须是 auto 或 2 到 30 秒"
        if resolution is not None and resolution not in WAN30_RESOLUTIONS:
            return "Wan 3.0 resolution must be 480P, 720P, or 1080P | Wan 3.0 分辨率必须是 480P、720P 或 1080P"
        if ratio is not None and ratio not in WAN30_RATIOS:
            return f"unsupported Wan 3.0 ratio: {ratio}"

        prompt_text = str(prompt or "").strip()
        if len(prompt_text) > WAN30_PROMPT_MAX_LENGTH:
            return (
                f"prompt exceeds {WAN30_PROMPT_MAX_LENGTH} characters "
                f"({len(prompt_text)})"
            )
        if strict and model in WAN30_R2V_MODELS and not prompt_text:
            return "prompt is required for Wan 3.0 R2V | Wan 3.0 参考生视频必须填写提示词"

        file_url_text = str(file_url or "").strip()
        link_url_text = str(link_url or "").strip()
        if file_url_text and link_url_text:
            return "file_url and link_url are mutually exclusive | file_url 与 link_url 不能同时填写"
        for name, value in (("file_url", file_url_text), ("link_url", link_url_text)):
            if value and not value.startswith(("http://", "https://")):
                return f"{name} must be an http(s) URL | {name} 必须是 http(s) URL"
            if len(value) > 2048:
                return f"{name} must not exceed 2048 characters | {name} 不能超过 2048 字符"

        if seed is not None:
            try:
                seed_value = int(seed)
            except (TypeError, ValueError):
                return "seed must be an integer | seed 必须是整数"
            if not 0 <= seed_value <= 2147483647:
                return "seed must be 0 to 2147483647 | seed 必须在 0 到 2147483647 之间"

        if strict and model in WAN30_I2V_MODELS:
            if kwargs.get("image1") is None:
                return "image1 is required for Wan 3.0 I2V | Wan 3.0 图生视频必须连接 image1 首帧"
            unsupported = [
                name
                for name in (
                    *[f"image{index}" for index in range(3, MAX_WAN30_IMAGES + 1)],
                    *[f"video{index}" for index in range(1, MAX_WAN30_VIDEOS + 1)],
                    *[f"audio{index}" for index in range(1, MAX_WAN30_AUDIOS + 1)],
                )
                if kwargs.get(name) is not None
            ]
            if unsupported or file_url_text or link_url_text:
                return "Wan 3.0 I2V accepts only image1 and optional image2 | Wan 3.0 图生视频只接受 image1 和可选 image2"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Wan_3_0_video"

    def _gather_slots(
        self,
        kwargs: Dict[str, Any],
        base_name: str,
        count: int,
    ) -> List[Tuple[int, Any]]:
        slots = [
            (index, kwargs.get(f"{base_name}{index}"))
            for index in range(1, count + 1)
            if kwargs.get(f"{base_name}{index}") is not None
        ]
        connected = [index for index, _ in slots]
        if connected and connected != list(range(1, len(connected) + 1)):
            print(
                f"[{self._log_prefix}] WARNING: {base_name} slots {connected} have gaps; "
                f"they will be compacted to {base_name} order 1..{len(connected)}."
            )
        return slots

    def collect_media(self, kwargs, config, progress_cb):
        validation = self.VALIDATE_INPUTS(strict=True, **kwargs)
        if validation is not True:
            raise SeedanceAPIError(validation)

        model = kwargs.get("model")
        image_limit = 2 if model in WAN30_I2V_MODELS else MAX_WAN30_IMAGES
        image_slots = self._gather_slots(kwargs, "image", image_limit)
        video_slots = (
            self._gather_slots(kwargs, "video", MAX_WAN30_VIDEOS)
            if model in WAN30_R2V_MODELS
            else []
        )
        audio_slots = (
            self._gather_slots(kwargs, "audio", MAX_WAN30_AUDIOS)
            if model in WAN30_R2V_MODELS
            else []
        )
        total = len(image_slots) + len(video_slots) + len(audio_slots)
        if total == 0:
            progress_cb(1.0)
            return {"images": [], "video_urls": [], "audio_urls": []}

        video_mime = {
            "mp4": "video/mp4",
            "mov": "video/quicktime",
            "avi": "video/x-msvideo",
            "mkv": "video/x-matroska",
        }
        done = 0
        image_urls: List[str] = []
        video_urls: List[str] = []
        audio_urls: List[str] = []

        for slot, image in image_slots:
            image_urls.append(upload_media(
                image_to_png_bytes(image),
                f"wan30_image_{slot}.png",
                "image/png",
                config,
                logger_prefix=self._log_prefix,
            ))
            done += 1
            progress_cb(done / total)

        for slot, video in video_slots:
            video_bytes, extension = video_to_bytes(video)
            video_urls.append(upload_media(
                video_bytes,
                f"wan30_video_{slot}.{extension}",
                video_mime.get(extension, "video/mp4"),
                config,
                logger_prefix=self._log_prefix,
            ))
            done += 1
            progress_cb(done / total)

        for slot, audio in audio_slots:
            audio_urls.append(upload_media(
                audio_to_wav_bytes(audio),
                f"wan30_audio_{slot}.wav",
                "audio/wav",
                config,
                logger_prefix=self._log_prefix,
            ))
            done += 1
            progress_cb(done / total)

        return {
            "images": image_urls,
            "video_urls": video_urls,
            "audio_urls": audio_urls,
        }

    def build_payload(self, kwargs, media):
        model = kwargs["model"]
        prompt = str(kwargs.get("prompt") or "").strip()
        validation = self.VALIDATE_INPUTS(
            model=model,
            prompt=prompt,
            seconds=kwargs.get("seconds"),
            resolution=kwargs.get("resolution"),
            ratio=kwargs.get("ratio"),
            file_url=kwargs.get("file_url"),
            link_url=kwargs.get("link_url"),
            seed=kwargs.get("seed"),
            strict=False,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        metadata: Dict[str, Any] = {
            "resolution": kwargs["resolution"],
            "ratio": kwargs["ratio"],
            "generate_audio": bool(kwargs.get("generate_audio", True)),
            "seed": int(kwargs.get("seed", 0)),
        }
        payload: Dict[str, Any] = {
            "model": model,
            "seconds": str(kwargs["seconds"]),
            "metadata": metadata,
        }
        if prompt:
            payload["prompt"] = prompt

        images = list(media.get("images") or [])
        if model in WAN30_I2V_MODELS:
            if not images:
                raise SeedanceAPIError(
                    "image1 is required for Wan 3.0 I2V | Wan 3.0 图生视频必须连接 image1 首帧"
                )
            payload["images"] = images[:2]
            if model in WAN30_THINKING_MODELS:
                metadata["enable_thinking"] = bool(kwargs.get("enable_thinking", False))
            return payload

        if not prompt:
            raise SeedanceAPIError(
                "prompt is required for Wan 3.0 R2V | Wan 3.0 参考生视频必须填写提示词"
            )
        if images:
            payload["images"] = images[:MAX_WAN30_IMAGES]
        video_urls = list(media.get("video_urls") or [])
        if video_urls:
            metadata["video_url"] = video_urls[:MAX_WAN30_VIDEOS]
        audio_urls = list(media.get("audio_urls") or [])
        if audio_urls:
            metadata["audio_url"] = audio_urls[:MAX_WAN30_AUDIOS]

        file_url = str(kwargs.get("file_url") or "").strip()
        link_url = str(kwargs.get("link_url") or "").strip()
        if file_url:
            metadata["file_url"] = file_url
        if link_url:
            metadata["link_url"] = link_url
        if model in WAN30_THINKING_MODELS:
            metadata["enable_thinking"] = bool(
                kwargs.get("enable_thinking", False) or file_url or link_url
            )
        return payload


# ---------------------------------------------------------------------------
# Zhenzhen video generation
# ---------------------------------------------------------------------------

class ZhenzhenVideoGenerationBase(SeedanceVideoNodeBase):
    """Shared Zhenzhen video text/image-to-video payload shape."""

    MODELS: List[str] = []
    DEFAULT_MODEL = ""
    LOG_PREFIX = "Zhenzhen_video"
    SECONDS = ZHENZHEN_VIDEO_SECONDS
    DEFAULT_SECONDS = "4"
    SUPPORTED_RESOLUTIONS = ZHENZHEN_VIDEO_RESOLUTIONS
    SUPPORTED_RATIOS = RATIOS
    DEFAULT_RATIO = "16:9"
    MAX_IMAGES = MAX_ZHENZHEN_VIDEO_IMAGES

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {}
        for i in range(1, cls.MAX_IMAGES + 1):
            optional[f"image{i}"] = ("IMAGE", {
                "tooltip": (
                    f"Optional reference image {i}; connected images are submitted as images[]. | "
                    f"可选参考图 {i}，连接后通过 images[] 提交。"
                ),
            })
        optional["api_config"] = ("SEEDANCE_CONFIG", {
            "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
        })
        optional["skip_error"] = ("BOOLEAN", {
            "default": False,
            "tooltip": "On failure return a placeholder error video instead of stopping the workflow. | 失败时输出占位错误视频。",
        })

        return {
            "required": {
                "model": (cls.MODELS, {
                    "default": cls.DEFAULT_MODEL,
                    "tooltip": "Zhenzhen video model. | Zhenzhen 视频模型。",
                }),
                "prompt": _prompt_input(required=True),
                "seconds": (cls.SECONDS, {
                    "default": cls.DEFAULT_SECONDS,
                    "tooltip": "Video duration in seconds, submitted as a string. | 视频时长，按字符串提交。",
                }),
                "resolution": (cls.SUPPORTED_RESOLUTIONS, {
                    "default": cls.SUPPORTED_RESOLUTIONS[0],
                    "tooltip": "Target resolution. | 目标分辨率。",
                }),
                "ratio": (cls.SUPPORTED_RATIOS, {
                    "default": cls.DEFAULT_RATIO,
                    "tooltip": "Optional aspect ratio forwarded as metadata.ratio. | 可选画幅比例，透传为 metadata.ratio。",
                }),
                "negative_prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": "Optional negative prompt forwarded to metadata. | 可选反向提示词，透传到 metadata。",
                }),
                "seed": ("INT", {
                    "default": -1,
                    "min": -1,
                    "max": 2147483647,
                    "step": 1,
                    "tooltip": "-1 = random seed; non-negative values are forwarded to metadata.seed. | -1 表示随机种子，非负整数透传到 metadata.seed。",
                }),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        model=None,
        prompt=None,
        seconds=None,
        resolution=None,
        ratio=None,
        negative_prompt=None,
        seed=None,
        strict=False,
        **kwargs,
    ):
        if model not in (None, *cls.MODELS):
            return f"unsupported Zhenzhen video model: {model}"
        if seconds is not None and str(seconds) not in cls.SECONDS:
            return (
                f"Zhenzhen video seconds must be one of {', '.join(cls.SECONDS)} | "
                "Zhenzhen 视频时长不在当前模型支持范围内"
            )
        if resolution is not None and resolution not in cls.SUPPORTED_RESOLUTIONS:
            return (
                f"Zhenzhen video resolution must be one of {', '.join(cls.SUPPORTED_RESOLUTIONS)} | "
                "Zhenzhen 视频分辨率不在当前模型支持范围内"
            )
        if ratio is not None and ratio not in cls.SUPPORTED_RATIOS:
            return f"unsupported ratio: {ratio}"
        if prompt is not None and len(str(prompt)) > PROMPT_MAX_LENGTH:
            return f"prompt exceeds {PROMPT_MAX_LENGTH} characters ({len(str(prompt))})"
        if strict and not str(prompt or "").strip():
            return "prompt is required for Zhenzhen video | Zhenzhen 视频必须填写提示词"
        if negative_prompt is not None and len(str(negative_prompt)) > PROMPT_MAX_LENGTH:
            return f"negative_prompt exceeds {PROMPT_MAX_LENGTH} characters ({len(str(negative_prompt))})"
        if seed is not None:
            try:
                seed_value = int(seed)
            except (TypeError, ValueError):
                return "seed must be an integer | seed 必须是整数"
            if not -1 <= seed_value <= 2147483647:
                return "seed must be -1 to 2147483647 | seed 必须在 -1 到 2147483647 之间"
        return True

    @property
    def _log_prefix(self) -> str:
        return self.LOG_PREFIX

    def _connected_images(self, kwargs: Dict[str, Any]) -> List[Tuple[int, Any]]:
        slots = [
            (i, kwargs.get(f"image{i}"))
            for i in range(1, self.MAX_IMAGES + 1)
            if kwargs.get(f"image{i}") is not None
        ]
        connected = [i for i, _ in slots]
        if connected and connected != list(range(1, len(connected) + 1)):
            print(
                f"[{self._log_prefix}] WARNING: image slots {connected} have gaps; "
                f"they will be compacted to images order 1..{len(connected)}."
            )
        return slots

    def collect_media(self, kwargs, config, progress_cb):
        image_slots = self._connected_images(kwargs)
        if not image_slots:
            progress_cb(1.0)
            return {}

        urls = []
        for done, (slot, image) in enumerate(image_slots, start=1):
            url = upload_media(
                image_to_png_bytes(image),
                f"{self._log_prefix.lower()}_reference_{slot}.png",
                "image/png",
                config,
                logger_prefix=self._log_prefix,
            )
            urls.append(url)
            progress_cb(done / len(image_slots))
        return {"images": urls}

    def build_payload(self, kwargs, media):
        prompt = str(kwargs.get("prompt") or "").strip()
        validation = self.VALIDATE_INPUTS(
            model=kwargs.get("model"),
            prompt=prompt,
            seconds=kwargs.get("seconds"),
            resolution=kwargs.get("resolution"),
            ratio=kwargs.get("ratio"),
            negative_prompt=kwargs.get("negative_prompt"),
            seed=kwargs.get("seed"),
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        metadata: Dict[str, Any] = {"resolution": kwargs["resolution"]}
        ratio = str(kwargs.get("ratio") or "").strip()
        if ratio and ratio != "adaptive":
            metadata["ratio"] = ratio
        negative_prompt = str(kwargs.get("negative_prompt") or "").strip()
        if negative_prompt:
            metadata["negative_prompt"] = negative_prompt
        seed = kwargs.get("seed", -1)
        if seed is not None and int(seed) >= 0:
            metadata["seed"] = int(seed)

        payload: Dict[str, Any] = {
            "model": kwargs["model"],
            "prompt": prompt,
            "seconds": str(kwargs["seconds"]),
            "metadata": metadata,
        }
        images = media.get("images") or []
        if images:
            payload["images"] = images[:self.MAX_IMAGES]
        return payload


class ZhenzhenVideoGOmniFlash(ZhenzhenVideoGenerationBase):
    """zhenzhen-video-g-omni-flash via /v1/videos."""

    MODELS = [ZHENZHEN_VIDEO_G_OMNI_FLASH_MODEL]
    DEFAULT_MODEL = ZHENZHEN_VIDEO_G_OMNI_FLASH_MODEL
    LOG_PREFIX = "Zhenzhen_video_g_omni_flash"


class ZhenzhenVideoGOmniFlashLowprice(SeedanceVideoNodeBase):
    """Documented text, frame, reference-image, and reference-video modes."""

    MODEL = ZHENZHEN_VIDEO_G_OMNI_FLASH_LOWPRICE_MODEL
    LOG_PREFIX = "Zhenzhen_video_g_omni_flash_lowprice"
    MEDIA_STEM = "zhenzhen_omni_lowprice"

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {
            f"image{index}": (
                "IMAGE",
                {
                    "tooltip": (
                        f"Reference image {index}; frame mode uses image1, reference mode accepts 1 or 3 images. | "
                        f"参考图片 {index}；首帧模式使用 image1，参考模式支持 1 或 3 张。"
                    ),
                },
            )
            for index in range(1, 4)
        }
        optional.update({
            "input_video": (
                "VIDEO",
                {"tooltip": "Local reference video; use only in reference_video mode. | 本地参考视频，仅用于参考视频模式。"},
            ),
            "video_url": (
                "STRING",
                {
                    "default": "",
                    "tooltip": "Public HTTP(S) reference video URL; use instead of input_video. | 公网参考视频直链，与本地视频二选一。",
                },
            ),
            "api_config": (
                "SEEDANCE_CONFIG",
                {"tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used."},
            ),
            "skip_error": (
                "BOOLEAN",
                {
                    "default": False,
                    "tooltip": "On failure return a placeholder video instead of stopping. | 失败时输出占位视频而不中断工作流。",
                },
            ),
        })
        return {
            "required": {
                "mode": (
                    ZHENZHEN_VIDEO_G_OMNI_FLASH_LOWPRICE_MODES,
                    {
                        "default": "text",
                        "tooltip": "Text, first-frame, reference-image, or reference-video generation. | 文生、首帧、参考图或参考视频生成。",
                    },
                ),
                "prompt": _prompt_input(required=True),
                "seconds": (
                    ZHENZHEN_VIDEO_G_OMNI_FLASH_LOWPRICE_SECONDS,
                    {"default": "6", "tooltip": "Duration; omitted automatically for reference-video mode. | 时长；参考视频模式自动省略。"},
                ),
                "resolution": (
                    ZHENZHEN_VIDEO_G_OMNI_FLASH_LOWPRICE_RESOLUTIONS,
                    {"default": "720p", "tooltip": "Output resolution. | 输出分辨率。"},
                ),
                "aspect_ratio": (
                    ZHENZHEN_VIDEO_G_OMNI_FLASH_LOWPRICE_RATIOS,
                    {"default": "16:9", "tooltip": "Output aspect ratio. | 输出画幅。"},
                ),
                "nsfw_check": (
                    "BOOLEAN",
                    {"default": False, "tooltip": "Enable the documented content check. | 启用文档中的内容检查。"},
                ),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        mode=None,
        prompt=None,
        seconds=None,
        resolution=None,
        aspect_ratio=None,
        video_url=None,
        strict=False,
        **kwargs,
    ):
        if mode not in (None, *ZHENZHEN_VIDEO_G_OMNI_FLASH_LOWPRICE_MODES):
            return f"unsupported mode: {mode}"
        if seconds is not None and str(seconds) not in ZHENZHEN_VIDEO_G_OMNI_FLASH_LOWPRICE_SECONDS:
            return "seconds must be 4, 6, 8, or 10 | 时长必须为 4、6、8 或 10 秒"
        if resolution is not None and resolution not in ZHENZHEN_VIDEO_G_OMNI_FLASH_LOWPRICE_RESOLUTIONS:
            return f"unsupported resolution: {resolution}"
        if aspect_ratio is not None and aspect_ratio not in ZHENZHEN_VIDEO_G_OMNI_FLASH_LOWPRICE_RATIOS:
            return f"unsupported aspect_ratio: {aspect_ratio}"
        prompt_text = str(prompt or "").strip()
        if strict and not prompt_text:
            return "prompt is required | 必须填写提示词"
        if len(prompt_text) > PROMPT_MAX_LENGTH:
            return f"prompt exceeds {PROMPT_MAX_LENGTH} characters"
        direct_url = str(video_url or "").strip()
        if direct_url and urlparse(direct_url).scheme.lower() not in {"http", "https"}:
            return "video_url must be an http(s) URL | video_url 必须是 http(s) 公网直链"
        if not strict:
            return True

        image_slots = [
            index for index in range(1, 4)
            if kwargs.get(f"image{index}") is not None
        ]
        has_local_video = kwargs.get("input_video") is not None
        if mode == "text":
            if image_slots or has_local_video or direct_url:
                return "text mode does not accept reference media | 文生模式不能连接参考素材"
        elif mode == "frame":
            if image_slots != [1] or has_local_video or direct_url:
                return "frame mode requires exactly image1 | 首帧模式必须且只能连接 image1"
        elif mode == "reference_images":
            if len(image_slots) not in {1, 3} or image_slots != list(range(1, len(image_slots) + 1)):
                return "reference_images mode requires contiguous image1 or image1..image3 | 参考图模式需要 image1 或连续三张图"
            if has_local_video or direct_url:
                return "reference_images mode does not accept video | 参考图模式不能连接视频"
        elif mode == "reference_video":
            if image_slots:
                return "reference_video mode does not accept images | 参考视频模式不能连接图片"
            if has_local_video == bool(direct_url):
                return "reference_video mode requires exactly one of input_video or video_url | 参考视频模式必须在本地视频和直链中二选一"
        return True

    @property
    def _log_prefix(self) -> str:
        return self.LOG_PREFIX

    def collect_media(self, kwargs, config, progress_cb):
        validation = self.VALIDATE_INPUTS(strict=True, **kwargs)
        if validation is not True:
            raise SeedanceAPIError(validation)

        mode = kwargs["mode"]
        if mode in {"frame", "reference_images"}:
            images = []
            source_images = [
                kwargs[f"image{index}"]
                for index in range(1, 4)
                if kwargs.get(f"image{index}") is not None
            ]
            for index, image in enumerate(source_images, 1):
                images.append(upload_media(
                    image_to_png_bytes(image),
                    f"{self.MEDIA_STEM}_reference_{index}.png",
                    "image/png",
                    config,
                    logger_prefix=self._log_prefix,
                ))
                progress_cb(index / len(source_images))
            return {"images": images}

        if mode == "reference_video":
            direct_url = str(kwargs.get("video_url") or "").strip()
            if direct_url:
                progress_cb(1.0)
                return {"video_url": direct_url}
            video_bytes, extension = video_to_bytes(kwargs["input_video"])
            video_url = upload_media(
                video_bytes,
                f"{self.MEDIA_STEM}_reference.{extension}",
                "video/mp4",
                config,
                logger_prefix=self._log_prefix,
            )
            progress_cb(1.0)
            return {"video_url": video_url}

        progress_cb(1.0)
        return {}

    def build_payload(self, kwargs, media):
        mode = kwargs["mode"]
        payload: Dict[str, Any] = {
            "model": self.MODEL,
            "prompt": str(kwargs["prompt"]).strip(),
            "resolution": kwargs["resolution"],
            "aspect_ratio": kwargs["aspect_ratio"],
            "nsfw_check": bool(kwargs["nsfw_check"]),
        }
        if mode != "reference_video":
            payload["seconds"] = str(kwargs["seconds"])
        if mode == "frame":
            payload["generation_type"] = "frame"
            payload["images"] = list(media["images"])
        elif mode == "reference_images":
            payload["generation_type"] = "reference"
            payload["images"] = list(media["images"])
        elif mode == "reference_video":
            payload["metadata"] = {"video_url": media["video_url"]}
        return payload


class ZhenzhenVideoGOmni11FlashLowprice(ZhenzhenVideoGOmniFlashLowprice):
    """zhenzhen-video-g-omni-1.1-flash-lowprice via /v1/videos."""

    MODEL = ZHENZHEN_VIDEO_G_OMNI_11_FLASH_LOWPRICE_MODEL
    LOG_PREFIX = "Zhenzhen_video_g_omni_1_1_flash_lowprice"
    MEDIA_STEM = "zhenzhen_omni_1_1_lowprice"


class ZhenzhenVideoGKV15(ZhenzhenVideoGenerationBase):
    """zhenzhen-video-gk-v15 via /v1/videos."""

    MODELS = [ZHENZHEN_VIDEO_GK_V15_MODEL]
    DEFAULT_MODEL = ZHENZHEN_VIDEO_GK_V15_MODEL
    LOG_PREFIX = "Zhenzhen_video_gk_v15"
    SECONDS = ZHENZHEN_VIDEO_GK_SECONDS
    DEFAULT_SECONDS = "6"


class ZhenzhenVideoV31(ZhenzhenVideoGenerationBase):
    """Zhenzhen Video V3.1 fast/quality/lite via /v1/videos."""

    MODELS = ZHENZHEN_VIDEO_V31_MODELS
    DEFAULT_MODEL = ZHENZHEN_VIDEO_V31_FAST_MODEL
    LOG_PREFIX = "Zhenzhen_video_v31"
    SECONDS = ZHENZHEN_VIDEO_V31_SECONDS
    DEFAULT_SECONDS = "8"
    SUPPORTED_RESOLUTIONS = ZHENZHEN_VIDEO_V31_RESOLUTIONS
    SUPPORTED_RATIOS = ZHENZHEN_VIDEO_V31_RATIOS
    MAX_IMAGES = MAX_ZHENZHEN_VIDEO_V31_IMAGES

    def _validate_image_mode(self, model: str, images: List[Any]):
        if model == ZHENZHEN_VIDEO_V31_LITE_MODEL and images:
            raise SeedanceAPIError(
                "zhenzhen-video-v31-lite is text-to-video only and does not accept images | "
                "zhenzhen-video-v31-lite 仅支持文生视频，不能连接图片"
            )
        if model == ZHENZHEN_VIDEO_V31_QUALITY_MODEL and len(images) >= 3:
            raise SeedanceAPIError(
                "zhenzhen-video-v31-quality does not accept 3-image reference mode | "
                "zhenzhen-video-v31-quality 不支持三图 reference 模式"
            )

    def collect_media(self, kwargs, config, progress_cb):
        image_slots = self._connected_images(kwargs)
        self._validate_image_mode(kwargs.get("model"), [image for _, image in image_slots])
        return super().collect_media(kwargs, config, progress_cb)

    def build_payload(self, kwargs, media):
        images = list(media.get("images") or [])
        self._validate_image_mode(kwargs.get("model"), images)
        return super().build_payload(kwargs, media)


# ---------------------------------------------------------------------------
# Kling video
# ---------------------------------------------------------------------------

def _collect_flash_video_media(model, kwargs, config, progress_cb, log_prefix):
    flash_video.validate(model, kwargs, strict=True)
    encoded_images = preview_models.encode_references(kwargs, 10)
    local, urls = flash_video.video_references(model, kwargs)
    encoded_videos = []
    for index, video in local:
        data, extension = video_to_bytes(video)
        kling_v4.validate_local_video(data, extension)
        encoded_videos.append((index, data, extension))
    media = {"images": [], "videos": []}
    total = len(encoded_images) + len(encoded_videos)
    done = 0
    for index, data in encoded_images:
        media["images"].append(upload_media(data, f"flash_image_{index}.png", "image/png", config, logger_prefix=log_prefix))
        done += 1
        progress_cb(done / max(1, total))
    for index, data, extension in encoded_videos:
        filename = f"flash_video_{index}.{extension}"
        media["videos"].append(upload_media(data, filename, mimetypes.guess_type(filename)[0] or "application/octet-stream",
                                          config, logger_prefix=log_prefix))
        done += 1
        progress_cb(done / max(1, total))
    media["videos"].extend(urls)
    progress_cb(1.0)
    return media


class ZhenzhenVideoGOmni12FlashLowprice(SeedanceVideoNodeBase):
    @classmethod
    def INPUT_TYPES(cls):
        optional = {f"image{i}": ("IMAGE",) for i in range(1, 11)}
        optional.update(video1=("VIDEO",), video_urls=("STRING", {"default": "", "multiline": True,
            "tooltip": "One public HTTP(S) reference video URL; use instead of video1 | 一条公网视频直链，与本地 video1 二选一"}),
            api_config=("SEEDANCE_CONFIG",), skip_error=("BOOLEAN", {"default": False}))
        return {"required": {
            "prompt": ("STRING", {"default": "", "multiline": True}),
            "seconds": ("INT", {"default": 3, "min": 3, "max": 15}),
            "resolution": (flash_video.PROFILES[flash_video.OMNI_MODEL]["resolutions"], {"default": "720p"}),
            "aspect_ratio": (flash_video.PROFILES[flash_video.OMNI_MODEL]["ratios"], {"default": "16:9"}),
        }, "optional": optional}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            flash_video.validate(flash_video.OMNI_MODEL, kwargs, strict=strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    def collect_media(self, kwargs, config, progress_cb):
        return _collect_flash_video_media(flash_video.OMNI_MODEL, kwargs, config, progress_cb, self._log_prefix)

    def build_payload(self, kwargs, media):
        return flash_video.payload(flash_video.OMNI_MODEL, kwargs, media)


class Kling4VideoBase(SeedanceVideoNodeBase):
    KIND = "t2v"

    @classmethod
    def INPUT_TYPES(cls):
        required = {
            "prompt": ("STRING", {"default": "", "multiline": True,
                "tooltip": "English/26000 + non-English/11000 <=1 | 混合语言长度按文档计算"}),
            "seconds": ("INT", {"default": 3, "min": 3, "max": 30}),
            "resolution": (kling_v4.RESOLUTIONS, {"default": "720p"}),
        }
        if cls.KIND != "i2v":
            required["ratio"] = (kling_v4.RATIOS + (["adaptive"] if cls.KIND == "omni" else []), {"default": "16:9"})
        required["watermark"] = (kling_v4.WATERMARKS, {"default": "api_default"})
        optional = {}
        if cls.KIND in {"i2v", "omni"}:
            optional.update({f"image{i}": ("IMAGE",) for i in range(1, 3 if cls.KIND == "i2v" else 11)})
        if cls.KIND == "omni":
            optional.update({f"video{i}": ("VIDEO",) for i in range(1, 6)})
            for name, tooltip in (
                ("video_urls", "Public video URLs, appended after local videos; <=5 total, <=30s combined. URL size/duration is validated by API. | 公网视频按行填写，排在本地视频之后，总共最多5段、30秒，每段最多300MB"),
                ("image_element_ids", "Image-element IDs, one per line or JSON array. They precede video-element IDs in elementIds. | 图片主体ID，每行一个，排在视频主体ID之前"),
                ("video_element_ids", "At most 3 video-element IDs; videos plus video elements <=5. | 最多3个视频主体ID，与参考视频合计最多5项"),
                ("voice_ids", "Up to 3 voice IDs, one per line or JSON array | 最多3个音色ID，每行一个或JSON数组"),
            ):
                required[name] = ("STRING", {"default": "", "multiline": True, "tooltip": tooltip})
        optional.update({"api_config": ("SEEDANCE_CONFIG",), "skip_error": ("BOOLEAN", {"default": False})})
        return {"required": required, "optional": optional}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            kling_v4.validate_video(cls.KIND, kwargs, strict=strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    def collect_media(self, kwargs, config, progress_cb):
        kling_v4.validate_video(self.KIND, kwargs, strict=True)
        images = [kwargs[f"image{i}"] for i in range(1, 3 if self.KIND == "i2v" else 11)
                  if kwargs.get(f"image{i}") is not None] if self.KIND != "t2v" else []
        videos = [kwargs[f"video{i}"] for i in range(1, 6) if kwargs.get(f"video{i}") is not None] if self.KIND == "omni" else []
        encoded_images = [kling_v4.image_bytes(image, image_to_png_bytes) for image in images]
        encoded_videos = []
        total_duration = 0.0
        for video in videos:
            data, extension = video_to_bytes(video)
            info = kling_v4.validate_local_video(data, extension)
            total_duration += info["duration"]
            encoded_videos.append((data, extension))
        if total_duration > 30:
            raise SeedanceAPIError("Kling 4 Omni reference videos must total at most 30 seconds")
        count = len(encoded_images) + len(encoded_videos)
        media = {"images": [], "videos": []}
        done = 0
        for i, data in enumerate(encoded_images, start=1):
            media["images"].append(upload_media(data, f"kling4_image_{i}.png", "image/png", config, logger_prefix=self._log_prefix))
            done += 1
            progress_cb(done / max(1, count))
        for i, (data, extension) in enumerate(encoded_videos, start=1):
            filename = f"kling4_video_{i}.{extension}"
            content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
            media["videos"].append(upload_media(data, filename, content_type, config, logger_prefix=self._log_prefix))
            done += 1
            progress_cb(done / max(1, count))
        if self.KIND == "omni":
            media["videos"].extend(kling_v4.string_list(kwargs.get("video_urls", ""), "video_urls"))
        progress_cb(1.0)
        return media

    def build_payload(self, kwargs, media):
        return kling_v4.video_payload(self.KIND, kwargs, media)

    def _execute_inner(self, **kwargs):
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)
        media = self.collect_media(kwargs, config, lambda value: self._update_progress(pbar, value * self.PROGRESS_UPLOAD_END))
        payload = self.build_payload(kwargs, media)
        task_id = submit_legacy_video_task(payload, config, logger_prefix=self._log_prefix)
        self._update_progress(pbar, self.PROGRESS_SUBMIT_END)
        final = poll_legacy_video_task(task_id, config, logger_prefix=self._log_prefix,
            on_progress=lambda value: self._update_progress(pbar, self.PROGRESS_SUBMIT_END + value * 0.75))
        self._update_progress(pbar, self.PROGRESS_POLL_END)
        url = extract_legacy_video_url(final)
        video = download_video(url, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 100)
        return self._make_success_result(video, url, task_id, final)


class Kling4TextToVideo(Kling4VideoBase):
    KIND = "t2v"


class Kling4ImageToVideo(Kling4VideoBase):
    KIND = "i2v"


class Kling4Omni(Kling4VideoBase):
    KIND = "omni"
    SEEDANCE_EXPLICIT_CACHE_ONLY_SEED = True

    @classmethod
    def INPUT_TYPES(cls):
        schema = super().INPUT_TYPES()
        # Preserve the complete legacy widget prefix, including the seed control.
        schema["optional"].update(seed=("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff}),
            model=(["kling-v4-omni", flash_video.KLING_MODEL], {"default": "kling-v4-omni"}))
        return schema

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        model = kwargs.get("model", "kling-v4-omni")
        if model == "kling-v4-omni":
            return super().VALIDATE_INPUTS(strict=strict, **kwargs)
        if model != flash_video.KLING_MODEL:
            return "Unsupported Kling 4 Omni model"
        try:
            flash_video.validate(model, kwargs, strict=strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    def collect_media(self, kwargs, config, progress_cb):
        if kwargs.get("model", "kling-v4-omni") == flash_video.KLING_MODEL:
            return _collect_flash_video_media(flash_video.KLING_MODEL, kwargs, config, progress_cb, self._log_prefix)
        return super().collect_media(kwargs, config, progress_cb)

    def build_payload(self, kwargs, media):
        if kwargs.get("model", "kling-v4-omni") == flash_video.KLING_MODEL:
            return flash_video.payload(flash_video.KLING_MODEL, kwargs, media)
        return super().build_payload(kwargs, media)

    def _execute_inner(self, **kwargs):
        valid = self.VALIDATE_INPUTS(strict=True, **kwargs)
        if valid is not True:
            raise SeedanceAPIError(valid)
        if kwargs.get("model", "kling-v4-omni") == flash_video.KLING_MODEL:
            return SeedanceVideoNodeBase._execute_inner(self, **kwargs)
        return super()._execute_inner(**kwargs)


class Kling4CustomElement(SeedanceVideoNodeBase):
    RETURN_TYPES = ("STRING",) * 5
    RETURN_NAMES = ("element_id", "voice_id", "trial_url", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "element_name": ("STRING", {"default": "", "tooltip": "1-20 characters | 主体名称1-20字"}),
            "prompt": ("STRING", {"default": "", "multiline": True, "tooltip": "1-100 characters | 主体描述1-100字"}),
            "reference_type": (["image_refer", "video_refer"], {"default": "image_refer"}),
            "video_url": ("STRING", {"default": "", "tooltip": "MP4/MOV, 3-8s, 1080p, 16:9 or 9:16, <=200MB; API validates URL media"}),
            "element_voice_id": ("STRING", {"default": ""}),
            "tag_list": ("STRING", {"default": "", "tooltip": "One tag per line or JSON string array; o_101 ... o_108"}),
        }, "optional": {
            **{f"image{i}": ("IMAGE",) for i in range(1, 5)}, "input_video": ("VIDEO",),
            "api_config": ("SEEDANCE_CONFIG",), "skip_error": ("BOOLEAN", {"default": False}),
        }}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            kling_v4.validate_element(kwargs, strict=strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    def collect_media(self, kwargs, config, progress_cb):
        kling_v4.validate_element(kwargs, strict=True)
        if kwargs.get("reference_type", "image_refer") == "image_refer":
            data = [kling_v4.image_bytes(kwargs[f"image{i}"], image_to_png_bytes, element=True)
                    for i in range(1, 5) if kwargs.get(f"image{i}") is not None]
            if len(set(data)) != len(data):
                raise SeedanceAPIError("Element references must show different views; duplicate images were provided")
            urls = []
            for i, value in enumerate(data, start=1):
                urls.append(upload_media(value, f"kling4_element_{i}.png", "image/png", config, logger_prefix=self._log_prefix))
                progress_cb(i / len(data))
            return {"images": urls}
        if kwargs.get("input_video") is not None:
            data, extension = video_to_bytes(kwargs["input_video"])
            kling_v4.validate_local_video(data, extension, element=True)
            filename = f"kling4_element.{extension}"
            content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
            url = upload_media(data, filename, content_type, config, logger_prefix=self._log_prefix)
        else:
            url = kwargs["video_url"].strip()
        progress_cb(1.0)
        return {"videos": [url]}

    def build_payload(self, kwargs, media):
        return kling_v4.element_payload(kwargs, media)

    def _make_error_result(self, error_msg):
        response = json.dumps({"error": error_msg}, ensure_ascii=False)
        return {"ui": {"text": [response]}, "result": ("", "", "", "", response)}

    def _execute_inner(self, **kwargs):
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)
        media = self.collect_media(kwargs, config, lambda value: self._update_progress(pbar, value * 15))
        task_id = submit_legacy_video_task(self.build_payload(kwargs, media), config, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 20)
        final = poll_legacy_video_task(task_id, config, logger_prefix=self._log_prefix,
            on_progress=lambda value: self._update_progress(pbar, 20 + value * 0.75))
        values = kling_v4.named_results(final)
        if not values.get("element_id"):
            raise SeedanceAPIError("Kling 4 custom element completed without element_id")
        response = json.dumps(final, ensure_ascii=False, indent=2)
        self._update_progress(pbar, 100)
        return {"ui": {"text": [response]}, "result": (
            values["element_id"], values.get("voice_id", ""), values.get("trial_url", ""), task_id, response,
        )}


class Kling4CustomVoice(SeedanceVideoNodeBase):
    RETURN_TYPES = ("STRING", "AUDIO", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("voice_id", "trial_audio", "trial_url", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "voice_name": ("STRING", {"default": ""}),
            "source_mode": (["audio", "video_id"], {"default": "audio"}),
            "audio_url": ("STRING", {"default": "", "tooltip": "Public audio URL up to 10MB; leave empty for local AUDIO | 音频直链，最多10MB，与本地音频二选一"}),
            "video_id": ("STRING", {"default": "", "tooltip": "Provider videoId, not a generic local task_id | 上游视频ID，不是通用本地任务ID"}),
        }, "optional": {"audio": ("AUDIO",), "api_config": ("SEEDANCE_CONFIG",), "skip_error": ("BOOLEAN", {"default": False})}}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            kling_v4.validate_voice(kwargs, strict=strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    def collect_media(self, kwargs, config, progress_cb):
        kling_v4.validate_voice(kwargs, strict=True)
        if kwargs.get("source_mode", "audio") == "video_id":
            progress_cb(1.0)
            return {}
        url = kwargs.get("audio_url", "").strip()
        if kwargs.get("audio") is not None:
            data = audio_to_wav_bytes(kwargs["audio"])
            if len(data) > 10 * 1024 * 1024:
                raise SeedanceAPIError("Kling 4 voice sample must not exceed 10 MB")
            url = upload_media(data, "kling4_voice.wav", "audio/wav", config, logger_prefix=self._log_prefix)
        progress_cb(1.0)
        return {"audio_url": url}

    def build_payload(self, kwargs, media):
        kling_v4.validate_voice(kwargs)
        if not kwargs.get("voice_name", "").strip():
            raise SeedanceAPIError("voice_name is required")
        metadata = {"voiceName": kwargs["voice_name"].strip()}
        if kwargs.get("source_mode", "audio") == "video_id":
            if not kwargs.get("video_id", "").strip():
                raise SeedanceAPIError("video_id is required")
            metadata["videoId"] = kwargs["video_id"].strip()
        else:
            if not media.get("audio_url"):
                raise SeedanceAPIError("An audio source is required")
            metadata["audio_url"] = media["audio_url"]
        return {"model": "kling-v4-custom-voice", "metadata": metadata}

    def _make_error_result(self, error_msg):
        response = json.dumps({"error": error_msg}, ensure_ascii=False)
        return {"ui": {"text": [response]}, "result": ("", make_silent_audio(), "", "", response)}

    def _execute_inner(self, **kwargs):
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)
        media = self.collect_media(kwargs, config, lambda value: self._update_progress(pbar, value * 15))
        task_id = submit_legacy_video_task(self.build_payload(kwargs, media), config, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 20)
        final = poll_legacy_video_task(task_id, config, logger_prefix=self._log_prefix,
            on_progress=lambda value: self._update_progress(pbar, 20 + value * 0.75))
        values = kling_v4.named_results(final)
        if not values.get("voice_id"):
            raise SeedanceAPIError("Kling 4 custom voice completed without voice_id")
        url = values.get("trial_url", "")
        audio = download_audio(url, logger_prefix=self._log_prefix)[0] if url else make_silent_audio()
        response = json.dumps(final, ensure_ascii=False, indent=2)
        self._update_progress(pbar, 100)
        return {"ui": {"text": [response]}, "result": (values["voice_id"], audio, url, task_id, response)}


class KlingVideo(SeedanceVideoNodeBase):
    """Kling t2v/i2v/r2v via /v1/videos."""

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {}
        for i in range(1, MAX_KLING_REFERENCE_IMAGES + 1):
            optional[f"image{i}"] = ("IMAGE", {
                "tooltip": (
                    f"Optional Kling image {i}. i2v uses image1 and optionally image2 "
                    f"as an end frame; r2v uses connected images in compacted order. | "
                    f"可选 Kling 图片 {i}；图生视频使用 image1，可选 image2 作为尾帧；"
                    "r2v 按已连接图片顺序提交。"
                ),
            })
        optional["api_config"] = ("SEEDANCE_CONFIG", {
            "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
        })
        optional["skip_error"] = ("BOOLEAN", {
            "default": False,
            "tooltip": "On failure return a placeholder error video instead of stopping the workflow. | 失败时输出占位错误视频。",
        })

        return {
            "required": {
                "model": (KLING_VIDEO_MODELS, {
                    "default": KLING_T2V_MODELS[0],
                    "tooltip": (
                        "Kling task type. t2v uses prompt; i2v uses image1 and optional image2; "
                        "o3-r2v uses up to 4 images. | Kling 任务类型：文生、图生/首尾帧、O3 参考生视频。"
                    ),
                }),
                "prompt": _prompt_input(required=False),
                "seconds": (KLING_SECONDS, {
                    "default": "5",
                    "tooltip": "Kling supports 5 or 10 seconds. | Kling 支持 5 或 10 秒。",
                }),
                "ratio": (RATIOS, {
                    "default": "16:9",
                    "tooltip": "Aspect ratio forwarded as metadata.ratio when not adaptive. | 非 adaptive 时透传为 metadata.ratio。",
                }),
                "negative_prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": "Optional negative prompt forwarded to metadata. | 可选反向提示词，透传到 metadata。",
                }),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        model=None,
        prompt=None,
        seconds=None,
        ratio=None,
        negative_prompt=None,
        strict=False,
        **kwargs,
    ):
        if model not in (None, *KLING_VIDEO_MODELS):
            return f"unsupported Kling model: {model}"
        if seconds is not None and str(seconds) not in KLING_SECONDS:
            return "Kling seconds must be 5 or 10 | Kling 时长必须是 5 或 10 秒"
        if ratio is not None and ratio not in RATIOS:
            return f"unsupported ratio: {ratio}"
        if prompt is not None and len(str(prompt)) > PROMPT_MAX_LENGTH:
            return f"prompt exceeds {PROMPT_MAX_LENGTH} characters ({len(str(prompt))})"
        if negative_prompt is not None and len(str(negative_prompt)) > PROMPT_MAX_LENGTH:
            return f"negative_prompt exceeds {PROMPT_MAX_LENGTH} characters ({len(str(negative_prompt))})"
        if strict and model in (*KLING_T2V_MODELS, *KLING_R2V_MODELS) and not str(prompt or "").strip():
            return "prompt is required for Kling text/reference-to-video | Kling 文生视频/参考生视频必须填写提示词"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Kling_video"

    def _connected_images(self, kwargs: Dict[str, Any]) -> List[Tuple[int, Any]]:
        slots = [
            (i, kwargs.get(f"image{i}"))
            for i in range(1, MAX_KLING_REFERENCE_IMAGES + 1)
            if kwargs.get(f"image{i}") is not None
        ]
        connected = [i for i, _ in slots]
        if connected and connected != list(range(1, len(connected) + 1)):
            print(
                f"[{self._log_prefix}] WARNING: Kling image slots {connected} have gaps; "
                f"they will be compacted to imageUrls order 1..{len(connected)}."
            )
        return slots

    def _required_image_slots(self, kwargs: Dict[str, Any]) -> Tuple[List[Tuple[int, Any]], str]:
        model = kwargs.get("model")
        connected = self._connected_images(kwargs)
        by_slot = {slot: image for slot, image in connected}
        if model in KLING_T2V_MODELS:
            return [], ""
        if model in KLING_I2V_MODELS:
            slots = [(slot, by_slot[slot]) for slot in (1, 2) if slot in by_slot]
            return slots, "image1 is required for Kling image-to-video | Kling 图生视频必须连接 image1"
        if model in KLING_R2V_MODELS:
            return connected[:MAX_KLING_REFERENCE_IMAGES], (
                "at least one image is required for Kling reference-to-video | Kling 参考生视频至少需要 1 张图"
            )
        return [], f"unsupported Kling model: {model}"

    def collect_media(self, kwargs, config, progress_cb):
        image_slots, required_message = self._required_image_slots(kwargs)
        model = kwargs.get("model")
        if model in KLING_T2V_MODELS:
            progress_cb(1.0)
            return {}
        if not image_slots:
            raise SeedanceAPIError(required_message)

        urls = []
        for done, (slot, image) in enumerate(image_slots, start=1):
            url = upload_media(
                image_to_png_bytes(image),
                f"kling_reference_{slot}.png",
                "image/png",
                config,
                logger_prefix=self._log_prefix,
            )
            urls.append(url)
            progress_cb(done / len(image_slots))
        return {"images": urls}

    def build_payload(self, kwargs, media):
        model = kwargs["model"]
        prompt = str(kwargs.get("prompt") or "").strip()
        validation = self.VALIDATE_INPUTS(
            model=model,
            prompt=prompt,
            seconds=kwargs.get("seconds"),
            ratio=kwargs.get("ratio"),
            negative_prompt=kwargs.get("negative_prompt"),
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        metadata: Dict[str, Any] = {}
        ratio = str(kwargs.get("ratio") or "").strip()
        if ratio and ratio != "adaptive":
            metadata["ratio"] = ratio
        negative_prompt = str(kwargs.get("negative_prompt") or "").strip()
        if negative_prompt:
            metadata["negative_prompt"] = negative_prompt

        payload: Dict[str, Any] = {
            "model": model,
            "seconds": str(kwargs["seconds"]),
            "metadata": metadata,
        }
        if prompt:
            payload["prompt"] = prompt

        images = media.get("images") or []
        if model in KLING_I2V_MODELS:
            if not images:
                raise SeedanceAPIError("image1 is required for Kling image-to-video | Kling 图生视频必须连接 image1")
            payload["images"] = images[:2]
        elif model in KLING_R2V_MODELS:
            if not images:
                raise SeedanceAPIError("at least one image is required for Kling reference-to-video | Kling 参考生视频至少需要 1 张图")
            payload["images"] = images[:MAX_KLING_REFERENCE_IMAGES]
        return payload


class KlingEditVideo(SeedanceVideoNodeBase):
    """Kling O3 video edit via /v1/videos and metadata.content video_url."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": (KLING_EDIT_MODELS, {
                    "default": KLING_EDIT_MODELS[0],
                    "tooltip": "Kling O3 edit model. | Kling O3 视频编辑模型。",
                }),
                "video_url": ("STRING", {
                    "default": "",
                    "tooltip": "Optional public MP4 URL. Leave empty when connecting input_video. | 可选公网 MP4 直链；连接 input_video 时可留空。",
                }),
                "prompt": _prompt_input(required=True),
                "seconds": (KLING_SECONDS, {
                    "default": "5",
                    "tooltip": "Kling edit supports 5 or 10 seconds. | Kling 编辑支持 5 或 10 秒。",
                }),
            },
            "optional": {
                "input_video": ("VIDEO", {
                    "tooltip": "Optional local ComfyUI video to upload for Kling edit. | 可选本地 ComfyUI 视频，节点会先上传再编辑。",
                }),
                "api_config": ("SEEDANCE_CONFIG", {
                    "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
                }),
                "skip_error": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "On failure return a placeholder error video instead of stopping the workflow. | 失败时输出占位错误视频。",
                }),
            },
        }

    @classmethod
    def VALIDATE_INPUTS(cls, model=None, video_url=None, prompt=None, seconds=None, strict=False, **kwargs):
        if model not in (None, *KLING_EDIT_MODELS):
            return f"unsupported Kling edit model: {model}"
        if seconds is not None and str(seconds) not in KLING_SECONDS:
            return "Kling edit seconds must be 5 or 10 | Kling 编辑时长必须是 5 或 10 秒"
        url_text = str(video_url or "").strip()
        if url_text and not url_text.startswith(("http://", "https://")):
            return "video_url must be an http(s) URL | video_url 必须是 http(s) URL"
        prompt_text = str(prompt or "").strip()
        if strict and not prompt_text:
            return "prompt is required for Kling edit | Kling 编辑必须填写提示词"
        if len(prompt_text) > PROMPT_MAX_LENGTH:
            return f"prompt exceeds {PROMPT_MAX_LENGTH} characters ({len(prompt_text)})"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Kling_edit"

    def collect_media(self, kwargs, config, progress_cb):
        video_url = str(kwargs.get("video_url") or "").strip()
        if video_url:
            progress_cb(1.0)
            return {"video_url": video_url}

        input_video = kwargs.get("input_video")
        if input_video is None:
            raise SeedanceAPIError(
                "connect input_video or provide video_url for Kling edit | Kling 编辑需要连接 input_video 或填写 video_url"
            )

        video_bytes, ext = video_to_bytes(input_video)
        video_mime = {
            "mp4": "video/mp4",
            "mov": "video/quicktime",
            "avi": "video/x-msvideo",
            "mkv": "video/x-matroska",
        }.get(ext, "video/mp4")
        url = upload_media(
            video_bytes,
            f"kling_edit_input.{ext}",
            video_mime,
            config,
            logger_prefix=self._log_prefix,
        )
        progress_cb(1.0)
        return {"video_url": url}

    def build_payload(self, kwargs, media):
        video_url = str(media.get("video_url") or "").strip()
        if not video_url:
            raise SeedanceAPIError("video_url is required for Kling edit | Kling 编辑必须提供视频直链")

        prompt = str(kwargs.get("prompt") or "").strip()
        validation = self.VALIDATE_INPUTS(
            model=kwargs.get("model"),
            video_url=video_url,
            prompt=prompt,
            seconds=kwargs.get("seconds"),
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        return {
            "model": kwargs["model"],
            "prompt": prompt,
            "seconds": str(kwargs["seconds"]),
            "metadata": {
                "content": [
                    {
                        "type": "video_url",
                        "video_url": {"url": video_url},
                    }
                ],
            },
        }


# ---------------------------------------------------------------------------
# Hailuo 2.3 video
# ---------------------------------------------------------------------------

class Hailuo23Video(SeedanceVideoNodeBase):
    """Hailuo 2.3 t2v/i2v/fast-i2v via /v1/videos."""

    @classmethod
    def INPUT_TYPES(cls):
        optional = {
            "first_image": ("IMAGE", {
                "tooltip": (
                    "Required for Hailuo i2v / fast-i2v models; sent as images[0]. "
                    "Short edge must be greater than 300px and aspect ratio must be "
                    "between 2:5 and 5:2. | Hailuo 图生视频 / fast 图生视频必填，"
                    "作为 images[0] 提交；短边需大于 300px，宽高比需在 2:5 到 5:2 之间。"
                ),
            }),
            "api_config": ("SEEDANCE_CONFIG", {
                "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
            }),
            "skip_error": ("BOOLEAN", {
                "default": False,
                "tooltip": "On failure return a placeholder error video instead of stopping the workflow. | 失败时输出占位错误视频。",
            }),
        }

        return {
            "required": {
                "model": (HAILUO23_MODELS, {
                    "default": HAILUO23_T2V_MODELS[0],
                    "tooltip": (
                        "Hailuo 2.3 task type. t2v uses prompt only; i2v / fast-i2v "
                        "uses first_image. | Hailuo 2.3 任务类型：文生视频只用提示词，"
                        "图生视频 / fast 图生视频使用首帧图。"
                    ),
                }),
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": "Text prompt, up to 2000 characters for Hailuo 2.3. | Hailuo 2.3 提示词最多 2000 字符。",
                }),
                "seconds": (HAILUO23_SECONDS, {
                    "default": "6",
                    "tooltip": "Hailuo 2.3 supports 6 or 10 seconds; 1080p is limited to 6 seconds. | 支持 6 或 10 秒；1080p 仅支持 6 秒。",
                }),
                "resolution": (HAILUO23_RESOLUTIONS, {
                    "default": "768p",
                    "tooltip": "Hailuo 2.3 supports 768p or 1080p; 1080p is limited to 6 seconds. | 支持 768p 或 1080p；1080p 仅支持 6 秒。",
                }),
                "ratio": (RATIOS, {
                    "default": "16:9",
                    "tooltip": "Used for Hailuo text-to-video only; image-to-video follows the input image. | 仅文生视频使用；图生视频跟随输入图片比例。",
                }),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        model=None,
        prompt=None,
        seconds=None,
        resolution=None,
        ratio=None,
        strict=False,
        **kwargs,
    ):
        if model not in (None, *HAILUO23_MODELS):
            return f"unsupported Hailuo 2.3 model: {model}"
        if seconds is not None and str(seconds) not in HAILUO23_SECONDS:
            return "Hailuo 2.3 seconds must be 6 or 10 | Hailuo 2.3 时长必须是 6 或 10 秒"
        if resolution is not None and resolution not in HAILUO23_RESOLUTIONS:
            return "Hailuo 2.3 resolution must be 768p or 1080p | Hailuo 2.3 分辨率只能是 768p 或 1080p"
        if str(seconds or "") == "10" and resolution == "1080p":
            return "Hailuo 2.3 1080p only supports 6 seconds | Hailuo 2.3 的 1080p 仅支持 6 秒"
        if ratio is not None and ratio not in RATIOS:
            return f"unsupported ratio: {ratio}"
        prompt_text = str(prompt or "")
        if len(prompt_text) > HAILUO23_PROMPT_MAX_LENGTH:
            return f"prompt exceeds {HAILUO23_PROMPT_MAX_LENGTH} characters ({len(prompt_text)})"
        if strict and model in HAILUO23_T2V_MODELS and not prompt_text.strip():
            return "prompt is required for Hailuo text-to-video | Hailuo 文生视频必须填写提示词"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Hailuo_2_3_video"

    def _validate_first_image_shape(self, image: Any):
        shape = getattr(image, "shape", None)
        if not shape or len(shape) < 3:
            return

        if len(shape) >= 4:
            height = int(shape[1])
            width = int(shape[2])
        else:
            height = int(shape[0])
            width = int(shape[1])

        short_edge = min(width, height)
        if short_edge < HAILUO23_MIN_IMAGE_SHORT_EDGE:
            raise SeedanceAPIError(
                "Hailuo first_image short edge must be greater than 300px | "
                "Hailuo 首帧图短边必须大于 300px"
            )

        ratio = width / height if height else 0
        if not HAILUO23_MIN_ASPECT_RATIO <= ratio <= HAILUO23_MAX_ASPECT_RATIO:
            raise SeedanceAPIError(
                "Hailuo first_image aspect ratio must be between 2:5 and 5:2 | "
                "Hailuo 首帧图宽高比必须在 2:5 到 5:2 之间"
            )

    def collect_media(self, kwargs, config, progress_cb):
        model = kwargs.get("model")
        if model in HAILUO23_T2V_MODELS:
            progress_cb(1.0)
            return {}

        first_image = kwargs.get("first_image")
        if first_image is None:
            raise SeedanceAPIError(
                "first_image is required for Hailuo image-to-video | Hailuo 图生视频必须连接首帧图"
            )

        self._validate_first_image_shape(first_image)
        url = upload_media(
            image_to_png_bytes(first_image),
            "hailuo23_first_frame.png",
            "image/png",
            config,
            logger_prefix=self._log_prefix,
        )
        progress_cb(1.0)
        return {"images": [url]}

    def build_payload(self, kwargs, media):
        model = kwargs["model"]
        prompt = str(kwargs.get("prompt") or "").strip()
        validation = self.VALIDATE_INPUTS(
            model=model,
            prompt=prompt,
            seconds=kwargs.get("seconds"),
            resolution=kwargs.get("resolution"),
            ratio=kwargs.get("ratio"),
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        metadata: Dict[str, Any] = {"resolution": kwargs["resolution"]}
        payload: Dict[str, Any] = {
            "model": model,
            "seconds": str(kwargs["seconds"]),
            "metadata": metadata,
        }

        if model in HAILUO23_T2V_MODELS:
            ratio = str(kwargs.get("ratio") or "").strip()
            if ratio and ratio != "adaptive":
                metadata["ratio"] = ratio
            payload["prompt"] = prompt
            return payload

        images = media.get("images") or []
        if not images:
            raise SeedanceAPIError(
                "first_image is required for Hailuo image-to-video | Hailuo 图生视频必须连接首帧图"
            )
        payload["images"] = images[:1]
        if prompt:
            payload["prompt"] = prompt
        return payload


# ---------------------------------------------------------------------------
# Hailuo H3 video
# ---------------------------------------------------------------------------

class HailuoH3Video(SeedanceVideoNodeBase):
    """Hailuo H3 t2v/i2v/multi via /v1/videos."""

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {}
        for i in range(1, MAX_HAILUO_H3_IMAGES + 1):
            optional[f"image{i}"] = ("IMAGE", {
                "tooltip": (
                    f"H3 image {i}. I2V uses image1 as the first frame and image2 as "
                    f"the optional last frame; Multi accepts up to 9 images. | H3 图片 {i}；"
                    "I2V 用 image1 作为首帧、image2 作为可选尾帧；Multi 最多支持 9 张图。"
                ),
            })
        for i in range(1, MAX_HAILUO_H3_VIDEOS + 1):
            optional[f"video{i}"] = ("VIDEO", {
                "tooltip": (
                    f"H3 Multi reference video {i}, up to 3 videos. | "
                    f"H3 Multi 参考视频 {i}，最多 3 个。"
                ),
            })
        for i in range(1, MAX_HAILUO_H3_AUDIOS + 1):
            optional[f"audio{i}"] = ("AUDIO", {
                "tooltip": (
                    f"H3 Multi reference audio {i}, up to 3 audios. | "
                    f"H3 Multi 参考音频 {i}，最多 3 个。"
                ),
            })
        optional["api_config"] = ("SEEDANCE_CONFIG", {
            "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
        })
        optional["skip_error"] = ("BOOLEAN", {
            "default": False,
            "tooltip": "On failure return a placeholder error video instead of stopping the workflow. | 失败时输出占位错误视频。",
        })

        return {
            "required": {
                "model": (HAILUO_H3_MODELS, {
                    "default": HAILUO_H3_T2V_MODEL,
                    "tooltip": (
                        "Hailuo H3 domestic/global task type: text-to-video, first/last-frame "
                        "image-to-video, or multimodal reference video. | Hailuo H3 国内/海外"
                        "支持文生视频、首尾帧图生视频和多模态参考生视频。"
                    ),
                }),
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": (
                        "Required for T2V and Multi; optional for I2V. Multi prompts can "
                        "reference @Image 1, @Video 1, and @Audio 1. | T2V 与 Multi 必填，"
                        "I2V 可选；Multi 可用 @Image 1、@Video 1、@Audio 1 指代素材。"
                    ),
                }),
                "seconds": (HAILUO_H3_SECONDS, {
                    "default": "5",
                    "tooltip": "Hailuo H3 supports 5 to 15 seconds. | Hailuo H3 支持 5 到 15 秒。",
                }),
                "resolution": (HAILUO_H3_RESOLUTIONS, {
                    "default": "768P",
                    "tooltip": "Hailuo H3 output resolution: 768P or 2K. | Hailuo H3 输出分辨率支持 768P 或 2K。",
                }),
                "ratio": (RATIOS, {
                    "default": "16:9",
                    "tooltip": (
                        "Used by H3 T2V and Multi, including adaptive; I2V follows the "
                        "input frame. | H3 T2V 与 Multi 使用，支持 adaptive；I2V 跟随输入帧。"
                    ),
                }),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        model=None,
        prompt=None,
        seconds=None,
        resolution=None,
        ratio=None,
        strict=False,
        **kwargs,
    ):
        if model not in (None, *HAILUO_H3_MODELS):
            return f"unsupported Hailuo H3 model: {model}"
        if seconds is not None and str(seconds) not in HAILUO_H3_SECONDS:
            return "Hailuo H3 seconds must be 5 to 15 | Hailuo H3 时长必须为 5 到 15 秒"
        if resolution is not None and resolution not in HAILUO_H3_RESOLUTIONS:
            return "Hailuo H3 resolution must be 768P or 2K | Hailuo H3 分辨率必须为 768P 或 2K"
        if ratio is not None and ratio not in RATIOS:
            return f"unsupported ratio: {ratio}"
        prompt_text = str(prompt or "")
        if len(prompt_text) > PROMPT_MAX_LENGTH:
            return f"prompt exceeds {PROMPT_MAX_LENGTH} characters ({len(prompt_text)})"
        if (
            strict
            and model in (*HAILUO_H3_T2V_MODELS, *HAILUO_H3_MULTI_MODELS)
            and not prompt_text.strip()
        ):
            return "prompt is required for Hailuo H3 T2V and Multi | Hailuo H3 文生与多模态必须填写提示词"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Hailuo_H3_video"

    def _gather_slots(
        self,
        kwargs: Dict[str, Any],
        base_name: str,
        count: int,
    ) -> List[Tuple[int, Any]]:
        slots = [
            (i, kwargs.get(f"{base_name}{i}"))
            for i in range(1, count + 1)
            if kwargs.get(f"{base_name}{i}") is not None
        ]
        connected = [i for i, _ in slots]
        if connected and connected != list(range(1, len(connected) + 1)):
            print(
                f"[{self._log_prefix}] WARNING: {base_name} slots {connected} have gaps; "
                f"they will be compacted to {base_name} order 1..{len(connected)}."
            )
        return slots

    def collect_media(self, kwargs, config, progress_cb):
        model = kwargs.get("model")
        if model in HAILUO_H3_T2V_MODELS:
            progress_cb(1.0)
            return {}

        if model in HAILUO_H3_I2V_MODELS and kwargs.get("image1") is None:
            raise SeedanceAPIError(
                "image1 is required for Hailuo H3 I2V | Hailuo H3 图生视频必须连接 image1 首帧"
            )

        image_limit = 2 if model in HAILUO_H3_I2V_MODELS else MAX_HAILUO_H3_IMAGES
        image_slots = self._gather_slots(kwargs, "image", image_limit)
        video_slots = (
            self._gather_slots(kwargs, "video", MAX_HAILUO_H3_VIDEOS)
            if model in HAILUO_H3_MULTI_MODELS
            else []
        )
        audio_slots = (
            self._gather_slots(kwargs, "audio", MAX_HAILUO_H3_AUDIOS)
            if model in HAILUO_H3_MULTI_MODELS
            else []
        )

        if model in HAILUO_H3_MULTI_MODELS and not (
            image_slots or video_slots or audio_slots
        ):
            raise SeedanceAPIError(
                "Hailuo H3 Multi requires at least one image, video, or audio | "
                "Hailuo H3 Multi 至少需要 1 个图片、视频或音频素材"
            )

        video_mime = {
            "mp4": "video/mp4",
            "avi": "video/x-msvideo",
            "mov": "video/quicktime",
            "mkv": "video/x-matroska",
        }
        total = len(image_slots) + len(video_slots) + len(audio_slots)
        done = 0
        image_urls: List[str] = []
        video_urls: List[str] = []
        audio_urls: List[str] = []

        for slot, image in image_slots:
            image_urls.append(upload_media(
                image_to_png_bytes(image),
                f"hailuo_h3_image_{slot}.png",
                "image/png",
                config,
                logger_prefix=self._log_prefix,
            ))
            done += 1
            progress_cb(done / total)

        for slot, video in video_slots:
            video_bytes, ext = video_to_bytes(video)
            video_urls.append(upload_media(
                video_bytes,
                f"hailuo_h3_video_{slot}.{ext}",
                video_mime.get(ext, "video/mp4"),
                config,
                logger_prefix=self._log_prefix,
            ))
            done += 1
            progress_cb(done / total)

        for slot, audio in audio_slots:
            audio_urls.append(upload_media(
                audio_to_wav_bytes(audio),
                f"hailuo_h3_audio_{slot}.wav",
                "audio/wav",
                config,
                logger_prefix=self._log_prefix,
            ))
            done += 1
            progress_cb(done / total)

        return {
            "images": image_urls,
            "video_urls": video_urls,
            "audio_urls": audio_urls,
        }

    def build_payload(self, kwargs, media):
        model = kwargs["model"]
        prompt = str(kwargs.get("prompt") or "").strip()
        validation = self.VALIDATE_INPUTS(
            model=model,
            prompt=prompt,
            seconds=kwargs.get("seconds"),
            resolution=kwargs.get("resolution"),
            ratio=kwargs.get("ratio"),
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        metadata: Dict[str, Any] = {"resolution": kwargs["resolution"]}
        payload: Dict[str, Any] = {
            "model": model,
            "seconds": str(kwargs["seconds"]),
            "metadata": metadata,
        }

        if model in (*HAILUO_H3_T2V_MODELS, *HAILUO_H3_MULTI_MODELS):
            metadata["ratio"] = str(kwargs.get("ratio") or "adaptive")
            payload["prompt"] = prompt

        images = media.get("images") or []
        if model in HAILUO_H3_I2V_MODELS:
            if not images:
                raise SeedanceAPIError(
                    "image1 is required for Hailuo H3 I2V | Hailuo H3 图生视频必须连接 image1 首帧"
                )
            payload["images"] = images[:2]
            if prompt:
                payload["prompt"] = prompt
            return payload

        if model in HAILUO_H3_MULTI_MODELS:
            video_urls = media.get("video_urls") or []
            audio_urls = media.get("audio_urls") or []
            if not (images or video_urls or audio_urls):
                raise SeedanceAPIError(
                    "Hailuo H3 Multi requires at least one image, video, or audio | "
                    "Hailuo H3 Multi 至少需要 1 个图片、视频或音频素材"
                )
            if images:
                payload["images"] = images[:MAX_HAILUO_H3_IMAGES]
            if video_urls:
                metadata["video_url"] = video_urls[:MAX_HAILUO_H3_VIDEOS]
            if audio_urls:
                metadata["audio_url"] = audio_urls[:MAX_HAILUO_H3_AUDIOS]
        return payload


# ---------------------------------------------------------------------------
# Hailuo H3 Max video
# ---------------------------------------------------------------------------

class HailuoH3MaxVideo(SeedanceVideoNodeBase):
    """Hailuo H3 Max/Max Turbo text-to-video and frame-based image-to-video."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": (HAILUO_H3_MAX_MODELS, {
                    "default": HAILUO_H3_MAX_T2V_MODEL,
                    "tooltip": (
                        "H3 Max/Max Turbo text-to-video or first/last-frame image-to-video. | "
                        "H3 Max/Max Turbo 文生视频或首尾帧图生视频。"
                    ),
                }),
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": (
                        "Required for every H3 Max model, 1 to 20480 characters. | "
                        "所有 H3 Max 模型均必填，长度 1 到 20480 个字符。"
                    ),
                }),
                "seconds": (HAILUO_H3_MAX_SECONDS, {
                    "default": "5",
                    "tooltip": "H3 Max supports 5 to 15 seconds. | H3 Max 支持 5 到 15 秒。",
                }),
                "resolution": (HAILUO_H3_MAX_RESOLUTIONS, {
                    "default": "480P",
                    "tooltip": (
                        "H3 Max uses uppercase 480P/768P; Max Turbo uses lowercase "
                        "480p/768p. | H3 Max 使用大写 480P/768P；Max Turbo 使用小写 "
                        "480p/768p。"
                    ),
                }),
                "ratio": (HAILUO_H3_MAX_RATIOS, {
                    "default": "16:9",
                    "tooltip": (
                        "Required by H3 Max T2V; H3 Max I2V follows the input frame and "
                        "does not send this field. | H3 Max 文生视频必填；图生视频跟随输入帧，"
                        "不会发送此字段。"
                    ),
                }),
            },
            "optional": {
                "image1": ("IMAGE", {
                    "tooltip": "Required first frame for H3 Max I2V. | H3 Max 图生视频必填首帧。",
                }),
                "image2": ("IMAGE", {
                    "tooltip": "Optional last frame for H3 Max I2V. | H3 Max 图生视频可选尾帧。",
                }),
                "api_config": ("SEEDANCE_CONFIG", {
                    "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
                }),
                "skip_error": ("BOOLEAN", {
                    "default": False,
                    "tooltip": (
                        "On failure return a placeholder error video instead of stopping "
                        "the workflow. | 失败时输出占位错误视频并继续工作流。"
                    ),
                }),
            },
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        model=None,
        prompt=None,
        seconds=None,
        resolution=None,
        ratio=None,
        strict=False,
        **kwargs,
    ):
        if model not in (None, *HAILUO_H3_MAX_MODELS):
            return f"unsupported Hailuo H3 Max model: {model}"
        if seconds is not None and str(seconds) not in HAILUO_H3_MAX_SECONDS:
            return "Hailuo H3 Max seconds must be 5 to 15 | Hailuo H3 Max 时长必须为 5 到 15 秒"
        if resolution is not None:
            allowed_resolutions = (
                HAILUO_H3_MAX_TURBO_RESOLUTIONS
                if model in HAILUO_H3_MAX_TURBO_MODELS
                else HAILUO_H3_MAX_STANDARD_RESOLUTIONS
            )
            if resolution not in allowed_resolutions:
                return (
                    f"Hailuo H3 Max resolution for {model or 'this model'} must be "
                    f"{' or '.join(allowed_resolutions)}"
                )
        if ratio is not None and ratio not in HAILUO_H3_MAX_RATIOS:
            return f"unsupported Hailuo H3 Max ratio: {ratio}"

        prompt_text = str(prompt or "")
        if len(prompt_text) > PROMPT_MAX_LENGTH:
            return f"prompt exceeds {PROMPT_MAX_LENGTH} characters ({len(prompt_text)})"
        if strict and not prompt_text.strip():
            return "prompt is required for Hailuo H3 Max | Hailuo H3 Max 必须填写提示词"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Hailuo_H3_Max_video"

    def collect_media(self, kwargs, config, progress_cb):
        validation = self.VALIDATE_INPUTS(strict=True, **kwargs)
        if validation is not True:
            raise SeedanceAPIError(validation)

        if kwargs["model"] in HAILUO_H3_MAX_T2V_MODELS:
            progress_cb(1.0)
            return {}

        if kwargs.get("image1") is None:
            raise SeedanceAPIError(
                "image1 is required for Hailuo H3 Max I2V | Hailuo H3 Max 图生视频必须连接 image1 首帧"
            )

        image_urls: List[str] = []
        image_values = [kwargs.get("image1"), kwargs.get("image2")]
        connected_images = [image for image in image_values if image is not None]
        total = len(connected_images)
        for index, image in enumerate(connected_images, start=1):
            image_urls.append(upload_media(
                image_to_png_bytes(image),
                f"hailuo_h3_max_frame_{index}.png",
                "image/png",
                config,
                logger_prefix=self._log_prefix,
            ))
            progress_cb(index / total)
        return {"images": image_urls}

    def build_payload(self, kwargs, media):
        validation = self.VALIDATE_INPUTS(strict=True, **kwargs)
        if validation is not True:
            raise SeedanceAPIError(validation)

        model = kwargs["model"]
        metadata: Dict[str, Any] = {"resolution": kwargs["resolution"]}
        payload: Dict[str, Any] = {
            "model": model,
            "prompt": str(kwargs["prompt"]).strip(),
            "seconds": str(kwargs["seconds"]),
            "metadata": metadata,
        }

        if model in HAILUO_H3_MAX_T2V_MODELS:
            metadata["ratio"] = kwargs["ratio"]
            return payload

        images = media.get("images") or []
        if not images:
            raise SeedanceAPIError(
                "image1 is required for Hailuo H3 Max I2V | Hailuo H3 Max 图生视频必须连接 image1 首帧"
            )
        payload["images"] = images[:2]
        return payload


# ---------------------------------------------------------------------------
# MiniMax H3 V2 video generation
# ---------------------------------------------------------------------------

class MinimaxH3V2Video(SeedanceVideoNodeBase):
    """MiniMax-H3 text, keyframe, reference, and audio-driven video."""

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {
            "first_frame": ("IMAGE", {
                "tooltip": "Optional first keyframe. | 可选首帧关键帧。",
            }),
            "last_frame": ("IMAGE", {
                "tooltip": "Optional last keyframe. | 可选尾帧关键帧。",
            }),
        }
        for i in range(1, MAX_MINIMAX_H3_V2_IMAGES + 1):
            optional[f"image{i}"] = ("IMAGE", {
                "tooltip": (
                    f"Reference image {i}, up to 9. | 参考图片 {i}，最多 9 张。"
                ),
            })
        for i in range(1, MAX_MINIMAX_H3_V2_VIDEOS + 1):
            optional[f"video{i}"] = ("VIDEO", {
                "tooltip": (
                    f"Reference video {i}, up to 3. Use the matching start-time "
                    f"control below. | 参考视频 {i}，最多 3 个；起始秒数使用对应控件。"
                ),
            })
        for i in range(1, MAX_MINIMAX_H3_V2_AUDIOS + 1):
            optional[f"audio{i}"] = ("AUDIO", {
                "tooltip": (
                    f"Reference audio {i}, up to 3. | 参考音频 {i}，最多 3 条。"
                ),
            })
        optional["drive_audio"] = ("AUDIO", {
            "tooltip": (
                "Optional drive audio, separate from the three reference audios. "
                "It enables 4-60 second generation. | 可选驱动音频，不占 3 条参考"
                "音频名额；连接后可生成 4 到 60 秒。"
            ),
        })
        optional["api_config"] = ("SEEDANCE_CONFIG", {
            "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
        })
        optional["skip_error"] = ("BOOLEAN", {
            "default": False,
            "tooltip": (
                "On failure return a placeholder error video instead of stopping the "
                "workflow. | 失败时输出占位错误视频并继续工作流。"
            ),
        })

        return {
            "required": {
                "model": ([MINIMAX_H3_V2_MODEL], {
                    "default": MINIMAX_H3_V2_MODEL,
                    "tooltip": (
                        "Exact case-sensitive MiniMax V2 model name. | MiniMax V2 "
                        "模型名区分大小写。"
                    ),
                }),
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": (
                        "Required non-empty text, up to 10000 characters. | 必填非空"
                        "文本，最多 10000 字符。"
                    ),
                }),
                "duration": ("INT", {
                    "default": 4, "min": 4, "max": 60, "step": 1,
                    "tooltip": (
                        "4-15 seconds normally; 4-60 only with drive_audio. | 普通"
                        "生成 4 到 15 秒；连接 drive_audio 后可到 60 秒。"
                    ),
                }),
                "resolution": (MINIMAX_H3_V2_RESOLUTIONS, {
                    "default": "480P",
                    "tooltip": "Documented output resolution: 480P or 768P. | 输出分辨率。",
                }),
                "ratio": (MINIMAX_H3_V2_RATIOS, {
                    "default": "16:9",
                    "tooltip": (
                        "Pure text requires a fixed ratio. adaptive/auto require a "
                        "keyframe; api_default omits the field for reference/keyframe "
                        "requests. | 纯文本必须固定比例；adaptive/auto 仅用于关键帧；"
                        "api_default 在参考或关键帧请求中省略比例。"
                    ),
                }),
                "audio_mode": (MINIMAX_H3_V2_AUDIO_MODES, {
                    "default": "api_default",
                    "tooltip": (
                        "Audio-control mode. Non-native drive modes require drive_audio. | "
                        "音频控制模式；非 native 驱动模式必须连接 drive_audio。"
                    ),
                }),
                "denoise_strength": ("FLOAT", {
                    "default": 0.35, "min": 0.0, "max": 1.0, "step": 0.01,
                    "tooltip": (
                        "Audio denoise strength; lock_source is fixed to 0. | 音频降噪"
                        "强度；lock_source 固定为 0。"
                    ),
                }),
                "add_drive_as_reference": (["api_default", "true", "false"], {
                    "default": "api_default",
                    "tooltip": (
                        "Whether drive audio also acts as a reference. | 是否同时把驱动"
                        "音频作为参考音频。"
                    ),
                }),
                "video1_start_seconds": ("FLOAT", {
                    "default": 0.0, "min": 0.0, "max": 3600.0, "step": 0.1,
                    "tooltip": "Start offset for video1. | video1 起始秒数。",
                }),
                "video2_start_seconds": ("FLOAT", {
                    "default": 0.0, "min": 0.0, "max": 3600.0, "step": 0.1,
                    "tooltip": "Start offset for video2. | video2 起始秒数。",
                }),
                "video3_start_seconds": ("FLOAT", {
                    "default": 0.0, "min": 0.0, "max": 3600.0, "step": 0.1,
                    "tooltip": "Start offset for video3. | video3 起始秒数。",
                }),
            },
            "optional": optional,
        }
    @classmethod
    def VALIDATE_INPUTS(
        cls,
        model=None,
        prompt=None,
        duration=None,
        resolution=None,
        ratio=None,
        audio_mode=None,
        denoise_strength=None,
        add_drive_as_reference=None,
        strict=False,
        **kwargs,
    ):
        if model not in (None, MINIMAX_H3_V2_MODEL):
            return f"unsupported MiniMax H3 V2 model: {model}"

        prompt_text = str(prompt or "")
        if len(prompt_text) > MINIMAX_H3_V2_PROMPT_MAX_LENGTH:
            return (
                f"prompt exceeds {MINIMAX_H3_V2_PROMPT_MAX_LENGTH} characters "
                f"({len(prompt_text)})"
            )
        if strict and not prompt_text.strip():
            return "prompt is required for MiniMax-H3 | MiniMax-H3 必须填写提示词"

        if duration is not None:
            try:
                duration_value = int(duration)
            except (TypeError, ValueError):
                return "duration must be an integer | duration 必须是整数"
            if duration_value < 4 or duration_value > 60:
                return "duration must be 4 to 60 | duration 必须为 4 到 60 秒"
            if strict and duration_value > 15 and kwargs.get("drive_audio") is None:
                return (
                    "duration above 15 requires drive_audio | 超过 15 秒必须连接 "
                    "drive_audio"
                )

        if resolution is not None and str(resolution).upper() not in MINIMAX_H3_V2_RESOLUTIONS:
            return "resolution must be 480P or 768P | 分辨率必须为 480P 或 768P"
        if ratio is not None and ratio not in MINIMAX_H3_V2_RATIOS:
            return f"unsupported MiniMax-H3 ratio: {ratio}"
        if audio_mode is not None and audio_mode not in MINIMAX_H3_V2_AUDIO_MODES:
            return f"unsupported MiniMax-H3 audio_mode: {audio_mode}"
        if add_drive_as_reference is not None and add_drive_as_reference not in (
            "api_default", "true", "false",
        ):
            return "add_drive_as_reference must be api_default, true, or false"
        if denoise_strength is not None:
            try:
                denoise_value = float(denoise_strength)
            except (TypeError, ValueError):
                return "denoise_strength must be a number"
            if denoise_value < 0.0 or denoise_value > 1.0:
                return "denoise_strength must be between 0 and 1"

        if not strict:
            return True

        has_keyframe = any(
            kwargs.get(name) is not None for name in ("first_frame", "last_frame")
        )
        has_reference = any(
            kwargs.get(f"image{i}") is not None
            for i in range(1, MAX_MINIMAX_H3_V2_IMAGES + 1)
        ) or any(
            kwargs.get(f"video{i}") is not None
            for i in range(1, MAX_MINIMAX_H3_V2_VIDEOS + 1)
        ) or any(
            kwargs.get(f"audio{i}") is not None
            for i in range(1, MAX_MINIMAX_H3_V2_AUDIOS + 1)
        )
        has_drive = kwargs.get("drive_audio") is not None
        is_pure_text = not (has_keyframe or has_reference or has_drive)

        if ratio == "api_default" and is_pure_text:
            return (
                "pure text generation requires a fixed ratio | 纯文本生成必须选择固定比例"
            )
        if ratio in ("adaptive", "auto") and not has_keyframe:
            return (
                "adaptive/auto ratio requires first_frame or last_frame | "
                "adaptive/auto 比例必须连接首帧或尾帧"
            )

        selected_mode = str(audio_mode or "api_default")
        selected_add = str(add_drive_as_reference or "api_default")
        if not has_drive and selected_mode in (
            "lock_source", "remix_source", "reference_only",
        ):
            return f"audio_mode={selected_mode} requires drive_audio"
        if not has_drive and selected_add != "api_default":
            return "add_drive_as_reference requires drive_audio"
        if selected_mode == "reference_only" and selected_add == "false":
            return "reference_only does not allow add_drive_as_reference=false"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Minimax_H3_V2_video"

    def _gather_slots(
        self,
        kwargs: Dict[str, Any],
        base_name: str,
        count: int,
    ) -> List[Tuple[int, Any]]:
        slots = [
            (i, kwargs.get(f"{base_name}{i}"))
            for i in range(1, count + 1)
            if kwargs.get(f"{base_name}{i}") is not None
        ]
        connected = [i for i, _ in slots]
        if connected and connected != list(range(1, len(connected) + 1)):
            print(
                f"[{self._log_prefix}] WARNING: {base_name} slots {connected} have "
                f"gaps; they will be compacted in connected order."
            )
        return slots
    def collect_media(self, kwargs, config, progress_cb):
        validation = self.VALIDATE_INPUTS(strict=True, **kwargs)
        if validation is not True:
            raise SeedanceAPIError(validation)

        jobs: List[Tuple[str, int, Any]] = []
        if kwargs.get("first_frame") is not None:
            jobs.append(("first_frame", 0, kwargs["first_frame"]))
        if kwargs.get("last_frame") is not None:
            jobs.append(("last_frame", 0, kwargs["last_frame"]))
        jobs.extend(
            ("reference_image", slot, value)
            for slot, value in self._gather_slots(
                kwargs, "image", MAX_MINIMAX_H3_V2_IMAGES
            )
        )
        jobs.extend(
            ("reference_video", slot, value)
            for slot, value in self._gather_slots(
                kwargs, "video", MAX_MINIMAX_H3_V2_VIDEOS
            )
        )
        jobs.extend(
            ("reference_audio", slot, value)
            for slot, value in self._gather_slots(
                kwargs, "audio", MAX_MINIMAX_H3_V2_AUDIOS
            )
        )
        if kwargs.get("drive_audio") is not None:
            jobs.append(("drive_audio", 0, kwargs["drive_audio"]))

        if not jobs:
            progress_cb(1.0)
            return {
                "first_frame": None,
                "last_frame": None,
                "reference_images": [],
                "reference_videos": [],
                "reference_audios": [],
                "drive_audio": None,
            }

        result: Dict[str, Any] = {
            "first_frame": None,
            "last_frame": None,
            "reference_images": [],
            "reference_videos": [],
            "reference_audios": [],
            "drive_audio": None,
        }
        video_mime = {
            "mp4": "video/mp4",
            "avi": "video/x-msvideo",
            "mov": "video/quicktime",
            "mkv": "video/x-matroska",
            "webm": "video/webm",
        }

        for index, (role, slot, value) in enumerate(jobs, start=1):
            if role in ("first_frame", "last_frame", "reference_image"):
                filename = (
                    f"minimax_h3_{role}.png" if not slot
                    else f"minimax_h3_image_{slot}.png"
                )
                media_url = upload_media(
                    image_to_png_bytes(value),
                    filename,
                    "image/png",
                    config,
                    logger_prefix=self._log_prefix,
                )
            elif role == "reference_video":
                video_bytes, extension = video_to_bytes(value)
                media_url = upload_media(
                    video_bytes,
                    f"minimax_h3_video_{slot}.{extension}",
                    video_mime.get(extension, "video/mp4"),
                    config,
                    logger_prefix=self._log_prefix,
                )
            else:
                filename = (
                    "minimax_h3_drive_audio.wav" if role == "drive_audio"
                    else f"minimax_h3_audio_{slot}.wav"
                )
                media_url = upload_media(
                    audio_to_wav_bytes(value),
                    filename,
                    "audio/wav",
                    config,
                    logger_prefix=self._log_prefix,
                )

            if role in ("first_frame", "last_frame", "drive_audio"):
                result[role] = media_url
            elif role == "reference_image":
                result["reference_images"].append((slot, media_url))
            elif role == "reference_video":
                result["reference_videos"].append((slot, media_url))
            else:
                result["reference_audios"].append((slot, media_url))
            progress_cb(index / len(jobs))

        return result

    @staticmethod
    def _url_content(media_type: str, role: str, media_url: str) -> Dict[str, Any]:
        return {
            "type": media_type,
            media_type: {"url": media_url},
            "role": role,
        }
    def build_payload(self, kwargs, media):
        validation = self.VALIDATE_INPUTS(strict=True, **kwargs)
        if validation is not True:
            raise SeedanceAPIError(validation)

        content: List[Dict[str, Any]] = [{
            "type": "text",
            "text": str(kwargs["prompt"]).strip(),
        }]
        if media.get("first_frame"):
            content.append(self._url_content(
                "image_url", "first_frame", media["first_frame"]
            ))
        if media.get("last_frame"):
            content.append(self._url_content(
                "image_url", "last_frame", media["last_frame"]
            ))
        for _slot, media_url in media.get("reference_images") or []:
            content.append(self._url_content(
                "image_url", "reference_image", media_url
            ))
        for slot, media_url in media.get("reference_videos") or []:
            item = self._url_content("video_url", "reference_video", media_url)
            start_seconds = float(kwargs.get(f"video{slot}_start_seconds", 0.0))
            if start_seconds > 0:
                item["start_time_seconds"] = start_seconds
            content.append(item)
        for _slot, media_url in media.get("reference_audios") or []:
            content.append(self._url_content(
                "audio_url", "reference_audio", media_url
            ))
        if media.get("drive_audio"):
            content.append(self._url_content(
                "audio_url", "drive_audio", media["drive_audio"]
            ))

        payload: Dict[str, Any] = {
            "model": MINIMAX_H3_V2_MODEL,
            "content": content,
            "resolution": str(kwargs["resolution"]).upper(),
            "duration": int(kwargs["duration"]),
        }
        ratio = str(kwargs.get("ratio") or "16:9")
        if ratio != "api_default":
            payload["ratio"] = ratio

        mode_choice = str(kwargs.get("audio_mode") or "api_default")
        add_choice = str(
            kwargs.get("add_drive_as_reference") or "api_default"
        )
        has_drive = bool(media.get("drive_audio"))
        if mode_choice != "api_default" or add_choice != "api_default":
            effective_mode = mode_choice
            if effective_mode == "api_default":
                effective_mode = "lock_source" if has_drive else "native"
            audio_control: Dict[str, Any] = {"mode": effective_mode}
            audio_control["denoise_strength"] = (
                0.0 if effective_mode == "lock_source"
                else float(kwargs.get("denoise_strength", 0.35))
            )
            if add_choice != "api_default":
                audio_control["add_drive_as_reference"] = add_choice == "true"
            payload["audio_control"] = audio_control
        return payload

    def _execute_inner(self, **kwargs):
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)

        try:
            media = self.collect_media(
                kwargs,
                config,
                lambda frac: self._update_progress(
                    pbar,
                    frac * self.PROGRESS_UPLOAD_END,
                ),
            )
        except SeedanceAPIError:
            raise
        except Exception as error:
            raise RuntimeError(
                f"[{self._log_prefix}] Media upload failed: {error}"
            ) from error
        self._update_progress(pbar, self.PROGRESS_UPLOAD_END)

        payload = self.build_payload(kwargs, media)
        task_id = submit_minimax_h3_v2_task(
            payload,
            config,
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, self.PROGRESS_SUBMIT_END)

        poll_span = self.PROGRESS_POLL_END - self.PROGRESS_SUBMIT_END

        def on_progress(progress: int):
            self._update_progress(
                pbar,
                self.PROGRESS_SUBMIT_END + progress / 100.0 * poll_span,
            )

        final_response = poll_minimax_h3_v2_task(
            task_id,
            config,
            on_progress=on_progress,
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, self.PROGRESS_POLL_END)

        video_url = extract_minimax_h3_v2_video_url(final_response)
        video = download_video(video_url, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 100)
        return self._make_success_result(
            video,
            video_url,
            task_id,
            final_response,
        )

# ---------------------------------------------------------------------------
# MiniMax H3 Context IR prompt enhancement
# ---------------------------------------------------------------------------

class MinimaxH3ContextIR:
    """Enhance video prompts with text, image, or multimodal context."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("STRING", "STRING", "STRING")
    RETURN_NAMES = ("result_text", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {}
        for index in range(1, MAX_MINMAX_H3_CONTEXT_IR_IMAGES + 1):
            optional[f"image{index}"] = ("IMAGE", {
                "tooltip": (
                    f"Context image {index}. Image mode accepts image1 and optional image2; "
                    f"Multimodal accepts up to 9 images. | 上下文图片 {index}；Image 模式"
                    "使用 image1 和可选 image2，Multimodal 最多支持 9 张图。"
                ),
            })
        for index in range(1, MAX_MINMAX_H3_CONTEXT_IR_VIDEOS + 1):
            optional[f"video{index}"] = ("VIDEO", {
                "tooltip": (
                    f"Multimodal reference video {index}, up to 3 videos. | "
                    f"多模态参考视频 {index}，最多 3 个。"
                ),
            })
        for index in range(1, MAX_MINMAX_H3_CONTEXT_IR_AUDIOS + 1):
            optional[f"audio{index}"] = ("AUDIO", {
                "tooltip": (
                    f"Multimodal reference audio {index}, up to 3 audios. | "
                    f"多模态参考音频 {index}，最多 3 个。"
                ),
            })
        optional["api_config"] = ("SEEDANCE_CONFIG", {
            "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
        })
        optional["skip_error"] = ("BOOLEAN", {
            "default": False,
            "tooltip": (
                "On failure return empty text and an error response instead of stopping "
                "the workflow. | 失败时返回空文本和错误响应，不中断工作流。"
            ),
        })

        return {
            "required": {
                "model": (MINMAX_H3_CONTEXT_IR_MODELS, {
                    "default": MINMAX_H3_CONTEXT_IR_TEXT_MODEL,
                    "tooltip": (
                        "Enhance a video prompt from text, first/last frames, or mixed "
                        "image/video/audio references. | 使用文本、首尾帧或图像/视频/"
                        "音频混合素材增强视频提示词。"
                    ),
                }),
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": "Video prompt to enhance, 1 to 7000 characters. | 待增强的视频提示词，1 到 7000 字符。",
                }),
                "seconds": (MINMAX_H3_CONTEXT_IR_SECONDS, {
                    "default": "4",
                    "tooltip": "Target video duration from 4 to 15 seconds. | 目标视频时长为 4 到 15 秒。",
                }),
                "ratio": (MINMAX_H3_CONTEXT_IR_RATIOS, {
                    "default": "16:9",
                    "tooltip": (
                        "Text mode requires a fixed ratio. Multimodal also supports "
                        "adaptive or api_default; Image mode does not send ratio. | Text "
                        "必须选择固定比例；Multimodal 还支持 adaptive 或 api_default；"
                        "Image 不发送比例。"
                    ),
                }),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        model=None,
        prompt=None,
        seconds=None,
        ratio=None,
        strict=False,
        **kwargs,
    ):
        if model not in (None, *MINMAX_H3_CONTEXT_IR_MODELS):
            return f"unsupported MiniMax H3 Context IR model: {model}"
        if seconds is not None and str(seconds) not in MINMAX_H3_CONTEXT_IR_SECONDS:
            return "Context IR seconds must be 4 to 15 | Context IR 时长必须为 4 到 15 秒"
        if ratio is not None and ratio not in MINMAX_H3_CONTEXT_IR_RATIOS:
            return f"unsupported Context IR ratio: {ratio}"

        prompt_text = str(prompt or "").strip()
        if len(prompt_text) > MINMAX_H3_CONTEXT_IR_PROMPT_MAX_LENGTH:
            return (
                f"prompt exceeds {MINMAX_H3_CONTEXT_IR_PROMPT_MAX_LENGTH} characters "
                f"({len(prompt_text)})"
            )
        if strict and not prompt_text:
            return "prompt is required for Context IR | Context IR 必须填写提示词"
        if (
            model == MINMAX_H3_CONTEXT_IR_TEXT_MODEL
            and ratio is not None
            and ratio not in MINMAX_H3_CONTEXT_IR_TEXT_RATIOS
        ):
            return "Context IR Text requires a fixed documented ratio | Text 模式必须选择固定比例"

        if strict and model == MINMAX_H3_CONTEXT_IR_IMAGE_MODEL:
            connected = [
                index
                for index in range(1, MAX_MINMAX_H3_CONTEXT_IR_IMAGES + 1)
                if kwargs.get(f"image{index}") is not None
            ]
            if not connected or connected[0] != 1:
                return "image1 is required for Context IR Image | Image 模式必须连接 image1"
            if any(index > 2 for index in connected):
                return "Context IR Image accepts only image1 and image2 | Image 模式只支持 image1 和 image2"

        if strict and model == MINMAX_H3_CONTEXT_IR_MULTIMODAL_MODEL:
            has_media = any(
                kwargs.get(f"{family}{index}") is not None
                for family, count in (
                    ("image", MAX_MINMAX_H3_CONTEXT_IR_IMAGES),
                    ("video", MAX_MINMAX_H3_CONTEXT_IR_VIDEOS),
                    ("audio", MAX_MINMAX_H3_CONTEXT_IR_AUDIOS),
                )
                for index in range(1, count + 1)
            )
            if not has_media:
                return (
                    "Context IR Multimodal requires at least one image, video, or audio | "
                    "Multimodal 模式至少需要一个图片、视频或音频素材"
                )
        return True

    @property
    def _log_prefix(self) -> str:
        return "Minimax_H3_Context_IR"

    def _update_progress(self, pbar, value: float):
        if pbar is not None:
            try:
                pbar.update_absolute(int(value), 100)
            except Exception:
                pass

    def _gather_slots(self, kwargs, family: str, count: int):
        slots = [
            (index, kwargs.get(f"{family}{index}"))
            for index in range(1, count + 1)
            if kwargs.get(f"{family}{index}") is not None
        ]
        connected = [index for index, _ in slots]
        if connected and connected != list(range(1, len(connected) + 1)):
            print(
                f"[{self._log_prefix}] WARNING: {family} slots {connected} have gaps; "
                f"they will be compacted to {family} order 1..{len(connected)}."
            )
        return slots

    def collect_media(self, kwargs, config, progress_cb):
        model = kwargs.get("model")
        if model == MINMAX_H3_CONTEXT_IR_TEXT_MODEL:
            progress_cb(1.0)
            return {}

        image_count = (
            2
            if model == MINMAX_H3_CONTEXT_IR_IMAGE_MODEL
            else MAX_MINMAX_H3_CONTEXT_IR_IMAGES
        )
        image_slots = self._gather_slots(kwargs, "image", image_count)
        video_slots = (
            self._gather_slots(kwargs, "video", MAX_MINMAX_H3_CONTEXT_IR_VIDEOS)
            if model == MINMAX_H3_CONTEXT_IR_MULTIMODAL_MODEL
            else []
        )
        audio_slots = (
            self._gather_slots(kwargs, "audio", MAX_MINMAX_H3_CONTEXT_IR_AUDIOS)
            if model == MINMAX_H3_CONTEXT_IR_MULTIMODAL_MODEL
            else []
        )

        video_mime = {
            "mp4": "video/mp4",
            "avi": "video/x-msvideo",
            "mov": "video/quicktime",
            "mkv": "video/x-matroska",
        }
        total = len(image_slots) + len(video_slots) + len(audio_slots)
        done = 0
        images: List[str] = []
        video_urls: List[str] = []
        audio_urls: List[str] = []

        for slot, image in image_slots:
            images.append(upload_media(
                image_to_png_bytes(image),
                f"minmax_h3_context_ir_image_{slot}.png",
                "image/png",
                config,
                logger_prefix=self._log_prefix,
            ))
            done += 1
            progress_cb(done / max(1, total))

        for slot, video in video_slots:
            video_bytes, extension = video_to_bytes(video)
            video_urls.append(upload_media(
                video_bytes,
                f"minmax_h3_context_ir_video_{slot}.{extension}",
                video_mime.get(extension, "video/mp4"),
                config,
                logger_prefix=self._log_prefix,
            ))
            done += 1
            progress_cb(done / max(1, total))

        for slot, audio in audio_slots:
            audio_urls.append(upload_media(
                audio_to_wav_bytes(audio),
                f"minmax_h3_context_ir_audio_{slot}.wav",
                "audio/wav",
                config,
                logger_prefix=self._log_prefix,
            ))
            done += 1
            progress_cb(done / max(1, total))

        return {
            "images": images,
            "video_urls": video_urls,
            "audio_urls": audio_urls,
        }

    def build_payload(self, kwargs, media):
        model = kwargs["model"]
        validation = self.VALIDATE_INPUTS(
            model=model,
            prompt=kwargs.get("prompt"),
            seconds=kwargs.get("seconds"),
            ratio=kwargs.get("ratio"),
            strict=True,
            **{
                key: value
                for key, value in kwargs.items()
                if key.startswith(("image", "video", "audio"))
            },
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        payload: Dict[str, Any] = {
            "model": model,
            "prompt": str(kwargs.get("prompt") or "").strip(),
            "seconds": str(kwargs["seconds"]),
        }
        metadata: Dict[str, Any] = {}

        if model == MINMAX_H3_CONTEXT_IR_TEXT_MODEL:
            metadata["ratio"] = kwargs["ratio"]
        elif model == MINMAX_H3_CONTEXT_IR_IMAGE_MODEL:
            images = media.get("images") or []
            if not images:
                raise SeedanceAPIError(
                    "image1 is required for Context IR Image | Image 模式必须连接 image1"
                )
            payload["images"] = images[:2]
        else:
            images = media.get("images") or []
            video_urls = media.get("video_urls") or []
            audio_urls = media.get("audio_urls") or []
            if not (images or video_urls or audio_urls):
                raise SeedanceAPIError(
                    "Context IR Multimodal requires at least one image, video, or audio | "
                    "Multimodal 模式至少需要一个图片、视频或音频素材"
                )
            ratio = str(kwargs.get("ratio") or "api_default")
            if ratio != "api_default":
                metadata["ratio"] = ratio
            if images:
                payload["images"] = images[:MAX_MINMAX_H3_CONTEXT_IR_IMAGES]
            if video_urls:
                metadata["video_urls"] = video_urls[:MAX_MINMAX_H3_CONTEXT_IR_VIDEOS]
            if audio_urls:
                metadata["audio_url"] = audio_urls[:MAX_MINMAX_H3_CONTEXT_IR_AUDIOS]

        if metadata:
            payload["metadata"] = metadata
        return payload

    def _make_error_result(self, error_msg: str) -> Dict:
        response = json.dumps({"error": error_msg}, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": ["", response]},
            "result": ("", "", response),
        }

    def execute(self, **kwargs):
        skip_error = bool(kwargs.pop("skip_error", False))
        try:
            return self._execute_inner(**kwargs)
        except Exception as error:
            if skip_error:
                message = f"{self._log_prefix}: {error}"
                print(f"[{self._log_prefix}] skip_error=True, returning empty text: {error}")
                return self._make_error_result(message)
            raise

    def _execute_inner(self, **kwargs):
        validation = self.VALIDATE_INPUTS(strict=True, **kwargs)
        if validation is not True:
            raise SeedanceAPIError(validation)

        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)
        media = self.collect_media(
            kwargs,
            config,
            lambda fraction: self._update_progress(pbar, fraction * 15),
        )
        self._update_progress(pbar, 15)

        payload = self.build_payload(kwargs, media)
        task_id = submit_context_ir_task(
            payload,
            config,
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 20)

        final_response = poll_context_ir_task(
            task_id,
            config,
            on_progress=lambda progress: self._update_progress(
                pbar, 20 + progress / 100.0 * 80
            ),
            logger_prefix=self._log_prefix,
        )
        result_text = extract_context_ir_text(final_response)
        response = json.dumps(final_response, ensure_ascii=False, indent=2)
        self._update_progress(pbar, 100)
        return {
            "ui": {"text": [result_text, response]},
            "result": (result_text, task_id, response),
        }


# ---------------------------------------------------------------------------
# FLUX 3 Video
# ---------------------------------------------------------------------------

class Flux3Video(SeedanceVideoNodeBase):
    """FLUX 3 t2v/i2v/v2v/draft-enhance across domestic and global routes."""

    RETURN_TYPES = ("VIDEO", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("video", "video_url", "draft_cache", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {
            f"image{index}": ("IMAGE", {
                "tooltip": (
                    f"FLUX 3 I2V keyframe {index} of {MAX_FLUX3_IMAGES}; keyframes "
                    "are submitted in slot order. | "
                    f"FLUX 3 图生视频关键帧 {index}/{MAX_FLUX3_IMAGES}，按插槽顺序提交。"
                ),
            })
            for index in range(1, MAX_FLUX3_IMAGES + 1)
        }
        optional.update({
            "input_video": ("VIDEO", {
                "tooltip": "Local MP4 source for V2V. | V2V 使用的本地 MP4 视频。",
            }),
            "video_url": ("STRING", {
                "default": "",
                "tooltip": (
                    "Public MP4 URL for V2V. Used instead of input_video when set. | "
                    "V2V 公网 MP4 直链；填写后优先于本地视频。"
                ),
            }),
            "draft_cache": ("STRING", {
                "default": "",
                "tooltip": (
                    "Draft cache returned by a completed FLUX 3 task with draft enabled; "
                    "required by Draft Enhance. | 开启草稿后由已完成 FLUX 3 任务返回，"
                    "Draft Enhance 必填。"
                ),
            }),
            "api_config": ("SEEDANCE_CONFIG", {
                "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
            }),
            "skip_error": ("BOOLEAN", {
                "default": False,
                "tooltip": "Return a placeholder video on failure. | 失败时输出占位视频。",
            }),
        })
        return {
            "required": {
                "model": (FLUX3_VIDEO_MODELS, {
                    "default": FLUX3_T2V_MODELS[0],
                    "tooltip": (
                        "FLUX 3 domestic/global T2V, I2V, V2V, and Draft Enhance. | "
                        "FLUX 3 国内/海外文生、图生、视频编辑与草稿增强。"
                    ),
                }),
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": (
                        "Required for T2V, I2V, and V2V; Draft Enhance uses draft_cache. | "
                        "文生、图生和视频编辑必填；草稿增强使用 draft_cache。"
                    ),
                }),
                "seconds": (FLUX3_SECONDS, {
                    "default": "5",
                    "tooltip": "FLUX 3 supports 5 to 20 seconds. | FLUX 3 支持 5 到 20 秒。",
                }),
                "resolution": (FLUX3_RESOLUTIONS, {
                    "default": "hd",
                    "tooltip": "Output resolution: HD or FHD. | 输出分辨率：HD 或 FHD。",
                }),
                "ratio": (FLUX3_RATIOS, {
                    "default": "auto",
                    "tooltip": "Documented FLUX 3 output ratio. | 文档支持的 FLUX 3 画面比例。",
                }),
                "draft": ("BOOLEAN", {
                    "default": False,
                    "tooltip": (
                        "Request a reusable draft cache for a later Draft Enhance task. | "
                        "生成可供 Draft Enhance 继续使用的草稿缓存。"
                    ),
                }),
                "audio_mode": (FLUX3_AUDIO_MODES, {
                    "default": "api_default",
                    "tooltip": (
                        "Keep the API default, enable generated audio, or disable it. | "
                        "使用接口默认值、开启生成音频或关闭生成音频。"
                    ),
                }),
                "safety_tolerance": (FLUX3_SAFETY_TOLERANCES, {
                    "default": "api_default",
                    "tooltip": (
                        "Keep the API default or send safety tolerance 0 (strictest) to 4. | "
                        "使用接口默认值，或设置 0（最严格）到 4。"
                    ),
                }),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        model=None,
        prompt=None,
        seconds=None,
        resolution=None,
        ratio=None,
        audio_mode=None,
        safety_tolerance=None,
        video_url=None,
        draft_cache=None,
        strict=False,
        **kwargs,
    ):
        if model not in (None, *FLUX3_VIDEO_MODELS):
            return f"unsupported FLUX 3 model: {model}"
        if seconds is not None and str(seconds) not in FLUX3_SECONDS:
            return "FLUX 3 seconds must be 5 to 20 | FLUX 3 时长必须为 5 到 20 秒"
        if resolution is not None and resolution not in FLUX3_RESOLUTIONS:
            return f"unsupported FLUX 3 resolution: {resolution}"
        if ratio is not None and ratio not in FLUX3_RATIOS:
            return f"unsupported FLUX 3 ratio: {ratio}"
        if audio_mode is not None and audio_mode not in FLUX3_AUDIO_MODES:
            return f"unsupported FLUX 3 audio mode: {audio_mode}"
        if (
            safety_tolerance is not None
            and str(safety_tolerance) not in FLUX3_SAFETY_TOLERANCES
        ):
            return f"unsupported FLUX 3 safety tolerance: {safety_tolerance}"

        prompt_text = str(prompt or "")
        if len(prompt_text) > PROMPT_MAX_LENGTH:
            return f"prompt exceeds {PROMPT_MAX_LENGTH} characters ({len(prompt_text)})"
        url_text = str(video_url or "").strip()
        if url_text and not url_text.startswith(("http://", "https://")):
            return "video_url must be an http(s) URL | video_url 必须是 http(s) 公网直链"

        if not strict or model is None:
            return True
        if model not in FLUX3_DRAFT_ENHANCE_MODELS and not prompt_text.strip():
            return "prompt is required for FLUX 3 generation | FLUX 3 生成必须填写提示词"
        if model in FLUX3_I2V_MODELS and kwargs.get("image1") is None:
            return "image1 is required for FLUX 3 I2V | FLUX 3 图生视频必须连接 image1"
        if (
            model in FLUX3_V2V_MODELS
            and kwargs.get("input_video") is None
            and not url_text
        ):
            return "input_video or video_url is required for FLUX 3 V2V | FLUX 3 视频编辑必须提供视频"
        if model in FLUX3_DRAFT_ENHANCE_MODELS and not str(draft_cache or "").strip():
            return "draft_cache is required for FLUX 3 Draft Enhance | FLUX 3 草稿增强必须提供 draft_cache"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Flux_3_video"

    def _gather_images(self, kwargs: Dict[str, Any]) -> List[Tuple[int, Any]]:
        slots = [
            (index, kwargs.get(f"image{index}"))
            for index in range(1, MAX_FLUX3_IMAGES + 1)
            if kwargs.get(f"image{index}") is not None
        ]
        connected = [index for index, _image in slots]
        if connected and connected != list(range(1, len(connected) + 1)):
            print(
                f"[{self._log_prefix}] WARNING: image slots {connected} have gaps; "
                f"they will be compacted to image order 1..{len(connected)}."
            )
        return slots

    def collect_media(self, kwargs, config, progress_cb):
        model = kwargs.get("model")
        if model in FLUX3_I2V_MODELS:
            image_slots = self._gather_images(kwargs)
            if not image_slots or kwargs.get("image1") is None:
                raise SeedanceAPIError(
                    "image1 is required for FLUX 3 I2V | FLUX 3 图生视频必须连接 image1"
                )
            urls: List[str] = []
            for completed, (slot, image) in enumerate(image_slots, start=1):
                urls.append(upload_media(
                    image_to_png_bytes(image),
                    f"flux3_keyframe_{slot}.png",
                    "image/png",
                    config,
                    logger_prefix=self._log_prefix,
                ))
                progress_cb(completed / len(image_slots))
            return {"images": urls}

        if model in FLUX3_V2V_MODELS:
            direct_url = str(kwargs.get("video_url") or "").strip()
            if direct_url:
                if not direct_url.startswith(("http://", "https://")):
                    raise SeedanceAPIError(
                        "video_url must be an http(s) URL | video_url 必须是 http(s) 公网直链"
                    )
                progress_cb(1.0)
                return {"video_url": direct_url}
            input_video = kwargs.get("input_video")
            if input_video is None:
                raise SeedanceAPIError(
                    "input_video or video_url is required for FLUX 3 V2V | FLUX 3 视频编辑必须提供视频"
                )
            video_bytes, extension = video_to_bytes(input_video)
            url = upload_media(
                video_bytes,
                f"flux3_source.{extension}",
                {
                    "mp4": "video/mp4",
                    "avi": "video/x-msvideo",
                    "mov": "video/quicktime",
                    "mkv": "video/x-matroska",
                }.get(extension, "video/mp4"),
                config,
                logger_prefix=self._log_prefix,
            )
            progress_cb(1.0)
            return {"video_url": url}

        progress_cb(1.0)
        return {}

    def build_payload(self, kwargs, media):
        model = kwargs["model"]
        prompt = str(kwargs.get("prompt") or "").strip()
        validation = self.VALIDATE_INPUTS(
            model=model,
            prompt=prompt,
            seconds=kwargs.get("seconds"),
            resolution=kwargs.get("resolution"),
            ratio=kwargs.get("ratio"),
            audio_mode=kwargs.get("audio_mode"),
            safety_tolerance=kwargs.get("safety_tolerance"),
            video_url=kwargs.get("video_url"),
            draft_cache=kwargs.get("draft_cache"),
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        metadata: Dict[str, Any] = {
            "resolution": kwargs["resolution"],
            "ratio": kwargs["ratio"],
        }
        payload: Dict[str, Any] = {
            "model": model,
            "seconds": str(kwargs["seconds"]),
            "metadata": metadata,
        }

        if model in FLUX3_DRAFT_ENHANCE_MODELS:
            draft_cache = str(kwargs.get("draft_cache") or "").strip()
            if not draft_cache:
                raise SeedanceAPIError(
                    "draft_cache is required for FLUX 3 Draft Enhance | FLUX 3 草稿增强必须提供 draft_cache"
                )
            metadata["draft_cache"] = draft_cache
        else:
            if not prompt:
                raise SeedanceAPIError(
                    "prompt is required for FLUX 3 generation | FLUX 3 生成必须填写提示词"
                )
            payload["prompt"] = prompt

        if bool(kwargs.get("draft", False)) and model not in FLUX3_DRAFT_ENHANCE_MODELS:
            metadata["draft"] = True

        audio_mode = str(kwargs.get("audio_mode") or "api_default")
        if audio_mode == "enabled":
            metadata["generate_audio"] = True
        elif audio_mode == "disabled":
            metadata["generate_audio"] = False

        safety_tolerance = str(kwargs.get("safety_tolerance") or "api_default")
        if safety_tolerance != "api_default":
            metadata["safety_tolerance"] = int(safety_tolerance)

        if model in FLUX3_I2V_MODELS:
            images = list(media.get("images") or [])
            if not images:
                raise SeedanceAPIError(
                    "image1 is required for FLUX 3 I2V | FLUX 3 图生视频必须连接 image1"
                )
            payload["images"] = images[:MAX_FLUX3_IMAGES]
        elif model in FLUX3_V2V_MODELS:
            video_url = str(media.get("video_url") or "").strip()
            if not video_url:
                raise SeedanceAPIError(
                    "input_video or video_url is required for FLUX 3 V2V | FLUX 3 视频编辑必须提供视频"
                )
            metadata["video_url"] = video_url
        return payload

    def _make_error_result(self, error_msg: str) -> Dict:
        video = make_error_video(error_msg)
        response_str = json.dumps({"error": error_msg}, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": ["", "", response_str]},
            "result": (video, "", "", "", response_str),
        }

    def _make_success_result(
        self,
        video,
        video_url: str,
        task_id: str,
        final_response: Dict[str, Any],
    ) -> Dict:
        metadata = final_response.get("metadata")
        draft_cache = ""
        if isinstance(metadata, dict) and metadata.get("draft_cache"):
            draft_cache = str(metadata["draft_cache"])
        response_str = json.dumps(final_response, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": [video_url, draft_cache, response_str]},
            "result": (video, video_url, draft_cache, task_id, response_str),
        }


# ---------------------------------------------------------------------------
# MiniMax H3 OW video
# ---------------------------------------------------------------------------

class MinimaxH3OWVideo(SeedanceVideoNodeBase):
    """MiniMax H3 OW t2v/i2v/r2v via /v1/videos."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": (MINIMAX_H3_OW_MODELS, {
                    "default": MINIMAX_H3_OW_T2V_MODEL,
                    "tooltip": (
                        "MiniMax H3 OW task type: text-to-video, image-to-video, "
                        "or reference-image-to-video. | MiniMax H3 OW 支持文生视频、"
                        "图生视频和参考图生视频。"
                    ),
                }),
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": (
                        "Required for T2V and R2V; optional for I2V. | "
                        "T2V 与 R2V 必填，I2V 可选。"
                    ),
                }),
                "seconds": (MINIMAX_H3_OW_SECONDS, {
                    "default": "5",
                    "tooltip": "MiniMax H3 OW supports 5, 10, or 15 seconds. | 支持 5、10 或 15 秒。",
                }),
                "resolution": (MINIMAX_H3_OW_RESOLUTIONS, {
                    "default": "480p",
                    "tooltip": "MiniMax H3 OW supports 480p or 720p. | 支持 480p 或 720p。",
                }),
                "ratio": (MINIMAX_H3_OW_RATIOS, {
                    "default": "16:9",
                    "tooltip": "Documented MiniMax H3 OW output aspect ratio. | 文档支持的输出画幅。",
                }),
            },
            "optional": {
                "image1": ("IMAGE", {
                    "tooltip": (
                        "Required for I2V and R2V; ignored by T2V. | "
                        "I2V 与 R2V 必须连接，T2V 不使用。"
                    ),
                }),
                "api_config": ("SEEDANCE_CONFIG", {
                    "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
                }),
                "skip_error": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "On failure return a placeholder error video instead of stopping the workflow. | 失败时输出占位错误视频。",
                }),
            },
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        model=None,
        prompt=None,
        seconds=None,
        resolution=None,
        ratio=None,
        image1=None,
        strict=False,
        **kwargs,
    ):
        if model not in (None, *MINIMAX_H3_OW_MODELS):
            return f"unsupported MiniMax H3 OW model: {model}"
        if seconds is not None and str(seconds) not in MINIMAX_H3_OW_SECONDS:
            return "MiniMax H3 OW seconds must be 5, 10, or 15 | 时长必须为 5、10 或 15 秒"
        if resolution is not None and resolution not in MINIMAX_H3_OW_RESOLUTIONS:
            return "MiniMax H3 OW resolution must be 480p or 720p | 分辨率必须为 480p 或 720p"
        if ratio is not None and ratio not in MINIMAX_H3_OW_RATIOS:
            return f"unsupported MiniMax H3 OW ratio: {ratio}"
        prompt_text = str(prompt or "").strip()
        if len(prompt_text) > PROMPT_MAX_LENGTH:
            return f"prompt exceeds {PROMPT_MAX_LENGTH} characters ({len(prompt_text)})"
        if (
            strict
            and model in (MINIMAX_H3_OW_T2V_MODEL, MINIMAX_H3_OW_R2V_MODEL)
            and not prompt_text
        ):
            return "prompt is required for MiniMax H3 OW T2V and R2V | 文生与参考生视频必须填写提示词"
        if strict and model in (MINIMAX_H3_OW_I2V_MODEL, MINIMAX_H3_OW_R2V_MODEL) and image1 is None:
            return "image1 is required for MiniMax H3 OW I2V and R2V | 图生与参考生视频必须连接 image1"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Minimax_H3_OW_video"

    def collect_media(self, kwargs, config, progress_cb):
        model = kwargs.get("model")
        if model == MINIMAX_H3_OW_T2V_MODEL:
            progress_cb(1.0)
            return {}

        image = kwargs.get("image1")
        if image is None:
            raise SeedanceAPIError(
                "image1 is required for MiniMax H3 OW I2V and R2V | "
                "MiniMax H3 OW 图生与参考生视频必须连接 image1"
            )
        image_url = upload_media(
            image_to_png_bytes(image),
            "minimax_h3_ow_reference.png",
            "image/png",
            config,
            logger_prefix=self._log_prefix,
        )
        progress_cb(1.0)
        return {"images": [image_url]}

    def build_payload(self, kwargs, media):
        model = kwargs["model"]
        prompt = str(kwargs.get("prompt") or "").strip()
        validation = self.VALIDATE_INPUTS(
            model=model,
            prompt=prompt,
            seconds=kwargs.get("seconds"),
            resolution=kwargs.get("resolution"),
            ratio=kwargs.get("ratio"),
            image1=kwargs.get("image1"),
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        payload: Dict[str, Any] = {
            "model": model,
            "seconds": str(kwargs["seconds"]),
            "metadata": {
                "resolution": kwargs["resolution"],
                "ratio": kwargs["ratio"],
            },
        }
        if prompt:
            payload["prompt"] = prompt
        if model != MINIMAX_H3_OW_T2V_MODEL:
            images = media.get("images") or []
            if not images:
                raise SeedanceAPIError(
                    "image1 is required for MiniMax H3 OW I2V and R2V | "
                    "MiniMax H3 OW 图生与参考生视频必须连接 image1"
                )
            payload["images"] = images[:1]
        return payload


# ---------------------------------------------------------------------------
# MiniMax H3 OW Fast video
# ---------------------------------------------------------------------------

class MinimaxH3OWFastVideo(SeedanceVideoNodeBase):
    """MiniMax H3 OW Fast t2v/image/audio-driven video via /v1/videos."""

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {}
        for index in range(1, MAX_MINIMAX_H3_OW_FAST_IMAGES + 1):
            optional[f"image{index}"] = ("IMAGE", {
                "tooltip": (
                    f"Fast reference image {index}. I2V uses only image1; R2V accepts "
                    f"1 to 9 images. | Fast 参考图 {index}；I2V 仅使用 image1，R2V 支持 1 到 9 张图。"
                ),
            })
        optional["api_config"] = ("SEEDANCE_CONFIG", {
            "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
        })
        optional["audio"] = ("AUDIO", {
            "tooltip": (
                "Required only for FL2VA/REF2VA Audio Drive Fast; exactly one audio is uploaded. | "
                "仅 FL2VA/REF2VA 音频驱动 Fast 必填，上传且只使用一段音频。"
            ),
        })
        optional["skip_error"] = ("BOOLEAN", {
            "default": False,
            "tooltip": "On failure return a placeholder error video instead of stopping the workflow. | 失败时输出占位错误视频。",
        })

        return {
            "required": {
                "model": (MINIMAX_H3_OW_FAST_MODELS, {
                    "default": MINIMAX_H3_OW_FAST_I2V_MODEL,
                    "tooltip": (
                        "MiniMax H3 OW Fast text, image, multi-image reference, or audio-driven video. | "
                        "MiniMax H3 OW Fast 支持文生、图生、多图参考和音频驱动视频。"
                    ),
                }),
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": (
                        "Required for T2V/R2V Fast; optional for I2V and Audio Drive. | "
                        "T2V/R2V Fast 必填，I2V 与音频驱动可选。"
                    ),
                }),
                "seconds": (MINIMAX_H3_OW_SECONDS, {
                    "default": "5",
                    "tooltip": "MiniMax H3 OW Fast supports 5, 10, or 15 seconds. | 支持 5、10 或 15 秒。",
                }),
                "resolution": (MINIMAX_H3_OW_RESOLUTIONS, {
                    "default": "480p",
                    "tooltip": "MiniMax H3 OW Fast supports 480p or 720p. | 支持 480p 或 720p。",
                }),
                "ratio": (MINIMAX_H3_OW_RATIOS, {
                    "default": "16:9",
                    "tooltip": "Documented MiniMax H3 OW Fast output aspect ratio. | 文档支持的输出画幅。",
                }),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        model=None,
        prompt=None,
        seconds=None,
        resolution=None,
        ratio=None,
        strict=False,
        **kwargs,
    ):
        if model not in (None, *MINIMAX_H3_OW_FAST_MODELS):
            return f"unsupported MiniMax H3 OW Fast model: {model}"
        if seconds is not None and str(seconds) not in MINIMAX_H3_OW_SECONDS:
            return "MiniMax H3 OW Fast seconds must be 5, 10, or 15 | 时长必须为 5、10 或 15 秒"
        if resolution is not None and resolution not in MINIMAX_H3_OW_RESOLUTIONS:
            return "MiniMax H3 OW Fast resolution must be 480p or 720p | 分辨率必须为 480p 或 720p"
        if ratio is not None and ratio not in MINIMAX_H3_OW_RATIOS:
            return f"unsupported MiniMax H3 OW Fast ratio: {ratio}"

        prompt_text = str(prompt or "").strip()
        if len(prompt_text) > PROMPT_MAX_LENGTH:
            return f"prompt exceeds {PROMPT_MAX_LENGTH} characters ({len(prompt_text)})"
        if (
            strict
            and model in (MINIMAX_H3_OW_FAST_R2V_MODEL, MINIMAX_H3_OW_FAST_T2V_MODEL)
            and not prompt_text
        ):
            return "prompt is required for MiniMax H3 OW T2V/R2V Fast | T2V/R2V Fast 必须填写提示词"

        if strict:
            connected = [
                index
                for index in range(1, MAX_MINIMAX_H3_OW_FAST_IMAGES + 1)
                if kwargs.get(f"image{index}") is not None
            ]
            if model == MINIMAX_H3_OW_FAST_T2V_MODEL and connected:
                return "MiniMax H3 OW T2V Fast does not accept images | T2V Fast 不接受图片"
            if model != MINIMAX_H3_OW_FAST_T2V_MODEL and not connected:
                return "at least one image is required for MiniMax H3 OW Fast | Fast 视频至少需要 1 张图"
            if (
                model in (MINIMAX_H3_OW_FAST_I2V_MODEL, *MINIMAX_H3_OW_FAST_AUDIO_MODELS)
                and connected != [1]
            ):
                return "this MiniMax H3 OW Fast model requires exactly image1 | 当前 Fast 模型必须且只能连接 image1"
            audio = kwargs.get("audio")
            if model in MINIMAX_H3_OW_FAST_AUDIO_MODELS and audio is None:
                return "audio is required for MiniMax H3 OW Audio Drive Fast | 音频驱动 Fast 必须连接 audio"
            if model not in MINIMAX_H3_OW_FAST_AUDIO_MODELS and audio is not None:
                return "audio is only accepted by MiniMax H3 OW Audio Drive Fast | 仅音频驱动 Fast 接受 audio"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Minimax_H3_OW_fast_video"

    def _connected_images(self, kwargs):
        slots = [
            (index, kwargs.get(f"image{index}"))
            for index in range(1, MAX_MINIMAX_H3_OW_FAST_IMAGES + 1)
            if kwargs.get(f"image{index}") is not None
        ]
        connected = [index for index, _ in slots]
        if connected and connected != list(range(1, len(connected) + 1)):
            print(
                f"[{self._log_prefix}] WARNING: image slots {connected} have gaps; "
                f"they will be compacted to images order 1..{len(connected)}."
            )
        return slots

    def collect_media(self, kwargs, config, progress_cb):
        model = kwargs.get("model")
        if model == MINIMAX_H3_OW_FAST_T2V_MODEL:
            progress_cb(1.0)
            return {}

        image_slots = self._connected_images(kwargs)
        if not image_slots:
            raise SeedanceAPIError(
                "at least one image is required for MiniMax H3 OW Fast | Fast 视频至少需要 1 张图"
            )
        if (
            model in (MINIMAX_H3_OW_FAST_I2V_MODEL, *MINIMAX_H3_OW_FAST_AUDIO_MODELS)
            and [i for i, _ in image_slots] != [1]
        ):
            raise SeedanceAPIError(
                "this MiniMax H3 OW Fast model requires exactly image1 | 当前 Fast 模型必须且只能连接 image1"
            )

        image_urls = []
        upload_count = len(image_slots) + (1 if model in MINIMAX_H3_OW_FAST_AUDIO_MODELS else 0)
        for completed, (slot, image) in enumerate(image_slots, start=1):
            image_urls.append(upload_media(
                image_to_png_bytes(image),
                f"minimax_h3_ow_fast_reference_{slot}.png",
                "image/png",
                config,
                logger_prefix=self._log_prefix,
            ))
            progress_cb(completed / upload_count)

        media = {"images": image_urls}
        if model in MINIMAX_H3_OW_FAST_AUDIO_MODELS:
            audio = kwargs.get("audio")
            if audio is None:
                raise SeedanceAPIError(
                    "audio is required for MiniMax H3 OW Audio Drive Fast | 音频驱动 Fast 必须连接 audio"
                )
            media["audio_urls"] = [upload_media(
                audio_to_wav_bytes(audio),
                "minimax_h3_ow_fast_audio_drive.wav",
                "audio/wav",
                config,
                logger_prefix=self._log_prefix,
            )]
            progress_cb(1.0)
        return media

    def build_payload(self, kwargs, media):
        model = kwargs["model"]
        prompt = str(kwargs.get("prompt") or "").strip()
        validation_kwargs = {
            key: kwargs.get(key)
            for key in (f"image{index}" for index in range(1, MAX_MINIMAX_H3_OW_FAST_IMAGES + 1))
        }
        validation = self.VALIDATE_INPUTS(
            model=model,
            prompt=prompt,
            seconds=kwargs.get("seconds"),
            resolution=kwargs.get("resolution"),
            ratio=kwargs.get("ratio"),
            audio=kwargs.get("audio"),
            strict=True,
            **validation_kwargs,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        payload: Dict[str, Any] = {
            "model": model,
            "seconds": str(kwargs["seconds"]),
            "metadata": {
                "resolution": kwargs["resolution"],
                "ratio": kwargs["ratio"],
            },
        }
        if prompt:
            payload["prompt"] = prompt
        if model != MINIMAX_H3_OW_FAST_T2V_MODEL:
            images = list(media.get("images") or [])
            expected_max = (
                1
                if model in (MINIMAX_H3_OW_FAST_I2V_MODEL, *MINIMAX_H3_OW_FAST_AUDIO_MODELS)
                else MAX_MINIMAX_H3_OW_FAST_IMAGES
            )
            if not 1 <= len(images) <= expected_max:
                raise SeedanceAPIError(
                    "invalid MiniMax H3 OW Fast image count | MiniMax H3 OW Fast 图片数量无效"
                )
            payload["images"] = images
        if model in MINIMAX_H3_OW_FAST_AUDIO_MODELS:
            audio_urls = list(media.get("audio_urls") or [])
            if len(audio_urls) != 1:
                raise SeedanceAPIError(
                    "exactly one audio URL is required for MiniMax H3 OW Audio Drive Fast | "
                    "音频驱动 Fast 必须且只能提交一个音频 URL"
                )
            payload["metadata"]["audio_urls"] = audio_urls
        return payload


# ---------------------------------------------------------------------------
# Vidu Q3 video
# ---------------------------------------------------------------------------

class ViduQ3Video(SeedanceVideoNodeBase):
    """Vidu Q3 t2v/i2v/start-end/r2v via /v1/videos."""

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {}
        for i in range(1, MAX_VIDU_REFERENCE_IMAGES + 1):
            optional[f"image{i}"] = ("IMAGE", {
                "tooltip": (
                    f"Optional Vidu image {i}. i2v uses image1; start-end uses image1+image2; "
                    f"r2v uses connected images in compacted order. | 可选 Vidu 图片 {i}；"
                    "i2v 用 image1；首尾帧用 image1+image2；r2v 按已连接图片顺序提交。"
                ),
            })
        optional["api_config"] = ("SEEDANCE_CONFIG", {
            "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
        })
        optional["skip_error"] = ("BOOLEAN", {
            "default": False,
            "tooltip": "On failure return a placeholder error video instead of stopping the workflow. | 失败时输出占位错误视频。",
        })

        return {
            "required": {
                "model": (VIDU_VIDEO_MODELS, {
                    "default": "vidu-q3-turbo-t2v",
                    "tooltip": (
                        "Vidu Q3 task type. t2v uses prompt; i2v uses image1; "
                        "start-end uses image1+image2; r2v uses up to 9 images. | "
                        "Vidu Q3 任务类型：文生、图生、首尾帧、参考生视频。"
                    ),
                }),
                "prompt": _prompt_input(required=False),
                "seconds": (VIDU_SECONDS, {
                    "default": "4",
                    "tooltip": "Video duration in seconds, submitted as a string. | 视频时长，按字符串提交。",
                }),
                "ratio": (RATIOS, {
                    "default": "16:9",
                    "tooltip": "Aspect ratio forwarded as metadata.ratio for Vidu aspectRatio mapping. | 画幅会通过 metadata.ratio 映射给 Vidu aspectRatio。",
                }),
                "resolution": (VIDU_RESOLUTIONS, {
                    "default": "default",
                    "tooltip": "Optional metadata.resolution; default leaves the API default. | 可选 metadata.resolution；default 使用 API 默认值。",
                }),
                "seed": ("INT", {
                    "default": -1,
                    "min": -1,
                    "max": 2147483647,
                    "step": 1,
                    "tooltip": "-1 = random seed; non-negative values are forwarded to metadata.seed. | -1 表示随机种子，非负整数透传到 metadata.seed。",
                }),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        model=None,
        prompt=None,
        seconds=None,
        ratio=None,
        resolution=None,
        seed=None,
        strict=False,
        **kwargs,
    ):
        if model not in (None, *VIDU_VIDEO_MODELS):
            return f"unsupported Vidu Q3 model: {model}"
        if seconds is not None and str(seconds) not in VIDU_SECONDS:
            return "Vidu Q3 seconds must be 4-15 | Vidu Q3 时长必须是 4-15 秒"
        if ratio is not None and ratio not in RATIOS:
            return f"unsupported ratio: {ratio}"
        if resolution is not None and resolution not in VIDU_RESOLUTIONS:
            return "Vidu Q3 resolution must be default, 720p, or 1080p | Vidu Q3 分辨率只能是 default、720p 或 1080p"
        if prompt is not None and len(str(prompt)) > PROMPT_MAX_LENGTH:
            return f"prompt exceeds {PROMPT_MAX_LENGTH} characters ({len(str(prompt))})"
        if strict and model in VIDU_T2V_MODELS and not str(prompt or "").strip():
            return "prompt is required for Vidu text-to-video | Vidu 文生视频必须填写提示词"
        if seed is not None:
            try:
                seed_value = int(seed)
            except (TypeError, ValueError):
                return "seed must be an integer | seed 必须是整数"
            if not -1 <= seed_value <= 2147483647:
                return "seed must be -1 to 2147483647 | seed 必须在 -1 到 2147483647 之间"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Vidu_Q3_video"

    def _connected_images(self, kwargs: Dict[str, Any]) -> List[Tuple[int, Any]]:
        slots = [
            (i, kwargs.get(f"image{i}"))
            for i in range(1, MAX_VIDU_REFERENCE_IMAGES + 1)
            if kwargs.get(f"image{i}") is not None
        ]
        connected = [i for i, _ in slots]
        if connected and connected != list(range(1, len(connected) + 1)):
            print(
                f"[{self._log_prefix}] WARNING: Vidu image slots {connected} have gaps; "
                f"they will be compacted to imageUrls order 1..{len(connected)}."
            )
        return slots

    def _required_image_slots(self, kwargs: Dict[str, Any]) -> Tuple[List[Tuple[int, Any]], str]:
        model = kwargs.get("model")
        connected = self._connected_images(kwargs)
        by_slot = {slot: image for slot, image in connected}

        if model in VIDU_T2V_MODELS:
            return [], ""
        if model in VIDU_I2V_MODELS:
            return ([(1, by_slot[1])] if 1 in by_slot else []), (
                "image1 is required for Vidu image-to-video | Vidu 图生视频必须连接 image1"
            )
        if model in VIDU_START_END_MODELS:
            slots = [(slot, by_slot[slot]) for slot in (1, 2) if slot in by_slot]
            return slots, "image1 and image2 are required for Vidu start-end | Vidu 首尾帧必须连接 image1 和 image2"
        if model in VIDU_R2V_MODELS:
            return connected[:MAX_VIDU_REFERENCE_IMAGES], (
                "at least one image is required for Vidu reference-to-video | Vidu 参考生视频至少需要 1 张图"
            )
        return [], f"unsupported Vidu Q3 model: {model}"

    def collect_media(self, kwargs, config, progress_cb):
        image_slots, required_message = self._required_image_slots(kwargs)
        model = kwargs.get("model")
        if model in VIDU_T2V_MODELS:
            progress_cb(1.0)
            return {}
        if model in VIDU_START_END_MODELS and len(image_slots) != 2:
            raise SeedanceAPIError(required_message)
        if model not in VIDU_T2V_MODELS and not image_slots:
            raise SeedanceAPIError(required_message)

        urls = []
        for done, (slot, image) in enumerate(image_slots, start=1):
            url = upload_media(
                image_to_png_bytes(image),
                f"vidu_q3_reference_{slot}.png",
                "image/png",
                config,
                logger_prefix=self._log_prefix,
            )
            urls.append(url)
            progress_cb(done / len(image_slots))
        return {"images": urls}

    def build_payload(self, kwargs, media):
        model = kwargs["model"]
        prompt = str(kwargs.get("prompt") or "").strip()
        validation = self.VALIDATE_INPUTS(
            model=model,
            prompt=prompt,
            seconds=kwargs.get("seconds"),
            ratio=kwargs.get("ratio"),
            resolution=kwargs.get("resolution"),
            seed=kwargs.get("seed"),
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        metadata: Dict[str, Any] = {}
        ratio = str(kwargs.get("ratio") or "").strip()
        if ratio and ratio != "adaptive":
            metadata["ratio"] = ratio
        resolution = str(kwargs.get("resolution") or "").strip()
        if resolution and resolution != "default":
            metadata["resolution"] = resolution
        seed = kwargs.get("seed", -1)
        if seed is not None and int(seed) >= 0:
            metadata["seed"] = int(seed)

        payload: Dict[str, Any] = {
            "model": model,
            "seconds": str(kwargs["seconds"]),
            "metadata": metadata,
        }
        if prompt:
            payload["prompt"] = prompt

        images = media.get("images") or []
        if model in VIDU_I2V_MODELS:
            if not images:
                raise SeedanceAPIError("image1 is required for Vidu image-to-video | Vidu 图生视频必须连接 image1")
            payload["images"] = images[:1]
        elif model in VIDU_START_END_MODELS:
            if len(images) < 2:
                raise SeedanceAPIError("image1 and image2 are required for Vidu start-end | Vidu 首尾帧必须连接 image1 和 image2")
            payload["images"] = images[:2]
        elif model in VIDU_R2V_MODELS:
            if not images:
                raise SeedanceAPIError("at least one image is required for Vidu reference-to-video | Vidu 参考生视频至少需要 1 张图")
            payload["images"] = images[:MAX_VIDU_REFERENCE_IMAGES]
        return payload


class ViduQ4PreviewVideo(SeedanceVideoNodeBase):
    """Vidu Q4 domestic/global I2V and image/audio reference generation."""

    @classmethod
    def INPUT_TYPES(cls):
        optional = {
            f"image{i}": ("IMAGE", {"tooltip": f"Reference {i}/15 | 参考图 {i}/15"})
            for i in range(1, MAX_VIDU_Q4_IMAGES + 1)
        }
        optional.update({
            f"audio{i}": ("AUDIO", {
                "tooltip": f"R2V audio {i}/3; encoded as MP3 | 参考音频 {i}/3，自动转为 MP3",
            }) for i in range(1, MAX_VIDU_Q4_AUDIOS + 1)
        })
        optional["api_config"] = ("SEEDANCE_CONFIG", {})
        optional["skip_error"] = ("BOOLEAN", {"default": False})
        return {
            "required": {
                "model": (VIDU_Q4_MODELS, {"default": VIDU_Q4_MODELS[0]}),
                "prompt": ("STRING", {
                    "multiline": True, "default": "",
                    "tooltip": "Required for R2V; optional for I2V | 参考生视频必填，图生视频可留空",
                }),
                "seconds": (VIDU_Q4_SECONDS, {"default": "5"}),
                "resolution": (VIDU_Q4_RESOLUTIONS, {"default": "720p"}),
                "ratio": (VIDU_Q4_RATIOS, {"default": "16:9", "tooltip": "R2V only | 仅参考生视频生效"}),
                "generate_audio": ("BOOLEAN", {"default": True}),
                "is_rec": ("BOOLEAN", {"default": True}),
                "watermark": ("BOOLEAN", {"default": False}),
                **{
                    f"audio_url{i}": ("STRING", {
                        "default": "", "tooltip": "Public MP3 URL or connect audio | MP3 直链或连接音频",
                    }) for i in range(1, MAX_VIDU_Q4_AUDIOS + 1)
                },
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(cls, model=None, prompt=None, seconds=None, resolution=None,
                        ratio=None, strict=False, **kwargs):
        if model not in (None, *VIDU_Q4_MODELS):
            return "unsupported Vidu Q4 model | 不支持的 Vidu Q4 模型"
        if seconds is not None and str(seconds) not in VIDU_Q4_SECONDS:
            return "Vidu Q4 seconds must be 3-16 | 时长必须为 3-16 秒"
        if resolution is not None and resolution not in VIDU_Q4_RESOLUTIONS:
            return "unsupported Vidu Q4 resolution | 不支持的分辨率"
        reference_mode = str(model or "").endswith("-r2v")
        if reference_mode and ratio not in (None, *VIDU_Q4_RATIOS):
            return "unsupported Vidu Q4 reference ratio | 不支持的参考视频画幅"
        if strict and reference_mode and not str(prompt or "").strip():
            return "prompt is required for Vidu Q4 R2V | 参考生视频必须填写提示词"
        if reference_mode:
            for index in range(1, MAX_VIDU_Q4_AUDIOS + 1):
                url = str(kwargs.get(f"audio_url{index}") or "").strip()
                if url:
                    parsed = urlparse(url)
                    if parsed.scheme not in ("http", "https") or not parsed.netloc:
                        return "audio URL must use HTTP(S) | 音频直链必须为 HTTP(S)"
                if strict and url and kwargs.get(f"audio{index}") is not None:
                    return f"audio{index} accepts one local input or URL | 音频每路只能选择一个来源"
        return True

    @property
    def _log_prefix(self):
        return "Vidu_Q4_preview"

    def collect_media(self, kwargs, config, progress_cb):
        validation = self.VALIDATE_INPUTS(**kwargs, strict=True)
        if validation is not True:
            raise SeedanceAPIError(validation)
        reference_mode = kwargs["model"].endswith("-r2v")
        image_slots = [
            (index, kwargs[f"image{index}"])
            for index in range(1, MAX_VIDU_Q4_IMAGES + 1)
            if kwargs.get(f"image{index}") is not None
        ]
        if not reference_mode:
            if kwargs.get("image1") is None:
                raise SeedanceAPIError("Vidu Q4 I2V requires image1 | 图生视频必须连接 image1")
            if len(image_slots) != 1:
                raise SeedanceAPIError("Vidu Q4 I2V accepts exactly one image | 图生视频仅支持一张图")
        elif not image_slots:
            raise SeedanceAPIError("Vidu Q4 R2V requires 1-15 images | 参考生视频需要 1-15 张图")
        for _, image in image_slots:
            if len(getattr(image, "shape", ())) != 4 or int(image.shape[0]) != 1:
                raise SeedanceAPIError("each Vidu Q4 image input requires one image | 每路只能连接一张图")
        audio_slots = []
        if reference_mode:
            for index in range(1, MAX_VIDU_Q4_AUDIOS + 1):
                audio = kwargs.get(f"audio{index}")
                url = str(kwargs.get(f"audio_url{index}") or "").strip()
                if audio is not None:
                    waveform = audio.get("waveform") if isinstance(audio, dict) else None
                    shape = getattr(waveform, "shape", ())
                    if not shape or (len(shape) == 3 and int(shape[0]) != 1):
                        raise SeedanceAPIError("each audio input requires one AUDIO | 每路只能连接一段音频")
                if audio is not None or url:
                    audio_slots.append((index, audio, url))
        total = len(image_slots) + len(audio_slots)
        image_urls, audio_urls = [], []
        for index, image in image_slots:
            image_urls.append(upload_media(
                image_to_png_bytes(image), f"vidu_q4_image_{index}.png", "image/png",
                config, logger_prefix=self._log_prefix,
            ))
            progress_cb(len(image_urls) / total)
        for index, audio, url in audio_slots:
            if audio is not None:
                url = upload_media(
                    audio_to_mp3_bytes(audio), f"vidu_q4_audio_{index}.mp3", "audio/mpeg",
                    config, logger_prefix=self._log_prefix,
                )
            audio_urls.append(url)
            progress_cb((len(image_urls) + len(audio_urls)) / total)
        return {"images": image_urls, "audio_urls": audio_urls}

    def build_payload(self, kwargs, media):
        validation = self.VALIDATE_INPUTS(**kwargs, strict=True)
        if validation is not True:
            raise SeedanceAPIError(validation)
        reference_mode = kwargs["model"].endswith("-r2v")
        images = media.get("images") or []
        if not (1 <= len(images) <= MAX_VIDU_Q4_IMAGES if reference_mode else len(images) == 1):
            raise SeedanceAPIError("invalid Vidu Q4 image count | Vidu Q4 图片数量不正确")
        metadata = {
            "resolution": kwargs["resolution"],
            "generate_audio": bool(kwargs.get("generate_audio", True)),
            "is_rec": bool(kwargs.get("is_rec", True)),
            "watermark": bool(kwargs.get("watermark", False)),
        }
        if reference_mode:
            metadata["ratio"] = kwargs.get("ratio", "16:9")
            audio_urls = media.get("audio_urls") or []
            if len(audio_urls) > MAX_VIDU_Q4_AUDIOS:
                raise SeedanceAPIError("Vidu Q4 supports at most 3 audios | 最多支持三段音频")
            if audio_urls:
                metadata["audio_urls"] = audio_urls
        payload = {"model": kwargs["model"], "images": images,
                   "seconds": str(kwargs["seconds"]), "metadata": metadata}
        prompt = str(kwargs.get("prompt") or "").strip()
        if prompt:
            payload["prompt"] = prompt
        return payload

    def _execute_inner(self, **kwargs):
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        media = self.collect_media(
            kwargs, config, lambda fraction: self._update_progress(pbar, fraction * 15),
        )
        self._update_progress(pbar, 15)
        task_id = submit_legacy_video_task(
            self.build_payload(kwargs, media), config, logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 20)
        final = poll_legacy_video_task(
            task_id, config,
            on_progress=lambda value: self._update_progress(pbar, 20 + value * .75),
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 95)
        result_url = extract_legacy_video_url(final)
        video = download_video(result_url, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 100)
        return self._make_success_result(video, result_url, task_id, final)


class ViduQ3ShortPlay(SeedanceVideoNodeBase):
    """Vidu Q3 short-play generation via /v1/videos."""

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {}
        for i in range(1, MAX_VIDU_SHORT_PLAY_ASSETS + 1):
            optional[f"asset_image{i}"] = ("IMAGE", {
                "tooltip": (
                    f"Optional short-play reference asset {i}. At least asset_image1 is required. | "
                    f"短剧参考资产图 {i}，至少需要 asset_image1。"
                ),
            })
        optional["api_config"] = ("SEEDANCE_CONFIG", {
            "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
        })
        optional["skip_error"] = ("BOOLEAN", {
            "default": False,
            "tooltip": "On failure return a placeholder error video instead of stopping the workflow. | 失败时输出占位错误视频。",
        })

        return {
            "required": {
                "model": (VIDU_SHORT_PLAY_MODELS, {
                    "default": "vidu-q3-drama-short-play",
                    "tooltip": "Vidu Q3 short-play model. | Vidu Q3 短剧成片模型。",
                }),
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": "Short-play script content; forwarded as prompt/scriptContent. | 短剧脚本内容，会作为 prompt/scriptContent 提交。",
                }),
                "script_name": ("STRING", {
                    "default": "Vidu short play",
                    "tooltip": "Forwarded as metadata.script_name for Vidu scriptName. | 透传为 metadata.script_name，对应 Vidu scriptName。",
                }),
                "resolution": (["1080p"], {
                    "default": "1080p",
                    "tooltip": "Required by Vidu Q3 short-play. | Vidu Q3 短剧成片要求 1080p。",
                }),
                "duration": (VIDU_SHORT_PLAY_DURATIONS, {
                    "default": "8",
                    "tooltip": "Short-play duration in seconds, 8-12. | 短剧成片时长，8-12 秒。",
                }),
                "aspect_ratio": (VIDU_SHORT_PLAY_ASPECT_RATIOS, {
                    "default": "9:16",
                    "tooltip": "Short-play aspect ratio. | 短剧成片画幅。",
                }),
                "style": ("STRING", {
                    "default": "realistic",
                    "tooltip": "Video style, up to 30 characters. | 视频风格，最多 30 字符。",
                }),
                "asset_type": (VIDU_SHORT_PLAY_ASSET_TYPES, {
                    "default": "character",
                    "tooltip": "Type used for all connected reference assets. | 所有连接参考资产使用的类型。",
                }),
                "asset_name_prefix": ("STRING", {
                    "default": "Asset",
                    "tooltip": "Asset names are built as '<prefix> 1', '<prefix> 2'. | 资产名称会生成为“前缀 1、前缀 2”。",
                }),
                "asset_description": ("STRING", {
                    "default": "Reference asset",
                    "tooltip": "Description used for all connected assets. | 所有连接资产使用的描述。",
                }),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        model=None,
        prompt=None,
        script_name=None,
        resolution=None,
        duration=None,
        aspect_ratio=None,
        style=None,
        asset_type=None,
        asset_name_prefix=None,
        asset_description=None,
        strict=False,
        **kwargs,
    ):
        if model not in (None, *VIDU_SHORT_PLAY_MODELS):
            return f"unsupported Vidu short-play model: {model}"
        prompt_text = str(prompt or "").strip()
        if strict and not prompt_text:
            return "prompt/script content is required for Vidu short-play | Vidu 短剧成片必须填写脚本内容"
        if len(prompt_text) > PROMPT_MAX_LENGTH:
            return f"prompt exceeds {PROMPT_MAX_LENGTH} characters ({len(prompt_text)})"
        script_name_text = str(script_name or "").strip()
        if strict and not script_name_text:
            return "script_name is required for Vidu short-play | Vidu 短剧成片必须填写 script_name"
        if len(script_name_text) > 20:
            return "script_name must be 20 characters or fewer | script_name 不能超过 20 字符"
        if resolution is not None and resolution != "1080p":
            return "Vidu short-play resolution must be 1080p | Vidu 短剧成片分辨率必须是 1080p"
        if duration is not None and str(duration) not in VIDU_SHORT_PLAY_DURATIONS:
            return "Vidu short-play duration must be 8-12 | Vidu 短剧成片时长必须是 8-12 秒"
        if aspect_ratio is not None and aspect_ratio not in VIDU_SHORT_PLAY_ASPECT_RATIOS:
            return "Vidu short-play aspect_ratio must be 9:16 or 16:9 | Vidu 短剧成片画幅必须是 9:16 或 16:9"
        if style is not None and len(str(style)) > 30:
            return "style must be 30 characters or fewer | style 不能超过 30 字符"
        if asset_type is not None and asset_type not in VIDU_SHORT_PLAY_ASSET_TYPES:
            return f"unsupported asset_type: {asset_type}"
        if asset_name_prefix is not None and not str(asset_name_prefix).strip():
            return "asset_name_prefix is required | asset_name_prefix 必须填写"
        if asset_description is not None and not str(asset_description).strip():
            return "asset_description is required | asset_description 必须填写"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Vidu_Q3_short_play"

    def _connected_asset_images(self, kwargs: Dict[str, Any]) -> List[Tuple[int, Any]]:
        slots = [
            (i, kwargs.get(f"asset_image{i}"))
            for i in range(1, MAX_VIDU_SHORT_PLAY_ASSETS + 1)
            if kwargs.get(f"asset_image{i}") is not None
        ]
        connected = [i for i, _ in slots]
        if connected and connected != list(range(1, len(connected) + 1)):
            print(
                f"[{self._log_prefix}] WARNING: short-play asset slots {connected} have gaps; "
                f"they will be compacted to assets order 1..{len(connected)}."
            )
        return slots

    def collect_media(self, kwargs, config, progress_cb):
        asset_slots = self._connected_asset_images(kwargs)
        if not asset_slots:
            raise SeedanceAPIError(
                "asset_image1 is required for Vidu short-play | Vidu 短剧成片至少需要 asset_image1"
            )

        urls = []
        for done, (slot, image) in enumerate(asset_slots, start=1):
            url = upload_media(
                image_to_png_bytes(image),
                f"vidu_short_play_asset_{slot}.png",
                "image/png",
                config,
                logger_prefix=self._log_prefix,
            )
            urls.append(url)
            progress_cb(done / len(asset_slots))
        return {"asset_urls": urls}

    def build_payload(self, kwargs, media):
        prompt = str(kwargs.get("prompt") or "").strip()
        script_name = str(kwargs.get("script_name") or "").strip()
        validation = self.VALIDATE_INPUTS(
            model=kwargs.get("model"),
            prompt=prompt,
            script_name=script_name,
            resolution=kwargs.get("resolution"),
            duration=kwargs.get("duration"),
            aspect_ratio=kwargs.get("aspect_ratio"),
            style=kwargs.get("style"),
            asset_type=kwargs.get("asset_type"),
            asset_name_prefix=kwargs.get("asset_name_prefix"),
            asset_description=kwargs.get("asset_description"),
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)
        asset_urls = media.get("asset_urls") or []
        if not asset_urls:
            raise SeedanceAPIError(
                "at least one uploaded asset is required for Vidu short-play | Vidu 短剧成片至少需要 1 个参考资产"
            )

        asset_type = kwargs.get("asset_type") or "character"
        asset_prefix = str(kwargs.get("asset_name_prefix") or "Asset").strip()
        asset_description = str(kwargs.get("asset_description") or "Reference asset").strip()
        assets = [
            {
                "id": str(i),
                "type": asset_type,
                "name": f"{asset_prefix} {i}",
                "image_uri": url,
                "description": asset_description,
            }
            for i, url in enumerate(asset_urls[:MAX_VIDU_SHORT_PLAY_ASSETS], start=1)
        ]
        return {
            "model": kwargs["model"],
            "prompt": prompt,
            "metadata": {
                "script_name": script_name,
                "resolution": kwargs.get("resolution", "1080p"),
                "duration": int(kwargs.get("duration", "8")),
                "aspect_ratio": kwargs.get("aspect_ratio", "9:16"),
                "style": str(kwargs.get("style") or "realistic").strip(),
                "assets": assets,
            },
        }


# ---------------------------------------------------------------------------
# FlashVSR video upscaling
# ---------------------------------------------------------------------------

class FlashVSRVideoUpscale(SeedanceVideoNodeBase):
    """Upscale one 480P, 3-15 second video through the legacy video endpoint."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "video_url": ("STRING", {
                    "default": "",
                    "tooltip": (
                        "Optional public video URL. Leave empty when connecting "
                        "input_video. The source must be 480P and 3-15 seconds. | "
                        "可选公网视频直链；连接 input_video 时留空。源视频必须为 "
                        "480P，时长 3-15 秒。"
                    ),
                }),
            },
            "optional": {
                "input_video": ("VIDEO", {
                    "tooltip": (
                        "Local ComfyUI video to upload. Use exactly one local video or "
                        "one public URL. | 本地 ComfyUI 视频；本地视频和公网直链二选一。"
                    ),
                }),
                "api_config": ("SEEDANCE_CONFIG", {
                    "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
                }),
                "skip_error": ("BOOLEAN", {
                    "default": False,
                    "tooltip": (
                        "On failure return a placeholder error video instead of stopping "
                        "the workflow. | 失败时输出占位错误视频而不中断工作流。"
                    ),
                }),
            },
        }

    @classmethod
    def VALIDATE_INPUTS(cls, video_url=None, **kwargs):
        url_text = str(video_url or "").strip()
        if url_text and not url_text.startswith(("http://", "https://")):
            return "video_url must be an http(s) URL | video_url 必须是 http(s) URL"
        return True

    @property
    def _log_prefix(self) -> str:
        return FLASHVSR_VIDEO_UPSCALE_MODEL

    def collect_media(self, kwargs, config, progress_cb):
        video_url = str(kwargs.get("video_url") or "").strip()
        input_video = kwargs.get("input_video")
        if video_url and input_video is not None:
            raise SeedanceAPIError(
                "FlashVSR accepts exactly one source: input_video or video_url | "
                "FlashVSR 只能选择一个来源：input_video 或 video_url"
            )
        if video_url:
            progress_cb(1.0)
            return {"video_url": video_url}
        if input_video is None:
            raise SeedanceAPIError(
                "connect input_video or provide video_url for FlashVSR | "
                "FlashVSR 需要连接 input_video 或填写 video_url"
            )

        video_bytes, extension = video_to_bytes(input_video)
        video_mime = {
            "mp4": "video/mp4",
            "mov": "video/quicktime",
            "avi": "video/x-msvideo",
            "mkv": "video/x-matroska",
        }.get(extension, "video/mp4")
        url = upload_media(
            video_bytes,
            f"flashvsr_input.{extension}",
            video_mime,
            config,
            logger_prefix=self._log_prefix,
        )
        progress_cb(1.0)
        return {"video_url": url}

    def build_payload(self, kwargs, media):
        video_url = str(media.get("video_url") or "").strip()
        if not video_url:
            raise SeedanceAPIError(
                "metadata.video_url is required for FlashVSR | "
                "FlashVSR 必须提供 metadata.video_url"
            )
        return {
            "model": FLASHVSR_VIDEO_UPSCALE_MODEL,
            "metadata": {"video_url": video_url},
        }

    def _execute_inner(self, **kwargs):
        validation = self.VALIDATE_INPUTS(**kwargs)
        if validation is not True:
            raise SeedanceAPIError(validation)

        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)

        try:
            media = self.collect_media(
                kwargs,
                config,
                lambda fraction: self._update_progress(
                    pbar, fraction * self.PROGRESS_UPLOAD_END
                ),
            )
        except SeedanceAPIError:
            raise
        except Exception as error:
            raise RuntimeError(
                f"[{self._log_prefix}] Media upload failed: {error}"
            ) from error
        self._update_progress(pbar, self.PROGRESS_UPLOAD_END)

        payload = self.build_payload(kwargs, media)
        task_id = submit_legacy_video_task(
            payload,
            config,
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, self.PROGRESS_SUBMIT_END)

        poll_span = self.PROGRESS_POLL_END - self.PROGRESS_SUBMIT_END
        final_response = poll_legacy_video_task(
            task_id,
            config,
            on_progress=lambda progress: self._update_progress(
                pbar,
                self.PROGRESS_SUBMIT_END + progress / 100.0 * poll_span,
            ),
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, self.PROGRESS_POLL_END)

        result_url = extract_legacy_video_url(final_response)
        video = download_video(result_url, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 100)
        return self._make_success_result(
            video,
            result_url,
            task_id,
            final_response,
        )


# Preserve third-party imports and the existing ComfyUI workflow node type.
FashVSRVideoUpscale = FlashVSRVideoUpscale


# ---------------------------------------------------------------------------
# VOSR2 video upscaling
# ---------------------------------------------------------------------------

class AnimateMotionTransfer(SeedanceVideoNodeBase):
    """Transfer motion from one reference video to one character image."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image_url": ("STRING", {"default": "", "tooltip": "Character image URL; leave empty for input_image | 角色图片 URL；连接本地图时留空。"}),
                "video_url": ("STRING", {"default": "", "tooltip": "Motion video URL; leave empty for input_video | 动作视频 URL；连接本地视频时留空。"}),
                "resolution": (ANIMATE_MOTION_RESOLUTIONS, {"default": "720p"}),
                "ratio": (ANIMATE_MOTION_RATIOS, {"default": "adaptive"}),
                "custom_ratio": ("STRING", {"default": "16:9", "tooltip": "Used only with custom ratio, positive width:height | 仅自定义画幅时使用。"}),
                "frame_rate": ("INT", {"default": 30, "min": 1, "max": 999999, "step": 1}),
                "max_frames": ("INT", {"default": 0, "min": 0, "max": 999999, "step": 1,
                                      "tooltip": "0 uses API default; 1080p permits at most frame_rate x 10 | 0 使用接口默认值；1080p 最多 10 秒。"}),
                "skip_frames": ("INT", {"default": 0, "min": 0, "max": 999999, "step": 1}),
                "pose_method": (ANIMATE_MOTION_POSE_METHODS, {"default": "vitpose"}),
                "normal_mode": ("BOOLEAN", {"default": True}),
                "neck_correction": ("BOOLEAN", {"default": False}),
                "pose_strength": ("FLOAT", {"default": 1.0, "step": 0.01}),
                "camera_motion": ("BOOLEAN", {"default": False}),
                "camera_strength": ("FLOAT", {"default": 1.0, "step": 0.01}),
                "mask_mode": ("BOOLEAN", {"default": False}),
                "expression_strength": ("FLOAT", {"default": 0.8, "step": 0.01}),
                "chest_motion_strength": ("FLOAT", {"default": 0.2, "step": 0.01}),
            },
            "optional": {
                "input_image": ("IMAGE", {"tooltip": "One local character image | 一张本地角色图。"}),
                "input_video": ("VIDEO", {"tooltip": "One local motion reference video | 一条本地动作参考视频。"}),
                "api_config": ("SEEDANCE_CONFIG", {"tooltip": "Connect Seedance API Config or use SEEDANCE_API_KEY."}),
                "skip_error": ("BOOLEAN", {"default": False, "tooltip": "Return a placeholder on failure | 出错时输出占位视频。"}),
            },
        }

    @classmethod
    def VALIDATE_INPUTS(cls, image_url=None, video_url=None, resolution=None,
                        ratio=None, custom_ratio=None, frame_rate=None,
                        max_frames=None, skip_frames=None, pose_method=None,
                        strict=False, **kwargs):
        for label, value in (("image_url", image_url), ("video_url", video_url)):
            text = str(value or "").strip()
            if text and not text.startswith(("http://", "https://")):
                return f"{label} must be an http(s) URL"
        if resolution is not None and resolution not in ANIMATE_MOTION_RESOLUTIONS:
            return "unsupported Animate resolution"
        if ratio is not None and ratio not in ANIMATE_MOTION_RATIOS:
            return "unsupported Animate ratio"
        if ratio == "custom":
            parts = str(custom_ratio or "").strip().split(":")
            if len(parts) != 2 or any(not p.isdigit() or not 1 <= int(p) <= 999999 for p in parts):
                return "custom_ratio must be width:height with values 1..999999"
        if frame_rate is not None and not 1 <= int(frame_rate) <= 999999:
            return "frame_rate must be 1..999999"
        if max_frames is not None and not 0 <= int(max_frames) <= 999999:
            return "max_frames must be 0 (default) or 1..999999"
        if skip_frames is not None and not 0 <= int(skip_frames) <= 999999:
            return "skip_frames must be 0..999999"
        if resolution == "1080p" and max_frames and frame_rate and int(max_frames) > int(frame_rate) * 10:
            return "1080p max_frames cannot exceed frame_rate x 10"
        if pose_method is not None and pose_method not in ANIMATE_MOTION_POSE_METHODS:
            return "unsupported Animate pose_method"
        for key in ("pose_strength", "camera_strength", "expression_strength", "chest_motion_strength"):
            if kwargs.get(key) is not None and not math.isfinite(float(kwargs[key])):
                return f"{key} must be finite"
        if strict:
            if bool(str(image_url or "").strip()) == (kwargs.get("input_image") is not None):
                return "provide exactly one character image: image_url or input_image"
            if bool(str(video_url or "").strip()) == (kwargs.get("input_video") is not None):
                return "provide exactly one motion video: video_url or input_video"
            image = kwargs.get("input_image")
            if image is not None and (len(getattr(image, "shape", ())) != 4 or int(image.shape[0]) != 1):
                return "input_image must contain exactly one image, not a batch"
        return True

    @property
    def _log_prefix(self):
        return ANIMATE_MOTION_TRANSFER_MODEL

    def collect_media(self, kwargs, config, progress_cb):
        image_url = str(kwargs.get("image_url") or "").strip()
        video_url = str(kwargs.get("video_url") or "").strip()
        if not image_url:
            image_url = upload_media(
                image_to_png_bytes(kwargs["input_image"]), "animate_character.png", "image/png",
                config, logger_prefix=self._log_prefix,
            )
        progress_cb(.5)
        if not video_url:
            data, extension = video_to_bytes(kwargs["input_video"])
            mime = {"mp4": "video/mp4", "mov": "video/quicktime", "avi": "video/x-msvideo", "mkv": "video/x-matroska"}.get(extension, "video/mp4")
            video_url = upload_media(data, f"animate_motion.{extension}", mime,
                                     config, logger_prefix=self._log_prefix)
        progress_cb(1.0)
        return {"image_url": image_url, "video_url": video_url}

    def build_payload(self, kwargs, media):
        ratio = kwargs["custom_ratio"].strip() if kwargs["ratio"] == "custom" else kwargs["ratio"]
        metadata = {
            "video_url": [media["video_url"]],
            "resolution": kwargs["resolution"],
            "ratio": ratio,
            "frame_rate": int(kwargs["frame_rate"]),
            "pose_method": kwargs["pose_method"],
        }
        defaults = {
            "max_frames": 0, "skip_frames": 0, "normal_mode": True,
            "neck_correction": False, "pose_strength": 1.0,
            "camera_motion": False, "camera_strength": 1.0,
            "mask_mode": False, "expression_strength": 0.8,
            "chest_motion_strength": 0.2,
        }
        for key, default in defaults.items():
            value = kwargs[key]
            if value != default:
                metadata[key] = value
        return {"model": ANIMATE_MOTION_TRANSFER_MODEL,
                "images": [media["image_url"]], "metadata": metadata}

    def _execute_inner(self, **kwargs):
        validation = self.VALIDATE_INPUTS(**kwargs, strict=True)
        if validation is not True:
            raise SeedanceAPIError(validation)
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        media = self.collect_media(
            kwargs, config,
            lambda fraction: pbar.update_absolute(int(fraction * 15), 100) if pbar else None,
        )
        task_id = submit_legacy_video_task(
            self.build_payload(kwargs, media), config, logger_prefix=self._log_prefix,
        )
        final = poll_legacy_video_task(
            task_id, config,
            on_progress=(lambda value: pbar.update_absolute(20 + int(value * .75), 100)) if pbar else None,
            logger_prefix=self._log_prefix,
        )
        result_url = extract_legacy_video_url(final)
        video = download_video(result_url, logger_prefix=self._log_prefix)
        if pbar:
            pbar.update_absolute(100, 100)
        return self._make_success_result(video, result_url, task_id, final)


class VOSR2VideoUpscale(SeedanceVideoNodeBase):
    """Upscale exactly one video to 2K through the compatibility endpoint."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "video_url": ("STRING", {
                    "default": "",
                    "tooltip": (
                        "Optional public video URL. Leave empty when connecting input_video. | "
                        "可选公网视频直链；连接 input_video 时留空。"
                    ),
                }),
            },
            "optional": {
                "input_video": ("VIDEO", {
                    "tooltip": (
                        "Local ComfyUI video to upload. Use exactly one local video or "
                        "one public URL. The result is a 2K video. | 本地 ComfyUI 视频；"
                        "本地视频和公网直链二选一，结果为 2K 视频。"
                    ),
                }),
                "api_config": ("SEEDANCE_CONFIG", {
                    "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
                }),
                "skip_error": ("BOOLEAN", {
                    "default": False,
                    "tooltip": (
                        "On failure return a placeholder error video instead of stopping "
                        "the workflow. | 失败时输出占位错误视频而不中断工作流。"
                    ),
                }),
            },
        }

    @classmethod
    def VALIDATE_INPUTS(cls, video_url=None, **kwargs):
        url_text = str(video_url or "").strip()
        if url_text and not url_text.startswith(("http://", "https://")):
            return "video_url must be an http(s) URL | video_url 必须是 http(s) URL"
        return True

    @property
    def _log_prefix(self) -> str:
        return VOSR2_VIDEO_UPSCALE_MODEL

    def collect_media(self, kwargs, config, progress_cb):
        video_url = str(kwargs.get("video_url") or "").strip()
        input_video = kwargs.get("input_video")
        if video_url and input_video is not None:
            raise SeedanceAPIError(
                "VOSR2 video accepts exactly one source: input_video or video_url | "
                "VOSR2 视频只能选择一个来源：input_video 或 video_url"
            )
        if video_url:
            progress_cb(1.0)
            return {"video_url": video_url}
        if input_video is None:
            raise SeedanceAPIError(
                "connect input_video or provide video_url for VOSR2 video | "
                "VOSR2 视频需要连接 input_video 或填写 video_url"
            )

        video_bytes, extension = video_to_bytes(input_video)
        video_mime = {
            "mp4": "video/mp4",
            "mov": "video/quicktime",
            "avi": "video/x-msvideo",
            "mkv": "video/x-matroska",
        }.get(extension, "video/mp4")
        url = upload_media(
            video_bytes,
            f"vosr2_video_input.{extension}",
            video_mime,
            config,
            logger_prefix=self._log_prefix,
        )
        progress_cb(1.0)
        return {"video_url": url}

    def build_payload(self, kwargs, media):
        video_url = str(media.get("video_url") or "").strip()
        if not video_url:
            raise SeedanceAPIError(
                "metadata.video_url is required for VOSR2 video | "
                "VOSR2 视频必须提供 metadata.video_url"
            )
        return {
            "model": VOSR2_VIDEO_UPSCALE_MODEL,
            "metadata": {"video_url": video_url},
        }

    def _execute_inner(self, **kwargs):
        validation = self.VALIDATE_INPUTS(**kwargs)
        if validation is not True:
            raise SeedanceAPIError(validation)

        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)

        try:
            media = self.collect_media(
                kwargs,
                config,
                lambda fraction: self._update_progress(
                    pbar, fraction * self.PROGRESS_UPLOAD_END
                ),
            )
        except SeedanceAPIError:
            raise
        except Exception as error:
            raise RuntimeError(
                f"[{self._log_prefix}] Media upload failed: {error}"
            ) from error
        self._update_progress(pbar, self.PROGRESS_UPLOAD_END)

        task_id = submit_legacy_video_task(
            self.build_payload(kwargs, media),
            config,
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, self.PROGRESS_SUBMIT_END)

        poll_span = self.PROGRESS_POLL_END - self.PROGRESS_SUBMIT_END
        final_response = poll_legacy_video_task(
            task_id,
            config,
            on_progress=lambda progress: self._update_progress(
                pbar,
                self.PROGRESS_SUBMIT_END + progress / 100.0 * poll_span,
            ),
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, self.PROGRESS_POLL_END)

        result_url = extract_legacy_video_url(final_response)
        video = download_video(result_url, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 100)
        return self._make_success_result(
            video,
            result_url,
            task_id,
            final_response,
        )


# ---------------------------------------------------------------------------
# Topaz video restoration
# ---------------------------------------------------------------------------

class TopazVideoUpscale(SeedanceVideoNodeBase):
    """Restore one MP4 through the documented compatibility endpoint."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "video_url": ("STRING", {
                    "default": "",
                    "tooltip": (
                        "Public MP4 URL. Leave empty when connecting input_video. | "
                        "公网 MP4 直链；连接 input_video 时留空。"
                    ),
                }),
                "resolution": (TOPAZ_VIDEO_RESOLUTIONS, {
                    "default": "1080p",
                    "tooltip": (
                        "Output pixel budget; the source aspect ratio is preserved. | "
                        "输出总像素档位，保持源视频宽高比，不拉伸。"
                    ),
                }),
                "model": (TOPAZ_VIDEO_QUALITIES, {
                    "default": "Max",
                    "tooltip": (
                        "Restoration model, sent as metadata.quality. | "
                        "修复模型，作为 metadata.quality 提交；默认 Max。"
                    ),
                }),
            },
            "optional": {
                "input_video": ("VIDEO", {
                    "tooltip": (
                        "One local MP4, uploaded automatically. Use either this input "
                        "or video_url. | 单条本地 MP4，自动上传；与 video_url 二选一。"
                    ),
                }),
                "api_config": ("SEEDANCE_CONFIG", {
                    "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
                }),
                "skip_error": ("BOOLEAN", {
                    "default": False,
                    "tooltip": (
                        "Return an error placeholder without stopping other tasks. | "
                        "失败时返回占位错误视频，不中断其他任务。"
                    ),
                }),
            },
        }

    @classmethod
    def VALIDATE_INPUTS(cls, video_url=None, resolution=None, model=None, **kwargs):
        if resolution is not None and resolution not in TOPAZ_VIDEO_RESOLUTIONS:
            return "Topaz resolution must be 720p, 1080p, 2K, or 4K"
        if model is not None and model not in TOPAZ_VIDEO_QUALITIES:
            return "Topaz model must be Ultra, Max, High, Medium, or Low"
        url_text = str(video_url or "").strip()
        if url_text:
            try:
                parsed = urlparse(url_text)
                valid_url = parsed.scheme in {"http", "https"} and bool(parsed.hostname)
            except ValueError:
                valid_url = False
            if not valid_url:
                return "video_url must be a public http(s) MP4 URL | video_url 必须是公网 MP4 直链"
        return True

    @property
    def _log_prefix(self) -> str:
        return TOPAZ_VIDEO_UPSCALE_MODEL

    def collect_media(self, kwargs, config, progress_cb):
        video_url = str(kwargs.get("video_url") or "").strip()
        input_video = kwargs.get("input_video")
        if video_url and input_video is not None:
            raise SeedanceAPIError(
                "Topaz accepts exactly one source: input_video or video_url | "
                "Topaz 只能选择一个来源：input_video 或 video_url"
            )
        if video_url:
            progress_cb(1.0)
            return {"video_url": video_url}
        if input_video is None:
            raise SeedanceAPIError(
                "connect input_video or provide video_url for Topaz | "
                "Topaz 需要连接 input_video 或填写 video_url"
            )

        video_bytes, extension = video_to_bytes(input_video)
        if extension.lower() != "mp4" or video_bytes[4:8] != b"ftyp":
            raise SeedanceAPIError("Topaz requires an MP4 video | Topaz 仅支持 MP4 视频")
        if len(video_bytes) > 50 * 1024 * 1024:
            raise SeedanceAPIError("Topaz local upload must not exceed 50 MB | 本地视频不能超过 50 MB")
        video_url = upload_media(
            video_bytes,
            "topaz_input.mp4",
            "video/mp4",
            config,
            logger_prefix=self._log_prefix,
        )
        progress_cb(1.0)
        return {"video_url": video_url}

    def build_payload(self, kwargs, media):
        video_url = str(media.get("video_url") or "").strip()
        if not video_url:
            raise SeedanceAPIError("Topaz requires exactly one MP4 URL | Topaz 需要一条 MP4 直链")
        resolution = kwargs.get("resolution", "1080p")
        quality = kwargs.get("model", "Max")
        validation = self.VALIDATE_INPUTS(
            video_url=video_url, resolution=resolution, model=quality,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)
        return {
            "model": TOPAZ_VIDEO_UPSCALE_MODEL,
            "metadata": {
                "video_url": [video_url],
                "resolution": resolution,
                "quality": quality,
            },
        }

    def _execute_inner(self, **kwargs):
        validation = self.VALIDATE_INPUTS(**kwargs)
        if validation is not True:
            raise SeedanceAPIError(validation)

        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)
        media = self.collect_media(
            kwargs, config,
            lambda fraction: self._update_progress(pbar, fraction * self.PROGRESS_UPLOAD_END),
        )
        self._update_progress(pbar, self.PROGRESS_UPLOAD_END)
        task_id = submit_legacy_video_task(
            self.build_payload(kwargs, media), config, logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, self.PROGRESS_SUBMIT_END)
        poll_span = self.PROGRESS_POLL_END - self.PROGRESS_SUBMIT_END
        final_response = poll_legacy_video_task(
            task_id, config,
            on_progress=lambda progress: self._update_progress(
                pbar, self.PROGRESS_SUBMIT_END + progress / 100.0 * poll_span,
            ),
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, self.PROGRESS_POLL_END)
        result_url = extract_legacy_video_url(final_response)
        video = download_video(result_url, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 100)
        return self._make_success_result(video, result_url, task_id, final_response)


# ---------------------------------------------------------------------------
# Zhenzhen Upscaler video super-resolution
# ---------------------------------------------------------------------------

class ZhenzhenUpscalerVideo(SeedanceVideoNodeBase):
    """Video super-resolution via zhenzhen-upscaler and /v1/videos."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "video_url": ("STRING", {
                    "default": "",
                    "tooltip": (
                        "Optional public MP4 URL. Leave empty when connecting input_video. | "
                        "可选公网 MP4 直链；连接 input_video 时可留空。"
                    ),
                }),
                "resolution": (ZHENZHEN_UPSCALER_RESOLUTIONS, {
                    "default": "1080p",
                    "tooltip": "Target resolution: 720p, 1080p, 2k, or 4k. | 目标分辨率：720p、1080p、2k 或 4k。",
                }),
            },
            "optional": {
                "input_video": ("VIDEO", {
                    "tooltip": "Optional local ComfyUI video to upload for upscaling. | 可选本地 ComfyUI 视频，节点会先上传再超分。",
                }),
                "api_config": ("SEEDANCE_CONFIG", {
                    "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
                }),
                "skip_error": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "On failure return a placeholder error video instead of stopping the workflow. | 失败时输出占位错误视频。",
                }),
            },
        }

    @classmethod
    def VALIDATE_INPUTS(cls, video_url=None, resolution=None, **kwargs):
        if resolution is not None and resolution not in ZHENZHEN_UPSCALER_RESOLUTIONS:
            return (
                "Zhenzhen Upscaler resolution must be 720p, 1080p, 2k, or 4k | "
                "Zhenzhen Upscaler 分辨率只能是 720p、1080p、2k 或 4k"
            )
        url_text = str(video_url or "").strip()
        if url_text and not url_text.startswith(("http://", "https://")):
            return "video_url must be an http(s) URL | video_url 必须是 http(s) URL"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Zhenzhen_upscaler"

    def collect_media(self, kwargs, config, progress_cb):
        video_url = str(kwargs.get("video_url") or "").strip()
        if video_url:
            progress_cb(1.0)
            return {"video_url": video_url}

        input_video = kwargs.get("input_video")
        if input_video is None:
            raise SeedanceAPIError(
                "connect input_video or provide video_url for zhenzhen-upscaler | "
                "zhenzhen-upscaler 需要连接 input_video 或填写 video_url"
            )

        video_bytes, ext = video_to_bytes(input_video)
        video_mime = {
            "mp4": "video/mp4",
            "mov": "video/quicktime",
            "avi": "video/x-msvideo",
            "mkv": "video/x-matroska",
        }.get(ext, "video/mp4")
        url = upload_media(
            video_bytes,
            f"zhenzhen_upscaler_input.{ext}",
            video_mime,
            config,
            logger_prefix=self._log_prefix,
        )
        progress_cb(1.0)
        return {"video_url": url}

    def build_payload(self, kwargs, media):
        video_url = str(media.get("video_url") or "").strip()
        if not video_url:
            raise SeedanceAPIError(
                "video_url is required for zhenzhen-upscaler | zhenzhen-upscaler 必须提供视频直链"
            )

        return {
            "model": ZHENZHEN_UPSCALER_MODEL,
            "prompt": "upscale",
            "metadata": {
                "resolution": kwargs["resolution"],
                "content": [
                    {
                        "type": "video_url",
                        "video_url": {"url": video_url},
                    }
                ],
            },
        }


# ---------------------------------------------------------------------------
# Multimodal Video
# ---------------------------------------------------------------------------

class SeedanceMultimodalVideo(SeedanceVideoNodeBase):
    """Multimodal video: up to 9 images + 3 videos + 3 audios as references.

    Slot order defines the @Image N / @Video N / @Audio N numbering used in
    the prompt. Gaps are compacted (image1 + image3 become @Image 1/@Image 2)
    with a console warning.
    """

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {}
        for i in range(1, MAX_MULTI_IMAGES + 1):
            optional[f"image{i}"] = ("IMAGE", {
                "tooltip": f"Reference image, addressed as @Image {i} in the prompt. | 提示词中用 @Image {i} 指代。",
            })
        for i in range(1, MAX_MULTI_VIDEOS + 1):
            optional[f"video{i}"] = ("VIDEO", {
                "tooltip": (
                    f"Reference video (MP4 <=50MB), addressed as @Video {i}. | "
                    f"参考视频，提示词中用 @Video {i} 指代。"
                ),
            })
        for i in range(1, MAX_MULTI_AUDIOS + 1):
            optional[f"audio{i}"] = ("AUDIO", {
                "tooltip": f"Reference audio (<=50MB), addressed as @Audio {i}. | 参考音频，提示词中用 @Audio {i} 指代。",
            })
        optional.update(_optional_widgets())

        return {
            "required": {
                "model": _model_input(MULTI_MODELS),
                "prompt": _prompt_input(required=True),
                **_common_widgets(),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(cls, model=None, resolution=None, prompt=None, strict=False, **kwargs):
        if model and resolution:
            result = _validate_common(model, resolution, prompt)
            if result is not True:
                return result
        if strict and not str(prompt or "").strip():
            return "prompt is required for multimodal video | 多模态视频必须填写提示词"
        return True

    def _gather_slots(self, kwargs: Dict, base_name: str, count: int) -> List[Tuple[int, Any]]:
        slots = [
            (i, kwargs.get(f"{base_name}{i}"))
            for i in range(1, count + 1)
            if kwargs.get(f"{base_name}{i}") is not None
        ]
        connected = [i for i, _ in slots]
        if connected and connected != list(range(1, len(connected) + 1)):
            print(
                f"[{self._log_prefix}] WARNING: {base_name} slots {connected} have gaps; "
                f"they will be renumbered consecutively as @{base_name.capitalize()} 1..{len(connected)} in the prompt."
            )
        return slots

    def collect_media(self, kwargs, config, progress_cb):
        image_slots = self._gather_slots(kwargs, "image", MAX_MULTI_IMAGES)
        video_slots = self._gather_slots(kwargs, "video", MAX_MULTI_VIDEOS)
        audio_slots = self._gather_slots(kwargs, "audio", MAX_MULTI_AUDIOS)

        if not (image_slots or video_slots or audio_slots):
            raise SeedanceAPIError(
                "multimodal video requires at least one reference image, video, or audio | "
                "多模态视频至少需要连接 1 个参考图片/视频/音频素材"
            )

        _VIDEO_MIME = {"mp4": "video/mp4", "avi": "video/x-msvideo", "mov": "video/quicktime", "mkv": "video/x-matroska"}

        total = len(image_slots) + len(video_slots) + len(audio_slots)
        done = 0
        content: List[Dict[str, Any]] = []

        for i, tensor in image_slots:
            url = upload_media(
                image_to_png_bytes(tensor), f"image_{i}.png", "image/png",
                config, logger_prefix=self._log_prefix,
            )
            content.append({"type": "image_url", "image_url": {"url": url}})
            done += 1
            progress_cb(done / total)

        for i, value in video_slots:
            video_bytes, ext = video_to_bytes(value)
            url = upload_media(
                video_bytes, f"video_{i}.{ext}", _VIDEO_MIME.get(ext, "video/mp4"),
                config, logger_prefix=self._log_prefix,
            )
            content.append({"type": "video_url", "video_url": {"url": url}})
            done += 1
            progress_cb(done / total)

        for i, value in audio_slots:
            url = upload_media(
                audio_to_wav_bytes(value), f"audio_{i}.wav", "audio/wav",
                config, logger_prefix=self._log_prefix,
            )
            content.append({"type": "audio_url", "audio_url": {"url": url}})
            done += 1
            progress_cb(done / total)

        return {"content": content}

    def build_payload(self, kwargs, media):
        prompt = str(kwargs.get("prompt") or "").strip()
        if not prompt:
            raise SeedanceAPIError("prompt is required for multimodal video | 多模态视频必须填写提示词")
        payload = self._base_payload(kwargs)
        payload["prompt"] = prompt
        payload["metadata"]["content"] = media["content"]
        return payload


# ---------------------------------------------------------------------------
# Seedream image generation and editing
# ---------------------------------------------------------------------------

class SeedanceImageNodeBase:
    """Shared skip_error handling for IMAGE generation nodes."""

    def _make_error_result(self, error_msg: str) -> Dict[str, Any]:
        image = make_error_image(error_msg)
        response_str = json.dumps({"error": error_msg}, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": ["", response_str]},
            "result": (image, "", "", response_str),
        }

    def execute(self, **kwargs):
        skip_error = bool(kwargs.pop("skip_error", False))
        try:
            return self._execute_inner(**kwargs)
        except Exception as error:
            if skip_error:
                error_msg = f"{self._log_prefix}: {type(error).__name__}: {error}"
                print(
                    f"[{self._log_prefix}] skip_error=True, "
                    f"returning placeholder: {type(error).__name__}"
                )
                return self._make_error_result(error_msg)
            raise


class VOSR2ImageUpscale(SeedanceImageNodeBase):
    """Upscale exactly one image to 4K through the image task endpoint."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "input_image": ("IMAGE", {
                    "tooltip": (
                        "Exactly one source image. The result is a 4K image. | "
                        "必须连接且只能提交一张源图片，结果为 4K 图片。"
                    ),
                }),
            },
            "optional": {
                "api_config": ("SEEDANCE_CONFIG", {
                    "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
                }),
                "skip_error": ("BOOLEAN", {
                    "default": False,
                    "tooltip": (
                        "On failure return a placeholder error image instead of stopping "
                        "the workflow. | 失败时输出占位错误图片而不中断工作流。"
                    ),
                }),
            },
        }

    @property
    def _log_prefix(self) -> str:
        return VOSR2_IMAGE_UPSCALE_MODEL

    def _update_progress(self, pbar, value: float):
        if pbar is not None:
            try:
                pbar.update_absolute(int(value), 100)
            except Exception:
                pass

    @staticmethod
    def build_payload(image_url: str) -> Dict[str, Any]:
        url_text = str(image_url or "").strip()
        if not url_text:
            raise SeedanceAPIError(
                "exactly one image URL is required for VOSR2 image | "
                "VOSR2 图片必须且只能提供一个图片 URL"
            )
        return {
            "model": VOSR2_IMAGE_UPSCALE_MODEL,
            "images": [url_text],
        }

    def _execute_inner(self, input_image, api_config=None):
        shape = getattr(input_image, "shape", ())
        if len(shape) == 4 and int(shape[0]) != 1:
            raise SeedanceAPIError(
                "VOSR2 image accepts exactly one input image, not an image batch | "
                "VOSR2 图片只接受单张输入，不接受图片批次"
            )

        config = get_config(api_config)
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)

        image_url = upload_media(
            image_to_png_bytes(input_image),
            "vosr2_image_input.png",
            "image/png",
            config,
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 15)

        task_id = submit_image_task(
            self.build_payload(image_url),
            config,
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 20)

        final_response = poll_image_task(
            task_id,
            config,
            on_progress=lambda progress: self._update_progress(
                pbar, 20 + progress / 100.0 * 75
            ),
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 95)

        result_url = extract_image_url(final_response)
        image = download_image(result_url, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 100)

        response_str = json.dumps(final_response, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": [result_url, response_str]},
            "result": (image, result_url, task_id, response_str),
        }


class SeedreamV5ProImage(SeedanceImageNodeBase):
    """Seedream V5 Pro/Flash generation and 1-10 image editing."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {
            f"image{i}": ("IMAGE", {
                "tooltip": f"Optional editing reference image {i} of {MAX_SEEDREAM_IMAGES}. | 可选编辑参考图 {i}。",
            })
            for i in range(1, MAX_SEEDREAM_IMAGES + 1)
        }
        optional["api_config"] = ("SEEDANCE_CONFIG", {
            "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
        })
        optional["skip_error"] = ("BOOLEAN", {
            "default": False,
            "tooltip": "On failure return a placeholder image instead of stopping the workflow. | 失败时输出占位图片而不中断工作流。",
        })

        return {
            "required": {
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": (
                        "Prompt: Pro 5-2000 characters; Flash 5-5000 characters. | "
                        "提示词：Pro 为 5-2000 字符，Flash 为 5-5000 字符。"
                    ),
                }),
                "resolution": (SEEDREAM_RESOLUTIONS, {
                    "default": "2k",
                    "tooltip": (
                        "Pro supports 1k/2k; Flash also supports 1.5k; custom uses width and height. | "
                        "Pro 支持 1k/2k；Flash 另支持 1.5k；custom 使用宽高。"
                    ),
                }),
                "width": ("INT", {
                    "default": 1024,
                    "min": 240,
                    "max": 8192,
                    "step": 8,
                    "tooltip": "Used only when resolution is custom. | 仅 custom 分辨率时生效。",
                }),
                "height": ("INT", {
                    "default": 1024,
                    "min": 240,
                    "max": 8192,
                    "step": 8,
                    "tooltip": "Used only when resolution is custom. | 仅 custom 分辨率时生效。",
                }),
                "output_format": (SEEDREAM_OUTPUT_FORMATS, {
                    "default": "png",
                    "tooltip": "Result file format. | 输出图片格式。",
                }),
                "model_family": (SEEDREAM_MODEL_FAMILIES, {
                    "default": SEEDREAM_FAMILY_DOMESTIC,
                    "tooltip": (
                        "Choose domestic/overseas Pro or Flash; the node selects t2i or i2i "
                        "from connected references. | 选择国内/海外 Pro 或 Flash；节点按是否连接参考图"
                        "自动调用文生图或图生图模型。"
                    ),
                }),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        prompt=None,
        resolution=None,
        width=None,
        height=None,
        output_format=None,
        model_family=None,
        strict=False,
        **kwargs,
    ):
        family = model_family or SEEDREAM_FAMILY_DOMESTIC
        if family not in SEEDREAM_MODEL_FAMILIES:
            return f"unsupported model_family: {model_family}"
        prompt_text = str(prompt or "").strip()
        prompt_max = (
            SEEDREAM_FLASH_PROMPT_MAX_LENGTH
            if family in SEEDREAM_FLASH_FAMILIES
            else SEEDREAM_PRO_PROMPT_MAX_LENGTH
        )
        if (strict or prompt_text) and not SEEDREAM_PROMPT_MIN_LENGTH <= len(prompt_text) <= prompt_max:
            return (
                f"prompt must contain {SEEDREAM_PROMPT_MIN_LENGTH}-{prompt_max} "
                f"characters (got {len(prompt_text)}) | 提示词长度必须为 "
                f"{SEEDREAM_PROMPT_MIN_LENGTH}-{prompt_max} 字符"
            )
        allowed_resolutions = (
            SEEDREAM_FLASH_RESOLUTIONS
            if family in SEEDREAM_FLASH_FAMILIES
            else SEEDREAM_PRO_RESOLUTIONS
        )
        if resolution not in allowed_resolutions:
            return f"unsupported resolution: {resolution}"
        if output_format not in SEEDREAM_OUTPUT_FORMATS:
            return f"unsupported output_format: {output_format}"
        if resolution == "custom":
            if width is None or not 240 <= int(width) <= 8192:
                return "custom width must be between 240 and 8192"
            if height is None or not 240 <= int(height) <= 8192:
                return "custom height must be between 240 and 8192"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Seedream_v5_pro_image"

    def _update_progress(self, pbar, value: float):
        if pbar is not None:
            try:
                pbar.update_absolute(int(value), 100)
            except Exception:
                pass

    def _build_payload(
        self,
        prompt: str,
        resolution: str,
        width: int,
        height: int,
        output_format: str,
        images: List[str],
        model_family: str = SEEDREAM_FAMILY_DOMESTIC,
    ):
        model_pair = SEEDREAM_MODEL_PAIRS.get(model_family or SEEDREAM_FAMILY_DOMESTIC)
        if not model_pair:
            raise SeedanceAPIError(f"unsupported model_family: {model_family}")

        metadata: Dict[str, Any] = {"output_format": output_format}
        if resolution == "custom":
            metadata.update({"width": int(width), "height": int(height)})
        else:
            metadata["resolution"] = resolution

        payload: Dict[str, Any] = {
            "model": model_pair[1] if images else model_pair[0],
            "prompt": prompt,
            "metadata": metadata,
        }
        if images:
            payload["images"] = images
        return payload

    def _execute_inner(
        self,
        prompt: str,
        resolution: str,
        width: int,
        height: int,
        output_format: str,
        model_family: str = SEEDREAM_FAMILY_DOMESTIC,
        api_config=None,
        **kwargs,
    ):
        prompt_text = str(prompt or "").strip()
        validation = self.VALIDATE_INPUTS(
            prompt=prompt_text,
            resolution=resolution,
            width=width,
            height=height,
            output_format=output_format,
            model_family=model_family,
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        config = get_config(api_config)
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)

        references = [
            (i, kwargs.get(f"image{i}"))
            for i in range(1, MAX_SEEDREAM_IMAGES + 1)
            if kwargs.get(f"image{i}") is not None
        ]
        source_limit = (
            MAX_SEEDREAM_FLASH_SOURCE_BYTES
            if model_family in SEEDREAM_FLASH_FAMILIES
            else MAX_SEEDREAM_PRO_SOURCE_BYTES
        )
        image_urls: List[str] = []
        for done, (slot, tensor) in enumerate(references, start=1):
            image_shape = getattr(tensor, "shape", ())
            if len(image_shape) != 4 or int(image_shape[0]) != 1:
                raise SeedanceAPIError(
                    "each Seedream reference input must contain exactly one image | "
                    "每个 Seedream 参考图输入只能包含一张图片"
                )
            source_bytes = image_to_png_bytes(tensor)
            if len(source_bytes) > source_limit:
                limit_mib = source_limit // (1024 * 1024)
                raise SeedanceAPIError(
                    f"Seedream reference image {slot} exceeds {limit_mib} MB after PNG encoding | "
                    f"Seedream 参考图 {slot} 编码为 PNG 后超过 {limit_mib} MB"
                )
            image_url = upload_media(
                source_bytes,
                f"seedream_reference_{slot}.png",
                "image/png",
                config,
                logger_prefix=self._log_prefix,
            )
            image_urls.append(image_url)
            self._update_progress(pbar, done / len(references) * 15)
        self._update_progress(pbar, 15)

        payload = self._build_payload(
            prompt_text, resolution, width, height, output_format, image_urls, model_family
        )
        task_id = submit_image_task(payload, config, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 20)

        def on_progress(progress: int):
            self._update_progress(pbar, 20 + progress / 100.0 * 75)

        final_response = poll_image_task(
            task_id,
            config,
            on_progress=on_progress,
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 95)

        image_url = extract_image_url(final_response)
        image = download_image(image_url, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 100)

        response_str = json.dumps(final_response, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": [image_url, response_str]},
            "result": (image, image_url, task_id, response_str),
        }


# ---------------------------------------------------------------------------
# Seedream 5.5 generation/editing and layer decomposition
# ---------------------------------------------------------------------------

class _Seedream55Base(SeedanceImageNodeBase):
    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    LAYER = False
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING", "MASK", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response", "mask", "local_path")

    @classmethod
    def INPUT_TYPES(cls):
        models = seedream55.LAYER_MODELS if cls.LAYER else seedream55.IMAGE_MODELS
        required = {"model": (models, {"default": models[0]})}
        if cls.LAYER:
            required["image"] = ("IMAGE", {"tooltip": "Exactly one source image, not a batch | 单张源图，不能输入图片批次"})
        required.update(prompt=("STRING", {"default": "", "multiline": True}),
                        resolution=(seedream55.LAYER_RESOLUTIONS if cls.LAYER else seedream55.RESOLUTIONS,
                                    {"default": "auto" if cls.LAYER else "1k"}))
        if not cls.LAYER:
            required.update(width=("INT", {"default": 1024, "min": 240, "max": 11520, "step": 1}),
                            height=("INT", {"default": 1024, "min": 240, "max": 11520, "step": 1}),
                            background=(["auto", "transparent", "opaque"], {"default": "auto"}))
        else:
            required.update(max_images=("INT", {"default": 30, "min": 2, "max": 100, "tooltip": "Includes base image | 包含底图"}),
                            text_recognition=("BOOLEAN", {"default": False}))
        required.update(output_format=(["png", "jpeg"], {"default": "png"}), watermark=("BOOLEAN", {"default": False}),
                        safety_identifier=("STRING", {"default": "", "tooltip": "Optional, up to 64 characters | 可选，最多64字符"}),
                        filename_prefix=("STRING", {"default": "seedance/seedream55_layers" if cls.LAYER else "seedance/seedream55"}))
        optional = {} if cls.LAYER else {f"image{i}": ("IMAGE",) for i in range(1, 11)}
        optional.update(api_config=("SEEDANCE_CONFIG",), skip_error=("BOOLEAN", {"default": False}))
        return {"required": required, "optional": optional}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            return seedream55.validate(kwargs, layer=cls.LAYER, strict=strict)
        except SeedanceAPIError as exc:
            return str(exc)

    @property
    def _log_prefix(self):
        return "Seedream_5_5_Layers" if self.LAYER else "Seedream_5_5_Image"

    def _make_error_result(self, error_msg):
        image = make_error_image(error_msg)
        mask = image.new_zeros(image.shape[:3])
        response = json.dumps({"error": error_msg}, ensure_ascii=False)
        result = ([image], [mask], "[]", 0, "", response, "[]", "[]") if self.LAYER else (image, "", "", response, mask, "")
        return {"ui": {"text": [response]}, "result": result}

    def _execute_inner(self, **kwargs):
        seedream55.validate(kwargs, layer=self.LAYER, strict=True)
        prefix = kwargs.get("filename_prefix", "seedance/seedream55")
        image_artifacts.output_target(prefix)
        sources = {"image1": kwargs["image"]} if self.LAYER else kwargs
        encoded = seedream55.encode_references(sources)
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        progress = lambda value: pbar.update_absolute(int(value), 100) if pbar else None
        urls = []
        for index, data in encoded:
            urls.append(upload_media(data, f"seedream55_{index}.png", "image/png", config, logger_prefix=self._log_prefix))
        progress(15)
        task = submit_image_task(seedream55.payload(kwargs, urls, self.LAYER), config, logger_prefix=self._log_prefix)
        progress(20)
        final = poll_image_task(task, config, logger_prefix=self._log_prefix, on_progress=lambda value: progress(20 + value * .7))
        urls = extract_image_urls(final) if self.LAYER else [extract_image_url(final)]
        images, masks, paths, entries = [], [], [], []
        for index, url in enumerate(urls):
            image, mask, path, entry = seedream55.download_original(url, f"{prefix}_{index:03d}")
            images.append(image)
            masks.append(mask)
            paths.append(path)
            entries.append(entry)
            progress(90 + (index + 1) / len(urls) * 10)
        response = json.dumps(final, ensure_ascii=False)
        if self.LAYER:
            result = (images, masks, json.dumps(urls), len(urls), task, response,
                      json.dumps(paths), json.dumps(seedream55.layer_metadata(final, urls), ensure_ascii=False))
        else:
            result = (images[0], urls[0], task, response, masks[0], paths[0])
        return {"ui": {"images": entries}, "result": result}


class Seedream55Image(_Seedream55Base):
    pass


class Seedream55LayerDecomposition(_Seedream55Base):
    LAYER = True
    RETURN_TYPES = ("IMAGE", "MASK", "STRING", "INT", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("images", "masks", "image_urls", "image_count", "task_id", "response", "local_paths", "layers_json")
    OUTPUT_IS_LIST = (True, True, False, False, False, False, False, False)


# ---------------------------------------------------------------------------
# Seedream layer decomposition
# ---------------------------------------------------------------------------

class SeedreamV5ProLayerDecomposition(SeedanceImageNodeBase):
    """Split one source image through domestic or overseas Seedream."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    SEEDANCE_EXPLICIT_CACHE_ONLY_SEED = True
    RETURN_TYPES = ("IMAGE", "MASK", "STRING", "INT", "STRING", "STRING")
    RETURN_NAMES = (
        "images",
        "masks",
        "image_urls",
        "image_count",
        "task_id",
        "response",
    )
    OUTPUT_IS_LIST = (True, True, False, False, False, False)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE", {
                    "tooltip": (
                        "Exactly one source image, up to 30 MB after upload. | "
                        "必须连接 1 张待拆分图片，上传后不超过 30 MB。"
                    ),
                }),
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": (
                        "Optional decomposition instruction, up to 2000 characters. | "
                        "可选拆分要求，最多 2000 字符。"
                    ),
                }),
                "resolution": (SEEDREAM_LAYER_RESOLUTIONS, {
                    "default": "auto",
                    "tooltip": (
                        "Layer decomposition resolution: auto, 1k, 1.5k, or 2k. | "
                        "图层拆分分辨率：auto、1k、1.5k 或 2k。"
                    ),
                }),
                "output_format": (SEEDREAM_OUTPUT_FORMATS, {
                    "default": "png",
                    "tooltip": (
                        "PNG is recommended because generated layers may contain transparency. | "
                        "建议使用 PNG，生成图层可能包含透明通道。"
                    ),
                }),
            },
            "optional": {
                "api_config": ("SEEDANCE_CONFIG", {
                    "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
                }),
                "skip_error": ("BOOLEAN", {
                    "default": False,
                    "tooltip": (
                        "On failure return placeholder image/mask lists instead of stopping the workflow. | "
                        "失败时输出占位图片与蒙版列表而不中断工作流。"
                    ),
                }),
                "seed": ("INT", {
                    "default": 0,
                    "min": 0,
                    "max": 0xffffffffffffffff,
                    "step": 1,
                    "tooltip": (
                        "ComfyUI cache seed only; this value is not sent to Seedream. | "
                        "仅用于 ComfyUI 缓存，不会发送给 Seedream。"
                    ),
                }),
                # Model follows the pre-existing seed and its linked control so
                # every older workflow keeps the same serialized widget indexes.
                "model": (SEEDREAM_LAYER_DECOMPOSITION_MODELS, {
                    "default": SEEDREAM_LAYER_DECOMPOSITION_MODEL,
                    "tooltip": (
                        "Domestic Seedream or overseas Dola Seedream layer decomposition. | "
                        "选择国内 Seedream 或海外 Dola Seedream 图层拆分模型。"
                    ),
                }),
            },
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        image=None,
        prompt=None,
        resolution=None,
        output_format=None,
        model=None,
        strict=False,
        **kwargs,
    ):
        prompt_text = str(prompt or "").strip()
        if len(prompt_text) > SEEDREAM_LAYER_PROMPT_MAX_LENGTH:
            return (
                f"prompt must contain no more than {SEEDREAM_LAYER_PROMPT_MAX_LENGTH} "
                f"characters (got {len(prompt_text)}) | 提示词最多 "
                f"{SEEDREAM_LAYER_PROMPT_MAX_LENGTH} 字符"
            )
        if resolution not in (None, *SEEDREAM_LAYER_RESOLUTIONS):
            return f"unsupported layer decomposition resolution: {resolution}"
        if output_format not in (None, *SEEDREAM_OUTPUT_FORMATS):
            return f"unsupported output_format: {output_format}"
        if model not in (None, *SEEDREAM_LAYER_DECOMPOSITION_MODELS):
            return f"unsupported layer decomposition model: {model}"
        if strict and image is None:
            return (
                "image is required for layer decomposition | "
                "图层拆分必须连接 1 张输入图片"
            )
        image_shape = getattr(image, "shape", None)
        if strict and image_shape is not None:
            try:
                if len(image_shape) == 4 and int(image_shape[0]) != 1:
                    return (
                        "layer decomposition accepts exactly one source image, "
                        f"not a batch of {int(image_shape[0])} | "
                        "图层拆分只接受 1 张源图，不能连接多图批次"
                    )
            except (TypeError, ValueError):
                pass
        return True

    @property
    def _log_prefix(self) -> str:
        return "Seedream_v5_pro_layer_decomposition"

    def _make_error_result(self, error_msg: str) -> Dict[str, Any]:
        image = make_error_image(error_msg)
        mask = image.new_zeros((1, image.shape[1], image.shape[2]))
        response_str = json.dumps({"error": error_msg}, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": ["[]", response_str]},
            "result": ([image], [mask], "[]", 0, "", response_str),
        }

    def _update_progress(self, pbar, value: float):
        if pbar is not None:
            try:
                pbar.update_absolute(int(value), 100)
            except Exception:
                pass

    def _build_payload(
        self,
        source_url: str,
        prompt: str,
        resolution: str,
        output_format: str,
        model: str = SEEDREAM_LAYER_DECOMPOSITION_MODEL,
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "model": model,
            "images": [source_url],
            "metadata": {
                "resolution": resolution,
                "output_format": output_format,
            },
        }
        if prompt:
            payload["prompt"] = prompt
        return payload

    def _execute_inner(
        self,
        image,
        prompt: str,
        resolution: str,
        output_format: str,
        api_config=None,
        model: str = SEEDREAM_LAYER_DECOMPOSITION_MODEL,
        **kwargs,
    ):
        prompt_text = str(prompt or "").strip()
        validation = self.VALIDATE_INPUTS(
            image=image,
            prompt=prompt_text,
            resolution=resolution,
            output_format=output_format,
            model=model,
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        config = get_config(api_config)
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)
        source_bytes = image_to_png_bytes(image)
        if len(source_bytes) > MAX_SEEDREAM_LAYER_SOURCE_BYTES:
            raise SeedanceAPIError(
                "layer decomposition source image exceeds 30 MB after PNG encoding | "
                "图层拆分源图编码为 PNG 后超过 30 MB"
            )
        source_url = upload_media(
            source_bytes,
            "seedream_layer_source.png",
            "image/png",
            config,
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 15)

        payload = self._build_payload(
            source_url,
            prompt_text,
            resolution,
            output_format,
            model,
        )
        task_id = submit_image_task(payload, config, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 20)

        def on_progress(progress: int):
            self._update_progress(pbar, 20 + progress / 100.0 * 70)

        final_response = poll_image_task(
            task_id,
            config,
            on_progress=on_progress,
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 90)

        image_urls = extract_image_urls(final_response)
        images = []
        masks = []
        for index, image_url in enumerate(image_urls, start=1):
            layer_image, layer_mask = download_image_with_mask(
                image_url,
                logger_prefix=self._log_prefix,
            )
            images.append(layer_image)
            masks.append(layer_mask)
            self._update_progress(
                pbar,
                90 + index / max(1, len(image_urls)) * 10,
            )

        urls_str = json.dumps(image_urls, ensure_ascii=False)
        response_str = json.dumps(final_response, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": [urls_str, response_str]},
            "result": (
                images,
                masks,
                urls_str,
                len(image_urls),
                task_id,
                response_str,
            ),
        }


# ---------------------------------------------------------------------------
# Zhenzhen Image G-2 image generation and editing
# ---------------------------------------------------------------------------

class ZhenzhenImageG2(SeedanceImageNodeBase):
    """Zhenzhen Image G text-to-image and image-to-image."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {
            f"image{i}": ("IMAGE", {
                "tooltip": (
                    f"Optional reference image {i} of {MAX_ZHENZHEN_IMAGE_G_V2_LOWPRICE_IMAGES}; "
                    "G-2 i2i accepts image1..image10; lowprice accepts image1..image16. | "
                    "可选参考图；G-2 图像编辑支持前 10 张，lowprice 支持 16 张。"
                ),
            })
            for i in range(1, MAX_ZHENZHEN_IMAGE_G_V2_LOWPRICE_IMAGES + 1)
        }
        optional["api_config"] = ("SEEDANCE_CONFIG", {
            "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
        })
        optional["skip_error"] = ("BOOLEAN", {
            "default": False,
            "tooltip": "On failure return a placeholder image instead of stopping the workflow. | 失败时输出占位图片而不中断工作流。",
        })

        return {
            "required": {
                "model": (ZHENZHEN_IMAGE_G2_MODELS, {
                    "default": ZHENZHEN_IMAGE_G_V2_LOWPRICE_MODEL,
                    "tooltip": (
                        "Zhenzhen Image G task type. g2-t2i uses prompt only; "
                        "g2-i2i requires images; lowprice can run with or without images. | "
                        "G-2 文生图只用提示词；G-2 图生图需要参考图；lowprice 可选参考图。"
                    ),
                }),
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": (
                        "Lowprice prompt: 5 to 5000 characters; G-2 prompt: up to "
                        "20000 characters. | Lowprice 提示词 5 到 5000 字符；"
                        "G-2 提示词最多 20000 字符。"
                    ),
                }),
                "resolution": (ZHENZHEN_IMAGE_G_V2_LOWPRICE_RESOLUTIONS, {
                    "default": "1k",
                    "tooltip": (
                        "G-2 supports 1k only; lowprice supports 1k, 2k, and 4k. | "
                        "G-2 仅支持 1k；lowprice 支持 1k、2k、4k。"
                    ),
                }),
                "ratio": (RATIOS, {
                    "default": "adaptive",
                    "tooltip": (
                        "G-2 only: optional metadata.ratio. Hidden for lowprice. | "
                        "仅 G-2 使用 metadata.ratio；lowprice 模型会隐藏。"
                    ),
                }),
                "size": (ZHENZHEN_IMAGE_G_V2_LOWPRICE_SIZES, {
                    "default": "1:1",
                    "tooltip": (
                        "Lowprice only: common aspect ratios; choose custom for another ratio or WxH. | "
                        "仅 lowprice 使用：常用画幅比例；选择 custom 可填写其他比例或 WxH。"
                    ),
                }),
                "custom_size": ("STRING", {
                    "default": "",
                    "tooltip": (
                        "Lowprice custom size, for example 5:4 or 2048x1024. | "
                        "Lowprice 自定义尺寸，例如 5:4 或 2048x1024。"
                    ),
                }),
                "n": ("INT", {
                    "default": 1,
                    "min": 1,
                    "max": 10,
                    "step": 1,
                    "tooltip": (
                        "Lowprice only: top-level image count, 1 to 10. | "
                        "仅 lowprice 使用：顶层图片数量，1 到 10。"
                    ),
                }),
            },
            "optional": optional,
        }

    @staticmethod
    def _normalize_lowprice_size(value: Any) -> str:
        return str(value or "").strip().replace("X", "x")

    @classmethod
    def _valid_lowprice_size(cls, value: Any) -> bool:
        size_text = cls._normalize_lowprice_size(value)
        separator = ":" if ":" in size_text else "x" if "x" in size_text else ""
        if not separator:
            return False
        parts = [part.strip() for part in size_text.split(separator)]
        return (
            len(parts) == 2
            and all(part.isdigit() and int(part) > 0 for part in parts)
        )

    @classmethod
    def _resolve_lowprice_size(
        cls,
        size: Any,
        custom_size: Any = "",
    ) -> str:
        selected = cls._normalize_lowprice_size(size)
        resolved = (
            cls._normalize_lowprice_size(custom_size)
            if selected == "custom"
            else selected
        )
        if not cls._valid_lowprice_size(resolved):
            raise SeedanceAPIError(
                "lowprice size must be a positive aspect ratio or WxH, "
                "for example 16:9 or 2048x1024 | "
                "lowprice size 必须是正数画幅比例或 WxH，例如 16:9 或 2048x1024"
            )
        return resolved

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        model=None,
        prompt=None,
        resolution=None,
        ratio=None,
        size=None,
        custom_size=None,
        n=None,
        strict=False,
        **kwargs,
    ):
        if model not in (None, *ZHENZHEN_IMAGE_G2_MODELS):
            return f"unsupported Zhenzhen Image G model: {model}"
        prompt_text = str(prompt or "").strip()
        if strict and not prompt_text:
            return "prompt is required for Zhenzhen Image G | Zhenzhen Image G 必须填写提示词"
        if model == ZHENZHEN_IMAGE_G_V2_LOWPRICE_MODEL and prompt_text and strict:
            prompt_length = len(prompt_text)
            if prompt_length < ZHENZHEN_IMAGE_G_V2_LOWPRICE_PROMPT_MIN_LENGTH:
                return (
                    "lowprice prompt must contain 5 to 5000 characters "
                    f"({prompt_length}) | lowprice 提示词必须包含 5 到 5000 个字符"
                )
            if prompt_length > ZHENZHEN_IMAGE_G_V2_LOWPRICE_PROMPT_MAX_LENGTH:
                return (
                    "lowprice prompt must contain 5 to 5000 characters "
                    f"({prompt_length}) | lowprice 提示词必须包含 5 到 5000 个字符"
                )
        elif prompt_text and len(prompt_text) > ZHENZHEN_IMAGE_G2_PROMPT_MAX_LENGTH:
            return (
                f"prompt exceeds {ZHENZHEN_IMAGE_G2_PROMPT_MAX_LENGTH} characters "
                f"({len(prompt_text)}) | 提示词不能超过 {ZHENZHEN_IMAGE_G2_PROMPT_MAX_LENGTH} 字符"
            )
        if model in (ZHENZHEN_IMAGE_G2_T2I_MODEL, ZHENZHEN_IMAGE_G2_I2I_MODEL):
            if resolution is not None and resolution not in ZHENZHEN_IMAGE_G2_RESOLUTIONS:
                return "Zhenzhen Image G-2 resolution must be 1k | Zhenzhen Image G-2 分辨率只能是 1k"
            if ratio is not None and ratio not in RATIOS:
                return f"unsupported G-2 ratio: {ratio}"
        elif model == ZHENZHEN_IMAGE_G_V2_LOWPRICE_MODEL:
            if (
                resolution is not None
                and resolution not in ZHENZHEN_IMAGE_G_V2_LOWPRICE_RESOLUTIONS
            ):
                return f"unsupported lowprice resolution: {resolution}"
            should_validate_size = (
                size is not None
                and (
                    str(size).strip() != "custom"
                    or strict
                    or str(custom_size or "").strip()
                )
            )
            if should_validate_size:
                try:
                    cls._resolve_lowprice_size(size, custom_size)
                except SeedanceAPIError as error:
                    return str(error)
            if n is not None and not 1 <= int(n) <= 10:
                return "lowprice n must be between 1 and 10 | lowprice n 必须在 1 到 10 之间"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Zhenzhen_image_g2"

    def _update_progress(self, pbar, value: float):
        if pbar is not None:
            try:
                pbar.update_absolute(int(value), 100)
            except Exception:
                pass

    def _connected_images(self, kwargs: Dict[str, Any]) -> List[Tuple[int, Any]]:
        slots = [
            (i, kwargs.get(f"image{i}"))
            for i in range(1, MAX_ZHENZHEN_IMAGE_G_V2_LOWPRICE_IMAGES + 1)
            if kwargs.get(f"image{i}") is not None
        ]
        connected = [i for i, _ in slots]
        if connected and connected != list(range(1, len(connected) + 1)):
            print(
                f"[{self._log_prefix}] WARNING: Image G slots {connected} have gaps; "
                f"they will be compacted to images order 1..{len(connected)}."
            )
        return slots

    def _build_payload(
        self,
        model: str,
        prompt: str,
        resolution: str,
        ratio: str,
        images: List[str],
        size: str = "1:1",
        custom_size: str = "",
        n: int = 1,
    ) -> Dict[str, Any]:
        validation = self.VALIDATE_INPUTS(
            model=model,
            prompt=prompt,
            resolution=resolution,
            ratio=ratio,
            size=size,
            custom_size=custom_size,
            n=n,
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        if model == ZHENZHEN_IMAGE_G2_I2I_MODEL:
            if not images:
                raise SeedanceAPIError(
                    "at least one image is required for zhenzhen-image-g2-i2i | "
                    "zhenzhen-image-g2-i2i 至少需要 1 张参考图"
                )
            if len(images) > MAX_ZHENZHEN_IMAGE_G2_IMAGES:
                raise SeedanceAPIError(
                    f"zhenzhen-image-g2-i2i supports at most {MAX_ZHENZHEN_IMAGE_G2_IMAGES} images"
                )

        if (
            model == ZHENZHEN_IMAGE_G_V2_LOWPRICE_MODEL
            and len(images) > MAX_ZHENZHEN_IMAGE_G_V2_LOWPRICE_IMAGES
        ):
            raise SeedanceAPIError(
                f"zhenzhen-image-g-v2-lowprice supports at most "
                f"{MAX_ZHENZHEN_IMAGE_G_V2_LOWPRICE_IMAGES} images"
            )

        if model == ZHENZHEN_IMAGE_G_V2_LOWPRICE_MODEL:
            payload: Dict[str, Any] = {
                "model": model,
                "prompt": prompt,
                "n": int(n),
                "size": self._resolve_lowprice_size(size, custom_size),
                "metadata": {"resolution": resolution},
            }
            if images:
                payload["images"] = images
            return payload

        metadata: Dict[str, Any] = {"resolution": resolution}
        ratio_text = str(ratio or "").strip()
        if ratio_text and ratio_text != "adaptive":
            metadata["ratio"] = ratio_text

        payload = {
            "model": model,
            "prompt": prompt,
            "metadata": metadata,
        }
        if model == ZHENZHEN_IMAGE_G2_I2I_MODEL:
            payload["images"] = images
        return payload

    def _execute_inner(
        self,
        model: str,
        prompt: str,
        resolution: str,
        ratio: str,
        size: str = "1:1",
        custom_size: str = "",
        n: int = 1,
        api_config=None,
        **kwargs,
    ):
        prompt_text = str(prompt or "").strip()
        validation = self.VALIDATE_INPUTS(
            model=model,
            prompt=prompt_text,
            resolution=resolution,
            ratio=ratio,
            size=size,
            custom_size=custom_size,
            n=n,
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        config = get_config(api_config)
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)

        image_urls: List[str] = []
        if model in (ZHENZHEN_IMAGE_G2_I2I_MODEL, ZHENZHEN_IMAGE_G_V2_LOWPRICE_MODEL):
            references = self._connected_images(kwargs)
            if model == ZHENZHEN_IMAGE_G2_I2I_MODEL:
                if not references:
                    raise SeedanceAPIError(
                        "at least one image is required for zhenzhen-image-g2-i2i | "
                        "zhenzhen-image-g2-i2i 至少需要 1 张参考图"
                    )
                if len(references) > MAX_ZHENZHEN_IMAGE_G2_IMAGES:
                    raise SeedanceAPIError(
                        f"zhenzhen-image-g2-i2i supports at most "
                        f"{MAX_ZHENZHEN_IMAGE_G2_IMAGES} images"
                    )
            for done, (slot, tensor) in enumerate(references, start=1):
                image_url = upload_media(
                    image_to_png_bytes(tensor),
                    f"zhenzhen_image_g_reference_{slot}.png",
                    "image/png",
                    config,
                    logger_prefix=self._log_prefix,
                )
                image_urls.append(image_url)
                self._update_progress(pbar, done / len(references) * 15)
        self._update_progress(pbar, 15)

        payload = self._build_payload(
            model,
            prompt_text,
            resolution,
            ratio,
            image_urls,
            size=size,
            custom_size=custom_size,
            n=n,
        )
        task_id = submit_image_task(payload, config, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 20)

        def on_progress(progress: int):
            self._update_progress(pbar, 20 + progress / 100.0 * 75)

        final_response = poll_image_task(
            task_id,
            config,
            on_progress=on_progress,
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 95)

        image_url = extract_image_url(final_response)
        image = download_image(image_url, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 100)

        response_str = json.dumps(final_response, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": [image_url, response_str]},
            "result": (image, image_url, task_id, response_str),
        }


# ---------------------------------------------------------------------------
# Zhenzhen Image G v2.5 generation and editing
# ---------------------------------------------------------------------------

class _ZhenzhenImageG25Base(SeedanceImageNodeBase):
    """Shared upload, polling, and multi-image download flow for Image G v2.5."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response")
    MAX_IMAGES = 0
    FILE_PREFIX = "zhenzhen_image_g25"

    def _update_progress(self, pbar, value: float):
        if pbar is not None:
            try:
                pbar.update_absolute(int(value), 100)
            except Exception:
                pass

    def _connected_images(self, kwargs: Dict[str, Any]) -> List[Tuple[int, Any]]:
        slots = [
            (index, kwargs.get(f"image{index}"))
            for index in range(1, self.MAX_IMAGES + 1)
            if kwargs.get(f"image{index}") is not None
        ]
        connected = [index for index, _image in slots]
        if connected and connected != list(range(1, len(connected) + 1)):
            print(
                f"[{self._log_prefix}] WARNING: Image G v2.5 slots {connected} "
                f"have gaps; they will be compacted to images order "
                f"1..{len(connected)}."
            )
        return slots

    def _upload_references(self, references, config, pbar) -> List[str]:
        image_urls: List[str] = []
        total = max(1, len(references))
        for done, (slot, tensor) in enumerate(references, start=1):
            image_urls.append(
                upload_media(
                    image_to_png_bytes(tensor),
                    f"{self.FILE_PREFIX}_reference_{slot}.png",
                    "image/png",
                    config,
                    logger_prefix=self._log_prefix,
                )
            )
            self._update_progress(pbar, done / total * 15)
        self._update_progress(pbar, 15)
        return image_urls

    def _submit_and_download(self, payload, config, pbar):
        task_id = submit_image_task(
            payload,
            config,
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 20)

        final_response = poll_image_task(
            task_id,
            config,
            on_progress=lambda progress: self._update_progress(
                pbar, 20 + progress / 100.0 * 70
            ),
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 90)

        image_urls = extract_image_urls(final_response)
        images = []
        for index, image_url in enumerate(image_urls, start=1):
            images.append(
                download_image(image_url, logger_prefix=self._log_prefix)
            )
            self._update_progress(
                pbar, 90 + index / max(1, len(image_urls)) * 10
            )

        if not images:
            raise SeedanceAPIError(
                "Image G v2.5 completed without downloadable images | "
                "Image G v2.5 任务完成但没有可下载图片"
            )
        try:
            image = images[0] if len(images) == 1 else torch.cat(images, dim=0)
        except RuntimeError as error:
            raise SeedanceAPIError(
                "Image G v2.5 returned images with incompatible dimensions"
            ) from error

        primary_url = image_urls[0]
        response_str = json.dumps(final_response, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": [primary_url, response_str]},
            "result": (image, primary_url, task_id, response_str),
        }


class ZhenzhenImageG25Lowprice(_ZhenzhenImageG25Base):
    """LowPrice Image G v2.5 text-to-image and reference-image editing."""

    MAX_IMAGES = MAX_ZHENZHEN_IMAGE_G25_LOWPRICE_IMAGES
    FILE_PREFIX = "zhenzhen_image_g25_lowprice"

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {
            f"image{index}": ("IMAGE", {
                "tooltip": (
                    f"Optional reference image {index}/{cls.MAX_IMAGES}; connected "
                    "images are submitted in slot order. | 可选参考图，按槽位顺序提交。"
                ),
            })
            for index in range(1, cls.MAX_IMAGES + 1)
        }
        optional["api_config"] = ("SEEDANCE_CONFIG", {
            "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
        })
        optional["skip_error"] = ("BOOLEAN", {
            "default": False,
            "tooltip": (
                "On failure return a placeholder image instead of stopping the workflow. | "
                "失败时输出占位图片而不中断工作流。"
            ),
        })
        return {
            "required": {
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": "Required prompt, 1 to 5000 characters. | 必填提示词，1 到 5000 字符。",
                }),
                "resolution": (ZHENZHEN_IMAGE_G25_RESOLUTIONS, {
                    "default": "1k",
                    "tooltip": "Output resolution: 1k, 2k, or 4k. | 输出分辨率：1k、2k 或 4k。",
                }),
                "size": (ZHENZHEN_IMAGE_G25_LOWPRICE_SIZES, {
                    "default": "16:9",
                    "tooltip": "Documented output aspect ratio. | 文档支持的输出画幅比例。",
                }),
                "nsfw_check": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "Enable the documented pre-generation content check. | 启用文档规定的生成前内容检查。",
                }),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        prompt=None,
        resolution=None,
        size=None,
        strict=False,
        **kwargs,
    ):
        prompt_text = str(prompt or "").strip()
        if strict and not prompt_text:
            return "prompt is required for Image G v2.5 LowPrice | LowPrice 必须填写提示词"
        if prompt_text and len(prompt_text) > ZHENZHEN_IMAGE_G25_PROMPT_MAX_LENGTH:
            return "LowPrice prompt must contain 1 to 5000 characters | LowPrice 提示词必须为 1 到 5000 字符"
        if resolution is not None and resolution not in ZHENZHEN_IMAGE_G25_RESOLUTIONS:
            return f"unsupported Image G v2.5 LowPrice resolution: {resolution}"
        if size is not None and size not in ZHENZHEN_IMAGE_G25_LOWPRICE_SIZES:
            return f"unsupported Image G v2.5 LowPrice size: {size}"
        return True

    @property
    def _log_prefix(self) -> str:
        return ZHENZHEN_IMAGE_G25_LOWPRICE_MODEL

    @classmethod
    def _build_payload(
        cls,
        prompt: str,
        resolution: str,
        size: str,
        nsfw_check: bool,
        images: List[str],
    ) -> Dict[str, Any]:
        validation = cls.VALIDATE_INPUTS(
            prompt=prompt,
            resolution=resolution,
            size=size,
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)
        if len(images) > cls.MAX_IMAGES:
            raise SeedanceAPIError(
                f"{ZHENZHEN_IMAGE_G25_LOWPRICE_MODEL} supports at most "
                f"{cls.MAX_IMAGES} reference images"
            )
        payload: Dict[str, Any] = {
            "model": ZHENZHEN_IMAGE_G25_LOWPRICE_MODEL,
            "prompt": prompt,
            "n": 1,
            "size": size,
            "resolution": resolution,
            "nsfw_check": bool(nsfw_check),
        }
        if images:
            payload["images"] = list(images)
        return payload

    def _execute_inner(
        self,
        prompt: str,
        resolution: str,
        size: str,
        nsfw_check: bool,
        api_config=None,
        **kwargs,
    ):
        prompt_text = str(prompt or "").strip()
        validation = self.VALIDATE_INPUTS(
            prompt=prompt_text,
            resolution=resolution,
            size=size,
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        config = get_config(api_config)
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)
        image_urls = self._upload_references(
            self._connected_images(kwargs), config, pbar
        )
        payload = self._build_payload(
            prompt_text, resolution, size, nsfw_check, image_urls
        )
        return self._submit_and_download(payload, config, pbar)


class ZhenzhenImageG25Official(_ZhenzhenImageG25Base):
    """Official Flare/Sunburst Image G v2.5 generation and editing."""

    MAX_IMAGES = MAX_ZHENZHEN_IMAGE_G25_OFFICIAL_IMAGES
    FILE_PREFIX = "zhenzhen_image_g25_official"

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {
            f"image{index}": ("IMAGE", {
                "tooltip": (
                    f"Optional reference image {index}/{cls.MAX_IMAGES}; connected "
                    "images switch the request to editing mode. | 连接参考图后进入编辑模式。"
                ),
            })
            for index in range(1, cls.MAX_IMAGES + 1)
        }
        optional["api_config"] = ("SEEDANCE_CONFIG", {
            "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
        })
        optional["skip_error"] = ("BOOLEAN", {
            "default": False,
            "tooltip": (
                "On failure return a placeholder image instead of stopping the workflow. | "
                "失败时输出占位图片而不中断工作流。"
            ),
        })
        return {
            "required": {
                "model": (ZHENZHEN_IMAGE_G25_OFFICIAL_MODELS, {
                    "default": ZHENZHEN_IMAGE_G25_FLARE_MODEL,
                    "tooltip": (
                        "Flare is intended for everyday creation and fast iteration; "
                        "Sunburst focuses on precise editing. | Flare 适合日常创作与快速迭代；"
                        "Sunburst 侧重精细编辑。"
                    ),
                }),
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": "Required generation or editing prompt. | 必填的生成或编辑提示词。",
                }),
                "size": (ZHENZHEN_IMAGE_G25_OFFICIAL_SIZES, {
                    "default": "auto",
                    "tooltip": (
                        "Use preserve_reference to omit size, or choose a ratio/custom pixels. | "
                        "选择 preserve_reference 可省略 size 并保留参考图比例，也可选择比例或自定义像素。"
                    ),
                }),
                "custom_size": ("STRING", {
                    "default": "1024x1024",
                    "tooltip": "Used only when size is custom, for example 1536x864. | 仅 custom 使用，例如 1536x864。",
                }),
                "resolution": (ZHENZHEN_IMAGE_G25_RESOLUTIONS, {
                    "default": "1k",
                    "tooltip": "Ignored by the API for an exact custom pixel size. | 使用精确自定义像素尺寸时由 API 忽略。",
                }),
                "quality": (ZHENZHEN_IMAGE_G25_QUALITIES, {
                    "default": "auto",
                    "tooltip": "Rendering quality from auto through max. | 从 auto 到 max 的渲染质量。",
                }),
                "n": ("INT", {
                    "default": 1,
                    "min": 1,
                    "max": 4,
                    "step": 1,
                    "tooltip": "Request 1 to 4 images; all results return as one IMAGE batch. | 请求 1 到 4 张图，全部结果作为 IMAGE 批次返回。",
                }),
                "output_format": (ZHENZHEN_IMAGE_G25_OUTPUT_FORMATS, {
                    "default": "png",
                    "tooltip": "Output format: png, jpeg, or webp. | 输出格式：png、jpeg 或 webp。",
                }),
                "output_compression": ("INT", {
                    "default": 90,
                    "min": 0,
                    "max": 100,
                    "step": 1,
                    "tooltip": "JPEG/WebP only; omitted for PNG. | 仅 JPEG/WebP 使用，PNG 会省略。",
                }),
                "background": (ZHENZHEN_IMAGE_G25_BACKGROUNDS, {
                    "default": "auto",
                    "tooltip": "Transparent background requires PNG or WebP. | 透明背景必须配合 PNG 或 WebP。",
                }),
                "moderation": (ZHENZHEN_IMAGE_G25_MODERATION_LEVELS, {
                    "default": "low",
                    "tooltip": "Documented moderation level: low or auto. | 文档支持的审核等级：low 或 auto。",
                }),
            },
            "optional": optional,
        }

    @staticmethod
    def _normalize_custom_size(value: Any) -> str:
        return str(value or "").strip().replace("X", "x")

    @classmethod
    def _custom_size_error(cls, value: Any) -> Optional[str]:
        normalized = cls._normalize_custom_size(value)
        parts = [part.strip() for part in normalized.split("x")]
        if len(parts) != 2 or not all(part.isdigit() for part in parts):
            return "custom size must use WIDTHxHEIGHT, for example 1536x864"
        width, height = (int(part) for part in parts)
        if width <= 0 or height <= 0 or width % 16 or height % 16:
            return "custom width and height must be positive multiples of 16"
        if width > 3840 or height > 3840:
            return "custom width and height must not exceed 3840"
        if max(width, height) / min(width, height) > 3:
            return "custom aspect ratio must be between 1:3 and 3:1"
        pixels = width * height
        if not (
            ZHENZHEN_IMAGE_G25_MIN_CUSTOM_PIXELS
            <= pixels
            <= ZHENZHEN_IMAGE_G25_MAX_CUSTOM_PIXELS
        ):
            return "custom total pixels must be between 655360 and 8294400"
        return None

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        model=None,
        prompt=None,
        size=None,
        custom_size=None,
        resolution=None,
        quality=None,
        n=None,
        output_format=None,
        output_compression=None,
        background=None,
        moderation=None,
        strict=False,
        **kwargs,
    ):
        if model not in (None, *ZHENZHEN_IMAGE_G25_OFFICIAL_MODELS):
            return f"unsupported Image G v2.5 Official model: {model}"
        if strict and not str(prompt or "").strip():
            return "prompt is required for Image G v2.5 Official | Official 必须填写提示词"
        if size is not None and size not in ZHENZHEN_IMAGE_G25_OFFICIAL_SIZES:
            return f"unsupported Image G v2.5 Official size: {size}"
        if strict and size == "custom":
            custom_error = cls._custom_size_error(custom_size)
            if custom_error:
                return f"{custom_error} | 自定义尺寸不符合 Image G v2.5 文档约束"
        if resolution is not None and resolution not in ZHENZHEN_IMAGE_G25_RESOLUTIONS:
            return f"unsupported Image G v2.5 Official resolution: {resolution}"
        if quality is not None and quality not in ZHENZHEN_IMAGE_G25_QUALITIES:
            return f"unsupported Image G v2.5 Official quality: {quality}"
        if n is not None and not 1 <= int(n) <= 4:
            return "Image G v2.5 Official n must be between 1 and 4 | n 必须在 1 到 4 之间"
        if output_format is not None and output_format not in ZHENZHEN_IMAGE_G25_OUTPUT_FORMATS:
            return f"unsupported Image G v2.5 output format: {output_format}"
        if output_compression is not None and not 0 <= int(output_compression) <= 100:
            return "output_compression must be between 0 and 100 | 压缩值必须在 0 到 100 之间"
        if background is not None and background not in ZHENZHEN_IMAGE_G25_BACKGROUNDS:
            return f"unsupported Image G v2.5 background: {background}"
        if moderation is not None and moderation not in ZHENZHEN_IMAGE_G25_MODERATION_LEVELS:
            return f"unsupported Image G v2.5 moderation: {moderation}"
        if background == "transparent" and output_format == "jpeg":
            return "transparent background requires png or webp | 透明背景必须使用 png 或 webp"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Zhenzhen_image_g25_official"

    @classmethod
    def _build_payload(
        cls,
        model: str,
        prompt: str,
        size: str,
        custom_size: str,
        resolution: str,
        quality: str,
        n: int,
        output_format: str,
        output_compression: int,
        background: str,
        moderation: str,
        images: List[str],
    ) -> Dict[str, Any]:
        validation = cls.VALIDATE_INPUTS(
            model=model,
            prompt=prompt,
            size=size,
            custom_size=custom_size,
            resolution=resolution,
            quality=quality,
            n=n,
            output_format=output_format,
            output_compression=output_compression,
            background=background,
            moderation=moderation,
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)
        if len(images) > cls.MAX_IMAGES:
            raise SeedanceAPIError(
                f"Image G v2.5 Official supports at most {cls.MAX_IMAGES} reference images"
            )

        payload: Dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "n": int(n),
            "quality": quality,
            "output_format": output_format,
            "background": background,
            "moderation": moderation,
        }
        if size == "custom":
            payload["size"] = cls._normalize_custom_size(custom_size)
        else:
            payload["resolution"] = resolution
            if size != "preserve_reference":
                payload["size"] = size
        if output_format in {"jpeg", "webp"}:
            payload["output_compression"] = int(output_compression)
        if images:
            payload["images"] = list(images)
        return payload

    def _execute_inner(
        self,
        model: str,
        prompt: str,
        size: str,
        custom_size: str,
        resolution: str,
        quality: str,
        n: int,
        output_format: str,
        output_compression: int,
        background: str,
        moderation: str,
        api_config=None,
        **kwargs,
    ):
        prompt_text = str(prompt or "").strip()
        validation = self.VALIDATE_INPUTS(
            model=model,
            prompt=prompt_text,
            size=size,
            custom_size=custom_size,
            resolution=resolution,
            quality=quality,
            n=n,
            output_format=output_format,
            output_compression=output_compression,
            background=background,
            moderation=moderation,
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        config = get_config(api_config)
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)
        image_urls = self._upload_references(
            self._connected_images(kwargs), config, pbar
        )
        payload = self._build_payload(
            model,
            prompt_text,
            size,
            custom_size,
            resolution,
            quality,
            n,
            output_format,
            output_compression,
            background,
            moderation,
            image_urls,
        )
        return self._submit_and_download(payload, config, pbar)


# ---------------------------------------------------------------------------
# Qwen Image 3.0 image generation and editing
# ---------------------------------------------------------------------------

class _ReferenceImageGeneration(SeedanceImageNodeBase):
    """Single-image tasks with fully checked, ordered local references."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response")
    KIND = ""
    MAX_REFERENCES = 9

    @classmethod
    def INPUT_TYPES(cls):
        optional = {f"image{i}": ("IMAGE",) for i in range(1, cls.MAX_REFERENCES + 1)}
        optional["api_config"] = ("SEEDANCE_CONFIG",)
        optional["skip_error"] = ("BOOLEAN", {"default": False})
        return {"required": cls.controls(), "optional": optional}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        if cls.KIND == "flux":
            return flux3_variants.validate(kwargs, strict=strict)
        if cls.KIND in ("krea", "z_image"):
            return image_models_26.validate_basic(cls.KIND, kwargs, strict=strict)
        return preview_models.validate(cls.KIND, kwargs, strict=strict)

    @property
    def _log_prefix(self):
        return self.__class__.__name__

    @classmethod
    def build_payload(cls, kwargs, images):
        if cls.KIND == "flux":
            return flux3_variants.payload(kwargs, images)
        if cls.KIND in ("krea", "z_image"):
            return image_models_26.basic_payload(cls.KIND, kwargs, images)
        return preview_models.payload(cls.KIND, kwargs, images)

    def _execute_inner(self, **kwargs):
        valid = self.VALIDATE_INPUTS(strict=True, **kwargs)
        if valid is not True:
            raise SeedanceAPIError(valid)
        encoded = preview_models.encode_references(
            kwargs, self.MAX_REFERENCES,
            per_file=(10 if self.KIND == "flux" else 30 if self.KIND == "krea" else 50) * 1024 * 1024,
            total=preview_models.MUSE_REFERENCE_BYTES if self.KIND in ("muse_image", "muse_image2") else None,
        )
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        progress = lambda value: pbar.update_absolute(int(value), 100) if pbar else None
        progress(0)
        urls = []
        for index, data in encoded:
            urls.append(upload_media(data, f"reference_{index}.png", "image/png", config,
                                     logger_prefix=self._log_prefix))
            progress(len(urls) / len(encoded) * 15)
        task_id = submit_image_task(self.build_payload(kwargs, urls), config, logger_prefix=self._log_prefix)
        progress(20)
        final = poll_image_task(task_id, config, on_progress=lambda value: progress(20 + value * .75),
                                logger_prefix=self._log_prefix)
        progress(95)
        url = extract_image_url(final)
        image = download_image(url, logger_prefix=self._log_prefix)
        progress(100)
        response = json.dumps(final, ensure_ascii=False, indent=2)
        return {"ui": {"text": [url, response]}, "result": (image, url, task_id, response)}


class ZImageT2I(_ReferenceImageGeneration):
    KIND = "z_image"
    MAX_REFERENCES = 0

    @classmethod
    def controls(cls):
        return {
            "prompt": ("STRING", {"default": "", "multiline": True}),
            "ratio": (image_models_26.RATIOS, {"default": "1:1"}),
            "seed": ("INT", {"default": -1, "min": -1, "max": 9007199254740991}),
        }


class AnimaV1T2I(_ReferenceImageGeneration):
    MODEL = "Anima-v1-t2i"
    MAX_REFERENCES = 0

    @classmethod
    def controls(cls):
        return {
            "prompt": ("STRING", {"default": "", "multiline": True}),
            "ratio": (image_models_26.RATIOS, {"default": "1:1"}),
        }

    @classmethod
    def VALIDATE_INPUTS(cls, prompt=None, ratio="1:1", strict=False, **kwargs):
        if prompt is not None and not isinstance(prompt, str):
            return "prompt must be text"
        if strict and not (prompt or "").strip():
            return "Anima requires a non-empty prompt | Anima 必须填写提示词"
        if ratio not in image_models_26.RATIOS:
            return "Unsupported Anima aspect ratio | Anima 不支持该比例"
        try:
            preview_models.references(kwargs, cls.MAX_REFERENCES)
        except SeedanceAPIError:
            return "Anima is text-to-image only | Anima 不支持参考图"
        return True

    @classmethod
    def build_payload(cls, kwargs, images):
        if images:
            raise SeedanceAPIError("Anima is text-to-image only")
        return {"model": cls.MODEL, "prompt": kwargs["prompt"].strip(),
                "metadata": {"ratio": kwargs.get("ratio", "1:1")}}


class _Ideogram46Base(SeedanceImageNodeBase):
    """Shared image task handling for both Ideogram 4.6 nodes."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    EDIT = False
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING", "MASK")
    RETURN_NAMES = ("image", "image_url", "task_id", "response", "mask")

    @classmethod
    def INPUT_TYPES(cls):
        ratios = [ideogram46.SOURCE_RATIO, *ideogram46.RATIOS] if cls.EDIT else ideogram46.RATIOS
        required = {
            "prompt": ("STRING", {"default": "", "multiline": True, "tooltip": "1–10000 characters | 1–10000 个字符"}),
            "aspect_ratio": (ratios, {"default": ratios[0]}),
            "resolution": (ideogram46.RESOLUTIONS, {"default": "1k"}),
            "quality": (ideogram46.QUALITIES, {"default": "medium", "tooltip": "very_low: 1k / 2k only | 仅支持 1k / 2k"}),
        }
        optional = {}
        if cls.EDIT:
            required = {"image1": ("IMAGE", {"tooltip": "Base image to edit | 待编辑原图"}), **required}
            required.update(
                edit_precision=(ideogram46.PRECISIONS, {"default": "regular"}),
                mask_url=("STRING", {"default": "", "tooltip": "Optional public mask URL, same size as image1. With a mask, use at most 3 additional references. | 公开蒙版 URL，尺寸须与原图一致；另可传最多 3 张参考图。"}),
            )
            optional.update({f"image{i}": ("IMAGE",) for i in range(2, ideogram46.MAX_IMAGES + 1)})
        else:
            required.update(background=(ideogram46.BACKGROUNDS, {"default": "opaque"}),
                            enable_prompt_expansion=("BOOLEAN", {"default": False}))
        optional.update(api_config=("SEEDANCE_CONFIG",), skip_error=("BOOLEAN", {"default": False}))
        return {"required": required, "optional": optional}

    @property
    def _log_prefix(self):
        return ideogram46.EDIT_MODEL if self.EDIT else ideogram46.TEXT_MODEL

    def _make_error_result(self, error_msg):
        fallback = super()._make_error_result(error_msg)
        image = fallback["result"][0]
        fallback["result"] += (image.new_zeros(image.shape[:3]),)
        return fallback

    def _execute_inner(self, **kwargs):
        body = ideogram46.plan(kwargs, edit=self.EDIT)
        encoded = preview_models.encode_references(kwargs, ideogram46.MAX_IMAGES) if self.EDIT else []
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)

        def progress(value):
            if pbar:
                pbar.update_absolute(int(value), 100)

        progress(0)
        if self.EDIT:
            body["images"] = []
            for index, data in encoded:
                body["images"].append(upload_media(data, f"ideogram_reference_{index}.png", "image/png", config,
                                                   logger_prefix=self._log_prefix))
                progress(len(body["images"]) / len(encoded) * 15)
        task = submit_image_task(body, config, logger_prefix=self._log_prefix)
        progress(20)
        final = poll_image_task(task, config, logger_prefix=self._log_prefix,
                                on_progress=lambda value: progress(20 + value * .75))
        progress(95)
        url = extract_image_url(final)
        image, mask = download_image_with_mask(url, logger_prefix=self._log_prefix)
        progress(100)
        response = json.dumps(final, ensure_ascii=False, indent=2)
        return {"ui": {"text": [url, response]}, "result": (image, url, task, response, mask)}


class ZhenzhenIdeogram46(SeedanceImageNodeBase):
    """Independent Zhenzhen SKU: text generation or 1–6 reference images."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response")
    _log_prefix = dec15_models.IDEOGRAM

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "prompt": ("STRING", {"default": "", "multiline": True}),
            "ratio": (dec15_models.IDEOGRAM_RATIOS, {"default": "3:4"}),
            "resolution": (dec15_models.IDEOGRAM_RES, {"default": "1k"}),
        }, "optional": {
            **{f"image{i}": ("IMAGE",) for i in range(1, 7)},
            "api_config": ("SEEDANCE_CONFIG", {}),
            "skip_error": ("BOOLEAN", {"default": False}),
        }}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            dec15_models.ideogram_request(kwargs, strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    def _execute_inner(self, **kwargs):
        body, refs = dec15_models.ideogram_request(kwargs, strict=True)
        encoded = [(i, nov21_models.image_bytes(image, f"image{i}")) for i, image in refs]
        cfg = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        progress = lambda value: pbar.update_absolute(int(value), 100) if pbar else None
        if encoded:
            body["images"] = [upload_media(data, f"image{i}.png", "image/png", cfg,
                                           logger_prefix=self._log_prefix) for i,data in encoded]
        task = submit_image_task(body,cfg,logger_prefix=self._log_prefix)
        progress(20)
        result = poll_image_task(task,cfg,logger_prefix=self._log_prefix,on_progress=lambda value:progress(20+value*.75))
        url = extract_image_url(result)
        image = download_image(url,logger_prefix=self._log_prefix)
        progress(100)
        response = json.dumps(result,ensure_ascii=False)
        return {"ui":{"text":[url,response]},"result":(image,url,task,response)}


class Ideogram46(_Ideogram46Base):
    """Ideogram 4.6 text-to-image with an optional transparent background."""


class Ideogram46Edit(_Ideogram46Base):
    """Edit one base image with optional style/content references."""

    EDIT = True


class KreaV3Image(_ReferenceImageGeneration):
    KIND = "krea"
    MAX_REFERENCES = 8

    @classmethod
    def controls(cls):
        return {
            "model": (image_models_26.KREA_MODELS, {"default": image_models_26.KREA_MODELS[0]}),
            "prompt": ("STRING", {"default": "", "multiline": True}),
            "size": ([*image_models_26.KREA_SIZES, "custom"], {"default": "1:1"}),
            "width": ("INT", {"default": 1024, "min": 256, "max": 4096}),
            "height": ("INT", {"default": 1024, "min": 256, "max": 4096}),
            "model_variant": (["berry", "jam"], {"default": "berry"}),
            "reasoning_level": (["low", "medium"], {"default": "low"}),
            "output_format": (["png", "jpeg"], {"default": "png"}),
            "negative_prompt": ("STRING", {"default": "", "multiline": True}),
            "seed": ("INT", {"default": -1, "min": -1, "max": 2147483647}),
        }


class SeedanceSaveGIF:
    CATEGORY = "Seedance"
    FUNCTION = "save"
    OUTPUT_NODE = True
    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("gif_path", "durations_json")

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "filename_prefix": ("STRING", {"default": "seedance/saved_gif"}),
            "source_mode": (["auto", "original", "frames"], {"default": "auto",
                "tooltip": "Auto prefers source_path, otherwise IMAGE frames | 自动模式优先复制原始 GIF，否则编码 IMAGE 帧"}),
            "fps": ("FLOAT", {"default": 10.0, "min": .1, "max": 100.0, "step": .1,
                "tooltip": "Frame encoding only; durations_json takes priority | 仅帧编码使用；逐帧时长优先"}),
            "loop": ("INT", {"default": 0, "min": 0, "max": 65535,
                "tooltip": "Frame encoding only; 0 loops forever | 仅帧编码使用；0 为无限循环"}),
        }, "optional": {
            "images": ("IMAGE",),
            "source_path": ("STRING", {"forceInput": True,
                "tooltip": "Connect G 2.6 local_path for byte-preserving copying | 连接 G 2.6 的 local_path，原样复制 GIF"}),
            "durations_json": ("STRING", {"forceInput": True,
                "tooltip": "Frame durations in milliseconds; flat or G 2.6 nested JSON arrays | 逐帧毫秒时长，支持普通数组和 G 2.6 嵌套数组"}),
        }}

    def save(self, **kwargs):
        path, entry, count, durations = gif_export.save_gif(**kwargs)
        return {"ui": {"images": [entry], "animated": (count > 1,)},
                "result": (path, json.dumps(durations))}


class ZhenzhenImageG26(SeedanceImageNodeBase):
    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE",) + ("STRING",) * 7
    RETURN_NAMES = ("image", "image_url", "task_id", "response", "local_path", "urls_json", "paths_json", "durations_json")
    _log_prefix = "Image G 2.6"
    SEEDANCE_EXPLICIT_CACHE_ONLY_SEED = True

    @classmethod
    def INPUT_TYPES(cls):
        optional = {f"image{i}": ("IMAGE",) for i in range(1, 17)}
        optional.update(api_config=("SEEDANCE_CONFIG",), skip_error=("BOOLEAN", {"default": False}),
            seed=("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff}),
            version=(["api_default", "flare", "sunburst"], {"default": "api_default"}))
        return {"required": {
            "model": (image_models_26.G26_MODELS, {"default": image_models_26.G26_MODELS[0]}),
            "mode": (["image", "gif"], {"default": "image", "tooltip": "GIF preserves all frames and automatically saves the original animation | GIF 保留全部帧并自动保存原始动图"}),
            "prompt": ("STRING", {"default": "", "multiline": True}),
            "size": (image_models_26.IMAGE_SIZES, {"default": "1:1"}),
            "width": ("INT", {"default": 1024, "min": 16, "max": 3840, "step": 16}),
            "height": ("INT", {"default": 1024, "min": 16, "max": 3840, "step": 16}),
            "resolution": (["1k", "2k", "4k"], {"default": "1k"}),
            "quality": (image_models_26.QUALITIES, {"default": "auto"}),
            "complexity": (["api_default", "low", "medium", "high"], {"default": "api_default"}),
            "n": ("INT", {"default": 1, "min": 1, "max": 4}),
            "output_format": (["png", "jpeg", "webp"], {"default": "png"}),
            "output_compression": ("INT", {"default": -1, "min": -1, "max": 100}),
            "frame_size": (image_models_26.FRAME_SIZES, {"default": "512x512"}),
            "frame_width": ("INT", {"default": 512, "min": 16, "max": 3840, "step": 16}),
            "frame_height": ("INT", {"default": 512, "min": 16, "max": 3840, "step": 16}),
            "frame_count": ("INT", {"default": 9, "min": 2, "max": 16}),
            "frame_duration_ms": ("INT", {"default": 200, "min": 20, "step": 10}),
            "mask_url": ("STRING", {"default": ""}),
            "markup_url": ("STRING", {"default": ""}),
            "filename_prefix": ("STRING", {"default": "seedance/g26"}),
        }, "optional": optional}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        return image_models_26.validate_g26(kwargs, strict=strict)

    @classmethod
    def build_payload(cls, kwargs, images):
        return image_models_26.g26_payload(kwargs, images)

    def _make_error_result(self, error_msg):
        result = super()._make_error_result(error_msg)
        result["result"] += ("", "[]", "[]", "[]")
        return result

    def execute(self, **kwargs):
        # The collector owns per-slot failure handling inside a concurrent worker.
        if progress_is_suppressed():
            kwargs["skip_error"] = False
        return super().execute(**kwargs)

    def _execute_inner(self, **kwargs):
        valid = self.VALIDATE_INPUTS(strict=True, **kwargs)
        if valid is not True:
            raise SeedanceAPIError(valid)
        prefix = kwargs.get("filename_prefix", "seedance/g26")
        image_artifacts.output_target(prefix)
        lowprice = kwargs.get("model", image_models_26.G26_MODELS[0]) == image_models_26.G26_MODELS[0]
        encoded = preview_models.encode_references(kwargs, image_models_26.G26_LOWPRICE_MAX_REFERENCES if lowprice else 16)
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        progress = lambda value: pbar.update_absolute(int(value), 100) if pbar else None
        progress(0)
        refs = [upload_media(data, f"reference_{index}.png", "image/png", config, logger_prefix=self._log_prefix)
                for index, data in encoded]
        task_id = submit_image_task(self.build_payload(kwargs, refs), config, logger_prefix=self._log_prefix)
        progress(20)
        final = poll_image_task(task_id, config, on_progress=lambda value: progress(20 + value * .7), logger_prefix=self._log_prefix)
        urls = extract_image_urls(final)
        if not urls:
            raise SeedanceAPIError("Image task returned no result URLs")
        images, paths, entries, durations = [], [], [], []
        animated = False
        for index, url in enumerate(urls):
            image, path, entry, timing, extension = image_artifacts.download_original(
                url, prefix, kwargs.get("mode", "image") == "gif", self._log_prefix)
            images.append(image)
            paths.append(path)
            entries.append(entry)
            durations.append(timing)
            animated |= image.shape[0] > 1
            progress(90 + 10 * (index + 1) / len(urls))
        if len({tuple(image.shape[1:]) for image in images}) != 1:
            raise SeedanceAPIError("Result images have different dimensions; originals were saved but cannot form one IMAGE batch")
        response = json.dumps(final, ensure_ascii=False, indent=2)
        ui = {"images": entries, "text": [paths[0]]}
        if animated:
            ui["animated"] = (True,)
        return {"ui": ui, "result": (torch.cat(images), urls[0], task_id, response, paths[0],
                    json.dumps(urls), json.dumps(paths), json.dumps(durations))}


class HunyuanImage35Preview(_ReferenceImageGeneration):
    KIND = "hy"
    MAX_REFERENCES = 5

    @classmethod
    def controls(cls):
        return {
            "prompt": ("STRING", {"default": "", "multiline": True}),
            "size": (preview_models.HY_SIZES, {"default": "auto"}),
            "resolution": (preview_models.HY_RESOLUTIONS, {"default": "1K"}),
            "width": ("INT", {"default": 1024, "min": 256, "max": 8192, "step": 1}),
            "height": ("INT", {"default": 1024, "min": 256, "max": 8192, "step": 1}),
            "negative_prompt": ("STRING", {"default": "", "multiline": True}),
            "seed": ("INT", {"default": 0, "min": 0, "max": 9007199254740991,
                              "tooltip": "0 selects a random API result | 0 表示上游随机"}),
        }


class MuseImage2(_ReferenceImageGeneration):
    KIND = "muse_image2"
    MAX_REFERENCES = 10

    @classmethod
    def controls(cls):
        return {
            "prompt": ("STRING", {"default": "", "multiline": True}),
            "size": (preview_models.MUSE2_SIZES, {"default": "auto"}),
            "resolution": (preview_models.MUSE2_RESOLUTIONS, {"default": "1K"}),
        }


class MuseImage(_ReferenceImageGeneration):
    KIND = "muse_image"

    @classmethod
    def controls(cls):
        return {
            "prompt": ("STRING", {"default": "", "multiline": True}),
            "size": (preview_models.MUSE_SIZES, {"default": "auto"}),
        }


class Flux3ImageVariants(_ReferenceImageGeneration):
    KIND = "flux"
    MAX_REFERENCES = 10

    @classmethod
    def controls(cls):
        return {
            "model": (flux3_variants.MODELS, {"default": flux3_variants.MODELS[0]}),
            "prompt": ("STRING", {"default": "", "multiline": True}),
            "resolution": (flux3_variants.RESOLUTIONS, {"default": "1k"}),
            "aspect_ratio": (flux3_variants.RATIOS, {"default": "auto"}),
            "grounding": ("BOOLEAN", {"default": True}),
            "safety_tolerance": ("INT", {"default": 2, "min": 0, "max": 4}),
            "steps": ("INT", {"default": 0, "min": 0, "max": 16,
                               "tooltip": "0 uses the API default | 0 使用接口默认步数"}),
            "output_format": (["api_default", "jpeg", "png"], {"default": "api_default"}),
            "seed": ("INT", {"default": 0, "min": 0, "max": 2147483647,
                              "tooltip": "Klein: API seed; standard: cache only | Klein 传给接口，标准版仅控制缓存"}),
        }


class MuseVideo(SeedanceVideoNodeBase):
    """Fixed ten-second Muse video with optional composition references."""

    @classmethod
    def INPUT_TYPES(cls):
        optional = {f"image{i}": ("IMAGE",) for i in range(1, 10)}
        optional["api_config"] = ("SEEDANCE_CONFIG",)
        optional["skip_error"] = ("BOOLEAN", {"default": False})
        return {
            "required": {
                "prompt": ("STRING", {"default": "", "multiline": True}),
                "size": (preview_models.MUSE_SIZES, {"default": "auto"}),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        return preview_models.validate("muse_video", kwargs, strict=strict)

    def build_payload(self, kwargs, media=None):
        return preview_models.payload("muse_video", kwargs, (media or {}).get("images", []))

    def _execute_inner(self, **kwargs):
        valid = self.VALIDATE_INPUTS(strict=True, **kwargs)
        if valid is not True:
            raise SeedanceAPIError(valid)
        encoded = preview_models.encode_references(kwargs, 9, total=preview_models.MUSE_REFERENCE_BYTES)
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)
        images = []
        for index, data in encoded:
            images.append(upload_media(data, f"reference_{index}.png", "image/png", config,
                                       logger_prefix=self._log_prefix))
            self._update_progress(pbar, len(images) / len(encoded) * 15)
        task_id = submit_legacy_video_task(self.build_payload(kwargs, {"images": images}), config,
                                            logger_prefix=self._log_prefix)
        self._update_progress(pbar, 20)
        final = poll_legacy_video_task(task_id, config, logger_prefix=self._log_prefix,
            on_progress=lambda value: self._update_progress(pbar, 20 + value * .75))
        self._update_progress(pbar, 95)
        url = extract_legacy_video_url(final)
        video = download_video(url, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 100)
        return self._make_success_result(video, url, task_id, final)


class Flux3Image(SeedanceImageNodeBase):
    """FLUX 3 text generation and reference-image editing."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        optional = {
            f"image{i}": ("IMAGE", {"tooltip": f"Reference image {i}/10 | 参考图 {i}/10"})
            for i in range(1, MAX_FLUX3_IMAGE_REFERENCES + 1)
        }
        optional["api_config"] = ("SEEDANCE_CONFIG", {})
        optional["skip_error"] = ("BOOLEAN", {"default": False})
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "resolution": (FLUX3_IMAGE_RESOLUTIONS, {"default": "1k"}),
                "aspect_ratio": (FLUX3_IMAGE_RATIOS, {"default": "auto"}),
                "grounding": ("BOOLEAN", {"default": True}),
                "safety_tolerance": ("INT", {"default": 2, "min": 0, "max": 4}),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(cls, prompt=None, resolution=None, aspect_ratio=None,
                        safety_tolerance=None, strict=False, **kwargs):
        if strict and not str(prompt or "").strip():
            return "FLUX 3 Image requires a prompt | 必须填写提示词"
        if resolution not in (None, *FLUX3_IMAGE_RESOLUTIONS):
            return "unsupported FLUX 3 Image resolution | 不支持的分辨率"
        if aspect_ratio not in (None, *FLUX3_IMAGE_RATIOS):
            return "unsupported FLUX 3 Image aspect ratio | 不支持的画幅比例"
        if safety_tolerance is not None:
            try:
                if int(safety_tolerance) != safety_tolerance or not 0 <= int(safety_tolerance) <= 4:
                    return "safety_tolerance must be an integer from 0 to 4"
            except (TypeError, ValueError):
                return "safety_tolerance must be an integer from 0 to 4"
        return True

    @property
    def _log_prefix(self):
        return FLUX3_IMAGE_MODEL

    def build_payload(self, kwargs, images):
        validation = self.VALIDATE_INPUTS(**kwargs, strict=True)
        if validation is not True:
            raise SeedanceAPIError(validation)
        if len(images) > MAX_FLUX3_IMAGE_REFERENCES:
            raise SeedanceAPIError("FLUX 3 Image accepts at most 10 references | 最多十张参考图")
        payload = {
            "model": FLUX3_IMAGE_MODEL, "prompt": str(kwargs["prompt"]).strip(),
            "resolution": kwargs["resolution"], "aspect_ratio": kwargs["aspect_ratio"],
            "grounding": bool(kwargs.get("grounding", True)),
            "safety_tolerance": int(kwargs.get("safety_tolerance", 2)), "n": 1,
        }
        if images:
            payload["images"] = images
        return payload

    def _execute_inner(self, api_config=None, **kwargs):
        validation = self.VALIDATE_INPUTS(**kwargs, strict=True)
        if validation is not True:
            raise SeedanceAPIError(validation)
        references = [
            (index, kwargs[f"image{index}"])
            for index in range(1, MAX_FLUX3_IMAGE_REFERENCES + 1)
            if kwargs.get(f"image{index}") is not None
        ]
        for _, image in references:
            if len(getattr(image, "shape", ())) != 4 or int(image.shape[0]) != 1:
                raise SeedanceAPIError("each FLUX image input requires one image | 每路只能连接一张图")
        config = get_config(api_config)
        pbar = _make_progress_bar(100)
        urls = []
        for index, image in references:
            urls.append(upload_media(
                image_to_png_bytes(image), f"flux3_image_reference_{index}.png", "image/png",
                config, logger_prefix=self._log_prefix,
            ))
            if pbar:
                pbar.update_absolute(int(len(urls) / len(references) * 15), 100)
        task_id = submit_image_task(self.build_payload(kwargs, urls), config, logger_prefix=self._log_prefix)
        if pbar:
            pbar.update_absolute(20, 100)
        final = poll_image_task(
            task_id, config,
            on_progress=(lambda value: pbar.update_absolute(20 + int(value * .75), 100)) if pbar else None,
            logger_prefix=self._log_prefix,
        )
        if pbar:
            pbar.update_absolute(95, 100)
        result_url = extract_image_url(final)
        image = download_image(result_url, logger_prefix=self._log_prefix)
        if pbar:
            pbar.update_absolute(100, 100)
        response_str = json.dumps(final, ensure_ascii=False, indent=2)
        return {"ui": {"text": [result_url, response_str]},
                "result": (image, result_url, task_id, response_str)}


class _H3TurboContract:
    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True

    @classmethod
    def INPUT_TYPES(cls):
        spec = h3_turbo.PROFILES[cls.KIND]
        required = {"prompt": ("STRING", {"default": "", "multiline": True}),
                    "resolution": (spec["resolutions"], {"default": spec["default"]}),
                    "ratio": (spec["ratios"], {"default": spec["ratios"][0]})}
        if cls.KIND == "video":
            required["seconds"] = ([str(i) for i in range(3, 16)], {"default": "5"})
        else:
            if cls.KIND == "minimax_image":
                required["output_format"] = (["jpeg", "png", "webp"], {"default": "jpeg"})
            required["seed"] = ("INT", {"default": -1, "min": -1, "max": 2147483647,
                                        "tooltip": "-1 omits API seed; 0 is valid."})
        optional = {f"image{i}": ("IMAGE",) for i in range(1, spec["images"] + 1)}
        if cls.KIND == "video":
            optional.update({f"audio{i}": ("AUDIO", {"tooltip": "MP3/WAV references; local AUDIO is encoded to WAV. Total at most 10 MiB."}) for i in range(1, 4)})
        optional.update(api_config=("SEEDANCE_CONFIG",), skip_error=("BOOLEAN", {"default": False}))
        return {"required": required, "optional": optional}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            return h3_turbo.validate(cls.KIND, kwargs, strict)
        except SeedanceAPIError as error:
            return str(error)

    @property
    def _log_prefix(self):
        return h3_turbo.PROFILES[self.KIND]["model"]

    def _execute_inner(self, **kwargs):
        # Encode and validate every local reference before uploading any of them.
        media = h3_turbo.encode_media(self.KIND, kwargs)
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        def progress(value):
            if pbar:
                pbar.update_absolute(int(value), 100)
        images, audios = [], []
        for index, (name, data, mime) in enumerate(media):
            url = upload_media(data, name + (".png" if mime == "image/png" else ".wav"), mime,
                               config, logger_prefix=self._log_prefix)
            (images if mime == "image/png" else audios).append(url)
            progress(15 * (index + 1) / len(media))
        body = h3_turbo.payload(self.KIND, kwargs, images, audios)
        video = self.KIND == "video"
        submit = submit_legacy_video_task if video else submit_image_task
        poll = poll_legacy_video_task if video else poll_image_task
        task = submit(body, config, logger_prefix=self._log_prefix)
        progress(20)
        final = poll(task, config, on_progress=lambda value: progress(20 + value * .75), logger_prefix=self._log_prefix)
        url = extract_legacy_video_url(final) if video else extract_image_urls(final)[0]
        output = (download_video if video else download_image)(url, logger_prefix=self._log_prefix)
        progress(100)
        response = json.dumps(final, ensure_ascii=False, indent=2)
        return {"ui": {"text": [url, response]}, "result": (output, url, task, response)}


class MinimaxH3ComfyUIMax(_H3TurboContract, SeedanceVideoNodeBase):
    KIND = "video"


class MinimaxH3Image(_H3TurboContract, SeedanceImageNodeBase):
    KIND = "minimax_image"
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response")


class QwenImage21Turbo(_H3TurboContract, SeedanceImageNodeBase):
    KIND = "qwen"
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response")


class _H3ComfyVideo(SeedanceVideoNodeBase):
    @classmethod
    def INPUT_TYPES(cls):
        spec = h3_comfy.PROFILES[cls.KIND]
        required = {
            "prompt": ("STRING", {"default": "", "multiline": True,
                "tooltip": ("Use <Picture n> for views of the same person. Speech comes from the driving audio."
                            if cls.KIND == "digital" else
                            "Use <Picture n> for images. WF/SelfLift also support <Audio n>; Wuxi/CharSwap use audio descriptions.")}),
            "seconds": ([str(i) for i in range(spec["min_seconds"], 16)], {"default": "5"}),
            "resolution": (spec["resolutions"], {"default": spec["default"]}),
            "ratio": (h3_comfy.ratios(cls.KIND, "768p" if cls.KIND == "charswap" else spec["default"]),
                      {"default": "auto" if cls.KIND in h3_comfy.DURATION_MODES else "16:9"}),
        }
        if cls.KIND in h3_comfy.DURATION_MODES:
            required.update(duration_mode=(["seconds", "frames"], {"default": "seconds"}),
                            frames=(h3_comfy.FRAMES, {"default": 124}))
        if spec["seed"]:
            required["seed"] = ("INT", {"default": -1, "min": -1, "max": 2147483647})
        optional = {f"image{i}": ("IMAGE",) for i in range(1, spec["images"] + 1)}
        optional.update({f"audio{i}": ("AUDIO",) for i in range(1, spec["audios"] + 1)})
        optional.update({f"video{i}": ("VIDEO",) for i in range(1, spec["videos"] + 1)})
        if spec["videos"]:
            optional["video_urls"] = ("STRING", {"default": "", "multiline": True,
                "tooltip": "Public MP4 URLs, one per line. Local videos are submitted first; combined count uses the model limit."})
        optional.update(api_config=("SEEDANCE_CONFIG",), skip_error=("BOOLEAN", {"default": False}))
        if cls.KIND == "digital":
            optional["prompt_extend"] = ("BOOLEAN", {"default": True,
                "tooltip": "Use the API's default prompt expansion; turn off to send prompt_extend=false."})
        return {"required": required, "optional": optional}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            return h3_comfy.validate(cls.KIND, kwargs, strict)
        except (SeedanceAPIError, ValueError) as error:
            return str(error)

    @property
    def _log_prefix(self):
        return h3_comfy.PROFILES[self.KIND]["model"]

    def build_payload(self, kwargs, media):
        return h3_comfy.payload(self.KIND, kwargs, media["images"], media["audios"], media["videos"])

    def _execute_inner(self, **kwargs):
        encoded = h3_comfy.encode_media(self.KIND, kwargs)
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        media = {"images": [], "audios": [], "videos": []}
        for index, (name, data, mime) in enumerate(encoded):
            extension, family = {"image/png": ("png", "images"), "audio/wav": ("wav", "audios"), "video/mp4": ("mp4", "videos")}[mime]
            media[family].append(upload_media(data, name + "." + extension, mime, config, logger_prefix=self._log_prefix))
            self._update_progress(pbar, 15 * (index + 1) / len(encoded))
        media["videos"].extend(h3_comfy.video_urls(kwargs.get("video_urls", "")))
        task = submit_legacy_video_task(self.build_payload(kwargs, media), config, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 20)
        final = poll_legacy_video_task(task, config, logger_prefix=self._log_prefix,
                                      on_progress=lambda value: self._update_progress(pbar, 20 + value * .75))
        url = extract_legacy_video_url(final)
        video = download_video(url, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 100)
        return self._make_success_result(video, url, task, final)


class MinimaxH3ComfyUICharSwap(_H3ComfyVideo):
    KIND = "charswap"


class MinimaxH3ComfyUIWuxi(_H3ComfyVideo):
    KIND = "wuxi"


class MinimaxH3ComfyUIWF(_H3ComfyVideo):
    KIND = "wf"


class MinimaxH3ComfyUISelfLift(_H3ComfyVideo):
    KIND = "selflift"


class MinimaxH3ComfyUIDigitalHuman(_H3ComfyVideo):
    KIND = "digital"


class _LegacyReferenceVideo(SeedanceVideoNodeBase):
    """Submit documented legacy video tasks after preparing every local reference."""

    REQUIRE_HTTPS_UPLOADS = False

    def _append_reference(self, body, field, url):
        location = body if field == "images" else body["metadata"]
        location.setdefault(field, []).append(url)

    HTTPS_UPLOAD_ERROR = "FLUX 3.1 requires public HTTPS reference URLs"

    def _submit_config(self, config):
        return config

    def _execute_inner(self, **kwargs):
        body, media = self.prepare(kwargs)
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        for index, (field, filename, mime, data) in enumerate(media, 1):
            url = upload_media(data, filename, mime, config, logger_prefix=self._log_prefix)
            if self.REQUIRE_HTTPS_UPLOADS and not nov21_models.public_url(url, https=True):
                raise SeedanceAPIError(self.HTTPS_UPLOAD_ERROR)
            self._append_reference(body, field, url)
            self._update_progress(pbar, 15 * index / len(media))
        task = submit_legacy_video_task(body, self._submit_config(config), logger_prefix=self._log_prefix)
        self._update_progress(pbar, 20)
        final = poll_legacy_video_task(task, config, logger_prefix=self._log_prefix,
                                      on_progress=lambda value: self._update_progress(pbar, 20 + value * .75))
        return self._download_result(final, task, pbar)

    def _download_result(self, final, task, pbar):
        url = extract_legacy_video_url(final)
        video = download_video(url, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 100)
        return self._make_success_result(video, url, task, final)


class MuseVideo2(_LegacyReferenceVideo):
    """Muse 2 video: optional first frame or ordered reference images."""

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "generation_type": (preview_models.MUSE2_MODES, {"default": "auto", "tooltip":
                "auto: text or first frame + references; frame: one first frame; reference: 1–10 images. | 自动：文生或首帧加参考；frame：单首帧；reference：1–10 张参考图。"}),
            "prompt": ("STRING", {"default": "", "multiline": True}),
            "size": (preview_models.MUSE2_SIZES, {"default": "auto"}),
            "duration": ("INT", {"default": 10, "min": 4, "max": 30, "step": 1}),
        }, "optional": {
            **{f"image{i}": ("IMAGE",) for i in range(1, 11)},
            "api_config": ("SEEDANCE_CONFIG", {}),
            "skip_error": ("BOOLEAN", {"default": False}),
        }}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        return preview_models.validate("muse_video2", kwargs, strict=strict)

    @staticmethod
    def prepare(kwargs):
        body = preview_models.payload("muse_video2", kwargs, [])
        refs = preview_models.encode_references(kwargs, 10, total=preview_models.MUSE_REFERENCE_BYTES)
        return body, [("images", f"reference_{i}.png", "image/png", data) for i, data in refs]


class VolcSubtitleErase(_LegacyReferenceVideo):
    """Erase subtitles or all text from one uploaded clip."""

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "video1": ("VIDEO", {"tooltip": "MP4 / MOV / M4V / WEBM, ≤ 500 MB"}),
            "mode": (ltx_flux31.VOLC_MODES, {"default": "standard"}),
            "erase_type": (ltx_flux31.VOLC_TYPES, {"default": "subtitle", "tooltip": "subtitle: 只擦字幕；text: 擦除所有文字。"}),
            "encode_mode": (ltx_flux31.VOLC_ENCODING, {"default": "size", "tooltip": "size: 文件更小；quality: 画质优先。"}),
        }, "optional": {"api_config": ("SEEDANCE_CONFIG", {}), "skip_error": ("BOOLEAN", {"default": False})}}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            ltx_flux31.volc_request(kwargs, strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    def _append_reference(self, body, field, url):
        body["metadata"][field] = url  # video_url is scalar, unlike LTX.

    prepare = staticmethod(ltx_flux31.volc_prepare)


class MiaoshouSegmentVideo(_LegacyReferenceVideo):
    """Return every silent shot as an ordered ComfyUI list, not only the first URL."""

    RETURN_TYPES = ("VIDEO", "STRING", "STRING", "STRING", "STRING", "INT")
    RETURN_NAMES = ("clips", "clip_urls", "task_id", "response", "local_paths", "clip_count")
    OUTPUT_IS_LIST = (True, True, False, False, True, False)

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"video1": ("VIDEO", {"tooltip":
            "One MP4/MOV up to 120s. Clips are silent. | 单个 MP4/MOV，最长 120 秒，按原顺序输出无声片段。"})},
                "optional": {"api_config": ("SEEDANCE_CONFIG",), "skip_error": ("BOOLEAN", {"default": False})}}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            dec15_models.segment_request(kwargs, strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    prepare = staticmethod(dec15_models.segment_prepare)

    def _download_result(self, final, task, pbar):
        urls = dec15_models.segment_urls(final)
        clips, paths = [], []
        for i, url in enumerate(urls, 1):
            video, path = download_video_with_path(url, logger_prefix=self._log_prefix)
            clips.append(video)
            paths.append(path)
            self._update_progress(pbar, 95 + 5 * i / len(urls))
        response = json.dumps(final, ensure_ascii=False, indent=2)
        return {"ui": {"text": [*urls, response]}, "result": (clips, urls, task, response, paths, len(clips))}

    def _make_error_result(self, error_msg):
        result = super()._make_error_result(error_msg)
        video, url, task, response = result["result"]
        result["result"] = ([video], [url], task, response, [""], 0)
        return result


class PixVerseV7Video(_LegacyReferenceVideo):
    """PixVerse V7 text, first-frame and multimodal generation."""

    REQUIRE_HTTPS_UPLOADS = True
    HTTPS_UPLOAD_ERROR = "PixVerse V7 requires a public HTTPS reference URL"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "generation_type": (dec15_models.PIX_MODES, {"default": "auto", "tooltip":
                "Auto treats one image as first frame; select reference to use a single reference image. | 自动将单图视为首帧；单图作参考时选 reference。"}),
            "prompt": ("STRING", {"default": "", "multiline": True, "tooltip":
                "Required except first-frame mode. Use @image1, @video1 or @audio1 with trailing spaces. | 首帧模式可不填；素材名后加空格。"}),
            "seconds": ("INT", {"default": 5, "min": 3, "max": 60}),
            "resolution": (dec15_models.PIX_RES, {"default": "720p"}),
            "ratio": (dec15_models.PIX_RATIOS, {"default": "api_default"}),
            "generate_audio": ("BOOLEAN", {"default": False}),
            "nsfw_check": ("BOOLEAN", {"default": False}),
        }, "optional": {
            **{f"{media}{i}": (media.upper(),) for media, cap in dec15_models.PIX_LIMITS.items()
               for i in range(1, cap + 1)},
            "api_config": ("SEEDANCE_CONFIG", {}),
            "skip_error": ("BOOLEAN", {"default": False}),
        }}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            dec15_models.pix_request(kwargs, strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    prepare = staticmethod(dec15_models.pix_prepare)


class Kling45Preview(_LegacyReferenceVideo):
    """Kling 4.5 generation and draft conversion, using the documented legacy API."""

    REQUIRE_HTTPS_UPLOADS = True
    HTTPS_UPLOAD_ERROR = "Kling 4.5 requires a public HTTPS reference URL"
    SEEDANCE_EXPLICIT_CACHE_ONLY_SEED = True

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "model": (dec15_models.KLING, {"default": dec15_models.KLING[0]}),
            "prompt": ("STRING", {"default": "", "multiline": True}),
            "seconds": ("INT", {"default": 5, "min": 4, "max": 45}),
            "resolution": (dec15_models.KLING_RES, {"default": "1080p", "tooltip": "480p is a draft | 480p 为样片"}),
            "ratio": (dec15_models.KLING_RATIOS, {"default": "api_default"}),
            "watermark": ("BOOLEAN", {"default": False}),
        }, "optional": {
            "image1": ("IMAGE", {"tooltip": "First frame or Image 1 | 首帧或参考图 1（必填）"}),
            "image2": ("IMAGE", {"tooltip": "Optional last frame or Image 2 | 可选尾帧或参考图 2"}),
            "api_config": ("SEEDANCE_CONFIG", {}),
            "skip_error": ("BOOLEAN", {"default": False}),
            "draft_task_id": ("STRING", {"default": "", "tooltip":
                "Same-account completed 480p draft, valid 14 days. Connect its task_id, not its video URL. | 本账号 14 天内已完成的 480p 样片任务 ID，继承参考图和参数。"}),
            # Append after all legacy widgets and keep api_config at socket 2.
            "seed": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff}),
            "generation_type": (dec15_models.KLING_GENERATION_TYPES, {"default": "frame", "tooltip":
                "frame：首帧必填，尾帧可选。reference：按顺序接入 1–9 张图，提示词用 图1、图2 或 Image 1、Image 2 引用。"}),
            **{f"image{i}": ("IMAGE", {"tooltip": f"Image {i} | 参考图 {i}"})
               for i in range(3, dec15_models.KLING_MAX_REFERENCES + 1)},
        }}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            # Linked inputs (including the draft task ID) are None during graph validation.
            if not strict:
                kwargs = {key: value for key, value in kwargs.items() if value is not None}
            dec15_models.kling_request(kwargs, strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    prepare = staticmethod(dec15_models.kling_prepare)


class LTXSubtitleWatermarkRemove(_LegacyReferenceVideo):
    """Remove overlays from a source clip without submitting a prompt."""

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"video1": ("VIDEO", {"tooltip":
            "MP4/MOV, 5–20 seconds; use video you have permission to edit. | MP4/MOV，5–20 秒；请使用有权处理的视频。"})},
            "optional": {"api_config": ("SEEDANCE_CONFIG", {}), "skip_error": ("BOOLEAN", {"default": False})}}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            ltx_flux31.ltx_request(kwargs, strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    prepare = staticmethod(ltx_flux31.ltx_prepare)


class Flux31Video(_LegacyReferenceVideo):
    """Text, first frame or up to eight references combined."""

    REQUIRE_HTTPS_UPLOADS = True

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "generation_type": (ltx_flux31.MODES, {"default": "auto", "tooltip":
                "Auto uses one image as a first frame. Select reference to use one image as a reference. | 自动将单张图视为首帧；单图作参考时请选择 reference。"}),
            "prompt": ("STRING", {"default": "", "multiline": True, "tooltip":
                "Required, 1–10000 characters | 必填，1–10000 字符"}),
            "seconds": ("INT", {"default": 5, "min": 5, "max": 20}),
            "resolution": (ltx_flux31.RESOLUTIONS, {"default": "720p"}),
            "ratio": (ltx_flux31.RATIOS, {"default": "api_default", "tooltip":
                "Omit the API ratio by default; frame mode then follows its first image. | 默认不发送比例；首帧模式跟随首帧。"}),
            "quality": (ltx_flux31.QUALITIES, {"default": "high"}),
        }, "optional": {
            **{f"{kind}{i}": (kind.upper(),) for kind in ("image", "video", "audio")
               for i in range(1, ltx_flux31.MAX_REFERENCES + 1)},
            "api_config": ("SEEDANCE_CONFIG", {}),
            "skip_error": ("BOOLEAN", {"default": False}),
        }}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            ltx_flux31.flux_request(kwargs, strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    prepare = staticmethod(ltx_flux31.flux_prepare)


class _SeedanceDiscountVideo(_LegacyReferenceVideo):
    REQUIRE_HTTPS_UPLOADS = True
    HTTPS_UPLOAD_ERROR = "Seedance Discount requires public HTTPS reference URLs"

    @classmethod
    def INPUT_TYPES(cls):
        version = cls.VERSION
        resolutions = seedance_discount.RESOLUTIONS_26 if version == "2.6" else seedance_discount.RESOLUTIONS
        return {"required": {
            "model": (seedance_discount.MODELS[version], {"default": seedance_discount.MODELS[version][0]}),
            "prompt": ("STRING", {"default": "", "multiline": True, "tooltip":
                "Required in all modes, up to 7000 characters | 所有模式必填，最多 7000 字符"}),
            "seconds": ("INT", {"default": 5, "min": 4, "max": seedance_discount.MAX_SECONDS[version],
                                   "tooltip": "4–30 秒" if version == "2.6" else "2.5 Multi with video reference: up to 20 s | 2.5 多模态接参考视频时最多 20 秒"}),
            "resolution": (resolutions, {"default": resolutions[0]}),
            "ratio": (seedance_discount.RATIOS, {"default": "16:9", "tooltip":
                "I2V follows the first frame, regardless of this setting | 图生模式自动跟随首帧"}),
        }, "optional": {
            **{f"{family}{i}": (family.upper(),) for family, count in seedance_discount.LIMITS[version].items()
               for i in range(1, count + 1)},
            "api_config": ("SEEDANCE_CONFIG", {}),
            "skip_error": ("BOOLEAN", {"default": False}),
        }}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            seedance_discount.request(cls.VERSION, kwargs, strict=strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    def prepare(self, kwargs):
        return seedance_discount.prepare(self.VERSION, kwargs)


class Seedance20DiscountVideo(_SeedanceDiscountVideo):
    VERSION = "2.0"


class Seedance25DiscountVideo(_SeedanceDiscountVideo):
    VERSION = "2.5"


class HappyWanVideo(_LegacyReferenceVideo):
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "model": (happywan.MODELS, {"default": happywan.MODELS[0]}),
            "prompt": ("STRING", {"default": "", "multiline": True,
                                  "tooltip": "Required in every mode, maximum 20000 characters | 所有模式必填，最多 20000 字符"}),
            "seconds": ("INT", {"default": 5, "min": 2, "max": 45}),
            "duration_mode": (happywan.DURATIONS, {"default": "fixed", "tooltip":
                "Prime supports auto duration. Edit always follows the source video. | Prime 支持自动时长；编辑始终跟随源视频。"}),
            "resolution": (happywan.RESOLUTIONS, {"default": "720p"}),
            "ratio": (happywan.RATIOS, {"default": "adaptive", "tooltip":
                "Edit/extend always use adaptive. | 编辑和延长始终使用 adaptive。"}),
            "generate_audio": ("BOOLEAN", {"default": True}),
            "reference_task_type": (happywan.TASKS, {"default": "reference", "tooltip":
                "R2V only. Edit modifies the first source video; Prime extend returns only the new segment. | 仅参考生视频：编辑使用第一段视频，Prime 延长只返回新增片段。"}),
        }, "optional": {
            **{f"{family}{i}": (family.upper(),) for family, cap in happywan.CAPS.items() for i in range(1, cap + 1)},
            "api_config": ("SEEDANCE_CONFIG",),
            "skip_error": ("BOOLEAN", {"default": False}),
        }}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            happywan.request(kwargs, strict=strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    prepare = staticmethod(happywan.prepare)


class _ReferenceVideo26(_LegacyReferenceVideo):
    REQUIRE_HTTPS_UPLOADS = True
    HTTPS_UPLOAD_ERROR = "Reference uploads must return public HTTPS URLs"
    MAGI = False

    @classmethod
    def INPUT_TYPES(cls):
        models = [seedance26.MAGI] if cls.MAGI else seedance26.MODELS
        limits = seedance26.MAGI_LIMITS if cls.MAGI else seedance26.LIMITS
        required = {
            "model": (models, {"default": models[0]}),
            "prompt": ("STRING", {"default": "", "multiline": True, "tooltip":
                "仅参考模式，使用 @Image1、@Video1、@Audio1，最多 15000 字符" if cls.MAGI else
                "图生视频：image1 首帧、image2 尾帧；多模态可引用 @Image 1、@Video 1。"}),
            "seconds": ("INT", {"default": 5, "min": 4, "max": 30}),
            "resolution": (["1080p"] if cls.MAGI else seedance26.RESOLUTIONS,
                           {"default": "1080p" if cls.MAGI else "720p"}),
            "ratio": (seedance26.RATIOS if cls.MAGI else seedance26.RATIOS + ["adaptive"], {"default": "16:9"}),
        }
        if not cls.MAGI:
            required.update({
                "omni_reference_task_type": (seedance26.TASK_TYPES, {"default": "auto",
                    "tooltip": "extend 续写、edit 编辑均需参考视频。edit 仅 Global，自动跟随比例和时长。"}),
                "generate_audio": ("BOOLEAN", {"default": True}),
                "auto_duration": ("BOOLEAN", {"default": False}),
                "return_last_frame": ("BOOLEAN", {"default": False, "tooltip": "Global：尾帧信息见 response"}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 2147483647,
                                 "tooltip": "仅 Global 发送模型种子，其他型号只用于本地缓存。"}),
            })
        return {"required": required, "optional": {
            **{f"{family}{i}": (family.upper(),) for family, count in limits.items() for i in range(1, count + 1)},
            "api_config": ("SEEDANCE_CONFIG",),
            "skip_error": ("BOOLEAN", {"default": False}),
        }}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            # A linked model value is absent during ComfyUI's initial validation.
            if not strict and "model" not in kwargs:
                return True
            seedance26.request(kwargs, strict=strict, magi=cls.MAGI)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    def prepare(self, kwargs):
        return seedance26.prepare(kwargs, magi=self.MAGI)


class Seedance26Video(_ReferenceVideo26):
    """Seedance 2.6: domestic and Global, Standard and Flash."""

    def _append_reference(self, body, field, url):
        if not body["model"].endswith("-multi"):
            return super()._append_reference(body, field, url)
        # The API ignores top-level images when content is present. Keep every
        # reference in one ordered content array, including the images.
        kind = {"images": "image_url", "video_url": "video_url", "audio_urls": "audio_url"}[field]
        body["metadata"].setdefault("content", []).append({"type": kind, kind: {"url": url}})


class Seedance26LowPrice(_LegacyReferenceVideo):
    """Text or ordered references. Each media family has its own duration budget."""
    REQUIRE_HTTPS_UPLOADS = True
    HTTPS_UPLOAD_ERROR = "Reference uploads must return public HTTPS URLs"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "model": (seedance26.LOWPRICE_MODELS, {"default": seedance26.LOWPRICE}),
            "prompt": ("STRING", {"default": "", "multiline": True, "tooltip":
                "最多 15000 字符，不支持首尾帧。图/视频/音频上限：Flash 10/5/5，原版 30/10/10。原版每段音视频 2–30 秒，视频、音频分别累计不超过 30 秒。"}),
            "seconds": ("INT", {"default": 5, "min": 4, "max": 30}),
            "resolution": (seedance26.LOWPRICE_RESOLUTIONS, {"default": "720p"}),
            "ratio": (seedance26.RATIOS, {"default": "16:9"}),
        }, "optional": {
            **{f"{family}{i}": (family.upper(),) for family, count in seedance26.LIMITS.items()
               for i in range(1, count + 1)},
            "api_config": ("SEEDANCE_CONFIG",),
            "skip_error": ("BOOLEAN", {"default": False}),
        }}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            seedance26.lowprice_request(kwargs, strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    prepare = staticmethod(seedance26.prepare_lowprice)


class Magi2PerTask(_ReferenceVideo26):
    MAGI = True


class Magi2Video(_LegacyReferenceVideo):
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "model": (magi2.MODELS, {"default": magi2.MODELS[0]}),
            "generation_type": (magi2.MODES, {"default": "auto", "tooltip":
                "Auto uses 1-2 images as frames. Pick reference to use them as reference images. | 自动模式下 1-2 张图为首尾帧；参考图请选 reference。"}),
            "prompt": ("STRING", {"default": "", "multiline": True}),
            "seconds": ("INT", {"default": 5, "min": 4, "max": 30}),
            "ratio": (magi2.RATIOS, {"default": "api_default", "tooltip":
                "API default follows the first frame in frame mode. | 图生模式下 api_default 跟随首帧比例。"}),
            "generate_audio": ("BOOLEAN", {"default": True}),
            "seed": ("INT", {"default": 0, "min": 0, "max": 2147483647}),
        }, "optional": {
            **{f"{family}{i}": (type_, {"tooltip": tooltip})
               for family, type_, tooltip in (
                   ("image", "IMAGE", "One image per socket; in frame mode image1 is start, image2 is end. | 每路一张图；首尾帧模式按顺序连接。"),
                   ("video", "VIDEO", "2-30 s per clip, up to 30 s total. | 每段 2-30 秒，视频合计不超过 30 秒。"),
                   ("audio", "AUDIO", "2-30 s per clip, up to 30 s total. | 每段 2-30 秒，音频合计不超过 30 秒。"),
               ) for i in range(1, magi2.CAPS[family] + 1)},
            "api_config": ("SEEDANCE_CONFIG",),
            "skip_error": ("BOOLEAN", {"default": False}),
        }}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            magi2.request(kwargs, strict=strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    prepare = staticmethod(magi2.prepare)


class _H3Fixed768(_LegacyReferenceVideo):
    @classmethod
    def INPUT_TYPES(cls):
        _, images, audio, videos, seconds = h3_token.PROFILES[cls.KIND]
        ratios = ["auto"] if cls.KIND == "charswap" else h3_token.RATIOS
        required = {
            "prompt": ("STRING", {"default": "", "multiline": True}),
            "seconds": ([str(i) for i in range(seconds, 16)], {"default": "5"}),
            "ratio": (ratios, {"default": ratios[0]}),
        }
        if cls.KIND == "charswap":
            required.update(duration_mode=(["seconds", "frames"], {"default": "seconds"}),
                            frames=(h3_token.FRAMES, {"default": 124}))
        optional = {
            **{f"image{i}": ("IMAGE",) for i in range(1, (1 if cls.KIND == "digital" else images) + 1)},
            **{f"audio{i}": ("AUDIO",) for i in range(1, audio + 1)},
            **{f"video{i}": ("VIDEO",) for i in range(1, videos + 1)},
        }
        if videos:
            optional["video_urls"] = ("STRING", {"default": "", "tooltip": "One public MP4 URL instead of a local video."})
        optional.update(api_config=("SEEDANCE_CONFIG",), skip_error=("BOOLEAN", {"default": False}))
        if cls.KIND == "digital":
            # Append sockets so the original image1/audio1/api_config links retain their indexes.
            optional.update({f"image{i}": ("IMAGE",) for i in range(2, images + 1)})
        return {"required": required, "optional": optional}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            h3_token.plan(cls.KIND, kwargs, strict)
            return True
        except (SeedanceAPIError, ValueError) as error:
            return str(error)

    def prepare(self, kwargs):
        body, refs = h3_token.plan(self.KIND, kwargs, strict=True)
        return body, h3_token.encode(self.KIND, body, refs)


class MinimaxH3WFToken(_H3Fixed768):
    KIND = "wf"


class MinimaxH3JYToken(_H3Fixed768):
    KIND = "jy"


class MinimaxH3CharSwapToken(_H3Fixed768):
    KIND = "charswap"


class MinimaxH3CharSwapFastToken(_LegacyReferenceVideo):
    """One subject image and one source MP4; no prompt or reference audio."""

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "image1": ("IMAGE", {"tooltip": "One person, one image, up to 10 MiB | 单人参考图一张，不超过 10 MiB"}),
            "video1": ("VIDEO", {"tooltip": "One person in an MP4 up to 50 MiB | 单人源视频，MP4 不超过 50 MiB"}),
            "seconds": (dec09_models.SECONDS, {"default": "5", "tooltip": "5–15 s, no longer than the source clip | 5–15 秒，不超过源视频时长"}),
        }, "optional": {"api_config": ("SEEDANCE_CONFIG", {}), "skip_error": ("BOOLEAN", {"default": False})}}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            dec09_models.fast_request(kwargs, strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    prepare = staticmethod(dec09_models.fast_prepare)


class MinimaxH3DigitalHumanToken(_H3Fixed768):
    KIND = "digital"


class _H3MultiReferenceVideo(_LegacyReferenceVideo):
    """Separate model profiles sharing the legacy submit/poll/download flow."""

    @classmethod
    def INPUT_TYPES(cls):
        spec = h3_multiref.PROFILES[cls.KIND]
        required = {
            "prompt": ("STRING", {"default": "", "multiline": True,
                                  "tooltip": "Reference supplied media in order: <Picture n>, <Audio n> | 按连接素材顺序引用"}),
            "seconds": (list(h3_multiref.SECONDS), {"default": "5"}),
            "resolution": (list(spec.resolutions), {"default": h3_multiref.RESOLUTION_DEFAULT}),
            "ratio": (list(h3_multiref.RATIOS), {"default": "16:9"}),
        }
        optional = {
            **{f"image{i}": ("IMAGE", {"tooltip": "One image per socket, up to 10 MiB | 每路单图，最多 10 MiB"})
               for i in range(1, spec.images + 1)},
            **{f"audio{i}": ("AUDIO", {"tooltip": "One audio clip per socket, up to 10 MiB | 每路单段音频，最多 10 MiB"})
               for i in range(1, h3_multiref.MAX_AUDIO + 1)},
        }
        if spec.image_required:
            required = {"image1": optional.pop("image1"), **required}
            required["wuxia"] = ("BOOLEAN", {"default": False, "tooltip": "Enable action choreography | 开启武戏动作模式"})
        optional.update(api_config=("SEEDANCE_CONFIG",), skip_error=("BOOLEAN", {"default": False}))
        return {"required": required, "optional": optional}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            h3_multiref.plan(cls.KIND, kwargs, strict=strict)
            return True
        except SeedanceAPIError as exc:
            return str(exc)

    def prepare(self, kwargs):
        return h3_multiref.prepare(self.KIND, kwargs)


class MinimaxH3TudouDrama(_LegacyReferenceVideo):
    REQUIRE_HTTPS_UPLOADS = True
    HTTPS_UPLOAD_ERROR = "Tudou Drama references require public HTTPS URLs"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "prompt": ("STRING", {"default": "", "multiline": True, "tooltip":
                "最多 10000 UTF-8 字节；按连接顺序使用 <Picture 1> 和 <Audio 1>。"}),
            "seconds": ("INT", {"default": 5, "min": 3, "max": 15}),
            "resolution": (h3_multiref.TUDOU_RES, {"default": "480p"}),
            "ratio": (h3_multiref.TUDOU_RATIOS, {"default": "16:9"}),
            "seed": ("INT", {"default": -1, "min": -1, "max": 2147483647, "tooltip": "-1 不传种子"}),
        }, "optional": {
            **{f"image{i}": ("IMAGE", {"tooltip": "单张不超过 20 MiB，总计不超过 80 MiB"}) for i in range(1, 10)},
            **{f"audio{i}": ("AUDIO", {"tooltip": "音频合计不超过 15 秒和 10 MiB"}) for i in range(1, 4)},
            "api_config": ("SEEDANCE_CONFIG",), "skip_error": ("BOOLEAN", {"default": False}),
        }}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            h3_multiref.tudou_request(kwargs, strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    prepare = staticmethod(h3_multiref.prepare_tudou)


class MinimaxH3Turbo1MP(_H3MultiReferenceVideo):
    KIND = "turbo"


class MinimaxH3Ref768p(_H3MultiReferenceVideo):
    KIND = "ref"


class MinimaxH3Wuxia1440p(_H3MultiReferenceVideo):
    KIND = "wuxia"


class HeyGenAvatar6(_LegacyReferenceVideo):
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "model": (nov21_models.HEYGEN, {"default": nov21_models.HEYGEN[0]}),
            "avatar": ("STRING", {"default": "Abigail Sofa Front", "tooltip": "Use an available avatar name from the model Playground."}),
            "prompt": ("STRING", {"default": "", "multiline": True}),
            "voice": ("STRING", {"default": "Warm Pro Narrator"}),
            "motion_prompt": ("STRING", {"default": "", "multiline": True}),
            "ratio": (nov21_models.HEYGEN_RATIOS, {"default": "16:9"}),
            "resolution": (["1080p", "2k"], {"default": "1080p"}),
        }, "optional": {
            "audio": ("AUDIO",),
            "audio_url": ("STRING", {"default": "", "tooltip": "Public HTTPS MP3/WAV/M4A; overrides text and voice. Do not also connect audio."}),
            "api_config": ("SEEDANCE_CONFIG",), "skip_error": ("BOOLEAN", {"default": False}),
        }}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            nov21_models.heygen(kwargs, strict)
            return True
        except SeedanceAPIError as error:
            return str(error)

    def prepare(self, kwargs):
        body = nov21_models.heygen(kwargs, strict=True)
        audio = kwargs.get("audio")
        media = [("audio_urls", "speech.wav", "audio/wav", nov21_models.audio_bytes(audio))] if audio is not None else []
        return body, media


class QwenImageGlobal21(SeedanceImageNodeBase):
    """One-image Qwen 2.1 generation or editing with up to ten references."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        optional = {
            f"image{i}": ("IMAGE", {"tooltip": f"Reference image {i}/10 | 参考图 {i}/10"})
            for i in range(1, MAX_QWEN_IMAGE_GLOBAL_21_IMAGES + 1)
        }
        optional["api_config"] = ("SEEDANCE_CONFIG", {
            "tooltip": "Connect Seedance API Config or use SEEDANCE_API_KEY.",
        })
        optional["skip_error"] = ("BOOLEAN", {
            "default": False,
            "tooltip": "Return a placeholder on failure | 出错时输出占位图。",
        })
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "resolution": (QWEN_IMAGE_GLOBAL_21_RESOLUTIONS, {"default": "2k"}),
                "ratio": (QWEN_IMAGE_GLOBAL_21_RATIOS, {"default": "3:4"}),
                "seed": ("INT", {
                    "default": -1, "min": -1, "max": 9007199254740991,
                    "step": 1, "control_after_generate": True,
                    "tooltip": "-1 omits API seed; 0 is valid | -1 不发送种子，0 是有效种子。",
                }),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(cls, prompt=None, resolution=None, ratio=None, seed=None, strict=False, **kwargs):
        if strict and not str(prompt or "").strip():
            return "prompt is required | 必须填写提示词"
        if resolution is not None and resolution not in QWEN_IMAGE_GLOBAL_21_RESOLUTIONS:
            return "unsupported Qwen 2.1 resolution | 不支持的分辨率"
        if ratio is not None and ratio not in QWEN_IMAGE_GLOBAL_21_RATIOS:
            return "unsupported Qwen 2.1 ratio | 不支持的画幅"
        if seed is not None and not -1 <= int(seed) <= 9007199254740991:
            return "Qwen 2.1 seed must be -1 or 0..9007199254740991"
        return True

    @property
    def _log_prefix(self):
        return QWEN_IMAGE_GLOBAL_21_MODEL

    @staticmethod
    def build_payload(prompt, resolution, ratio, seed, images):
        payload = {
            "model": QWEN_IMAGE_GLOBAL_21_MODEL,
            "prompt": str(prompt).strip(),
            "metadata": {"ratio": ratio, "resolution": resolution},
        }
        if images:
            payload["images"] = images
        if int(seed) >= 0:
            payload["metadata"]["seed"] = int(seed)
        return payload

    def _execute_inner(self, prompt, resolution, ratio, seed, api_config=None, **kwargs):
        validation = self.VALIDATE_INPUTS(
            prompt=prompt, resolution=resolution, ratio=ratio, seed=seed, strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)
        references = [
            (index, kwargs[f"image{index}"])
            for index in range(1, MAX_QWEN_IMAGE_GLOBAL_21_IMAGES + 1)
            if kwargs.get(f"image{index}") is not None
        ]
        for _, image in references:
            if len(getattr(image, "shape", ())) != 4 or int(image.shape[0]) != 1:
                raise SeedanceAPIError("each Qwen 2.1 reference must be one IMAGE, not a batch | 每路只能连接一张图")

        config = get_config(api_config)
        pbar = _make_progress_bar(100)
        urls = []
        for index, image in references:
            urls.append(upload_media(
                image_to_png_bytes(image), f"qwen21_reference_{index}.png", "image/png",
                config, logger_prefix=self._log_prefix,
            ))
            if pbar:
                pbar.update_absolute(int(len(urls) / len(references) * 15), 100)
        task_id = submit_image_task(
            self.build_payload(prompt, resolution, ratio, seed, urls),
            config, logger_prefix=self._log_prefix,
        )
        final = poll_image_task(
            task_id, config,
            on_progress=(lambda value: pbar.update_absolute(20 + int(value * .75), 100)) if pbar else None,
            logger_prefix=self._log_prefix,
        )
        result_url = extract_image_urls(final)[0]
        image = download_image(result_url, logger_prefix=self._log_prefix)
        if pbar:
            pbar.update_absolute(100, 100)
        response_str = json.dumps(final, ensure_ascii=False, indent=2)
        return {"ui": {"text": [result_url, response_str]},
                "result": (image, result_url, task_id, response_str)}


class QwenImage30(SeedanceImageNodeBase):
    """Qwen Image 3.0/3.0 Pro domestic and global generation/editing."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {
            f"image{i}": ("IMAGE", {
                "tooltip": (
                    f"Qwen I2I reference image {i} of {MAX_QWEN_IMAGE_30_IMAGES}; "
                    "ignored by T2I. | Qwen 图像编辑参考图；文生图不使用。"
                ),
            })
            for i in range(1, MAX_QWEN_IMAGE_30_IMAGES + 1)
        }
        optional["api_config"] = ("SEEDANCE_CONFIG", {
            "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
        })
        optional["skip_error"] = ("BOOLEAN", {
            "default": False,
            "tooltip": "On failure return a placeholder image instead of stopping the workflow. | 失败时输出占位图片而不中断工作流。",
        })
        return {
            "required": {
                "model": (QWEN_IMAGE_30_MODELS, {
                    "default": QWEN_IMAGE_30_T2I_MODEL,
                    "tooltip": (
                        "Qwen Image 3.0 or Pro, domestic or global, for T2I/I2I. | "
                        "Qwen Image 3.0 / Pro 国内或海外文生图、图像编辑。"
                    ),
                }),
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": "Prompt, 5 to 2000 characters. | 提示词，5 到 2000 字符。",
                }),
                "negative_prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": "Optional negative prompt. | 可选负面提示词。",
                }),
                "prompt_extend": ("BOOLEAN", {
                    "default": True,
                    "tooltip": "Enable upstream prompt expansion. | 启用上游提示词扩写。",
                }),
                "sizing_mode": (QWEN_IMAGE_30_SIZING_MODES, {
                    "default": "auto",
                    "tooltip": (
                        "auto omits size; ratio sends metadata.ratio and resolution; "
                        "custom_size sends top-level size. | 自动模式省略尺寸；比例模式发送"
                        "画幅和分辨率；自定义模式发送顶层 size。"
                    ),
                }),
                "resolution": (QWEN_IMAGE_30_RESOLUTIONS, {
                    "default": "1k",
                    "tooltip": "Used only in ratio mode: 1k or 2k. | 仅比例模式使用：1k 或 2k。",
                }),
                "ratio": (QWEN_IMAGE_30_RATIOS, {
                    "default": "1:1",
                    "tooltip": "Used only in ratio mode. | 仅比例模式使用。",
                }),
                "custom_size": ("STRING", {
                    "default": "1024*1024",
                    "tooltip": (
                        "Used only in custom_size mode, for example 1024*1024. | "
                        "仅自定义模式使用，例如 1024*1024。"
                    ),
                }),
                "n": ("INT", {
                    "default": 1,
                    "min": 1,
                    "max": 6,
                    "step": 1,
                    "tooltip": "Number of images requested, 1 to 6. | 请求图片数量，1 到 6。",
                }),
                "seed": ("INT", {
                    "default": -1,
                    "min": -1,
                    "max": 2147483647,
                    "step": 1,
                    "control_after_generate": True,
                    "tooltip": "-1 omits metadata.seed; non-negative values are forwarded. | -1 不发送 seed。",
                }),
            },
            "optional": optional,
        }

    @staticmethod
    def _normalize_custom_size(value: Any) -> str:
        return str(value or "").strip().replace("X", "*").replace("x", "*")

    @classmethod
    def _valid_custom_size(cls, value: Any) -> bool:
        parts = [part.strip() for part in cls._normalize_custom_size(value).split("*")]
        return len(parts) == 2 and all(part.isdigit() and int(part) > 0 for part in parts)

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        model=None,
        prompt=None,
        sizing_mode=None,
        resolution=None,
        ratio=None,
        custom_size=None,
        n=None,
        seed=None,
        strict=False,
        **kwargs,
    ):
        if model not in (None, *QWEN_IMAGE_30_MODELS):
            return f"unsupported Qwen Image 3.0 model: {model}"
        prompt_text = str(prompt or "").strip()
        if strict and not prompt_text:
            return "prompt is required for Qwen Image 3.0 | Qwen Image 3.0 必须填写提示词"
        if prompt_text and not (
            QWEN_IMAGE_30_PROMPT_MIN_LENGTH
            <= len(prompt_text)
            <= QWEN_IMAGE_30_PROMPT_MAX_LENGTH
        ):
            return "Qwen Image 3.0 prompt must contain 5 to 2000 characters | 提示词必须包含 5 到 2000 个字符"
        if sizing_mode is not None and sizing_mode not in QWEN_IMAGE_30_SIZING_MODES:
            return f"unsupported Qwen Image 3.0 sizing_mode: {sizing_mode}"
        if resolution is not None and resolution not in QWEN_IMAGE_30_RESOLUTIONS:
            return "Qwen Image 3.0 resolution must be 1k or 2k | 分辨率必须为 1k 或 2k"
        if ratio is not None and ratio not in QWEN_IMAGE_30_RATIOS:
            return f"unsupported Qwen Image 3.0 ratio: {ratio}"
        if strict and sizing_mode == "custom_size" and not cls._valid_custom_size(custom_size):
            return "Qwen Image 3.0 custom_size must use positive WxH, for example 1024*1024 | 自定义尺寸必须为正数 WxH"
        if n is not None and not 1 <= int(n) <= 6:
            return "Qwen Image 3.0 n must be between 1 and 6 | n 必须在 1 到 6 之间"
        if seed is not None and int(seed) < -1:
            return "Qwen Image 3.0 seed must be -1 or non-negative | seed 必须为 -1 或非负数"
        connected = sum(
            kwargs.get(f"image{i}") is not None
            for i in range(1, MAX_QWEN_IMAGE_30_IMAGES + 1)
        )
        if strict and model in QWEN_IMAGE_30_I2I_MODELS and connected == 0:
            return "Qwen Image 3.0 I2I requires 1 to 3 images | Qwen 图像编辑需要 1 到 3 张参考图"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Qwen_image_3_0"

    def _update_progress(self, pbar, value: float):
        if pbar is not None:
            try:
                pbar.update_absolute(int(value), 100)
            except Exception:
                pass

    def _connected_images(self, kwargs: Dict[str, Any]) -> List[Tuple[int, Any]]:
        return [
            (i, kwargs.get(f"image{i}"))
            for i in range(1, MAX_QWEN_IMAGE_30_IMAGES + 1)
            if kwargs.get(f"image{i}") is not None
        ]

    def _build_payload(
        self,
        model: str,
        prompt: str,
        negative_prompt: str,
        prompt_extend: bool,
        sizing_mode: str,
        resolution: str,
        ratio: str,
        custom_size: str,
        n: int,
        seed: int,
        images: List[str],
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "n": int(n),
            "prompt_extend": bool(prompt_extend),
        }
        negative_text = str(negative_prompt or "").strip()
        if negative_text:
            payload["negative_prompt"] = negative_text

        metadata: Dict[str, Any] = {}
        if int(seed) >= 0:
            metadata["seed"] = int(seed)
        if sizing_mode == "ratio":
            metadata["ratio"] = ratio
            metadata["resolution"] = resolution
        elif sizing_mode == "custom_size":
            payload["size"] = self._normalize_custom_size(custom_size)
        if metadata:
            payload["metadata"] = metadata

        if model in QWEN_IMAGE_30_I2I_MODELS:
            if not 1 <= len(images) <= MAX_QWEN_IMAGE_30_IMAGES:
                raise SeedanceAPIError(
                    "Qwen Image 3.0 I2I requires 1 to 3 images | "
                    "Qwen 图像编辑需要 1 到 3 张参考图"
                )
            payload["images"] = images
        return payload

    def _execute_inner(
        self,
        model: str,
        prompt: str,
        negative_prompt: str,
        prompt_extend: bool,
        sizing_mode: str,
        resolution: str,
        ratio: str,
        custom_size: str,
        n: int,
        seed: int,
        api_config=None,
        **kwargs,
    ):
        prompt_text = str(prompt or "").strip()
        validation = self.VALIDATE_INPUTS(
            model=model,
            prompt=prompt_text,
            sizing_mode=sizing_mode,
            resolution=resolution,
            ratio=ratio,
            custom_size=custom_size,
            n=n,
            seed=seed,
            strict=True,
            **kwargs,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        config = get_config(api_config)
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)
        image_urls: List[str] = []
        if model in QWEN_IMAGE_30_I2I_MODELS:
            references = self._connected_images(kwargs)
            for done, (slot, tensor) in enumerate(references, start=1):
                image_urls.append(upload_media(
                    image_to_png_bytes(tensor),
                    f"qwen_image_3_reference_{slot}.png",
                    "image/png",
                    config,
                    logger_prefix=self._log_prefix,
                ))
                self._update_progress(pbar, done / len(references) * 15)
        self._update_progress(pbar, 15)

        payload = self._build_payload(
            model,
            prompt_text,
            negative_prompt,
            prompt_extend,
            sizing_mode,
            resolution,
            ratio,
            custom_size,
            n,
            seed,
            image_urls,
        )
        task_id = submit_image_task(payload, config, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 20)

        def on_progress(progress: int):
            self._update_progress(pbar, 20 + progress / 100.0 * 75)

        final_response = poll_image_task(
            task_id,
            config,
            on_progress=on_progress,
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 95)
        image_url = extract_image_url(final_response)
        image = download_image(image_url, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 100)

        response_str = json.dumps(final_response, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": [image_url, response_str]},
            "result": (image, image_url, task_id, response_str),
        }


# ---------------------------------------------------------------------------
# Zhenzhen Image GK v1.5 image generation and editing
# ---------------------------------------------------------------------------

class ZhenzhenImageGKV15(SeedanceImageNodeBase):
    """Zhenzhen Image GK v1.5 text-to-image and image editing."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": (ZHENZHEN_IMAGE_GK_V15_MODELS, {
                    "default": ZHENZHEN_IMAGE_GK_V15_MODEL,
                    "tooltip": (
                        "zhenzhen-image-gk-v15 for text-to-image; "
                        "zhenzhen-image-gk-v15-edit requires 1-5 reference images. | "
                        "文生图使用 gk-v15；图像编辑使用 gk-v15-edit，连接 1 到 5 张参考图。"
                    ),
                }),
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": "Prompt, up to 20000 characters. | 提示词，最多 20000 字符。",
                }),
                "size": (ZHENZHEN_IMAGE_GK_V15_SIZES, {
                    "default": "1:1",
                    "tooltip": "Top-level API size. | 顶层 size 参数。",
                }),
                "n": ("INT", {
                    "default": 1,
                    "min": 1,
                    "max": 10,
                    "step": 1,
                    "tooltip": "Number of images requested from the API, 1 to 10. This node downloads the primary result returned by the gateway. | 请求图片数量 1 到 10，节点下载网关返回的主结果。",
                }),
            },
            "optional": {
                "image1": ("IMAGE", {
                    "tooltip": "First reference for gk-v15-edit. | gk-v15-edit 的第一张参考图。",
                }),
                "api_config": ("SEEDANCE_CONFIG", {
                    "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
                }),
                "skip_error": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "On failure return a placeholder image instead of stopping the workflow. | 失败时输出占位图片而不中断工作流。",
                }),
                **{f"image{i}": ("IMAGE",) for i in range(2, MAX_ZHENZHEN_IMAGE_GK_V15_EDIT_IMAGES + 1)},
            },
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        model=None,
        prompt=None,
        size=None,
        n=None,
        image1=None,
        strict=False,
        **kwargs,
    ):
        if model not in (None, *ZHENZHEN_IMAGE_GK_V15_MODELS):
            return f"unsupported Zhenzhen Image GK model: {model}"
        prompt_text = str(prompt or "").strip()
        if strict and not prompt_text:
            return "prompt is required for Zhenzhen Image GK | Zhenzhen Image GK 必须填写提示词"
        if prompt_text and len(prompt_text) > ZHENZHEN_IMAGE_GK_V15_PROMPT_MAX_LENGTH:
            return (
                f"prompt exceeds {ZHENZHEN_IMAGE_GK_V15_PROMPT_MAX_LENGTH} characters "
                f"({len(prompt_text)}) | 提示词不能超过 {ZHENZHEN_IMAGE_GK_V15_PROMPT_MAX_LENGTH} 字符"
            )
        if size is not None and size not in ZHENZHEN_IMAGE_GK_V15_SIZES:
            return f"unsupported size: {size}"
        if n is not None:
            n_int = int(n)
            if not 1 <= n_int <= 10:
                return "n must be between 1 and 10 | n 必须在 1 到 10 之间"
        if model == ZHENZHEN_IMAGE_GK_V15_EDIT_MODEL:
            try:
                references = preview_models.references({"image1": image1, **kwargs}, MAX_ZHENZHEN_IMAGE_GK_V15_EDIT_IMAGES)
            except SeedanceAPIError as error:
                return str(error)
            if strict and not references:
                return "gk-v15-edit requires 1-5 reference images | gk-v15-edit 需要 1 到 5 张参考图"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Zhenzhen_image_gk_v15"

    def _update_progress(self, pbar, value: float):
        if pbar is not None:
            try:
                pbar.update_absolute(int(value), 100)
            except Exception:
                pass

    def _build_payload(
        self,
        model: str,
        prompt: str,
        size: str,
        n: int,
        images: List[str],
    ) -> Dict[str, Any]:
        if model == ZHENZHEN_IMAGE_GK_V15_EDIT_MODEL and len(images) > MAX_ZHENZHEN_IMAGE_GK_V15_EDIT_IMAGES:
            raise SeedanceAPIError("gk-v15-edit supports up to 5 reference images")
        validation = self.VALIDATE_INPUTS(
            model=model,
            prompt=prompt,
            size=size,
            n=n,
            image1=images[0] if images else None,
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        payload: Dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "n": int(n),
            "size": size,
        }
        if model == ZHENZHEN_IMAGE_GK_V15_EDIT_MODEL:
            payload["images"] = list(images)
        return payload

    def _execute_inner(
        self,
        model: str,
        prompt: str,
        size: str,
        n: int,
        image1=None,
        api_config=None,
        **kwargs,
    ):
        prompt_text = str(prompt or "").strip()
        validation = self.VALIDATE_INPUTS(
            model=model,
            prompt=prompt_text,
            size=size,
            n=n,
            image1=image1,
            strict=True,
            **kwargs,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        config = get_config(api_config)
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)

        image_urls: List[str] = []
        if model == ZHENZHEN_IMAGE_GK_V15_EDIT_MODEL:
            references = preview_models.references({"image1": image1, **kwargs}, MAX_ZHENZHEN_IMAGE_GK_V15_EDIT_IMAGES)
            encoded = [(i, nov21_models.image_bytes(image, f"image{i}")) for i, image in references]
            for i, data in encoded:
                image_urls.append(upload_media(data, f"zhenzhen_image_gk_v15_reference_{i}.png",
                                               "image/png", config, logger_prefix=self._log_prefix))
        self._update_progress(pbar, 15)

        payload = self._build_payload(model, prompt_text, size, n, image_urls)
        task_id = submit_image_task(payload, config, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 20)

        def on_progress(progress: int):
            self._update_progress(pbar, 20 + progress / 100.0 * 75)

        final_response = poll_image_task(
            task_id,
            config,
            on_progress=on_progress,
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 95)

        image_url = extract_image_url(final_response)
        image = download_image(image_url, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 100)

        response_str = json.dumps(final_response, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": [image_url, response_str]},
            "result": (image, image_url, task_id, response_str),
        }


# ---------------------------------------------------------------------------
# Zhenzhen Image GK v2 text-to-image
# ---------------------------------------------------------------------------

class ZhenzhenImageGKV2(SeedanceImageNodeBase):
    """Grok Imagine 2.0 text-to-image through the Zhenzhen gateway."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": "Text-to-image prompt, up to 20000 characters. | 文生图提示词，最多 20000 字符。",
                }),
                "size": (ZHENZHEN_IMAGE_GK_V2_SIZES, {
                    "default": "1:1",
                    "tooltip": "Output aspect ratio. | 输出画面比例。",
                }),
                "n": ("INT", {
                    "default": 1,
                    "min": 1,
                    "max": 12,
                    "step": 1,
                    "tooltip": "Number of images requested, 1 to 12; the node downloads the primary result. | 请求 1 到 12 张，节点下载主结果。",
                }),
            },
            "optional": {
                "api_config": ("SEEDANCE_CONFIG", {
                    "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
                }),
                "skip_error": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "On failure return a placeholder image instead of stopping the workflow. | 失败时输出占位图片而不中断工作流。",
                }),
            },
        }

    @classmethod
    def VALIDATE_INPUTS(cls, prompt=None, size=None, n=None, strict=False, **kwargs):
        prompt_text = str(prompt or "").strip()
        if strict and not prompt_text:
            return "prompt is required for Zhenzhen Image GK v2 | Zhenzhen Image GK v2 必须填写提示词"
        if prompt_text and len(prompt_text) > ZHENZHEN_IMAGE_GK_V2_PROMPT_MAX_LENGTH:
            return f"prompt must not exceed {ZHENZHEN_IMAGE_GK_V2_PROMPT_MAX_LENGTH} characters | 提示词过长"
        if size is not None and size not in ZHENZHEN_IMAGE_GK_V2_SIZES:
            return f"unsupported Zhenzhen Image GK v2 size: {size}"
        if n is not None and not 1 <= int(n) <= 12:
            return "n must be between 1 and 12 | n 必须在 1 到 12 之间"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Zhenzhen_image_gk_v2"

    def _update_progress(self, pbar, value: float):
        if pbar is not None:
            try:
                pbar.update_absolute(int(value), 100)
            except Exception:
                pass

    def _build_payload(self, prompt: str, size: str, n: int) -> Dict[str, Any]:
        validation = self.VALIDATE_INPUTS(
            prompt=prompt, size=size, n=n, strict=True
        )
        if validation is not True:
            raise SeedanceAPIError(validation)
        return {
            "model": ZHENZHEN_IMAGE_GK_V2_MODEL,
            "prompt": prompt,
            "size": size,
            "n": int(n),
        }

    def _execute_inner(self, prompt: str, size: str, n: int, api_config=None):
        prompt_text = str(prompt or "").strip()
        payload = self._build_payload(prompt_text, size, n)
        config = get_config(api_config)
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)

        task_id = submit_image_task(payload, config, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 20)

        final_response = poll_image_task(
            task_id,
            config,
            on_progress=lambda progress: self._update_progress(
                pbar, 20 + progress / 100.0 * 75
            ),
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 95)
        image_url = extract_image_url(final_response)
        image = download_image(image_url, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 100)

        response_str = json.dumps(final_response, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": [image_url, response_str]},
            "result": (image, image_url, task_id, response_str),
        }


# ---------------------------------------------------------------------------
# Zhenzhen Image GK v2 editing
# ---------------------------------------------------------------------------

class ZhenzhenImageGKV2Edit(SeedanceImageNodeBase):
    """Grok Imagine 2.0 editing with one to three reference images."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {
            f"image{index}": (
                "IMAGE",
                {
                    "tooltip": (
                        f"Reference image {index} of {MAX_ZHENZHEN_IMAGE_GK_V2_EDIT_IMAGES}. | "
                        f"参考图片 {index}，最多 {MAX_ZHENZHEN_IMAGE_GK_V2_EDIT_IMAGES} 张。"
                    )
                },
            )
            for index in range(1, MAX_ZHENZHEN_IMAGE_GK_V2_EDIT_IMAGES + 1)
        }
        optional["api_config"] = (
            "SEEDANCE_CONFIG",
            {
                "tooltip": (
                    "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used."
                )
            },
        )
        optional["skip_error"] = (
            "BOOLEAN",
            {
                "default": False,
                "tooltip": (
                    "On failure return a placeholder image instead of stopping. | "
                    "失败时输出占位图片而不中断工作流。"
                ),
            },
        )
        return {
            "required": {
                "prompt": (
                    "STRING",
                    {
                        "multiline": True,
                        "default": "",
                        "tooltip": "Image editing instruction. | 图像编辑指令。",
                    },
                ),
                "aspect_ratio": (
                    ZHENZHEN_IMAGE_GK_V2_EDIT_ASPECT_RATIOS,
                    {
                        "default": "auto",
                        "tooltip": "Documented output aspect ratio. | 文档支持的输出比例。",
                    },
                ),
                "resolution": (
                    ZHENZHEN_IMAGE_GK_V2_EDIT_RESOLUTIONS,
                    {
                        "default": "1k",
                        "tooltip": "Output resolution. | 输出分辨率。",
                    },
                ),
                "n": (
                    "INT",
                    {
                        "default": 1,
                        "min": 1,
                        "max": 10,
                        "step": 1,
                        "tooltip": "Number of requested images, 1 to 10. | 请求图片数量，1 到 10。",
                    },
                ),
                "nsfw_check": (
                    "BOOLEAN",
                    {
                        "default": False,
                        "tooltip": "Enable the documented content check. | 启用文档中的内容检查。",
                    },
                ),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        prompt=None,
        aspect_ratio=None,
        resolution=None,
        n=None,
        strict=False,
        **kwargs,
    ):
        prompt_text = str(prompt or "").strip()
        if strict and not prompt_text:
            return "prompt is required for Zhenzhen Image GK v2 Edit | 必须填写图像编辑指令"
        if aspect_ratio not in ZHENZHEN_IMAGE_GK_V2_EDIT_ASPECT_RATIOS:
            return f"unsupported aspect_ratio: {aspect_ratio}"
        if resolution not in ZHENZHEN_IMAGE_GK_V2_EDIT_RESOLUTIONS:
            return f"unsupported resolution: {resolution}"
        if n is not None and not 1 <= int(n) <= 10:
            return "n must be between 1 and 10 | n 必须在 1 到 10 之间"
        if strict:
            images = [
                kwargs.get(f"image{index}")
                for index in range(1, MAX_ZHENZHEN_IMAGE_GK_V2_EDIT_IMAGES + 1)
                if kwargs.get(f"image{index}") is not None
            ]
            if not images:
                return "1-3 reference images are required | 必须提供 1 到 3 张参考图片"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Zhenzhen_image_gk_v2_edit"

    @staticmethod
    def _update_progress(pbar, value: float):
        if pbar is not None:
            try:
                pbar.update_absolute(int(value), 100)
            except Exception:
                pass

    def _build_payload(
        self,
        prompt: str,
        image_urls: List[str],
        aspect_ratio: str,
        resolution: str,
        n: int,
        nsfw_check: bool,
    ) -> Dict[str, Any]:
        if not 1 <= len(image_urls) <= MAX_ZHENZHEN_IMAGE_GK_V2_EDIT_IMAGES:
            raise SeedanceAPIError("Zhenzhen Image GK v2 Edit requires 1-3 images")
        return {
            "model": ZHENZHEN_IMAGE_GK_V2_EDIT_MODEL,
            "prompt": str(prompt).strip(),
            "images": list(image_urls),
            "n": int(n),
            "aspect_ratio": aspect_ratio,
            "resolution": resolution,
            "nsfw_check": bool(nsfw_check),
        }

    def _execute_inner(
        self,
        prompt: str,
        aspect_ratio: str,
        resolution: str,
        n: int,
        nsfw_check: bool,
        api_config=None,
        **kwargs,
    ):
        validation = self.VALIDATE_INPUTS(
            prompt=prompt,
            aspect_ratio=aspect_ratio,
            resolution=resolution,
            n=n,
            strict=True,
            **kwargs,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        config = get_config(api_config)
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)
        images = [
            kwargs[f"image{index}"]
            for index in range(1, MAX_ZHENZHEN_IMAGE_GK_V2_EDIT_IMAGES + 1)
            if kwargs.get(f"image{index}") is not None
        ]
        image_urls = []
        for index, image in enumerate(images, 1):
            image_urls.append(
                upload_media(
                    image_to_png_bytes(image),
                    f"zhenzhen_image_gk_v2_edit_{index}.png",
                    "image/png",
                    config,
                    logger_prefix=self._log_prefix,
                )
            )
            self._update_progress(pbar, index / len(images) * 15)

        payload = self._build_payload(
            prompt,
            image_urls,
            aspect_ratio,
            resolution,
            n,
            nsfw_check,
        )
        task_id = submit_image_task(payload, config, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 20)
        final_response = poll_image_task(
            task_id,
            config,
            on_progress=lambda progress: self._update_progress(
                pbar, 20 + progress / 100.0 * 75
            ),
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 95)
        image_url = extract_image_url(final_response)
        image = download_image(image_url, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 100)
        response_str = json.dumps(final_response, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": [image_url, response_str]},
            "result": (image, image_url, task_id, response_str),
        }


# ---------------------------------------------------------------------------
# Hunyuan 3D v3.1
# ---------------------------------------------------------------------------

class _Image3DGeneration:
    """Image-only 3D families with native files and shared transport reliability."""

    CATEGORY = "Seedance/3D"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("FILE_3D", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("model_3d", "model_url", "local_path", "task_id", "response")
    FAMILY = "hitem"

    @classmethod
    def INPUT_TYPES(cls):
        required = {"model": (hitem_meshy.models(cls.FAMILY), {"default": hitem_meshy.models(cls.FAMILY)[0]})}
        if cls.FAMILY == "meshy":
            required.update({
                "topology": (["api_default", "triangle", "quad"], {"default": "api_default",
                    "tooltip": "API default, triangular or quad topology | 接口默认、三角面或四边面"}),
                "target_polycount": ("INT", {"default": 0, "min": 0, "max": 300000,
                    "tooltip": "0 omits this field; explicit values: 100-300000 | 0 使用接口默认，指定值范围100-300000"}),
                "symmetry_mode": (["api_default", "off", "auto", "on"], {"default": "api_default",
                    "tooltip": "API default; symmetry off, auto or on | 接口默认；对称关闭、自动或开启"}),
            })
            labels = {"should_remesh": "重网格", "enable_pbr": "PBR 材质", "ta_pose": "T 姿态", "should_texture": "生成纹理"}
            for name in hitem_meshy.BOOLEAN_FIELDS:
                required[name] = (hitem_meshy.OPTIONAL_BOOLEAN, {"default": "api_default",
                    "tooltip": f"{labels[name]}: api_default 不发送此参数，true 开启，false 关闭"})
        else:
            required.update({
                "request_type": (["mesh", "both"], {"default": "both",
                    "tooltip": "mesh: geometry; both: geometry and texture | mesh 生成几何体，both 生成几何体与纹理"}),
                "resolution": (["1536pro"] if cls.FAMILY == "portrait" else ["1536", "1536pro"],
                    {"default": "1536pro" if cls.FAMILY == "portrait" else "1536"}),
                "face": ("INT", {"default": 1000000, "min": 100000, "max": 2000000, "step": 10000}),
            })
        maximum = 1 if cls.FAMILY == "meshy" else 4
        optional = {f"image{i}": ("IMAGE", {"tooltip": "Exactly one source image | 连接一张参考图" if cls.FAMILY == "meshy"
                     else f"{hitem_meshy.VIEWS[i - 1]} view | 正、后、左、右顺序连续连接，每路一张图"})
                    for i in range(1, maximum + 1)}
        optional["api_config"] = ("SEEDANCE_CONFIG",)
        optional["skip_error"] = ("BOOLEAN", {"default": False})
        return {"required": required, "optional": optional}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        return hitem_meshy.validate(cls.FAMILY, kwargs, strict=strict)

    @classmethod
    def build_payload(cls, kwargs, images):
        return hitem_meshy.payload(cls.FAMILY, kwargs, images)

    def execute(self, **kwargs):
        skip_error = bool(kwargs.pop("skip_error", False))
        try:
            return self._execute_inner(**kwargs)
        except Exception as exc:
            if not skip_error:
                raise
            response = json.dumps({"error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False)
            return {"ui": {"text": ["", response]},
                    "result": (placeholder_file3d(str(exc)), "", "", "", response)}

    def _execute_inner(self, **kwargs):
        valid = self.VALIDATE_INPUTS(strict=True, **kwargs)
        if valid is not True:
            raise SeedanceAPIError(valid)
        maximum = 1 if self.FAMILY == "meshy" else 4
        encoded = preview_models.encode_references(kwargs, maximum)
        config = get_config(kwargs.get("api_config"))
        prefix = self.__class__.__name__
        pbar = _make_progress_bar(100)
        progress = lambda value: pbar.update_absolute(int(value), 100) if pbar else None
        progress(0)
        images = []
        for index, data in encoded:
            images.append(upload_media(data, f"{hitem_meshy.VIEWS[index - 1]}.png", "image/png",
                                       config, logger_prefix=prefix))
            progress(len(images) / len(encoded) * 15)
        task_id = submit_3d_task(self.build_payload(kwargs, images), config, logger_prefix=prefix)
        progress(20)
        final = poll_3d_task(task_id, config, logger_prefix=prefix,
                             on_progress=lambda value: progress(20 + value * .75))
        progress(95)
        url = extract_3d_url(final)
        downloaded = download_file(url, filename_prefix=self.FAMILY + "_3d", default_extension="glb", logger_prefix=prefix)
        path, format_ = hitem_meshy.prepare_model(downloaded)
        model = file3d_from_path(path, file_format=format_)
        progress(100)
        response = json.dumps(final, ensure_ascii=False, indent=2)
        return {"ui": {"text": [url, path, response]}, "result": (model, url, path, task_id, response)}


class Hitem3DV2(_Image3DGeneration):
    FAMILY = "hitem"


class Hitem3DPortrait21(_Image3DGeneration):
    FAMILY = "portrait"


class Meshy6Global(_Image3DGeneration):
    FAMILY = "meshy"
    SEEDANCE_EXPLICIT_CACHE_ONLY_SEED = True

    @classmethod
    def INPUT_TYPES(cls):
        inputs = super().INPUT_TYPES()
        # Preserve the complete original widget prefix, including seed controls.
        inputs["optional"].update({
            "seed": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff, "step": 1,
                             "control_after_generate": True}),
            "prompt": ("STRING", {"default": "", "multiline": True,
                                  "tooltip": "Text-to-3D: 1-600 characters | 文生3D：1-600字符"}),
            "art_style": (["realistic", "sculpture"], {"default": "realistic"}),
            "enable_prompt_expansion": ("BOOLEAN", {"default": False}),
        })
        return inputs


class Miora3D:
    CATEGORY = "Seedance/3D"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("FILE_3D", "STRING", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("model_3d", "model_url", "local_path", "task_id", "response", "files_json")

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "prompt": ("STRING", {"default": "", "multiline": True}),
            "generate_type": (["normal", "geometry"], {"default": "normal"}),
            "face_count": ("INT", {"default": 500000, "min": 3000, "max": 1500000}),
            "enable_pbr": ("BOOLEAN", {"default": False}),
        }, "optional": {
            **{f"image{i}": ("IMAGE", {"tooltip": f"View {i}: {view}"})
               for i, view in enumerate(nov21_models.MIORA_VIEWS, 1)},
            "api_config": ("SEEDANCE_CONFIG",), "skip_error": ("BOOLEAN", {"default": False}),
        }}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            nov21_models.miora(kwargs, strict)
            return True
        except SeedanceAPIError as error:
            return str(error)

    def execute(self, skip_error=False, **kwargs):
        config = None
        prefix = "Miora_3D"
        try:
            body, images = nov21_models.miora(kwargs, strict=True)
            materials = []
            for index, image in images:
                name = nov21_models.MIORA_VIEWS[index - 1]
                materials.append((name, nov21_models.image_bytes(image, name, 10_000_000)))
            config = get_config(kwargs.get("api_config"))
            pbar = _make_progress_bar(100)

            def progress(value):
                if pbar is not None:
                    pbar.update_absolute(int(value), 100)

            for index, (name, data) in enumerate(materials, 1):
                body.setdefault("images", []).append(upload_media(data, f"{name}.png", "image/png", config, logger_prefix=prefix))
                progress(15 * index / len(materials))
            task = submit_3d_task(body, config, logger_prefix=prefix)
            progress(20)
            final = poll_3d_task(task, config, logger_prefix=prefix, on_progress=lambda value: progress(20 + value * .70))
            urls = nov21_models.miora_urls(final)
            primary = None
            files = []
            for index, url in enumerate(urls, 1):
                path = download_file(url, filename_prefix=f"miora_{index}", default_extension="bin", logger_prefix=prefix)
                entry = {"url": url, "local_path": path}
                if primary is None:
                    try:
                        model_path, format_ = hitem_meshy.prepare_model(path)
                    except SeedanceAPIError:
                        pass
                    else:
                        primary = (file3d_from_path(model_path, file_format=format_), url, model_path)
                        entry.update(model_path=model_path, format=format_)
                files.append(entry)
                progress(90 + 10 * index / len(urls))
            if primary is None:
                raise SeedanceAPIError("Miora files were saved, but none contained a valid GLB or OBJ model")
            response = json.dumps(final, ensure_ascii=False, indent=2)
            return {"ui": {"text": [primary[1], primary[2], response]},
                    "result": (*primary, task, response, json.dumps(files, ensure_ascii=False))}
        except Exception as error:
            if not skip_error:
                raise
            message = llm.safe_error(error, config)
            response = json.dumps({"error": message}, ensure_ascii=False)
            return {"ui": {"text": [response]}, "result": (placeholder_file3d(message), "", "", "", response, "[]")}


class SeedanceLLMAPI:
    CATEGORY = "Seedance/LLM"
    SEEDANCE_EXPLICIT_CACHE_ONLY_SEED = True
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("STRING",) * 4
    RETURN_NAMES = ("text", "reasoning", "history_json", "response")

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "model": (llm.MODELS, {"default": llm.MODELS[0]}),
            "system_prompt": ("STRING", {"default": "You are a helpful assistant.", "multiline": True}),
            "prompt": ("STRING", {"default": "", "multiline": True}),
            "max_tokens": ("INT", {"default": 1024, "min": 1, "max": llm.MAX_OUTPUT_TOKENS, "tooltip": "Output budget including reasoning; the selected model's output limit still applies."}),
            "stream": ("BOOLEAN", {"default": False}),
            "temperature_mode": (["api_default", "custom"], {"default": "api_default"}),
            "temperature": ("FLOAT", {"default": .6, "min": 0, "max": 2, "step": .05}),
            "timeout": ("INT", {"default": 180, "min": 10, "max": 600}),
        }, "optional": {
            **{f"image{i}": ("IMAGE", {"tooltip": "Optional vision input; model support applies. One image per socket."}) for i in range(1, 5)},
            "history": ("STRING", {"default": "", "tooltip": "Optional previous history_json output."}),
            "api_config": ("SEEDANCE_CONFIG",),
            "skip_error": ("BOOLEAN", {"default": False}),
            "seed": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff, "step": 1,
                              "tooltip": "Local cache control only | 仅控制本地缓存"}),
            "decision_questions": ("STRING", {"default": "", "multiline": True, "tooltip":
                "Only Jev: named choice questions as JSON, with type, instructions and criteria. Prompt is the state. | 仅 Jev：填写 questions JSON；prompt 是待判断状态。"}),
            "reasoning_effort": (llm.EFFORTS, {"default": "api_default", "tooltip":
                "仅适用于 sn-5.6 / op-5.6，推理始终开启并计入输出上限。"}),
        }}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            return llm.validate(kwargs, strict, model_pending="model" not in kwargs)
        except SeedanceAPIError as error:
            return str(error)

    def execute(self, **kwargs):
        config = None
        try:
            llm.validate(kwargs, strict=True)
            config = get_config(kwargs.get("api_config"))
            pbar = _make_progress_bar(100)
            result = llm.complete(config, kwargs, lambda value: pbar.update_absolute(value, 100) if pbar else None)
            if pbar:
                pbar.update_absolute(100, 100)
            return {"ui": {"text": [result[0]]}, "result": result}
        except Exception as error:
            message = llm.safe_error(error, config)
            if not kwargs.get("skip_error", False):
                raise SeedanceAPIError(message) from None
            return {"ui": {"text": [message]}, "result": ("", "", kwargs.get("history", "") or "[]", json.dumps({"error": message}, ensure_ascii=False))}


class Tripo3DBase:
    CATEGORY = "Seedance/3D/Tripo"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    FAMILY = "generate"
    CONTRACT = tripo
    RETURN_TYPES = ("FILE_3D",) + ("STRING",) * 7
    RETURN_NAMES = ("model_3d", "model_url", "local_path", "task_id", "tripo_task_id", "files_json", "part_names_json", "response")

    @classmethod
    def INPUT_TYPES(cls):
        spec = cls.CONTRACT
        required = {"model": (spec.MODELS[cls.FAMILY], {"default": spec.MODELS[cls.FAMILY][0]})}
        required.update({field: spec.FIELDS[field] for field in spec.FAMILY_FIELDS[cls.FAMILY]})
        optional = {f"image{i}": ("IMAGE", {"tooltip": f"{view} view | 多视图/贴图顺序：正、左、后、右；每路一张图"})
                    for i, view in enumerate(tripo.VIEWS, 1)}
        if cls.FAMILY == "texture":
            optional["style_image"] = ("IMAGE", {"tooltip": "Optional style image for text retexturing | 文本贴图模式的可选风格图"})
        optional.update(api_config=("SEEDANCE_CONFIG",), skip_error=("BOOLEAN", {"default": False}))
        return {"required": required, "optional": optional}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            cls.CONTRACT.validate(cls.FAMILY, kwargs, strict=strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    def execute(self, **kwargs):
        skip = bool(kwargs.pop("skip_error", False))
        try:
            return self._execute_inner(**kwargs)
        except Exception as exc:
            if not skip:
                raise
            response = json.dumps({"error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False)
            placeholder = "" if self.FAMILY == "splat" else placeholder_file3d(str(exc))
            return {"ui": {"text": [response]}, "result": (placeholder, "", "", "", "", "[]", "[]", response)}

    def _execute_inner(self, **kwargs):
        self.CONTRACT.validate(self.FAMILY, kwargs, strict=True)
        roles = self.CONTRACT.image_roles(self.FAMILY, kwargs)
        encoded = []
        for local in roles:
            if kwargs.get(local) is None:
                continue
            # Validate and encode every local image before the first upload.
            data = preview_models.encode_references({"image1": kwargs[local]}, 1, per_file=tripo.IMAGE_LIMIT)[0][1]
            encoded.append((local, data))
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        progress = lambda value: pbar.update_absolute(int(value), 100) if pbar else None
        progress(0)
        uploaded = {}
        for index, (local, data) in enumerate(encoded, 1):
            uploaded[local] = upload_media(data, f"tripo_{local}.png", "image/png", config, logger_prefix="Tripo")
            progress(index / len(encoded) * 15)
        payload = self.CONTRACT.payload(self.FAMILY, kwargs, uploaded)
        task = submit_3d_task(payload, config, logger_prefix="Tripo")
        progress(20)
        final = poll_3d_task(task, config, logger_prefix="Tripo", on_progress=lambda value: progress(20 + value * .7))
        main, files, tripo_id, parts = tripo_artifacts.download_results(final, download_file)
        progress(100)
        first = main["local_path"] if self.FAMILY == "splat" else file3d_from_path(main["local_path"], main["actual_format"])
        return {"ui": {"text": [main["local_path"]]}, "result": (first, main["url"], main["local_path"], task, tripo_id,
            json.dumps(files, ensure_ascii=False), json.dumps(parts, ensure_ascii=False), json.dumps(final, ensure_ascii=False))}


class TripoGenerate(Tripo3DBase):
    FAMILY = "generate"


class TripoH35Generate(Tripo3DBase):
    CONTRACT = tripo35


class TripoTexture(Tripo3DBase):
    FAMILY = "texture"


class TripoRetopology(Tripo3DBase):
    FAMILY = "retopology"


class TripoMesh(Tripo3DBase):
    FAMILY = "mesh"


class TripoConvert(Tripo3DBase):
    FAMILY = "convert"


class TripoSplat(Tripo3DBase):
    FAMILY = "splat"
    RETURN_TYPES = ("STRING",) * 8
    RETURN_NAMES = ("splat_path",) + Tripo3DBase.RETURN_NAMES[1:]


class Hunyuan3DV31:
    """Hunyuan text/image to GLB with native ComfyUI 3D output."""

    CATEGORY = "Seedance/3D"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("FILE_3D_GLB", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("model_3d", "model_url", "local_path", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {
            f"image{index}": (
                "IMAGE",
                {
                    "tooltip": (
                        f"{HUNYUAN3D_IMAGE_VIEWS[index - 1]} view ({index}/8). "
                        "Connect views without gaps in the documented order. | "
                        f"{HUNYUAN3D_IMAGE_VIEWS[index - 1]} 视图（{index}/8），请按文档顺序连续连接。"
                    ),
                },
            )
            for index in range(1, 9)
        }
        optional.update({
            "api_config": (
                "SEEDANCE_CONFIG",
                {"tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used."},
            ),
            "skip_error": (
                "BOOLEAN",
                {
                    "default": False,
                    "tooltip": "On failure return a valid placeholder GLB instead of stopping. | 失败时输出有效占位 GLB 而不中断工作流。",
                },
            ),
        })
        return {
            "required": {
                "model": (
                    HUNYUAN3D_MODELS,
                    {
                        "default": HUNYUAN3D_TEXT_MODEL,
                        "tooltip": "Text-to-3D or ordered multi-view image-to-3D. | 文生 3D 或有序多视图图生 3D。",
                    },
                ),
                "prompt": (
                    "STRING",
                    {
                        "multiline": True,
                        "default": "",
                        "tooltip": "Required for both text-to-3D and image-to-3D. | 文生 3D 与图生 3D 均必须填写。",
                    },
                ),
                "face_count": (
                    "INT",
                    {
                        "default": 500000,
                        "min": 10000,
                        "max": 1500000,
                        "step": 10000,
                        "tooltip": "Target face count, 10,000 to 1,500,000. | 目标面数，10,000 到 1,500,000。",
                    },
                ),
                "enable_pbr": (
                    "BOOLEAN",
                    {"default": False, "tooltip": "Generate PBR materials. | 生成 PBR 材质。"},
                ),
                "generate_type": (
                    HUNYUAN3D_GENERATE_TYPES,
                    {"default": "Normal", "tooltip": "Documented generation type. | 文档规定的生成类型。"},
                ),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        model=None,
        prompt=None,
        face_count=None,
        generate_type=None,
        strict=False,
        **kwargs,
    ):
        if model not in (None, *HUNYUAN3D_MODELS):
            return f"unsupported Hunyuan 3D model: {model}"
        if face_count is not None:
            try:
                face_value = int(face_count)
            except (TypeError, ValueError):
                return "face_count must be an integer | face_count 必须是整数"
            if not 10000 <= face_value <= 1500000:
                return "face_count must be between 10000 and 1500000"
        if generate_type not in (None, *HUNYUAN3D_GENERATE_TYPES):
            return f"unsupported generate_type: {generate_type}"
        if not strict:
            return True
        image_slots = [
            index for index in range(1, 9)
            if kwargs.get(f"image{index}") is not None
        ]
        if not str(prompt or "").strip():
            return "prompt is required for Hunyuan 3D | 混元 3D 必须填写提示词"
        if model == HUNYUAN3D_TEXT_MODEL:
            if image_slots:
                return "text-to-3D does not accept images | 文生 3D 不能连接图片"
        elif model == HUNYUAN3D_IMAGE_MODEL:
            if not image_slots:
                return "image-to-3D requires 1 to 8 images | 图生 3D 需要 1 到 8 张图片"
            if image_slots != list(range(1, len(image_slots) + 1)):
                return "image views must be connected contiguously from image1 | 多视图必须从 image1 开始连续连接"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Hunyuan3D_v3_1"

    @staticmethod
    def _update_progress(pbar, value: float):
        if pbar is not None:
            try:
                pbar.update_absolute(int(value), 100)
            except Exception:
                pass

    def _error_result(self, error: Exception):
        message = f"{self._log_prefix}: {type(error).__name__}: {error}"
        response = json.dumps({"error": message}, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": ["", response]},
            "result": (placeholder_file3d(message), "", "", "", response),
        }

    def execute(self, **kwargs):
        skip_error = bool(kwargs.pop("skip_error", False))
        try:
            return self._execute_inner(**kwargs)
        except Exception as error:
            if skip_error:
                print(f"[{self._log_prefix}] skip_error=True, returning placeholder GLB: {type(error).__name__}")
                return self._error_result(error)
            raise

    def _execute_inner(
        self,
        model: str,
        prompt: str,
        face_count: int,
        enable_pbr: bool,
        generate_type: str,
        api_config=None,
        **kwargs,
    ):
        validation = self.VALIDATE_INPUTS(
            model=model,
            prompt=prompt,
            face_count=face_count,
            generate_type=generate_type,
            strict=True,
            **kwargs,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        config = get_config(api_config)
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)
        image_urls: List[str] = []
        images = [
            kwargs[f"image{index}"]
            for index in range(1, 9)
            if kwargs.get(f"image{index}") is not None
        ]
        for index, image in enumerate(images, 1):
            image_urls.append(upload_media(
                image_to_png_bytes(image),
                f"hunyuan3d_{HUNYUAN3D_IMAGE_VIEWS[index - 1]}.png",
                "image/png",
                config,
                logger_prefix=self._log_prefix,
            ))
            self._update_progress(pbar, index / len(images) * 15)
        self._update_progress(pbar, 15)

        payload: Dict[str, Any] = {
            "model": model,
            "face_count": int(face_count),
            "enable_pbr": bool(enable_pbr),
            "generate_type": generate_type,
        }
        prompt_text = str(prompt or "").strip()
        if prompt_text:
            payload["prompt"] = prompt_text
        if image_urls:
            payload["images"] = image_urls

        task_id = submit_3d_task(payload, config, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 20)
        final_response = poll_3d_task(
            task_id,
            config,
            on_progress=lambda progress: self._update_progress(
                pbar, 20 + progress / 100.0 * 75
            ),
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 95)
        model_url = extract_3d_url(final_response)
        local_path = download_glb(model_url, logger_prefix=self._log_prefix)
        model_3d = file3d_from_path(local_path)
        self._update_progress(pbar, 100)
        response = json.dumps(final_response, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": [model_url, local_path, response]},
            "result": (model_3d, model_url, local_path, task_id, response),
        }


# ---------------------------------------------------------------------------
# Zhenzhen Image GK v2 segmentation and region editing
# ---------------------------------------------------------------------------

class ZhenzhenImageGKV2Segment:
    """Segment a completed single-image GK v2 generation task."""

    CATEGORY = "Seedance/Image Tools"
    FUNCTION = "execute"
    RETURN_TYPES = ("STRING", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image_id", "objects_json", "result_json", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "source_task_id": (
                    "STRING",
                    {
                        "forceInput": True,
                        "tooltip": "Task ID from a completed single-image generation. | 已完成单图生成任务的 task_id。",
                    },
                ),
                "include_mask_rle": (
                    "BOOLEAN",
                    {"default": False, "tooltip": "Include mask RLE data in the segmentation result. | 在分割结果中包含掩码 RLE。"},
                ),
            },
            "optional": {
                "api_config": (
                    "SEEDANCE_CONFIG",
                    {"tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used."},
                ),
                "skip_error": (
                    "BOOLEAN",
                    {"default": False, "tooltip": "Return empty structured outputs instead of stopping. | 失败时返回空结构而不中断工作流。"},
                ),
            },
        }

    @classmethod
    def VALIDATE_INPUTS(cls, source_task_id=None, strict=False, **kwargs):
        if strict and not str(source_task_id or "").strip():
            return "source_task_id is required | 必须连接 source_task_id"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Zhenzhen_image_gk_v2_segment"

    def execute(self, source_task_id: str, include_mask_rle: bool, api_config=None, skip_error=False):
        try:
            validation = self.VALIDATE_INPUTS(source_task_id=source_task_id, strict=True)
            if validation is not True:
                raise SeedanceAPIError(validation)
            config = get_config(api_config)
            payload = {
                "model": ZHENZHEN_IMAGE_GK_V2_SEGMENT_MODEL,
                "operation": "segment",
                "source_task_id": str(source_task_id).strip(),
                "include_mask_rle": bool(include_mask_rle),
            }
            task_id = submit_image_task(payload, config, logger_prefix=self._log_prefix)
            final_response = poll_image_task(task_id, config, logger_prefix=self._log_prefix)
            result = extract_image_operation_result(final_response)
            image_id = str(result.get("image_id") or "").strip()
            if not image_id:
                raise SeedanceAPIError("Segment task completed without image_id")
            objects_json = json.dumps(result.get("objects") or [], ensure_ascii=False, indent=2)
            result_json = json.dumps(result, ensure_ascii=False, indent=2)
            response = json.dumps(final_response, ensure_ascii=False, indent=2)
            return {
                "ui": {"text": [objects_json, response]},
                "result": (image_id, objects_json, result_json, task_id, response),
            }
        except Exception as error:
            if not skip_error:
                raise
            message = f"{self._log_prefix}: {type(error).__name__}: {error}"
            response = json.dumps({"error": message}, ensure_ascii=False, indent=2)
            return {
                "ui": {"text": ["[]", response]},
                "result": ("", "[]", response, "", response),
            }


class ZhenzhenImageGKV2RegionEdit(SeedanceImageNodeBase):
    """Edit selected objects, boxes, or regions from a segmentation result."""

    CATEGORY = "Seedance/Image Tools"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image_id": (
                    "STRING",
                    {
                        "forceInput": True,
                        "tooltip": "image_id returned by the GK v2 segment node. | GK v2 分割节点返回的 image_id。",
                    },
                ),
                "prompt": (
                    "STRING",
                    {"multiline": True, "default": "", "tooltip": "Region editing instruction. | 区域编辑指令。"},
                ),
                "selection_mode": (
                    ZHENZHEN_IMAGE_GK_V2_REGION_SELECTION_MODES,
                    {"default": "object_indices", "tooltip": "How the target region is described. | 目标区域描述方式。"},
                ),
                "selection_json": (
                    "STRING",
                    {
                        "multiline": True,
                        "default": "[0]",
                        "tooltip": "JSON list matching the selected mode. | 与选择方式匹配的 JSON 数组。",
                    },
                ),
            },
            "optional": {
                "api_config": (
                    "SEEDANCE_CONFIG",
                    {"tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used."},
                ),
                "skip_error": (
                    "BOOLEAN",
                    {"default": False, "tooltip": "On failure return a placeholder image instead of stopping. | 失败时输出占位图片而不中断工作流。"},
                ),
            },
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        image_id=None,
        prompt=None,
        selection_mode=None,
        selection_json=None,
        strict=False,
        **kwargs,
    ):
        if selection_mode not in (None, *ZHENZHEN_IMAGE_GK_V2_REGION_SELECTION_MODES):
            return f"unsupported selection_mode: {selection_mode}"
        if not strict:
            return True
        if not str(image_id or "").strip():
            return "image_id is required | 必须连接 image_id"
        if not str(prompt or "").strip():
            return "prompt is required | 必须填写区域编辑指令"
        try:
            cls._parse_selection(selection_mode, selection_json)
        except SeedanceAPIError as error:
            return str(error)
        return True

    @staticmethod
    def _parse_selection(selection_mode: str, selection_json: str) -> List[Any]:
        try:
            value = json.loads(str(selection_json or ""))
        except json.JSONDecodeError as error:
            raise SeedanceAPIError(f"selection_json is invalid JSON: {error.msg}") from error
        if not isinstance(value, list) or not value:
            raise SeedanceAPIError("selection_json must be a non-empty JSON list | selection_json 必须是非空 JSON 数组")
        if selection_mode == "object_indices":
            if any(isinstance(item, bool) or not isinstance(item, int) or item < 0 for item in value):
                raise SeedanceAPIError("object_indices must contain non-negative integers")
        elif selection_mode == "boxes":
            if any(
                not isinstance(item, list)
                or not item
                or any(isinstance(number, bool) or not isinstance(number, (int, float)) for number in item)
                for item in value
            ):
                raise SeedanceAPIError("boxes must be a JSON list of numeric lists")
        elif selection_mode == "selection_regions":
            if any(not isinstance(item, dict) for item in value):
                raise SeedanceAPIError("selection_regions must be a JSON list of objects")
        return value

    @property
    def _log_prefix(self) -> str:
        return "Zhenzhen_image_gk_v2_region_edit"

    @staticmethod
    def _update_progress(pbar, value: float):
        if pbar is not None:
            try:
                pbar.update_absolute(int(value), 100)
            except Exception:
                pass

    def _execute_inner(
        self,
        image_id: str,
        prompt: str,
        selection_mode: str,
        selection_json: str,
        api_config=None,
    ):
        validation = self.VALIDATE_INPUTS(
            image_id=image_id,
            prompt=prompt,
            selection_mode=selection_mode,
            selection_json=selection_json,
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)
        payload = {
            "model": ZHENZHEN_IMAGE_GK_V2_REGION_EDIT_MODEL,
            "operation": "region_edit",
            "image_id": str(image_id).strip(),
            "prompt": str(prompt).strip(),
            selection_mode: self._parse_selection(selection_mode, selection_json),
        }
        config = get_config(api_config)
        pbar = _make_progress_bar(100)
        task_id = submit_image_task(payload, config, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 20)
        final_response = poll_image_task(
            task_id,
            config,
            on_progress=lambda progress: self._update_progress(
                pbar, 20 + progress / 100.0 * 75
            ),
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 95)
        image_url = extract_region_edit_url(final_response)
        image = download_image(image_url, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 100)
        response = json.dumps(final_response, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": [image_url, response]},
            "result": (image, image_url, task_id, response),
        }


# ---------------------------------------------------------------------------
# Wan 2.7 global image generation and editing
# ---------------------------------------------------------------------------

class Wan27GlobalImage(SeedanceImageNodeBase):
    """Wan 2.7 global T2I and one-to-nine-image editing."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {
            f"image{i}": ("IMAGE", {
                "tooltip": f"Wan I2I reference image {i} of {MAX_WAN27_GLOBAL_IMAGES}; ignored by T2I. | Wan 图像编辑参考图 {i}/{MAX_WAN27_GLOBAL_IMAGES}。",
            })
            for i in range(1, MAX_WAN27_GLOBAL_IMAGES + 1)
        }
        optional["api_config"] = ("SEEDANCE_CONFIG", {
            "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
        })
        optional["skip_error"] = ("BOOLEAN", {
            "default": False,
            "tooltip": "On failure return a placeholder image instead of stopping the workflow. | 失败时输出占位图片而不中断工作流。",
        })
        return {
            "required": {
                "model": (WAN27_GLOBAL_IMAGE_MODELS, {
                    "default": WAN27_GLOBAL_T2I_MODEL,
                    "tooltip": "Wan 2.7 global text generation or standard/Pro image editing. | Wan 2.7 海外文生图或标准/Pro 图像编辑。",
                }),
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": "T2I: up to 5000 characters; I2I: up to 2048. | 文生图最多 5000 字符，图像编辑最多 2048 字符。",
                }),
                "width": ("INT", {
                    "default": 1024, "min": 512, "max": 4096, "step": 8,
                    "tooltip": "T2I only. Output width, 512 to 4096. | 仅文生图使用，宽度 512 到 4096。",
                }),
                "height": ("INT", {
                    "default": 1024, "min": 512, "max": 4096, "step": 8,
                    "tooltip": "T2I only. Output height, 512 to 4096. | 仅文生图使用，高度 512 到 4096。",
                }),
                "thinking_mode": ("BOOLEAN", {
                    "default": True,
                    "tooltip": "T2I only. Enable upstream reasoning mode. | 仅文生图使用，启用上游思考模式。",
                }),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        model=None,
        prompt=None,
        width=None,
        height=None,
        strict=False,
        **kwargs,
    ):
        if model not in (None, *WAN27_GLOBAL_IMAGE_MODELS):
            return f"unsupported Wan 2.7 global image model: {model}"
        prompt_text = str(prompt or "").strip()
        if strict and not prompt_text:
            return "prompt is required for Wan 2.7 global image | Wan 2.7 海外图像必须填写提示词"
        limit = (
            WAN27_GLOBAL_T2I_PROMPT_MAX_LENGTH
            if model in (None, WAN27_GLOBAL_T2I_MODEL)
            else WAN27_GLOBAL_I2I_PROMPT_MAX_LENGTH
        )
        if prompt_text and len(prompt_text) > limit:
            return f"prompt must not exceed {limit} characters for {model} | 当前模型提示词过长"
        if model in (None, WAN27_GLOBAL_T2I_MODEL):
            if width is not None and not 512 <= int(width) <= 4096:
                return "width must be between 512 and 4096"
            if height is not None and not 512 <= int(height) <= 4096:
                return "height must be between 512 and 4096"
        connected = sum(
            kwargs.get(f"image{i}") is not None
            for i in range(1, MAX_WAN27_GLOBAL_IMAGES + 1)
        )
        if strict and model in WAN27_GLOBAL_I2I_MODELS and not 1 <= connected <= MAX_WAN27_GLOBAL_IMAGES:
            return "Wan 2.7 global I2I requires 1 to 9 images | Wan 2.7 海外图像编辑需要 1 到 9 张参考图"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Wan_2_7_global_image"

    def _update_progress(self, pbar, value: float):
        if pbar is not None:
            try:
                pbar.update_absolute(int(value), 100)
            except Exception:
                pass

    def _connected_images(self, kwargs: Dict[str, Any]) -> List[Tuple[int, Any]]:
        return [
            (i, kwargs.get(f"image{i}"))
            for i in range(1, MAX_WAN27_GLOBAL_IMAGES + 1)
            if kwargs.get(f"image{i}") is not None
        ]

    def _build_payload(
        self,
        model: str,
        prompt: str,
        width: int,
        height: int,
        thinking_mode: bool,
        images: List[str],
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"model": model, "prompt": prompt}
        if model == WAN27_GLOBAL_T2I_MODEL:
            payload["metadata"] = {
                "width": int(width),
                "height": int(height),
                "thinking_mode": bool(thinking_mode),
            }
        else:
            if not 1 <= len(images) <= MAX_WAN27_GLOBAL_IMAGES:
                raise SeedanceAPIError(
                    "Wan 2.7 global I2I requires 1 to 9 images | "
                    "Wan 2.7 海外图像编辑需要 1 到 9 张参考图"
                )
            payload["images"] = images
        return payload

    def _execute_inner(
        self,
        model: str,
        prompt: str,
        width: int,
        height: int,
        thinking_mode: bool,
        api_config=None,
        **kwargs,
    ):
        prompt_text = str(prompt or "").strip()
        validation = self.VALIDATE_INPUTS(
            model=model,
            prompt=prompt_text,
            width=width,
            height=height,
            strict=True,
            **kwargs,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        config = get_config(api_config)
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)
        references = self._connected_images(kwargs) if model in WAN27_GLOBAL_I2I_MODELS else []
        image_urls: List[str] = []
        for done, (slot, tensor) in enumerate(references, start=1):
            image_urls.append(upload_media(
                image_to_png_bytes(tensor),
                f"wan_2_7_global_reference_{slot}.png",
                "image/png",
                config,
                logger_prefix=self._log_prefix,
            ))
            self._update_progress(pbar, done / len(references) * 15)
        self._update_progress(pbar, 15)

        payload = self._build_payload(
            model, prompt_text, width, height, thinking_mode, image_urls
        )
        task_id = submit_image_task(payload, config, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 20)
        final_response = poll_image_task(
            task_id,
            config,
            on_progress=lambda progress: self._update_progress(
                pbar, 20 + progress / 100.0 * 75
            ),
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 95)
        image_url = extract_image_url(final_response)
        image = download_image(image_url, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 100)

        response_str = json.dumps(final_response, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": [image_url, response_str]},
            "result": (image, image_url, task_id, response_str),
        }


# ---------------------------------------------------------------------------
# Zhenzhen Image Nano Banana generation and editing
# ---------------------------------------------------------------------------

class MossImage(SeedanceImageNodeBase):
    """Moss and Moss JC text-to-image, with legacy Moss editing unchanged."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response")
    SEEDANCE_EXPLICIT_CACHE_ONLY_SEED = True

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {
                    "multiline": True, "default": "",
                    "tooltip": "Required generation description or editing instruction. | 必填生成描述或图像编辑指令。",
                }),
                "ratio": (MOSS_IMAGE_RATIOS, {"default": "9:16"}),
            },
            "optional": {
                "image1": ("IMAGE", {
                    "tooltip": "Optional single reference image; disconnect for text generation. | 可选单张参考图；不连接时为文生图。",
                }),
                "api_config": ("SEEDANCE_CONFIG", {}),
                "skip_error": ("BOOLEAN", {"default": False}),
                # Keep the old widget prefix, including the adjacent seed control.
                "seed": ("INT", {
                    "default": 0, "min": 0, "max": 0xffffffffffffffff, "step": 1,
                    "tooltip": "ComfyUI cache seed only; not sent to either model. | 仅用于缓存，不发送给模型。",
                }),
                "model": ([MOSS_IMAGE_MODEL, MOSS_IMAGE_JC_MODEL], {
                    "default": MOSS_IMAGE_MODEL,
                    "tooltip": "Moss Image JC is text-to-image only (no references). | JC 仅支持文生图，不接收参考图。",
                }),
                "resolution": (MOSS_IMAGE_JC_RESOLUTIONS, {
                    "default": "1k", "tooltip": "Moss Image JC only. | 仅适用于 Moss Image JC。",
                }),
            },
        }

    @property
    def _log_prefix(self):
        return "Moss_Image"

    @classmethod
    def VALIDATE_INPUTS(cls, prompt=None, ratio=None, image1=None, strict=False,
                        model=MOSS_IMAGE_MODEL, resolution="1k", **kwargs):
        if model not in (MOSS_IMAGE_MODEL, MOSS_IMAGE_JC_MODEL):
            return "unsupported Moss model | Moss 不支持该模型"
        if ratio is not None and ratio not in MOSS_IMAGE_RATIOS:
            return "unsupported Moss aspect ratio | Moss 不支持该画面比例"
        if model == MOSS_IMAGE_JC_MODEL and resolution not in MOSS_IMAGE_JC_RESOLUTIONS:
            return "unsupported Moss Image JC resolution | JC 仅支持 1k、2k、4k"
        if not strict:
            return True
        if not str(prompt or "").strip():
            return "Moss prompt is required | Moss 提示词不能为空"
        if image1 is not None:
            if model == MOSS_IMAGE_JC_MODEL:
                return "Moss Image JC does not accept reference images | JC 不支持参考图，请断开 image1"
            if (not isinstance(image1, torch.Tensor) or image1.ndim != 4 or image1.shape[0] != 1
                    or min(image1.shape[1:3]) < 1 or image1.shape[3] not in (3, 4)
                    or not torch.isfinite(image1).all()):
                return "Moss requires one valid reference image, not a batch | Moss 仅支持单张有效参考图，不能连接批量图片"
        return True

    def build_payload(self, kwargs, images):
        validation = self.VALIDATE_INPUTS(**kwargs, strict=True)
        if validation is not True:
            raise SeedanceAPIError(validation)
        model = kwargs.get("model", MOSS_IMAGE_MODEL)
        jc = model == MOSS_IMAGE_JC_MODEL
        if jc and images:
            raise SeedanceAPIError("Moss Image JC does not accept reference images | JC 不支持参考图")
        if len(images) > 1:
            raise SeedanceAPIError("Moss accepts at most one reference image | Moss 最多支持一张参考图")
        payload = {
            "model": model,
            "prompt": str(kwargs["prompt"]).strip(),
            "metadata": {"ratio": kwargs.get("ratio") or ("3:4" if jc else "9:16")},
        }
        if jc:
            payload["metadata"]["resolution"] = kwargs.get("resolution", "1k")
        if images:
            payload["images"] = images
        return payload

    def _execute_inner(self, prompt, ratio=None, image1=None, api_config=None,
                       model=MOSS_IMAGE_MODEL, resolution="1k", **kwargs):
        arguments = {"prompt": prompt, "ratio": ratio, "image1": image1, "model": model, "resolution": resolution}
        validation = self.VALIDATE_INPUTS(**arguments, strict=True)
        if validation is not True:
            raise SeedanceAPIError(validation)
        config = get_config(api_config)
        pbar = _make_progress_bar(100)

        def update(value):
            if pbar is not None:
                pbar.update_absolute(int(value), 100)

        update(0)
        images = []
        if image1 is not None:
            images.append(upload_media(
                image_to_png_bytes(image1), "moss_reference.png", "image/png",
                config, logger_prefix=self._log_prefix,
            ))
        update(15)
        task_id = submit_image_task(self.build_payload(arguments, images), config, logger_prefix=self._log_prefix)
        update(20)
        final = poll_image_task(task_id, config, logger_prefix=self._log_prefix,
                                on_progress=lambda value: update(20 + value * .75))
        update(95)
        try:
            image_url = extract_image_url(final)
        except SeedanceAPIError:
            image_url = extract_image_urls(final)[0]
        image = download_image(image_url, logger_prefix=self._log_prefix)
        update(100)
        response = json.dumps(final, ensure_ascii=False, indent=2)
        return {"ui": {"text": [image_url, response]}, "result": (image, image_url, task_id, response)}


class MAIImage26(SeedanceImageNodeBase):
    """MAI Image 2.6/Flash text generation and ordered reference composition."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": (MAI_IMAGE_MODELS, {"default": MAI_IMAGE_MODELS[0]}),
                "prompt": ("STRING", {
                    "multiline": True, "default": "",
                    "tooltip": "Required description or editing instruction; upstream limit about 32000 tokens. | 必填生成或编辑描述；上游限制约 32000 Token。",
                }),
                "resolution": (MAI_IMAGE_RESOLUTIONS, {"default": "1k"}),
                "size": (MAI_IMAGE_SIZES, {"default": "1:1"}),
                "custom_ratio": ("STRING", {
                    "default": "16:9",
                    "tooltip": "Positive integer W:H, between 1:4 and 4:1. | 正整数宽高比，范围 1:4 至 4:1。",
                }),
                "width": ("INT", {"default": 1536, "min": 768, "max": 3072, "step": 32}),
                "height": ("INT", {"default": 1024, "min": 768, "max": 3072, "step": 32}),
                "auto_aspect_ratio": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "Let the model choose the text-generation aspect ratio. | 由模型选择文生图画幅。",
                }),
                "web_grounding": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "Search current information with Bing before generation. | 生成前通过 Bing 检索当前信息。",
                }),
            },
            "optional": {
                **{f"image{i}": ("IMAGE", {
                    "tooltip": f"Optional reference {i}/5, one image per slot. | 可选参考图 {i}/5，每路一张。",
                }) for i in range(1, MAX_MAI_IMAGES + 1)},
                "api_config": ("SEEDANCE_CONFIG", {}),
                "skip_error": ("BOOLEAN", {"default": False}),
            },
        }

    @staticmethod
    def sizing_payload(kwargs):
        if kwargs.get("auto_aspect_ratio", False):
            return {"size": "auto", "resolution": str(kwargs.get("resolution", "1k")).lower(),
                    "auto_aspect_ratio": True}
        size = str(kwargs.get("size", "1:1")).strip()
        if size == "custom_pixels":
            width, height = kwargs.get("width", 1536), kwargs.get("height", 1024)
            if (type(width) is not int or type(height) is not int
                    or min(width, height) < 768 or width * height > MAI_MAX_PIXELS):
                raise SeedanceAPIError("MAI pixel dimensions require integer sides >=768 and area <=2359296 | MAI 宽高必须为整数、每边至少 768、总像素不超过 2359296")
            return {"width": width // 32 * 32, "height": height // 32 * 32}
        if size == "custom_ratio":
            size = str(kwargs.get("custom_ratio", "")).strip()
        if size != "auto":
            parts = size.split(":")
            if len(parts) != 2 or not all(part.isascii() and part.isdecimal() for part in parts):
                raise SeedanceAPIError("MAI size must be auto or a positive integer W:H ratio | MAI 画幅必须为 auto 或正整数宽高比")
            width, height = map(int, parts)
            if min(width, height) < 1 or width > height * 4 or height > width * 4:
                raise SeedanceAPIError("MAI aspect ratio must be between 1:4 and 4:1 | MAI 宽高比范围为 1:4 至 4:1")
        return {"size": size, "resolution": str(kwargs.get("resolution", "1k")).lower(),
                "auto_aspect_ratio": False}

    @classmethod
    def VALIDATE_INPUTS(cls, model=None, prompt=None, strict=False, has_images=False, **kwargs):
        if model is not None and model not in MAI_IMAGE_MODELS:
            return "unsupported MAI model | 不支持该 MAI 模型"
        if strict and not str(prompt or "").strip():
            return "MAI prompt is required | MAI 提示词不能为空"
        references = [kwargs.get(f"image{i}") for i in range(1, MAX_MAI_IMAGES + 1)
                      if kwargs.get(f"image{i}") is not None]
        if strict:
            for image in references:
                if len(getattr(image, "shape", ())) != 4 or int(image.shape[0]) != 1:
                    return "each MAI reference input requires one image | MAI 每路只能连接一张图"
            if not references and not has_images:
                resolution = str(kwargs.get("resolution", "1k")).lower()
                if kwargs.get("size") != "custom_pixels" or kwargs.get("auto_aspect_ratio", False):
                    if resolution not in MAI_IMAGE_RESOLUTIONS:
                        return "MAI resolution must be 1k or 2k | MAI 分辨率仅支持 1k 或 2k"
                try:
                    cls.sizing_payload(kwargs)
                except SeedanceAPIError as error:
                    return str(error)
        return True

    @property
    def _log_prefix(self):
        return "MAI_Image_2_6"

    def _update_progress(self, pbar, value):
        if pbar is not None:
            pbar.update_absolute(int(value), 100)

    def build_payload(self, kwargs, images):
        if len(images) > MAX_MAI_IMAGES:
            raise SeedanceAPIError("MAI accepts at most five references | MAI 最多支持 5 张参考图")
        # Reference sizing is upstream-controlled, so ignore inactive text controls.
        validation = self.VALIDATE_INPUTS(**{**kwargs, "has_images": bool(images)}, strict=True)
        if validation is not True:
            raise SeedanceAPIError(validation)
        payload = {"model": kwargs.get("model", MAI_IMAGE_MODELS[0]),
                   "prompt": str(kwargs.get("prompt", "")).strip(), "n": 1,
                   "web_grounding": bool(kwargs.get("web_grounding", False))}
        if images:
            payload["images"] = images
        else:
            payload.update(self.sizing_payload(kwargs))
        return payload

    def _execute_inner(self, **kwargs):
        validation = self.VALIDATE_INPUTS(**kwargs, strict=True)
        if validation is not True:
            raise SeedanceAPIError(validation)
        references = [(i, kwargs[f"image{i}"]) for i in range(1, MAX_MAI_IMAGES + 1)
                      if kwargs.get(f"image{i}") is not None]
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)
        urls = []
        for index, image in references:
            urls.append(upload_media(image_to_png_bytes(image), f"mai_reference_{index}.png",
                                     "image/png", config, logger_prefix=self._log_prefix))
            self._update_progress(pbar, len(urls) / len(references) * 15)
        self._update_progress(pbar, 15)
        task_id = submit_image_task(self.build_payload(kwargs, urls), config, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 20)
        final = poll_image_task(task_id, config, logger_prefix=self._log_prefix,
                                on_progress=lambda value: self._update_progress(pbar, 20 + value * .75))
        self._update_progress(pbar, 95)
        image_url = extract_image_url(final)
        image = download_image(image_url, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 100)
        response = json.dumps(final, ensure_ascii=False, indent=2)
        return {"ui": {"text": [image_url, response]},
                "result": (image, image_url, task_id, response)}


class _NovemberImageNode(SeedanceImageNodeBase):
    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response")

    @classmethod
    def image_inputs(cls, count):
        return {"prompt": ("STRING", {"default": "", "multiline": True})}, {
            **{f"image{i}": ("IMAGE",) for i in range(1, count + 1)},
            "api_config": ("SEEDANCE_CONFIG",),
            "skip_error": ("BOOLEAN", {"default": False}),
        }

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            image_nov19.payload(cls.KIND, kwargs, strict=strict)
            return True
        except SeedanceAPIError as error:
            return str(error)

    @property
    def _log_prefix(self):
        return type(self).__name__

    def _execute_inner(self, **kwargs):
        image_nov19.payload(self.KIND, kwargs)
        encoded = image_nov19.encode_references(self.KIND, kwargs)
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)

        def progress(value):
            if pbar is not None:
                pbar.update_absolute(int(value), 100)

        urls = []
        for index, data in encoded:
            urls.append(upload_media(data, f"reference_{index}.png", "image/png", config, logger_prefix=self._log_prefix))
            progress(15 * len(urls) / len(encoded))
        body = image_nov19.payload(self.KIND, kwargs, images=urls)
        task = submit_image_task(body, config, logger_prefix=self._log_prefix)
        progress(20)
        final = poll_image_task(task, config, logger_prefix=self._log_prefix,
                                on_progress=lambda value: progress(20 + value * .70))
        urls = extract_image_urls(final)
        if self.KIND == "mai":
            urls = urls[:1]
        elif len(urls) == 1 and (body.get("n", 1) > 1 or body["sequential_image_generation"] == "auto"):
            raise SeedanceAPIError("Kling returned only one image for a multi-image request")
        images = []
        for url in urls:
            images.append(download_image(url, logger_prefix=self._log_prefix))
            progress(90 + 10 * len(images) / len(urls))
        response = json.dumps(final, ensure_ascii=False, indent=2)
        output = (images, urls) if self.KIND == "kling" else (images[0], urls[0])
        return {"ui": {"text": [*urls, response]}, "result": (*output, task, response)}


class Kling4Image(_NovemberImageNode):
    KIND = "kling"
    RETURN_NAMES = ("images", "image_urls", "task_id", "response")
    OUTPUT_IS_LIST = (True, True, False, False)

    @classmethod
    def INPUT_TYPES(cls):
        required, optional = cls.image_inputs(10)
        required.update(
            size=(image_nov19.KLING_SIZES, {"default": "auto"}),
            resolution=(["2k", "4k"], {"default": "2k"}),
            sequential_image_generation=(["disabled", "auto"], {"default": "disabled",
                "tooltip": "disabled: independent images; auto: a related group of images."}),
            n=("INT", {"default": 1, "min": 1, "max": 9}),
            max_images=("INT", {"default": 2, "min": 2, "max": 4}),
            nsfw_check=("BOOLEAN", {"default": False}),
        )
        return {"required": required, "optional": optional}

    def _make_error_result(self, error_msg):
        output = super()._make_error_result(error_msg)
        image, url, task, response = output["result"]
        output["result"] = ([image], [url], task, response)
        return output


class MAIImage27(_NovemberImageNode):
    KIND = "mai"

    @classmethod
    def INPUT_TYPES(cls):
        required, optional = cls.image_inputs(5)
        required = {"model": (image_nov19.MAI_MODELS, {"default": image_nov19.MAI_MODELS[0]}), **required}
        maximum = image_nov19.MAI_MAX_PIXELS // 768
        required.update(
            resolution=(["1k", "2k"], {"default": "1k"}),
            size=(image_nov19.MAI_SIZES, {"default": "1:1"}),
            custom_ratio=("STRING", {"default": "16:9"}),
            width=("INT", {"default": 1536, "min": 768, "max": maximum}),
            height=("INT", {"default": 1024, "min": 768, "max": maximum}),
            background=(["auto", "opaque"], {"default": "auto"}),
            nsfw_check=("BOOLEAN", {"default": False}),
        )
        return {"required": required, "optional": optional}


class Kling4LongImage(SeedanceImageNodeBase):
    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response")
    _log_prefix = "Kling_V4_Long_Image"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "skill": (["ecommerce", "webpage"], {"default": "ecommerce"}),
            "prompt": ("STRING", {"default": "", "multiline": True}),
            "resolution": (["1k", "2k"], {"default": "1k"}),
            "length": (["medium", "short", "long"], {"default": "medium"}),
            "nsfw_check": ("BOOLEAN", {"default": False}),
        }, "optional": {
            **{f"image{i}": ("IMAGE",) for i in range(1, 4)},
            "style_image": ("IMAGE",), "subject_image": ("IMAGE",),
            "api_config": ("SEEDANCE_CONFIG",), "skip_error": ("BOOLEAN", {"default": False}),
        }}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            nov21_models.long_image(kwargs, strict)
            return True
        except SeedanceAPIError as error:
            return str(error)

    def _execute_inner(self, **kwargs):
        body, refs = nov21_models.long_image(kwargs, strict=True)
        materials = [(name, nov21_models.image_bytes(image, name)) for name, image in refs]
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)

        def progress(value):
            if pbar is not None:
                pbar.update_absolute(int(value), 100)

        for index, (name, data) in enumerate(materials, 1):
            url = upload_media(data, f"{name}.png", "image/png", config, logger_prefix=self._log_prefix)
            if body["skill"] == "ecommerce":
                body.setdefault("images", []).append(url)
            else:
                body.setdefault("image_with_roles", []).append({"url": url, "role": name})
            progress(15 * index / len(materials))
        task = submit_image_task(body, config, logger_prefix=self._log_prefix)
        progress(20)
        final = poll_image_task(task, config, logger_prefix=self._log_prefix,
                                on_progress=lambda value: progress(20 + value * .75))
        url = extract_image_url(final)
        image = download_image(url, logger_prefix=self._log_prefix)
        progress(100)
        response = json.dumps(final, ensure_ascii=False, indent=2)
        return {"ui": {"text": [url, response]}, "result": (image, url, task, response)}


class ZhenzhenImageNBLowprice(SeedanceImageNodeBase):
    """Independent NB Pro/2.1 Lowprice text generation and 14-image editing."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response")

    @property
    def _log_prefix(self):
        return "Zhenzhen_Image_NB_Lowprice"

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": (ZHENZHEN_IMAGE_NB_LOWPRICE_MODELS, {"default": ZHENZHEN_IMAGE_NB_LOWPRICE_MODELS[0]}),
                "prompt": ("STRING", {"multiline": True, "default": "",
                    "tooltip": "Generation or editing instruction, 1-5000 characters. | 生成或编辑描述，1-5000 字符。"}),
                "resolution": (ZHENZHEN_IMAGE_NB_21_RESOLUTIONS, {"default": "1k"}),
                "size": (ZHENZHEN_IMAGE_NB_LOWPRICE_SIZES, {"default": "1:1"}),
            },
            "optional": {
                **{f"image{i}": ("IMAGE", {"tooltip": f"Reference {i}/14, one image per slot. | 参考图 {i}/14，每路一张。"})
                   for i in range(1, 15)},
                "api_config": ("SEEDANCE_CONFIG", {}),
                "skip_error": ("BOOLEAN", {"default": False}),
            },
        }

    @classmethod
    def VALIDATE_INPUTS(cls, model=None, prompt=None, resolution=None, size=None, strict=False, **kwargs):
        if model not in (None, *ZHENZHEN_IMAGE_NB_LOWPRICE_MODELS):
            return "unsupported NB Lowprice model | 不支持该 NB Lowprice 模型"
        if strict and not 1 <= len(str(prompt or "").strip()) <= 5000:
            return "NB Lowprice prompt must contain 1-5000 characters | 提示词必须为 1-5000 字符"
        if resolution not in (None, *ZHENZHEN_IMAGE_NB_21_RESOLUTIONS):
            return "NB Lowprice resolution must be 1k, 2k or 4k | 分辨率仅支持 1k、2k、4k"
        sizes = (ZHENZHEN_IMAGE_NB_21_SIZES if model == ZHENZHEN_IMAGE_NB_LOWPRICE_MODELS[0]
                 else ZHENZHEN_IMAGE_NB_LOWPRICE_SIZES)
        if size not in (None, *sizes):
            return "unsupported NB Lowprice aspect ratio for this model | 此模型不支持该画幅比例"
        if strict:
            for i in range(1, 15):
                image = kwargs.get(f"image{i}")
                if image is not None and (len(getattr(image, "shape", ())) != 4 or int(image.shape[0]) != 1):
                    return "each NB Lowprice slot requires one image | 每路参考只能连接一张图"
        return True

    def build_payload(self, kwargs, images):
        validation = self.VALIDATE_INPUTS(**kwargs, strict=True)
        if validation is not True:
            raise SeedanceAPIError(validation)
        if len(images) > 14:
            raise SeedanceAPIError("NB Lowprice accepts at most 14 references | 最多支持 14 张参考图")
        payload = {"model": kwargs["model"], "prompt": str(kwargs["prompt"]).strip(), "n": 1,
                   "size": kwargs["size"], "metadata": {"resolution": kwargs["resolution"]}}
        if images:
            payload["images"] = images
        return payload

    def _execute_inner(self, **kwargs):
        validation = self.VALIDATE_INPUTS(**kwargs, strict=True)
        if validation is not True:
            raise SeedanceAPIError(validation)
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        update = lambda value: pbar.update_absolute(int(value), 100) if pbar is not None else None
        prefix = "Zhenzhen_Image_NB_Lowprice"
        update(0)
        references = [(i, kwargs[f"image{i}"]) for i in range(1, 15) if kwargs.get(f"image{i}") is not None]
        urls = []
        for i, image in references:
            urls.append(upload_media(image_to_png_bytes(image), f"nb_lowprice_reference_{i}.png",
                                     "image/png", config, logger_prefix=prefix))
            update(len(urls) / len(references) * 15)
        update(15)
        task_id = submit_image_task(self.build_payload(kwargs, urls), config, logger_prefix=prefix)
        update(20)
        final = poll_image_task(task_id, config, logger_prefix=prefix,
                                on_progress=lambda value: update(20 + value * .75))
        update(95)
        image_url = extract_image_url(final)
        image = download_image(image_url, logger_prefix=prefix)
        update(100)
        response = json.dumps(final, ensure_ascii=False, indent=2)
        return {"ui": {"text": [image_url, response]}, "result": (image, image_url, task_id, response)}


class ZhenzhenImageNB21(SeedanceImageNodeBase):
    """Independent Nano Banana 2.1 text generation and reference editing."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {
                    "multiline": True, "default": "",
                    "tooltip": "Required, 5-5000 characters | 必填，5-5000 字符",
                }),
                "resolution": (ZHENZHEN_IMAGE_NB_21_RESOLUTIONS, {"default": "1k"}),
                "size": (ZHENZHEN_IMAGE_NB_21_SIZES, {"default": "1:1"}),
            },
            "optional": {
                **{
                    f"image{i}": ("IMAGE", {
                        "tooltip": f"Optional reference {i}/14, one image per slot | 可选参考图 {i}/14，每路一张",
                    }) for i in range(1, MAX_ZHENZHEN_IMAGE_NB_21_IMAGES + 1)
                },
                "api_config": ("SEEDANCE_CONFIG", {}),
                "skip_error": ("BOOLEAN", {"default": False}),
            },
        }

    @classmethod
    def VALIDATE_INPUTS(cls, prompt=None, resolution=None, size=None, strict=False, **kwargs):
        if strict and not 5 <= len(str(prompt or "").strip()) <= 5000:
            return "NB 2.1 prompt must contain 5-5000 characters | NB 2.1 提示词必须为 5-5000 字符"
        if resolution not in (None, *ZHENZHEN_IMAGE_NB_21_RESOLUTIONS):
            return "NB 2.1 resolution must be 1k, 2k or 4k | NB 2.1 分辨率仅支持 1k、2k、4k"
        if size not in (None, *ZHENZHEN_IMAGE_NB_21_SIZES):
            return "unsupported NB 2.1 size | NB 2.1 不支持该画幅比例"
        return True

    @property
    def _log_prefix(self):
        return ZHENZHEN_IMAGE_NB_21_MODEL

    def _update_progress(self, pbar, value):
        if pbar is not None:
            pbar.update_absolute(int(value), 100)

    def build_payload(self, kwargs, images):
        validation = self.VALIDATE_INPUTS(**kwargs, strict=True)
        if validation is not True:
            raise SeedanceAPIError(validation)
        if len(images) > MAX_ZHENZHEN_IMAGE_NB_21_IMAGES:
            raise SeedanceAPIError("NB 2.1 accepts at most 14 references | NB 2.1 最多支持 14 张参考图")
        payload = {
            "model": ZHENZHEN_IMAGE_NB_21_MODEL,
            "prompt": str(kwargs["prompt"]).strip(),
            "n": 1,
            "size": kwargs["size"],
            "metadata": {"resolution": kwargs["resolution"]},
        }
        if images:
            payload["images"] = images
        return payload

    def _execute_inner(self, prompt, resolution, size, api_config=None, **kwargs):
        arguments = {"prompt": prompt, "resolution": resolution, "size": size}
        validation = self.VALIDATE_INPUTS(**arguments, strict=True)
        if validation is not True:
            raise SeedanceAPIError(validation)
        references = [
            (index, kwargs[f"image{index}"])
            for index in range(1, MAX_ZHENZHEN_IMAGE_NB_21_IMAGES + 1)
            if kwargs.get(f"image{index}") is not None
        ]
        for _, image in references:
            if len(getattr(image, "shape", ())) != 4 or int(image.shape[0]) != 1:
                raise SeedanceAPIError("each NB 2.1 input requires one image | NB 2.1 每路只能连接一张图")
        config = get_config(api_config)
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)
        urls = []
        for index, image in references:
            urls.append(upload_media(
                image_to_png_bytes(image), f"nb21_reference_{index}.png", "image/png",
                config, logger_prefix=self._log_prefix,
            ))
            self._update_progress(pbar, len(urls) / len(references) * 15)
        self._update_progress(pbar, 15)
        task_id = submit_image_task(self.build_payload(arguments, urls), config, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 20)
        final = poll_image_task(
            task_id, config,
            on_progress=lambda value: self._update_progress(pbar, 20 + value * .75),
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 95)
        image_url = extract_image_url(final)
        image = download_image(image_url, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 100)
        response = json.dumps(final, ensure_ascii=False, indent=2)
        return {"ui": {"text": [image_url, response]},
                "result": (image, image_url, task_id, response)}


class _ZhenzhenImageNB3Base(SeedanceImageNodeBase):
    """Shared transport for documented Nano Banana 3 generation profiles."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING", "MASK", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response", "mask", "local_path")
    SEEDANCE_EXPLICIT_CACHE_ONLY_SEED = True
    BACKGROUNDS = ["opaque", "transparent"]
    MAX_REFERENCES = 14
    MAX_PROMPT_CHARS = 10_000
    MAX_REFERENCE_BYTES = None
    RESOLUTIONS = ["1K", "2K", "4K", "8K"]
    RATIOS = ["1:1", "1:4", "1:8", "2:3", "3:2", "3:4", "4:1", "4:3",
              "4:5", "5:4", "8:1", "9:16", "16:9", "21:9"]

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"default": "", "multiline": True,
                                      "tooltip": f"必填，1–{cls.MAX_PROMPT_CHARS} 字符 | Required, 1–{cls.MAX_PROMPT_CHARS} characters"}),
                "aspect_ratio": (cls.RATIOS, {"default": cls.RATIOS[0]}),
                "resolution": (cls.RESOLUTIONS, {"default": "1K"}),
            },
            "optional": {
                **{f"image{i}": ("IMAGE",) for i in range(1, cls.MAX_REFERENCES + 1)},
                "api_config": ("SEEDANCE_CONFIG", {}),
                "skip_error": ("BOOLEAN", {"default": False}),
                # Keep the seed and its linked control before any newly added widgets.
                "seed": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff, "step": 1}),
                "background": (cls.BACKGROUNDS, {
                    "default": "opaque",
                    "tooltip": "transparent: 自动保存透明 PNG，输出 RGBA 和遮罩 | Save original PNG and return RGBA + mask",
                }),
            },
        }

    @classmethod
    def _request(cls, kwargs, strict):
        prompt = nov21_models.text(kwargs, "prompt", cls.MAX_PROMPT_CHARS, required=strict).strip()
        aspect_ratio = nov21_models.choice(kwargs, "aspect_ratio", cls.RATIOS)
        resolution = nov21_models.text(kwargs, "resolution", default="1K").upper()
        if resolution not in cls.RESOLUTIONS:
            raise SeedanceAPIError(f"{cls.MODEL} resolution must be one of: {', '.join(cls.RESOLUTIONS)}")
        background = nov21_models.choice(kwargs, "background", cls.BACKGROUNDS)
        body = {"model": cls.MODEL, "prompt": prompt, "aspect_ratio": aspect_ratio, "resolution": resolution}
        if background == "transparent":  # Omitted means opaque; preserve legacy requests.
            body["background"] = background
        return body, h3_comfy.slots(kwargs, "image", cls.MAX_REFERENCES)

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            cls._request(kwargs, strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    @property
    def _log_prefix(self):
        return self.MODEL

    def _make_error_result(self, error_msg):
        result = super()._make_error_result(error_msg)
        image = result["result"][0]
        result["result"] += (image.new_zeros(image.shape[:3]), "")
        return result

    def _execute_inner(self, **kwargs):
        body, refs = self._request(kwargs, True)
        encoded = [(index, nov21_models.image_bytes(image, f"image{index}", self.MAX_REFERENCE_BYTES))
                   for index, image in refs]
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)

        def progress(value):
            if pbar is not None:
                pbar.update_absolute(int(value), 100)

        for index, data in encoded:
            url = upload_media(data, f"nb3_reference_{index}.png", "image/png", config,
                               logger_prefix=self._log_prefix)
            parsed = urlparse(url)
            if parsed.scheme != "https" or not parsed.hostname:
                raise SeedanceAPIError("NB 3 upload must return a public HTTPS reference URL")
            body.setdefault("images", []).append(url)
            progress(15 * len(body["images"]) / len(encoded))
        task = submit_image_task(body, config, logger_prefix=self._log_prefix)
        progress(20)
        final = poll_image_task(task, config, on_progress=lambda value: progress(20 + value * .75),
                                logger_prefix=self._log_prefix)
        url = extract_image_url(final)
        response = json.dumps(final, ensure_ascii=False, indent=2)
        ui = {"text": [url, response]}
        if body.get("background") == "transparent":
            # Keep RGBA in the primary output: the concurrent collector forwards only IMAGE.
            image, mask, path, entry = seedream55.download_original(
                url, f"seedance/{self.MODEL}", require_png=True, logger_prefix=self._log_prefix
            )
            if image.shape[-1] != 4 or not mask.any():
                raise SeedanceAPIError(f"{self.MODEL}: requested transparent PNG but received no transparent pixels")
            ui["images"] = [entry]
        else:
            image = download_image(url, logger_prefix=self._log_prefix)
            mask, path = image.new_zeros(image.shape[:3]), ""
        progress(100)
        return {"ui": ui, "result": (image, url, task, response, mask, path)}


class ZhenzhenImageNB3(_ZhenzhenImageNB3Base):
    MODEL = "zhenzhen-image-nb-3"


class ZhenzhenImageNB3Lowprice(_ZhenzhenImageNB3Base):
    MODEL = "zhenzhen-image-nb-3-lowprice"
    MAX_PROMPT_CHARS = 5_000
    MAX_REFERENCE_BYTES = 10_000_000
    RATIOS = ["auto", *_ZhenzhenImageNB3Base.RATIOS]


class _NB3LayerDecompositionBase(SeedanceImageNodeBase):
    """Decompose a single source into bottom-to-top lossless PNG layers."""

    LAYER_MODEL = dec09_models.LAYERS
    LAYER_OUTPUT_PREFIX = "seedance/nb3_layers"
    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE", "MASK", "STRING", "INT", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("images", "masks", "image_urls", "image_count", "task_id", "response", "local_paths", "layers_json")
    OUTPUT_IS_LIST = (True, True, False, False, False, False, False, False)

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "image": ("IMAGE", {"tooltip": "One source image | 单张待拆分图片"}),
            "num_layers": ("INT", {"default": 4, "min": 3, "max": 6,
                                    "tooltip": "Counts the background; used when descriptions are blank | 包含背景；无逐层描述时使用"}),
            "layer_descriptions": ("STRING", {"default": "", "multiline": True,
                "tooltip": "Optional 3–6 lines, bottom to top, background first; max 500 chars per line | 可选 3–6 行，自下而上，第一行是背景，每行最多 500 字"}),
            "prompt": ("STRING", {"default": "", "multiline": True, "tooltip": "Optional overall instructions | 可选整体拆分要求"}),
            "resolution": (dec09_models.RESOLUTIONS, {"default": "2K"}),
            "aspect_ratio": (dec09_models.RATIOS, {"default": "auto"}),
            "seed": ("INT", {"default": -1, "min": -1, "max": 2**53 - 1, "tooltip": "-1 omits the API seed | -1 不传 API 种子"}),
            "filename_prefix": ("STRING", {"default": cls.LAYER_OUTPUT_PREFIX}),
        }, "optional": {"api_config": ("SEEDANCE_CONFIG", {}), "skip_error": ("BOOLEAN", {"default": False})}}

    @classmethod
    def _layers_request(cls, kwargs):
        return dec09_models.layers_request(kwargs, lowprice=cls.LAYER_MODEL == dec09_models.LAYERS_LOWPRICE)

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            cls._layers_request(kwargs)
            if strict and kwargs.get("image") is None:
                raise SeedanceAPIError("NB 3 decomposition requires one source image")
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    @property
    def _log_prefix(self):
        return self.LAYER_MODEL

    def _make_error_result(self, message):
        image = make_error_image(message)
        response = json.dumps({"error": message}, ensure_ascii=False)
        return {"ui": {"text": [response]}, "result": (
            [image], [image.new_zeros(image.shape[:3])], "[]", 0, "", response, "[]", "[]")}

    def _execute_inner(self, image, filename_prefix=None, **kwargs):
        if filename_prefix is None:
            filename_prefix = self.LAYER_OUTPUT_PREFIX
        body = self._layers_request(kwargs)
        image_artifacts.output_target(filename_prefix)
        config = get_config(kwargs.get("api_config"))
        data = nov21_models.image_bytes(image, "image")
        pbar = _make_progress_bar(100)

        def progress(value):
            if pbar is not None:
                pbar.update_absolute(int(value), 100)

        url = upload_media(data, "nb3_source.png", "image/png", config, logger_prefix=self._log_prefix)
        body["images"] = [dec09_models.image_url(url, https=True)]
        task = submit_image_task(body, config, logger_prefix=self._log_prefix)
        progress(20)
        final = poll_image_task(task, config, logger_prefix=self._log_prefix,
                                on_progress=lambda value: progress(20 + value * .65))
        urls, layers = dec09_models.layer_results(final)
        pictures, masks, paths, entries = [], [], [], []
        for index, url in enumerate(urls):
            tensor, mask, path, entry = seedream55.download_original(
                url, f"{filename_prefix}_{index:02d}", require_png=True, logger_prefix=self._log_prefix)
            if pictures and tensor.shape[1:3] != pictures[0].shape[1:3]:
                raise SeedanceAPIError("NB 3 returned layers of different dimensions")
            pictures.append(tensor)
            masks.append(mask)
            paths.append(path)
            entries.append(entry)
            progress(85 + 15 * (index + 1) / len(urls))
        return {"ui": {"images": entries}, "result": (
            pictures, masks, json.dumps(urls), len(urls), task, json.dumps(final, ensure_ascii=False),
            json.dumps(paths, ensure_ascii=False), json.dumps(layers, ensure_ascii=False))}


class ZhenzhenImageNB3LayerDecomposition(_NB3LayerDecompositionBase):
    """Standard NB3 decomposition retains API seed support."""


class ZhenzhenImageNB3LayerDecompositionLowprice(_NB3LayerDecompositionBase):
    """Lowprice NB3 decomposition: the ComfyUI seed controls cache only."""

    LAYER_MODEL = dec09_models.LAYERS_LOWPRICE
    LAYER_OUTPUT_PREFIX = "seedance/nb3_layers_lowprice"
    SEEDANCE_EXPLICIT_CACHE_ONLY_SEED = True

    @classmethod
    def INPUT_TYPES(cls):
        fields = super().INPUT_TYPES()
        fields["required"]["seed"] = ("INT", {"default": 0, "min": 0, "max": 2**53 - 1,
            "tooltip": "Controls ComfyUI caching only | 仅控制 ComfyUI 缓存，不发送给 API"})
        return fields


class ZhenzhenImageNB(SeedanceImageNodeBase):
    """Zhenzhen Nano Banana text-to-image and image editing."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {
            f"image{i}": ("IMAGE", {
                "tooltip": (
                    f"Optional reference image {i} of {MAX_ZHENZHEN_IMAGE_NB_IMAGES}; "
                    "connected images are uploaded and submitted in slot order. | "
                    f"可选参考图 {i}/{MAX_ZHENZHEN_IMAGE_NB_IMAGES}，按槽位顺序上传提交。"
                ),
            })
            for i in range(1, MAX_ZHENZHEN_IMAGE_NB_IMAGES + 1)
        }
        optional["api_config"] = ("SEEDANCE_CONFIG", {
            "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
        })
        optional["skip_error"] = ("BOOLEAN", {
            "default": False,
            "tooltip": "On failure return a placeholder image instead of stopping the workflow. | 失败时输出占位图片而不中断工作流。",
        })

        return {
            "required": {
                "model": (ZHENZHEN_IMAGE_NB_MODELS, {
                    "default": ZHENZHEN_IMAGE_NB_FLASH_MODEL,
                    "tooltip": (
                        "Nano Banana model. Every model supports text-to-image and optional "
                        "reference-image editing. | Nano Banana 模型，均支持文生图和可选参考图编辑。"
                    ),
                }),
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": (
                        "Required prompt. zhenzhen-image-nb-flash supports up to 1000 characters. | "
                        "必填提示词；zhenzhen-image-nb-flash 最多 1000 字符。"
                    ),
                }),
                "resolution": (ZHENZHEN_IMAGE_NB_RESOLUTIONS, {
                    "default": "1k",
                    "tooltip": "Model-specific output resolution. | 按模型限制的输出分辨率。",
                }),
                "size": (ZHENZHEN_IMAGE_NB_SIZES, {
                    "default": "1:1",
                    "tooltip": "Model-specific aspect ratio. | 按模型限制的画幅比例。",
                }),
                "n": ("INT", {
                    "default": 1,
                    "min": 1,
                    "max": 4,
                    "step": 1,
                    "tooltip": (
                        "Requested image count. Only nb-2-lite supports 1 to 4; other models require 1. "
                        "The node downloads the primary gateway result. | 请求图片数量；仅 nb-2-lite "
                        "支持 1 到 4，其他模型固定为 1。节点下载网关返回的主结果。"
                    ),
                }),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        model=None,
        prompt=None,
        resolution=None,
        size=None,
        n=None,
        strict=False,
        **kwargs,
    ):
        if model not in (None, *ZHENZHEN_IMAGE_NB_MODELS):
            return f"unsupported Zhenzhen Image NB model: {model}"

        prompt_text = str(prompt or "").strip()
        if strict and not prompt_text:
            return "prompt is required for Zhenzhen Image NB | Zhenzhen Image NB 必须填写提示词"
        if (
            model == ZHENZHEN_IMAGE_NB_FLASH_MODEL
            and len(prompt_text) > ZHENZHEN_IMAGE_NB_FLASH_PROMPT_MAX_LENGTH
        ):
            return (
                f"zhenzhen-image-nb-flash prompt exceeds "
                f"{ZHENZHEN_IMAGE_NB_FLASH_PROMPT_MAX_LENGTH} characters "
                f"({len(prompt_text)}) | nb-flash 提示词不能超过 "
                f"{ZHENZHEN_IMAGE_NB_FLASH_PROMPT_MAX_LENGTH} 字符"
            )

        if model in ZHENZHEN_IMAGE_NB_MODEL_RESOLUTIONS:
            allowed_resolutions = ZHENZHEN_IMAGE_NB_MODEL_RESOLUTIONS[model]
            if resolution is not None and resolution not in allowed_resolutions:
                return (
                    f"{model} resolution must be one of {', '.join(allowed_resolutions)} | "
                    "当前模型不支持所选分辨率"
                )

        if model in ZHENZHEN_IMAGE_NB_MODEL_SIZES:
            allowed_sizes = ZHENZHEN_IMAGE_NB_MODEL_SIZES[model]
            if size is not None and size not in allowed_sizes:
                return (
                    f"{model} size must be one of {', '.join(allowed_sizes)} | "
                    "当前模型不支持所选画幅比例"
                )

        if n is not None and model in ZHENZHEN_IMAGE_NB_MODEL_N_RANGE:
            try:
                n_value = int(n)
            except (TypeError, ValueError):
                return "n must be an integer | n 必须是整数"
            minimum, maximum = ZHENZHEN_IMAGE_NB_MODEL_N_RANGE[model]
            if not minimum <= n_value <= maximum:
                return (
                    f"{model} n must be between {minimum} and {maximum} | "
                    "当前模型不支持所选图片数量"
                )
        return True

    @property
    def _log_prefix(self) -> str:
        return "Zhenzhen_image_nb"

    def _update_progress(self, pbar, value: float):
        if pbar is not None:
            try:
                pbar.update_absolute(int(value), 100)
            except Exception:
                pass

    def _connected_images(self, kwargs: Dict[str, Any]) -> List[Tuple[int, Any]]:
        slots = [
            (i, kwargs.get(f"image{i}"))
            for i in range(1, MAX_ZHENZHEN_IMAGE_NB_IMAGES + 1)
            if kwargs.get(f"image{i}") is not None
        ]
        connected = [i for i, _ in slots]
        if connected and connected != list(range(1, len(connected) + 1)):
            print(
                f"[{self._log_prefix}] WARNING: NB image slots {connected} have gaps; "
                f"they will be compacted to images order 1..{len(connected)}."
            )
        return slots

    def _build_payload(
        self,
        model: str,
        prompt: str,
        resolution: str,
        size: str,
        n: int,
        images: List[str],
    ) -> Dict[str, Any]:
        validation = self.VALIDATE_INPUTS(
            model=model,
            prompt=prompt,
            resolution=resolution,
            size=size,
            n=n,
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        payload: Dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "n": int(n),
            "size": size,
            "metadata": {"resolution": resolution},
        }
        if images:
            payload["images"] = images[:MAX_ZHENZHEN_IMAGE_NB_IMAGES]
        return payload

    def _execute_inner(
        self,
        model: str,
        prompt: str,
        resolution: str,
        size: str,
        n: int,
        api_config=None,
        **kwargs,
    ):
        prompt_text = str(prompt or "").strip()
        validation = self.VALIDATE_INPUTS(
            model=model,
            prompt=prompt_text,
            resolution=resolution,
            size=size,
            n=n,
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        config = get_config(api_config)
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)

        references = self._connected_images(kwargs)
        image_urls: List[str] = []
        for done, (slot, tensor) in enumerate(references, start=1):
            image_url = upload_media(
                image_to_png_bytes(tensor),
                f"zhenzhen_image_nb_reference_{slot}.png",
                "image/png",
                config,
                logger_prefix=self._log_prefix,
            )
            image_urls.append(image_url)
            self._update_progress(pbar, done / len(references) * 15)
        self._update_progress(pbar, 15)

        payload = self._build_payload(model, prompt_text, resolution, size, n, image_urls)
        task_id = submit_image_task(payload, config, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 20)

        def on_progress(progress: int):
            self._update_progress(pbar, 20 + progress / 100.0 * 75)

        final_response = poll_image_task(
            task_id,
            config,
            on_progress=on_progress,
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 95)

        image_url = extract_image_url(final_response)
        image = download_image(image_url, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 100)

        response_str = json.dumps(final_response, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": [image_url, response_str]},
            "result": (image, image_url, task_id, response_str),
        }


# ---------------------------------------------------------------------------
# Doubao Seed Audio generation
# ---------------------------------------------------------------------------

class DoubaoVoiceCloneICL:
    """Train a Doubao voice, then synthesize with its returned speaker ID."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("AUDIO", "STRING", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("audio", "audio_url", "audio_path", "speaker", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": (DOUBAO_VOICE_MODELS, {"default": DOUBAO_VOICE_CLONE_MODEL,
                    "tooltip": "Clone trains a voice; ICL synthesizes with the returned speaker. | Clone 训练音色；ICL 用返回的 speaker 合成。"}),
                "prompt": ("STRING", {"multiline": True, "default": "",
                    "tooltip": "Clone preview: 4-300 characters; synthesis: 1-10000. | 克隆试听文本 4-300 字符；合成文本 1-10000。"}),
                "speaker": ("STRING", {"default": "",
                    "tooltip": "ICL: connect the training speaker output; use the same account. | ICL：连接训练 speaker 输出，使用同一账号。"}),
                "audio_url": ("STRING", {"default": "",
                    "tooltip": "Clone: public sample URL, <=10 MB; OR local AUDIO. Raw PCM requires 24 kHz mono. | 克隆：10 MB 内语音直链，与本地音频二选一；裸 PCM 须为 24 kHz 单声道。"}),
                "custom_speaker_id": ("STRING", {"default": "",
                    "tooltip": "Optional ID: 8-256 characters, English initial. Blank lets the API assign it. | 可选 ID：8-256 字符，英文字母开头；留空由服务分配。"}),
                "language": (DOUBAO_CLONE_LANGUAGES, {"default": "api_default",
                    "tooltip": "Match the recording: 0=Chinese, 1=English. api_default omits the code. | 匹配样本语种：0 中文、1 英语；api_default 不提交代码。"}),
                "reference_text": ("STRING", {"multiline": True, "default": "",
                    "tooltip": "Matching transcript, at most 2000 characters. | 对应参考音频文本，最多 2000 字符。"}),
                **{name: (DOUBAO_OPTIONAL_BOOLEAN, {"default": "api_default"}) for name in DOUBAO_CLONE_BOOLEAN_FIELDS},
                "voice_model": (DOUBAO_ICL_VOICE_MODELS, {"default": "seed-tts-2.0-standard",
                    "tooltip": "Specified models omit context_texts instructions. | 指定模型时不提交 context_texts 指令。"}),
                "output_format": (DOUBAO_AUDIO_FORMATS, {"default": "mp3"}),
                "sample_rate": (DOUBAO_ICL_SAMPLE_RATES, {"default": "24000"}),
                **{name: ("FLOAT", {"default": 0.0, "min": lower, "max": upper, "step": 1})
                   for name, lower, upper in [("speech_rate", -50, 100), ("loudness_rate", -50, 100), ("pitch", -12, 12)]},
                "explicit_language": (DOUBAO_ICL_LANGUAGES, {"default": "api_default"}),
                "context_texts": ("STRING", {"multiline": True, "default": "",
                    "tooltip": "Voice instructions <=500 characters, only with voice_model=api_default. | 音色指令最多 500 字符，仅 voice_model=api_default 时生效。"}),
                "advanced_mode": ("BOOLEAN", {"default": False}),
                "training_speaker_id": ("STRING", {"default": "",
                    "tooltip": "Provider training ID, NOT custom_speaker_id. | 上游训练 ID，不是 custom_speaker_id。"}),
                "bit_rate": ("INT", {"default": 0, "min": 0, "max": 160000, "step": 1000,
                    "tooltip": "0 omits the setting; explicit range 16000-160000. | 0 不提交；手动范围 16000-160000。"}),
                "max_length_to_filter_parenthesis": (["api_default", "0", "100"], {"default": "api_default"}),
                "silence_duration": ("INT", {"default": 0, "min": 0, "max": 30000, "step": 100}),
                **{name: (DOUBAO_OPTIONAL_BOOLEAN, {"default": "api_default"}) for name in DOUBAO_ICL_BOOLEAN_FIELDS},
                "latex_parser": (["api_default", "v2"], {"default": "api_default"}),
                **{name: ("STRING", {"default": ""}) for name in DOUBAO_ICL_METADATA_STRINGS},
            },
            "optional": {
                "reference_audio": ("AUDIO", {"tooltip": "One clear voice sample; encoded WAV <=10 MB. | 一段清晰人声，编码后 WAV 不超过 10 MB。"}),
                "api_config": ("SEEDANCE_CONFIG", {}),
                "skip_error": ("BOOLEAN", {"default": False}),
            },
        }

    @classmethod
    def VALIDATE_INPUTS(cls, model=None, prompt=None, strict=False, **kwargs):
        if model not in (None, *DOUBAO_VOICE_MODELS):
            return "unsupported Doubao voice model | 不支持该 Doubao 音色模型"
        if not strict:
            return True
        clone = model == DOUBAO_VOICE_CLONE_MODEL
        minimum, maximum = (4, 300) if clone else (1, 10000)
        if not minimum <= len(str(prompt or "").strip()) <= maximum:
            return f"Doubao prompt must contain {minimum}-{maximum} characters | 文本长度须为 {minimum}-{maximum} 字符"
        if clone:
            audio = kwargs.get("reference_audio")
            audio_url = str(kwargs.get("audio_url") or "").strip()
            if (audio is not None) == bool(audio_url):
                return "provide exactly one reference_audio OR audio_url | 本地音频与音频直链必须二选一"
            if audio_url and (urlparse(audio_url).scheme not in ("http", "https") or not urlparse(audio_url).netloc):
                return "audio_url must be a public HTTP(S) URL | 音频须为公网 HTTP(S) 直链"
            if audio is not None:
                waveform = audio.get("waveform") if isinstance(audio, dict) else None
                if (not isinstance(waveform, torch.Tensor) or waveform.ndim != 3
                        or waveform.shape[0] != 1 or min(waveform.shape[1:]) < 1
                        or not torch.isfinite(waveform).all() or int(audio.get("sample_rate", 0)) <= 0):
                    return "reference_audio requires one valid AUDIO waveform | 参考音频必须为一段有效 AUDIO"
            custom_id = str(kwargs.get("custom_speaker_id") or "").strip()
            if custom_id and (not 8 <= len(custom_id) <= 256 or custom_id[0] not in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"):
                return "custom_speaker_id requires 8-256 characters and an English initial | 自定义 ID 须为 8-256 字符且英文字母开头"
            if len(str(kwargs.get("reference_text") or "").strip()) > 2000:
                return "reference_text exceeds 2000 characters | 参考文本超过 2000 字符"
            if kwargs.get("language", "api_default") not in DOUBAO_CLONE_LANGUAGES:
                return "unsupported training language code | 不支持该训练语言代码"
            boolean_fields = DOUBAO_CLONE_BOOLEAN_FIELDS
        else:
            if not str(kwargs.get("speaker") or "").strip():
                return "speaker is required; connect the trained voice ID | 必须填写或连接训练返回的 speaker"
            enums = {"voice_model": DOUBAO_ICL_VOICE_MODELS, "output_format": DOUBAO_AUDIO_FORMATS,
                     "sample_rate": DOUBAO_ICL_SAMPLE_RATES, "explicit_language": DOUBAO_ICL_LANGUAGES,
                     "max_length_to_filter_parenthesis": ["api_default", "0", "100"], "latex_parser": ["api_default", "v2"]}
            defaults = {"voice_model": "seed-tts-2.0-standard", "output_format": "mp3", "sample_rate": "24000"}
            for name, values in enums.items():
                if str(kwargs.get(name, defaults.get(name, "api_default"))) not in values:
                    return f"unsupported Doubao {name} | 不支持该 {name}"
            for name, lower, upper in [("speech_rate", -50, 100), ("loudness_rate", -50, 100),
                                        ("pitch", -12, 12), ("silence_duration", 0, 30000)]:
                value = kwargs.get(name, 0)
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not lower <= value <= upper:
                    return f"{name} must be between {lower} and {upper} | {name} 范围 {lower}-{upper}"
            bit_rate = kwargs.get("bit_rate", 0)
            if type(bit_rate) is not int or (bit_rate != 0 and not 16000 <= bit_rate <= 160000):
                return "bit_rate must be 0 (omit) or 16000-160000 | bit_rate 须为 0（省略）或 16000-160000"
            if kwargs.get("voice_model", "seed-tts-2.0-standard") == "api_default" and len(str(kwargs.get("context_texts") or "").strip()) > 500:
                return "context_texts exceeds 500 characters | 音色指令超过 500 字符"
            for name in DOUBAO_ICL_METADATA_STRINGS:
                if len(str(kwargs.get(name) or "").strip()) > 128:
                    return f"{name} exceeds 128 characters | {name} 超过 128 字符"
            if kwargs.get("latex_parser") == "v2" and kwargs.get("disable_markdown_filter") == "enabled":
                return "latex_parser v2 requires Markdown filtering | LaTeX v2 不能禁用 Markdown 过滤"
            boolean_fields = DOUBAO_ICL_BOOLEAN_FIELDS
        for name in boolean_fields:
            if kwargs.get(name, "api_default") not in DOUBAO_OPTIONAL_BOOLEAN:
                return f"{name} must be api_default, enabled or disabled | {name} 设置无效"
        return True

    def build_payload(self, kwargs, uploaded_audio_url=""):
        validation = self.VALIDATE_INPUTS(**kwargs, strict=True)
        if validation is not True:
            raise SeedanceAPIError(validation)
        clone = kwargs["model"] == DOUBAO_VOICE_CLONE_MODEL
        if clone:
            metadata = {"audio_url": uploaded_audio_url or str(kwargs.get("audio_url") or "").strip()}
            if not metadata["audio_url"]:
                raise SeedanceAPIError("clone reference has not been uploaded | 克隆参考音频尚未上传")
            for name in ("custom_speaker_id", "reference_text"):
                if str(kwargs.get(name) or "").strip():
                    metadata[name] = str(kwargs[name]).strip()
            if str(kwargs.get("training_speaker_id") or "").strip():
                metadata["speaker_id"] = str(kwargs["training_speaker_id"]).strip()
            if kwargs.get("language", "api_default") != "api_default":
                metadata["language"] = str(kwargs["language"])
            boolean_fields = DOUBAO_CLONE_BOOLEAN_FIELDS
        else:
            metadata = {"speaker": str(kwargs["speaker"]).strip(), "format": kwargs.get("output_format", "mp3"),
                        "sample_rate": str(kwargs.get("sample_rate", "24000")),
                        **{name: kwargs.get(name, 0) for name in ("speech_rate", "loudness_rate", "pitch", "silence_duration")}}
            voice_model = kwargs.get("voice_model", "seed-tts-2.0-standard")
            if voice_model != "api_default":
                metadata["voice_model"] = voice_model
            elif str(kwargs.get("context_texts") or "").strip():
                metadata["context_texts"] = str(kwargs["context_texts"]).strip()
            if kwargs.get("explicit_language", "api_default") != "api_default":
                metadata["explicit_language"] = kwargs["explicit_language"]
            if kwargs.get("bit_rate", 0):
                metadata["bit_rate"] = kwargs["bit_rate"]
            if kwargs.get("max_length_to_filter_parenthesis", "api_default") != "api_default":
                metadata["max_length_to_filter_parenthesis"] = int(kwargs["max_length_to_filter_parenthesis"])
            if kwargs.get("latex_parser") == "v2":
                metadata.update(latex_parser="v2", disable_markdown_filter=False)
            for name in DOUBAO_ICL_METADATA_STRINGS:
                if str(kwargs.get(name) or "").strip():
                    metadata[name] = str(kwargs[name]).strip()
            boolean_fields = DOUBAO_ICL_BOOLEAN_FIELDS
        for name in boolean_fields:
            value = kwargs.get(name, "api_default")
            if value != "api_default":
                metadata[name] = value == "enabled"
        return {"model": kwargs["model"], "prompt": str(kwargs["prompt"]).strip(), "metadata": metadata}

    def execute(self, skip_error=False, **kwargs):
        try:
            return self._execute_inner(**kwargs)
        except Exception as error:
            if not skip_error:
                raise
            response = json.dumps({"error": f"Doubao Voice: {type(error).__name__}: {error}"}, ensure_ascii=False)
            return {"ui": {"text": [response]}, "result": (make_silent_audio(24000, 1.0), "", "", "", "", response)}

    def _execute_inner(self, **kwargs):
        validation = self.VALIDATE_INPUTS(**kwargs, strict=True)
        if validation is not True:
            raise SeedanceAPIError(validation)
        prefix = "Doubao_Voice_Clone_ICL"
        clone = kwargs["model"] == DOUBAO_VOICE_CLONE_MODEL
        reference = None
        if clone and kwargs.get("reference_audio") is not None:
            reference = audio_to_wav_bytes(kwargs["reference_audio"])
            if len(reference) > 10 * 1024 * 1024:
                raise SeedanceAPIError("encoded clone reference exceeds 10 MB | 克隆参考音频编码后超过 10 MB")
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        update = lambda value: pbar.update_absolute(int(value), 100) if pbar is not None else None
        update(0)
        uploaded = upload_media(reference, "doubao_voice_reference.wav", "audio/wav", config,
                                logger_prefix=prefix) if reference is not None else ""
        update(15)
        task_id = submit_audio_task(self.build_payload(kwargs, uploaded), config, logger_prefix=prefix)
        update(20)
        final = poll_audio_task(task_id, config, logger_prefix=prefix,
                                on_progress=lambda value: update(20 + value * .75))
        speaker = str(final.get("data", {}).get("result_text") or "").strip() if clone else str(kwargs["speaker"]).strip()
        if not speaker:
            raise SeedanceAPIError("training succeeded without a speaker ID | 训练结果缺少音色 ID")
        update(95)
        audio_url = extract_audio_url(final)
        audio, audio_path = download_audio(audio_url, output_format="" if clone else kwargs.get("output_format", "mp3"),
                                          sample_rate=24000 if clone else int(kwargs.get("sample_rate", "24000")), logger_prefix=prefix)
        update(100)
        response = json.dumps(final, ensure_ascii=False, indent=2)
        return {"ui": {"text": [audio_url, audio_path, speaker, response]},
                "result": (audio, audio_url, audio_path, speaker, task_id, response)}


class DoubaoSeedTTS20:
    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("AUDIO", "STRING", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("audio", "audio_url", "audio_path", "speaker", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "prompt": ("STRING", {"default": "", "multiline": True}),
            "speaker": ("STRING", {"default": doubao_tts.VIVI, "tooltip": "Use Voice Library or enter an available custom voice ID."}),
            "context_texts": ("STRING", {"default": "", "multiline": True}),
            "explicit_language": (doubao_tts.LANGUAGES, {"default": "api_default"}),
            "speech_rate": ("FLOAT", {"default": 0, "min": -50, "max": 100, "step": 1}),
            "loudness_rate": ("FLOAT", {"default": 0, "min": -50, "max": 100, "step": 1}),
            "pitch": ("FLOAT", {"default": 0, "min": -12, "max": 12, "step": 1}),
            "output_format": (doubao_tts.FORMATS, {"default": "mp3"}),
            "sample_rate": (doubao_tts.SAMPLE_RATES, {"default": "24000"}),
            "advanced_mode": ("BOOLEAN", {"default": False}),
            "voice_model": (doubao_tts.VOICE_MODELS, {"default": "api_default"}),
            "explicit_dialect": (["api_default", "dongbei", "shaanxi", "sichuan"], {"default": "api_default"}),
            "bit_rate": ("INT", {"default": 0, "min": 0, "max": 160000, "step": 1000}),
            "silence_duration": ("INT", {"default": 0, "min": 0, "max": 30000}),
            "max_length_to_filter_parenthesis": (["api_default", "0", "100"], {"default": "api_default"}),
            "latex_parser": (["api_default", "v2"], {"default": "api_default"}),
            "ssml": ("STRING", {"default": "", "multiline": True, "tooltip": "Custom voices only; 2.0 library voices use context_texts instead."}),
            **{name: (doubao_tts.OPTIONAL_BOOLEAN, {"default": "api_default"}) for name in doubao_tts.BOOLEANS},
            **{name: ("STRING", {"default": ""}) for name in doubao_tts.STRINGS},
        }, "optional": {"api_config": ("SEEDANCE_CONFIG",), "skip_error": ("BOOLEAN", {"default": False})}}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            return doubao_tts.validate(kwargs, strict)
        except SeedanceAPIError as error:
            return str(error)

    def execute(self, skip_error=False, **kwargs):
        try:
            body = doubao_tts.payload(kwargs)
            config = get_config(kwargs.get("api_config"))
            pbar = _make_progress_bar(100)
            update = lambda value: pbar.update_absolute(int(value), 100) if pbar is not None else None
            task = submit_audio_task(body, config, logger_prefix="Doubao_Seed_TTS_2_0")
            update(20)
            final = poll_audio_task(task, config, logger_prefix="Doubao_Seed_TTS_2_0", on_progress=lambda value: update(20 + value * .75))
            url = extract_audio_url(final)
            audio, audio_path = download_audio(url, output_format=kwargs.get("output_format", "mp3"),
                                              sample_rate=int(kwargs.get("sample_rate", "24000")), logger_prefix="Doubao_Seed_TTS_2_0")
            update(100)
            response = json.dumps(final, ensure_ascii=False, indent=2)
            return {"ui": {"text": [url, audio_path, response]}, "result": (audio, url, audio_path, body["metadata"]["speaker"], task, response)}
        except Exception as error:
            if not skip_error:
                raise
            response = json.dumps({"error": str(error)}, ensure_ascii=False)
            return {"ui": {"text": [response]}, "result": (make_silent_audio(24000, 1.0), "", "", "", "", response)}


class SeedTTS30:
    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("AUDIO", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("audio", "audio_url", "audio_path", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "prompt": ("STRING", {"default": "", "multiline": True, "tooltip": "Text to speak, 1-5000 characters."}),
            "voice": (seed_tts30.VOICES, {"default": seed_tts30.DEFAULT_VOICE}),
            "instructions": ("STRING", {"default": "", "multiline": True,
                "tooltip": "Optional tone, pace, emotion or accent instructions, up to 1000 characters."}),
            "speed": ("FLOAT", {"default": 1.0, "min": 0.5, "max": 2.0, "step": 0.01}),
        }, "optional": {
            "voice_id": ("STRING", {"default": "", "tooltip": "Optional short name or full ID; overrides voice."}),
            "api_config": ("SEEDANCE_CONFIG",),
            "skip_error": ("BOOLEAN", {"default": False}),
        }}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            seed_tts30.payload(kwargs, strict)
        except SeedanceAPIError as error:
            return str(error)
        return True

    def execute(self, skip_error=False, **kwargs):
        prefix = "Seed_TTS_3_0"
        config = None
        try:
            body = seed_tts30.payload(kwargs, strict=True)
            config = get_config(kwargs.get("api_config"))
            pbar = _make_progress_bar(100)

            def progress(value):
                if pbar is not None:
                    pbar.update_absolute(int(value), 100)

            task = submit_audio_task(body, config, logger_prefix=prefix)
            progress(20)
            final = poll_audio_task(task, config, logger_prefix=prefix,
                                    on_progress=lambda value: progress(20 + value * .75))
            url = extract_audio_url(final)
            audio, path = download_audio(url, output_format="wav", sample_rate=seed_tts30.SAMPLE_RATE, logger_prefix=prefix)
            progress(100)
            response = json.dumps(final, ensure_ascii=False, indent=2)
            return {"ui": {"text": [url, path, response]}, "result": (audio, url, path, task, response)}
        except Exception as error:
            if not skip_error:
                raise
            response = json.dumps({"error": llm.safe_error(error, config)}, ensure_ascii=False)
            return {"ui": {"text": [response]},
                    "result": (make_silent_audio(seed_tts30.SAMPLE_RATE, 1.0), "", "", "", response)}


class DoubaoSeedAudio:
    """Asynchronous doubao-seed-audio-1.0 generation via /v1/audio/generations."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("AUDIO", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("audio", "audio_url", "audio_path", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {
            "reference_image": ("IMAGE", {
                "tooltip": "Optional reference image. Cannot be used with speaker or reference audio. | 可选参考图，不能与音色 ID 或参考音频同时使用。",
            })
        }
        for i in range(1, MAX_DOUBAO_REFERENCE_AUDIOS + 1):
            optional[f"reference_audio{i}"] = ("AUDIO", {
                "tooltip": f"Optional reference audio {i} of 3. Cannot be used with speaker or reference image. | 可选参考音频 {i}/3，不能与音色 ID 或参考图同时使用。",
            })
        optional["api_config"] = ("SEEDANCE_CONFIG", {
            "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
        })
        optional["skip_error"] = ("BOOLEAN", {
            "default": False,
            "tooltip": "On failure return 1 second of silence instead of stopping the workflow. | 失败时输出 1 秒静音。",
        })

        return {
            "required": {
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": "Audio prompt, 5-2048 characters. | 音频提示词，5-2048 字符。",
                }),
                "speaker": ("STRING", {
                    "default": "",
                    "tooltip": "Optional speaker/voice id. Mutually exclusive with reference image/audio. | 可选音色 ID，不能与参考图/参考音频同时使用。",
                }),
                "output_format": (DOUBAO_AUDIO_FORMATS, {
                    "default": "wav",
                    "tooltip": "Audio file format. wav is easiest for ComfyUI decoding. | 输出格式，wav 最容易被 ComfyUI 解码。",
                }),
                "sample_rate": (DOUBAO_SAMPLE_RATES, {
                    "default": "24000",
                    "tooltip": "Output sample rate. | 输出采样率。",
                }),
                "speech_rate": ("INT", {
                    "default": 0, "min": -50, "max": 100, "step": 1,
                    "tooltip": "Speech rate adjustment, -50 to 100. | 语速，-50 到 100。",
                }),
                "loudness_rate": ("INT", {
                    "default": 0, "min": -50, "max": 100, "step": 1,
                    "tooltip": "Loudness adjustment, -50 to 100. | 音量，-50 到 100。",
                }),
                "pitch_rate": ("INT", {
                    "default": 0, "min": -12, "max": 12, "step": 1,
                    "tooltip": "Pitch adjustment, -12 to 12. | 音高，-12 到 12。",
                }),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        prompt=None,
        output_format=None,
        sample_rate=None,
        speech_rate=None,
        loudness_rate=None,
        pitch_rate=None,
        strict=False,
        **kwargs,
    ):
        prompt_text = str(prompt or "").strip()
        if (strict or prompt_text) and not DOUBAO_PROMPT_MIN_LENGTH <= len(prompt_text) <= DOUBAO_PROMPT_MAX_LENGTH:
            return (
                f"prompt must contain {DOUBAO_PROMPT_MIN_LENGTH}-{DOUBAO_PROMPT_MAX_LENGTH} "
                f"characters (got {len(prompt_text)}) | 提示词长度必须为 "
                f"{DOUBAO_PROMPT_MIN_LENGTH}-{DOUBAO_PROMPT_MAX_LENGTH} 字符"
            )
        if output_format not in DOUBAO_AUDIO_FORMATS:
            return f"unsupported output_format: {output_format}"
        if str(sample_rate) not in DOUBAO_SAMPLE_RATES:
            return f"unsupported sample_rate: {sample_rate}"
        for name, value, low, high in (
            ("speech_rate", speech_rate, -50, 100),
            ("loudness_rate", loudness_rate, -50, 100),
            ("pitch_rate", pitch_rate, -12, 12),
        ):
            if value is None:
                continue
            value_int = int(value)
            if not low <= value_int <= high:
                return f"{name} must be between {low} and {high}"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Doubao_seed_audio"

    def _update_progress(self, pbar, value: float):
        if pbar is not None:
            try:
                pbar.update_absolute(int(value), 100)
            except Exception:
                pass

    def _connected_reference_audios(self, kwargs: Dict[str, Any]) -> List[Tuple[int, Any]]:
        return [
            (i, kwargs.get(f"reference_audio{i}"))
            for i in range(1, MAX_DOUBAO_REFERENCE_AUDIOS + 1)
            if kwargs.get(f"reference_audio{i}") is not None
        ]

    def _validate_reference_modes(self, speaker: str, reference_image: Any, reference_audios: List[Tuple[int, Any]]):
        modes = [
            bool(str(speaker or "").strip()),
            reference_image is not None,
            bool(reference_audios),
        ]
        if sum(1 for enabled in modes if enabled) > 1:
            raise SeedanceAPIError(
                "Doubao Seed Audio accepts only one of speaker, reference_image, or reference_audio. | "
                "Doubao Seed Audio 的 speaker、参考图、参考音频三类只能选择一种。"
            )

    def _build_payload(
        self,
        prompt: str,
        speaker: str,
        output_format: str,
        sample_rate: str,
        speech_rate: int,
        loudness_rate: int,
        pitch_rate: int,
        image_urls: List[str],
        audio_urls: List[str],
    ) -> Dict[str, Any]:
        self._validate_reference_modes(speaker, image_urls[0] if image_urls else None, [(i, url) for i, url in enumerate(audio_urls, 1)])
        metadata: Dict[str, Any] = {
            "format": output_format,
            "sample_rate": str(sample_rate),
            "speech_rate": int(speech_rate),
            "loudness_rate": int(loudness_rate),
            "pitch_rate": int(pitch_rate),
        }

        speaker_text = str(speaker or "").strip()
        if speaker_text:
            metadata["speaker"] = speaker_text
        if audio_urls:
            metadata["audio_urls"] = audio_urls[:MAX_DOUBAO_REFERENCE_AUDIOS]

        payload: Dict[str, Any] = {
            "model": DOUBAO_SEED_AUDIO_MODEL,
            "prompt": prompt,
            "metadata": metadata,
        }
        if image_urls:
            payload["images"] = image_urls[:1]
        return payload

    def _upload_references(self, kwargs, config, progress_cb):
        reference_image = kwargs.get("reference_image")
        reference_audios = self._connected_reference_audios(kwargs)
        speaker = str(kwargs.get("speaker") or "").strip()
        self._validate_reference_modes(speaker, reference_image, reference_audios)

        image_urls: List[str] = []
        audio_urls: List[str] = []
        total = (1 if reference_image is not None else 0) + len(reference_audios)
        if total == 0:
            progress_cb(1.0)
            return image_urls, audio_urls

        done = 0
        if reference_image is not None:
            image_url = upload_media(
                image_to_png_bytes(reference_image),
                "doubao_seed_audio_reference.png",
                "image/png",
                config,
                logger_prefix=self._log_prefix,
            )
            image_urls.append(image_url)
            done += 1
            progress_cb(done / total)

        for i, audio in reference_audios:
            audio_url = upload_media(
                audio_to_wav_bytes(audio),
                f"doubao_seed_audio_reference_{i}.wav",
                "audio/wav",
                config,
                logger_prefix=self._log_prefix,
            )
            audio_urls.append(audio_url)
            done += 1
            progress_cb(done / total)

        return image_urls, audio_urls

    def _make_error_result(self, error_msg: str, sample_rate: str = "24000") -> Dict:
        response_str = json.dumps({"error": error_msg}, ensure_ascii=False, indent=2)
        audio = make_silent_audio(int(sample_rate or 24000), 1.0)
        return {
            "ui": {"text": ["", "", response_str]},
            "result": (audio, "", "", "", response_str),
        }

    def execute(
        self,
        prompt: str,
        speaker: str,
        output_format: str,
        sample_rate: str,
        speech_rate: int,
        loudness_rate: int,
        pitch_rate: int,
        api_config=None,
        skip_error: bool = False,
        **kwargs,
    ):
        try:
            return self._execute_inner(
                prompt=prompt,
                speaker=speaker,
                output_format=output_format,
                sample_rate=sample_rate,
                speech_rate=speech_rate,
                loudness_rate=loudness_rate,
                pitch_rate=pitch_rate,
                api_config=api_config,
                **kwargs,
            )
        except Exception as e:
            if skip_error:
                err_msg = f"{self._log_prefix}: {e}"
                print(f"[{self._log_prefix}] skip_error=True, returning silence: {e}")
                return self._make_error_result(err_msg, sample_rate)
            raise

    def _execute_inner(
        self,
        prompt: str,
        speaker: str,
        output_format: str,
        sample_rate: str,
        speech_rate: int,
        loudness_rate: int,
        pitch_rate: int,
        api_config=None,
        **kwargs,
    ):
        prompt_text = str(prompt or "").strip()
        validation = self.VALIDATE_INPUTS(
            prompt=prompt_text,
            output_format=output_format,
            sample_rate=sample_rate,
            speech_rate=speech_rate,
            loudness_rate=loudness_rate,
            pitch_rate=pitch_rate,
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        config = get_config(api_config)
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)

        image_urls, audio_urls = self._upload_references(
            {**kwargs, "speaker": speaker},
            config,
            lambda frac: self._update_progress(pbar, frac * 15),
        )
        self._update_progress(pbar, 15)

        payload = self._build_payload(
            prompt_text,
            speaker,
            output_format,
            sample_rate,
            speech_rate,
            loudness_rate,
            pitch_rate,
            image_urls,
            audio_urls,
        )
        task_id = submit_audio_task(payload, config, logger_prefix=self._log_prefix)
        self._update_progress(pbar, 20)

        def on_progress(progress: int):
            self._update_progress(pbar, 20 + progress / 100.0 * 75)

        final_response = poll_audio_task(
            task_id,
            config,
            on_progress=on_progress,
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 95)

        audio_url = extract_audio_url(final_response)
        audio, audio_path = download_audio(
            audio_url,
            output_format=output_format,
            sample_rate=int(sample_rate),
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 100)

        response_str = json.dumps(final_response, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": [audio_url, audio_path, response_str]},
            "result": (audio, audio_url, audio_path, task_id, response_str),
        }


# ---------------------------------------------------------------------------
# Asynchronous speech and music
# ---------------------------------------------------------------------------

class _AsyncAudioGeneration:
    FORMAT = "wav"
    SAMPLE_RATE = 24000
    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("AUDIO", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("audio", "audio_url", "audio_path", "task_id", "response")

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            cls.payload(kwargs, strict)
            return True
        except SeedanceAPIError as error:
            return str(error)

    def attach_reference(self, body, kwargs, config):
        """Subclasses with local references upload only after validation and configuration."""

    def execute(self, skip_error=False, **kwargs):
        config = None
        prefix = self.PREFIX
        try:
            body = self.payload(kwargs, strict=True)
            config = get_config(kwargs.get("api_config"))
            self.attach_reference(body, kwargs, config)
            task = submit_audio_task(body, config, logger_prefix=prefix)
            pbar = _make_progress_bar(100)

            def progress(value):
                if pbar is not None:
                    pbar.update_absolute(int(value), 100)

            progress(20)
            final = poll_audio_task(task, config, logger_prefix=prefix,
                                    on_progress=lambda value: progress(20 + value * .75))
            url = extract_audio_url(final)
            audio, path = download_audio(url, output_format=self.FORMAT, sample_rate=self.SAMPLE_RATE, logger_prefix=prefix)
            progress(100)
            response = json.dumps(final, ensure_ascii=False, indent=2)
            return {"ui": {"text": [url, path, response]}, "result": (audio, url, path, task, response)}
        except Exception as error:
            if not skip_error:
                raise
            response = json.dumps({"error": llm.safe_error(error, config)}, ensure_ascii=False)
            return {"ui": {"text": [response]}, "result": (make_silent_audio(self.SAMPLE_RATE, 1.0), "", "", "", response)}


class Gemini25TTS(_AsyncAudioGeneration):
    PREFIX = "Gemini_2_5_TTS"
    payload = staticmethod(nov21_models.gemini_tts)

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "model": (nov21_models.GEMINI_TTS, {"default": nov21_models.GEMINI_TTS[1]}),
            "prompt": ("STRING", {"default": "", "multiline": True}),
            "voice": (nov21_models.GEMINI_VOICES, {"default": "Kore"}),
            "instructions": ("STRING", {"default": "", "multiline": True}),
        }, "optional": {"api_config": ("SEEDANCE_CONFIG",), "skip_error": ("BOOLEAN", {"default": False})}}


class StepAudio3TTS(_AsyncAudioGeneration):
    MODEL = "stepfun/stepaudio-3-tts"
    PREFIX = "StepAudio3_TTS"
    VOICES = ["lively-girl", "livelybreezy-female", "elegantgentle-female", "magnetic-voiced-male",
              "vibrant-youth", "soft-spoken-gentleman", "zixinnansheng"]

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "model": ([cls.MODEL], {"default": cls.MODEL}),
            "prompt": ("STRING", {"default": "", "multiline": True, "tooltip": "中文、英文或日文，最多 5000 字符"}),
            "voice": (cls.VOICES, {"default": cls.VOICES[0]}),
            "speed": ("FLOAT", {"default": 1.0, "min": 0.5, "max": 2.0, "step": 0.1}),
        }, "optional": {"api_config": ("SEEDANCE_CONFIG",), "skip_error": ("BOOLEAN", {"default": False})}}

    @classmethod
    def payload(cls, kwargs, strict=False):
        speed = kwargs.get("speed", 1.0)
        if type(speed) not in (float, int) or not 0.5 <= speed <= 2:
            raise SeedanceAPIError("Speed must be between 0.5 and 2")
        return {"model": nov21_models.choice(kwargs, "model", [cls.MODEL]),
                "prompt": nov21_models.text(kwargs, "prompt", 5000, required=strict),
                "metadata": {"voice": nov21_models.choice(kwargs, "voice", cls.VOICES), "speed": speed}}


class Lyria4(_AsyncAudioGeneration):
    MODEL = "zhenzhen/lyria-4"
    PREFIX = "Lyria_4"
    FORMAT = "mp3"
    SAMPLE_RATE = 48000
    MAX_BYTES = 10 * 1024 * 1024

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "model": ([cls.MODEL], {"default": cls.MODEL}),
            "prompt": ("STRING", {"default": "", "multiline": True,
                "tooltip": "最多 5000 字符，可描述曲风、乐器、节奏，写入歌词或指定纯音乐。"}),
        }, "optional": {
            "audio1": ("AUDIO", {"tooltip": "可选器乐参考，3–300 秒，不含歌声或说话声。与 audio_url 二选一。"}),
            "audio_url": ("STRING", {"default": "", "tooltip": "可选公开 HTTPS 器乐参考，MP3 / WAV，最多 10 MiB。"}),
            "api_config": ("SEEDANCE_CONFIG",),
            "skip_error": ("BOOLEAN", {"default": False}),
        }}

    @classmethod
    def payload(cls, kwargs, strict=False):
        body = {"model": nov21_models.choice(kwargs, "model", [cls.MODEL]),
                "prompt": nov21_models.text(kwargs, "prompt", 5000, required=strict).strip()}
        refs = h3_comfy.slots(kwargs, "audio", 1)
        url = nov21_models.text(kwargs, "audio_url").strip()
        if url:
            if refs:
                raise SeedanceAPIError("Use either audio1 or audio_url, not both")
            if not nov21_models.public_url(url, https=True):
                raise SeedanceAPIError("Lyria 4 requires a public HTTPS instrumental track URL")
            body["metadata"] = {"audio_urls": [url]}
        return body

    def attach_reference(self, body, kwargs, config):
        audio = kwargs.get("audio1")
        if audio is None:
            return
        wave = audio.get("waveform") if isinstance(audio, dict) else None
        rate = audio.get("sample_rate") if isinstance(audio, dict) else None
        if (not isinstance(wave, torch.Tensor) or wave.ndim != 3 or wave.shape[0] != 1
                or wave.shape[1] not in (1, 2) or type(rate) is not int or rate < 1
                or not 3 * rate <= wave.shape[-1] <= 300 * rate or not torch.isfinite(wave).all()):
            raise SeedanceAPIError("Lyria 4 requires one finite mono/stereo instrumental clip of 3–300 seconds")
        # Prefer lossless upload. Longer stereo clips may exceed the limit as PCM.
        data = audio_to_wav_bytes(audio) if wave.numel() * 2 < self.MAX_BYTES else None
        filename, mime = "instrumental.wav", "audio/wav"
        if data is None or len(data) > self.MAX_BYTES:
            data = audio_to_mp3_bytes(audio)
            filename, mime = "instrumental.mp3", "audio/mpeg"
        if not data or len(data) > self.MAX_BYTES:
            raise SeedanceAPIError("Encoded instrumental reference must be at most 10 MiB")
        url = upload_media(data, filename, mime, config, logger_prefix=self.PREFIX)
        if not nov21_models.public_url(url, https=True):
            raise SeedanceAPIError("Lyria 4 reference upload must return a public HTTPS URL")
        body["metadata"] = {"audio_urls": [url]}


class StepAudio3ASRMax:
    MODEL = "stepfun/stepaudio-3-asr-max"
    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("text", "response")

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"model": ([cls.MODEL], {"default": cls.MODEL}), "audio": ("AUDIO",)},
                "optional": {"api_config": ("SEEDANCE_CONFIG",), "skip_error": ("BOOLEAN", {"default": False})}}

    def execute(self, skip_error=False, **kwargs):
        config = None
        try:
            model = nov21_models.choice(kwargs, "model", [self.MODEL])
            wav = nov21_models.audio_bytes(kwargs.get("audio"))
            config = get_config(kwargs.get("api_config"))
            result = transcribe_audio(wav, "reference.wav", "audio/wav", model, "json", config, logger_prefix=model)
        except Exception as exc:
            if not skip_error:
                raise
            result = ("", json.dumps({"error": llm.safe_error(exc, config)}, ensure_ascii=False))
        return {"ui": {"text": list(result)}, "result": result}


class GMDecisionLatest:
    MODEL = "zhenzhen/gm-decision-latest"
    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("STRING", "STRING", "STRING")
    RETURN_NAMES = ("answers_json", "first_choice", "response")
    EXAMPLE = json.dumps({"team": {"type": "choice", "instructions": "Which team should handle this request?",
                                  "criteria": {"delivery": "Orders and shipping", "support": "Technical support"}}},
                         indent=2)

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "model": ([cls.MODEL], {"default": cls.MODEL}),
            "state": ("STRING", {"default": "", "multiline": True}),
            "questions": ("STRING", {"default": cls.EXAMPLE, "multiline": True, "dynamicPrompts": False}),
        }, "optional": {"api_config": ("SEEDANCE_CONFIG",), "skip_error": ("BOOLEAN", {"default": False})}}

    @classmethod
    def payload(cls, kwargs):
        return {"model": nov21_models.choice(kwargs, "model", [cls.MODEL]),
                "state": nov21_models.text(kwargs, "state", required=True).strip(),
                "questions": llm.decision_questions(kwargs.get("questions", cls.EXAMPLE))}

    @classmethod
    def VALIDATE_INPUTS(cls, **kwargs):
        try:
            if "questions" in kwargs:
                llm.decision_questions(kwargs["questions"])
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    def execute(self, skip_error=False, **kwargs):
        config = None
        try:
            body = self.payload(kwargs)
            config = get_config(kwargs.get("api_config"))
            data = llm.complete_decision(config, body)
            answers = data["answers"]
            first = answers[next(iter(body["questions"]))]["choice"]
            result = (json.dumps(answers, ensure_ascii=False), first, json.dumps(data, ensure_ascii=False))
        except Exception as exc:
            if not skip_error:
                raise
            result = ("", "", json.dumps({"error": llm.safe_error(exc, config)}, ensure_ascii=False))
        return {"ui": {"text": [result[0] or result[2]]}, "result": result}


class SeedanceEmbeddings:
    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("STRING", "INT", "INT", "STRING", "STRING")
    RETURN_NAMES = ("vectors_json", "dimensions", "count", "model", "summary")

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "model": (dec24.EMBEDDINGS, {"default": dec24.EMBEDDINGS[0]}),
            "input_mode": (dec24.INPUT_MODES, {"default": "text", "tooltip":
                "text：整段文本；lines：每个非空行一条；json：字符串数组。向量按输入顺序返回。"}),
            "text": ("STRING", {"default": "", "multiline": True, "dynamicPrompts": False}),
        }, "optional": {"api_config": ("SEEDANCE_CONFIG",), "skip_error": ("BOOLEAN", {"default": False})}}

    def execute(self, skip_error=False, **kwargs):
        config = None
        try:
            body = dec24.embedding_request(kwargs)
            count = 1 if isinstance(body["input"], str) else len(body["input"])
            config = get_config(kwargs.get("api_config"))
            data = llm.post_json(config, "/v1/embeddings", body, "Embeddings")
            vectors = dec24.ordered_vectors(data, count)
            dimensions = len(vectors[0])
            summary = f"{body['model']} · {count} × {dimensions}"
            result = (json.dumps(vectors, separators=(",", ":")), dimensions, count, body["model"], summary)
        except Exception as exc:
            if not skip_error:
                raise
            result = ("[]", 0, 0, "", llm.safe_error(exc, config))
        return {"ui": {"text": [result[-1]]}, "result": result}


class SubQSnap:
    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("answers_json", "response")

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "model": ([dec24.SNAP], {"default": dec24.SNAP}),
            "state": ("STRING", {"default": "", "multiline": True}),
            "questions": ("STRING", {"default": GMDecisionLatest.EXAMPLE, "multiline": True,
                                     "dynamicPrompts": False, "tooltip": "JSON：choice 单选、noul 是非、score 评分"}),
        }, "optional": {
            **{f"image{i}": ("IMAGE",) for i in range(1, 17)},
            "api_config": ("SEEDANCE_CONFIG",), "skip_error": ("BOOLEAN", {"default": False}),
        }}

    @classmethod
    def VALIDATE_INPUTS(cls, **kwargs):
        try:
            if "questions" in kwargs:
                dec24.snap_questions(kwargs["questions"])
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    def execute(self, skip_error=False, **kwargs):
        config = None
        try:
            body = dec24.snap_request(kwargs, GMDecisionLatest.EXAMPLE)
            config = get_config(kwargs.get("api_config"))
            data = llm.post_json(config, "/v1/decisions", body, "SubQ Snap")
            answers = data.get("answers") if isinstance(data, dict) else None
            if not isinstance(answers, dict) or any(answers.get(k) is None for k in body["questions"]):
                raise SeedanceAPIError("SubQ response is missing answers")
            result = (json.dumps(answers, ensure_ascii=False), json.dumps(data, ensure_ascii=False))
        except Exception as exc:
            if not skip_error:
                raise
            result = ("", json.dumps({"error": llm.safe_error(exc, config)}, ensure_ascii=False))
        return {"ui": {"text": [result[0] or result[1]]}, "result": result}


class _SpeechTranscription:
    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("text", "response")

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "model": (cls.MODELS, {"default": cls.MODELS[0]}),
            "audio": ("AUDIO",),
            "response_format": (dec24.TRANSCRIPT_FORMATS, {"default": "json", "tooltip": cls.TIMESTAMPS}),
            "language": ("STRING", {"default": "", "tooltip": "留空自动识别，可输入语言代码，例如 zh。"}),
        }, "optional": {"api_config": ("SEEDANCE_CONFIG",), "skip_error": ("BOOLEAN", {"default": False})}}

    def execute(self, skip_error=False, **kwargs):
        config = None
        try:
            model, fmt, fields = dec24.transcript_fields(kwargs, self.MODELS)
            audio = nov21_models.audio_bytes(kwargs.get("audio"))
            config = get_config(kwargs.get("api_config"))
            result = transcribe_audio(audio, "reference.wav", "audio/wav", model, fmt, config,
                                      logger_prefix=model, extra_form=fields)
        except Exception as exc:
            if not skip_error:
                raise
            result = ("", json.dumps({"error": llm.safe_error(exc, config)}, ensure_ascii=False))
        return {"ui": {"text": list(result)}, "result": result}


class InworldSTT(_SpeechTranscription):
    MODELS = dec24.INWORLD_STT
    TIMESTAMPS = "verbose_json 在 response 的 words 中返回逐词时间戳。"


class VoxtralTranscribe(_SpeechTranscription):
    MODELS = dec24.VOXTRAL_STT
    TIMESTAMPS = "verbose_json 在 response 中返回逐句时间戳。"


class _CatalogSpeech(_AsyncAudioGeneration):
    @classmethod
    def INPUT_TYPES(cls):
        voices = [f"{key} | {label}" for key, label in dec24.VOICES[cls.CATALOG].items()]
        required = {
            "model": (cls.MODELS, {"default": cls.MODELS[0]}),
            "prompt": ("STRING", {"default": "", "multiline": True, "dynamicPrompts": False, "tooltip": cls.HINT}),
            "voice": (voices, {"default": voices[0]}),
        }
        if cls.CATALOG == "inworld":
            required.update(speed=("FLOAT", {"default": 1.0, "min": 0.5, "max": 1.5, "step": .05}),
                            instructions=("STRING", {"default": "", "multiline": True, "tooltip":
                                "仅标准版，最多 1000 个字符。切换到 Flash 后不发送此项。"}))
        return {"required": required,
                "optional": {"api_config": ("SEEDANCE_CONFIG",), "skip_error": ("BOOLEAN", {"default": False})}}

    @classmethod
    def payload(cls, kwargs, strict=False):
        return dec24.speech_request(kwargs, cls.MODELS, strict)


class InworldTTS(_CatalogSpeech):
    PREFIX = "Inworld_TTS"
    CATALOG = "inworld"
    MODELS = dec24.INWORLD
    HINT = "最多 4000 字符。标准版支持语气提示；Flash 不支持指令或方括号语气提示。"


class VoxtralTTS(_CatalogSpeech):
    PREFIX = "Voxtral_TTS"
    CATALOG = "voxtral"
    MODELS = dec24.VOXTRAL
    HINT = "最多 5000 字符，可写 [emotion=happy]、[pace=slow]、[pause]。"


class QwenAudio31TTS:
    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("AUDIO", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("audio", "audio_url", "audio_path", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        spec = qwen_audio31
        default = "api_default"
        return {"required": {
            "model": (spec.MODELS, {"default": spec.FLASH}),
            "prompt": ("STRING", {"default": "", "multiline": True,
                "tooltip": "Text to speak, or a scene description for Next. Next can cite @voice1 through @voice3."}),
            "voice": ([default, *spec.VOICES[spec.FLASH], *spec.VOICES[spec.PLUS]],
                {"default": default, "seedance_voice_profiles": spec.VOICES}),
            "instruction": ("STRING", {"default": "", "multiline": True}),
            "language_hint": ([default, *spec.LANGUAGES[spec.PLUS]], {"default": default}),
            "rate": ("FLOAT", {"default": 1.0, "min": 0.5, "max": 2.0, "step": .05}),
            "pitch": ("FLOAT", {"default": 1.0, "min": 0.5, "max": 2.0, "step": .05}),
            "volume": ("INT", {"default": 50, "min": 0, "max": 100}),
            "output_format": ([default, *spec.SYSTEM_FORMATS], {"default": default}),
            "sample_rate": ([default, *spec.SYSTEM_RATES], {"default": default}),
            "channels": (["1", "2"], {"default": "2"}),
            "enable_ssml": ("BOOLEAN", {"default": False}),
            "enable_cbr": ("BOOLEAN", {"default": False}),
            "enable_aigc_tag": ("BOOLEAN", {"default": False}),
            "seed": ("INT", {"default": -1, "min": -1, "max": 2147483647,
                "tooltip": "-1 uses the upstream default (Flash/Plus: 0; Next: 42). Flash/Plus accept 0-65535."}),
        }, "optional": {
            **{f"audio{i}": ("AUDIO",) for i in range(1, 4)},
            "audio_urls": ("STRING", {"default": "", "multiline": True,
                "tooltip": "Next only: public WAV/MP3/OGG URLs, one per line, after connected local references."}),
            "api_config": ("SEEDANCE_CONFIG",),
            "skip_error": ("BOOLEAN", {"default": False}),
        }}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            qwen_audio31.payload(kwargs, strict=strict)
            return True
        except (SeedanceAPIError, ValueError) as error:
            return str(error)

    def execute(self, skip_error=False, **kwargs):
        prefix = "Qwen_Audio_3_1_TTS"
        config = None
        try:
            qwen_audio31.payload(kwargs)
            encoded = qwen_audio31.encode_references(kwargs)
            config = get_config(kwargs.get("api_config"))
            pbar = _make_progress_bar(100)

            def progress(value):
                if pbar is not None:
                    pbar.update_absolute(int(value), 100)

            urls = []
            for index, data in encoded:
                urls.append(upload_media(data, f"voice_{index}.wav", "audio/wav", config, logger_prefix=prefix))
                progress(15 * len(urls) / len(encoded))
            body = qwen_audio31.payload(kwargs, uploaded=urls)
            task = submit_audio_task(body, config, logger_prefix=prefix)
            progress(20)
            final = poll_audio_task(task, config, logger_prefix=prefix,
                                    on_progress=lambda value: progress(20 + value * .75))
            url = extract_audio_url(final)
            metadata = body["metadata"]
            output_format = "ogg_opus" if metadata["format"] == "opus" else metadata["format"]
            audio, path = download_audio(url, output_format=output_format,
                sample_rate=int(metadata["sample_rate"]), pcm_channels=int(metadata.get("channels", "1")),
                logger_prefix=prefix)
            progress(100)
            response = json.dumps(final, ensure_ascii=False, indent=2)
            return {"ui": {"text": [url, path, response]}, "result": (audio, url, path, task, response)}
        except Exception as error:
            if not skip_error:
                raise
            response = json.dumps({"error": llm.safe_error(error, config)}, ensure_ascii=False)
            return {"ui": {"text": [response]}, "result": (make_silent_audio(24000, 1.0), "", "", "", response)}


class Qwen3TTS:
    """Qwen3 Flash and Instruct Flash text-to-speech."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("AUDIO", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("audio", "audio_url", "audio_path", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": (QWEN3_TTS_MODELS, {
                    "default": QWEN3_TTS_FLASH_MODEL,
                    "tooltip": "Flash reads text directly; Instruct Flash also accepts delivery instructions. | Flash 直接朗读，Instruct Flash 可接受表达指令。",
                }),
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": "Text to synthesize. | 需要合成的文本。",
                }),
                "voice": ("STRING", {
                    "default": "Cherry",
                    "tooltip": "Qwen3 TTS system or custom voice ID. | Qwen3 TTS 系统音色或自定义音色 ID。",
                }),
                "language_type": (QWEN3_TTS_LANGUAGE_TYPES, {
                    "default": "Chinese",
                    "tooltip": "Language matching the input text. | 与输入文本匹配的语言。",
                }),
                "instructions": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": "Instruct Flash only: natural-language speaking style, in Chinese or English. | 仅 Instruct Flash：中文或英文表达风格指令。",
                }),
                "optimize_instructions": ("BOOLEAN", {
                    "default": True,
                    "tooltip": "Instruct Flash only: refine non-empty instructions upstream. | 仅 Instruct Flash：优化非空表达指令。",
                }),
            },
            "optional": {
                "api_config": ("SEEDANCE_CONFIG", {
                    "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
                }),
                "skip_error": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "On failure return one second of silence instead of stopping the workflow. | 失败时输出 1 秒静音。",
                }),
            },
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls, model=None, prompt=None, voice=None, language_type=None, strict=False, **kwargs
    ):
        if model not in (None, *QWEN3_TTS_MODELS):
            return f"unsupported Qwen3 TTS model: {model}"
        prompt_text = str(prompt or "").strip()
        if strict and not prompt_text:
            return "prompt is required for Qwen3 TTS | Qwen3 TTS 必须填写合成文本"
        if strict and not str(voice or "").strip():
            return "voice is required for Qwen3 TTS | Qwen3 TTS 必须填写音色"
        if language_type not in (None, *QWEN3_TTS_LANGUAGE_TYPES):
            return f"unsupported Qwen3 TTS language_type: {language_type}"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Qwen3_TTS"

    def _update_progress(self, pbar, value: float):
        if pbar is not None:
            try:
                pbar.update_absolute(int(value), 100)
            except Exception:
                pass

    def _build_payload(
        self,
        model: str,
        prompt: str,
        voice: str,
        language_type: str,
        instructions: str,
        optimize_instructions: bool,
    ) -> Dict[str, Any]:
        metadata: Dict[str, Any] = {
            "voice": str(voice).strip(),
            "language_type": language_type,
        }
        instruction_text = str(instructions or "").strip()
        if model == QWEN3_TTS_INSTRUCT_FLASH_MODEL and instruction_text:
            metadata["instructions"] = instruction_text
            metadata["optimize_instructions"] = bool(optimize_instructions)
        return {"model": model, "prompt": prompt, "metadata": metadata}

    def _make_error_result(self, error_msg: str) -> Dict[str, Any]:
        response_str = json.dumps({"error": error_msg}, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": ["", "", response_str]},
            "result": (make_silent_audio(24000, 1.0), "", "", "", response_str),
        }

    def execute(
        self,
        model: str,
        prompt: str,
        voice: str,
        language_type: str,
        instructions: str,
        optimize_instructions: bool,
        api_config=None,
        skip_error: bool = False,
    ):
        try:
            return self._execute_inner(
                model, prompt, voice, language_type, instructions,
                optimize_instructions, api_config
            )
        except Exception as error:
            if skip_error:
                return self._make_error_result(
                    f"{self._log_prefix}: {type(error).__name__}: {error}"
                )
            raise

    def _execute_inner(
        self,
        model: str,
        prompt: str,
        voice: str,
        language_type: str,
        instructions: str,
        optimize_instructions: bool,
        api_config=None,
    ):
        prompt_text = str(prompt or "").strip()
        validation = self.VALIDATE_INPUTS(
            model=model,
            prompt=prompt_text,
            voice=voice,
            language_type=language_type,
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)
        config = get_config(api_config)
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)
        task_id = submit_audio_task(
            self._build_payload(
                model, prompt_text, voice, language_type,
                instructions, optimize_instructions
            ),
            config,
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 20)
        final_response = poll_audio_task(
            task_id,
            config,
            on_progress=lambda progress: self._update_progress(
                pbar, 20 + progress / 100.0 * 75
            ),
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 95)
        audio_url = extract_audio_url(final_response)
        audio, audio_path = download_audio(
            audio_url,
            output_format="wav",
            sample_rate=24000,
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 100)
        response_str = json.dumps(final_response, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": [audio_url, audio_path, response_str]},
            "result": (audio, audio_url, audio_path, task_id, response_str),
        }


# ---------------------------------------------------------------------------
# MiniMax music, speech, and voice cloning
# ---------------------------------------------------------------------------

class MinimaxAudio:
    """MiniMax 2.6 music, 2.8 speech, and voice cloning in one node."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("AUDIO", "STRING", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("audio", "audio_url", "audio_path", "result_text", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": (MINIMAX_AUDIO_MODELS, {
                    "default": MINIMAX_SPEECH_TURBO_MODEL,
                    "tooltip": "Choose music, HD/Turbo speech, or voice cloning. | 选择音乐、HD/Turbo 语音或声音克隆。",
                }),
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": "Music style, speech text, or clone preview text according to the selected model. | 按模型填写音乐风格、朗读文本或克隆试听文本。",
                }),
                "lyrics": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": "Music only: lyrics with optional structure tags. | 仅音乐：歌词，可包含结构标签。",
                }),
                "is_instrumental": ("BOOLEAN", {
                    "default": True,
                    "tooltip": "Music only: generate without vocals; lyrics are then omitted. | 仅音乐：生成纯音乐，此时不提交歌词。",
                }),
                "lyrics_optimizer": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "Music only: generate lyrics from the prompt when lyrics are empty. | 仅音乐：歌词为空时根据提示词生成歌词。",
                }),
                "voice_id": ("STRING", {
                    "default": "Wise_Woman",
                    "tooltip": "Speech only: MiniMax system or cloned voice ID. | 仅语音：MiniMax 系统或克隆音色 ID。",
                }),
                "speed": ("FLOAT", {
                    "default": 1.0, "min": 0.5, "max": 2.0, "step": 0.05,
                    "tooltip": "Speech only: playback speed. | 仅语音：语速。",
                }),
                "volume": ("FLOAT", {
                    "default": 1.0, "min": 0.1, "max": 10.0, "step": 0.1,
                    "tooltip": "Speech only: volume. | 仅语音：音量。",
                }),
                "pitch": ("INT", {
                    "default": 0, "min": -12, "max": 12, "step": 1,
                    "tooltip": "Speech only: pitch adjustment. | 仅语音：音高调整。",
                }),
                "language_boost": (MINIMAX_LANGUAGE_BOOSTS, {
                    "default": "auto",
                    "tooltip": "Speech only: language recognition enhancement. | 仅语音：语言识别增强。",
                }),
                "output_format": (MINIMAX_AUDIO_FORMATS, {
                    "default": "mp3",
                    "tooltip": "Music/speech output format. | 音乐或语音输出格式。",
                }),
                "sample_rate": (MINIMAX_SAMPLE_RATES, {
                    "default": "32000",
                    "tooltip": "Music/speech output sample rate. | 音乐或语音输出采样率。",
                }),
                "bitrate": (MINIMAX_BITRATES, {
                    "default": "128000",
                    "tooltip": "Music/speech output bitrate. | 音乐或语音输出码率。",
                }),
                "channel": (["1", "2"], {
                    "default": "1",
                    "tooltip": "Speech only: mono or stereo. | 仅语音：单声道或双声道。",
                }),
                "custom_voice_id": ("STRING", {
                    "default": "SeedanceVoice01",
                    "tooltip": "Voice Clone only: unique ID, 8-256 characters, starting with a letter. | 仅声音克隆：唯一 ID，8-256 字符且以字母开头。",
                }),
                "clone_target_model": (MINIMAX_SPEECH_MODELS, {
                    "default": MINIMAX_SPEECH_HD_MODEL,
                    "tooltip": "Voice Clone only: target speech model. | 仅声音克隆：目标语音模型。",
                }),
                "need_noise_reduction": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "Voice Clone only: reduce reference noise. | 仅声音克隆：降低参考音频噪声。",
                }),
                "need_volume_normalization": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "Voice Clone only: normalize reference volume. | 仅声音克隆：归一化参考音量。",
                }),
            },
            "optional": {
                "reference_audio": ("AUDIO", {
                    "tooltip": "Voice Clone only: one 10-second to 5-minute reference audio. | 仅声音克隆：一段 10 秒到 5 分钟的参考音频。",
                }),
                "api_config": ("SEEDANCE_CONFIG", {
                    "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
                }),
                "skip_error": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "On failure return one second of silence instead of stopping the workflow. | 失败时输出 1 秒静音。",
                }),
            },
        }

    @staticmethod
    def _valid_custom_voice_id(value: Any) -> bool:
        text = str(value or "").strip()
        return (
            8 <= len(text) <= 256
            and text[0].isalpha()
            and text[-1] not in "-_"
            and all(char.isalnum() or char in "-_" for char in text)
        )

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        model=None,
        prompt=None,
        lyrics=None,
        is_instrumental=None,
        lyrics_optimizer=None,
        voice_id=None,
        speed=None,
        volume=None,
        pitch=None,
        output_format=None,
        sample_rate=None,
        bitrate=None,
        channel=None,
        custom_voice_id=None,
        clone_target_model=None,
        reference_audio=None,
        strict=False,
        **kwargs,
    ):
        if model not in (None, *MINIMAX_AUDIO_MODELS):
            return f"unsupported MiniMax audio model: {model}"
        prompt_text = str(prompt or "").strip()
        if strict and not prompt_text:
            return "prompt is required for MiniMax audio | MiniMax 音频必须填写提示词或朗读文本"
        if output_format not in (None, *MINIMAX_AUDIO_FORMATS):
            return f"unsupported MiniMax output_format: {output_format}"
        if str(sample_rate) not in ("None", *MINIMAX_SAMPLE_RATES):
            return f"unsupported MiniMax sample_rate: {sample_rate}"
        if str(bitrate) not in ("None", *MINIMAX_BITRATES):
            return f"unsupported MiniMax bitrate: {bitrate}"
        if str(channel) not in ("None", "1", "2"):
            return "MiniMax channel must be 1 or 2"
        if speed is not None and not 0.5 <= float(speed) <= 2.0:
            return "MiniMax speed must be between 0.5 and 2.0"
        if volume is not None and not 0 < float(volume) <= 10:
            return "MiniMax volume must be greater than 0 and at most 10"
        if pitch is not None and not -12 <= int(pitch) <= 12:
            return "MiniMax pitch must be between -12 and 12"
        if strict and model == MINIMAX_MUSIC_MODEL:
            if not bool(is_instrumental) and not str(lyrics or "").strip() and not bool(lyrics_optimizer):
                return "MiniMax Music requires lyrics, lyrics_optimizer, or instrumental mode | 音乐必须填写歌词、启用歌词生成或选择纯音乐"
        if strict and model in MINIMAX_SPEECH_MODELS and not str(voice_id or "").strip():
            return "voice_id is required for MiniMax speech | MiniMax 语音必须填写 voice_id"
        if model == MINIMAX_VOICE_CLONE_MODEL:
            if strict and reference_audio is None:
                return "reference_audio is required for MiniMax Voice Clone | MiniMax 声音克隆必须连接参考音频"
            if strict and not cls._valid_custom_voice_id(custom_voice_id):
                return "custom_voice_id must be 8-256 letters/digits/-/_, start with a letter, and not end with -/_ | custom_voice_id 格式不正确"
            if clone_target_model not in (None, *MINIMAX_SPEECH_MODELS):
                return f"unsupported clone target model: {clone_target_model}"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Minimax_audio"

    def _update_progress(self, pbar, value: float):
        if pbar is not None:
            try:
                pbar.update_absolute(int(value), 100)
            except Exception:
                pass

    def _build_payload(self, kwargs: Dict[str, Any], audio_url: str = "") -> Dict[str, Any]:
        model = kwargs["model"]
        metadata: Dict[str, Any]
        if model == MINIMAX_MUSIC_MODEL:
            instrumental = bool(kwargs["is_instrumental"])
            metadata = {
                "is_instrumental": instrumental,
                "lyrics_optimizer": bool(kwargs["lyrics_optimizer"]),
                "format": kwargs["output_format"],
                "sample_rate": str(kwargs["sample_rate"]),
                "bitrate": str(kwargs["bitrate"]),
            }
            lyrics_text = str(kwargs.get("lyrics") or "").strip()
            if not instrumental and lyrics_text:
                metadata["lyrics"] = lyrics_text
        elif model in MINIMAX_SPEECH_MODELS:
            metadata = {
                "voice_id": str(kwargs["voice_id"]).strip(),
                "speed": float(kwargs["speed"]),
                "vol": float(kwargs["volume"]),
                "pitch": int(kwargs["pitch"]),
                "language_boost": kwargs["language_boost"],
                "format": kwargs["output_format"],
                "sample_rate": str(kwargs["sample_rate"]),
                "bitrate": str(kwargs["bitrate"]),
                "channel": int(kwargs["channel"]),
            }
        else:
            metadata = {
                "audio_url": audio_url,
                "custom_voice_id": str(kwargs["custom_voice_id"]).strip(),
                "model": kwargs["clone_target_model"],
                "need_noise_reduction": bool(kwargs["need_noise_reduction"]),
                "need_volume_normalization": bool(kwargs["need_volume_normalization"]),
            }
        return {
            "model": model,
            "prompt": str(kwargs["prompt"]).strip(),
            "metadata": metadata,
        }

    @staticmethod
    def _result_text(final_response: Dict[str, Any], fallback: str = "") -> str:
        candidates: List[Any] = [final_response]
        while candidates:
            value = candidates.pop(0)
            if isinstance(value, dict):
                for key in ("voice_id", "custom_voice_id", "result_text", "text"):
                    if value.get(key):
                        return str(value[key])
                candidates.extend(value.values())
            elif isinstance(value, list):
                candidates.extend(value)
        return fallback

    def _make_error_result(self, error_msg: str, sample_rate: str) -> Dict[str, Any]:
        response_str = json.dumps({"error": error_msg}, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": ["", "", "", response_str]},
            "result": (
                make_silent_audio(int(sample_rate or 32000), 1.0),
                "", "", "", "", response_str,
            ),
        }

    def execute(self, api_config=None, skip_error: bool = False, **kwargs):
        try:
            return self._execute_inner(api_config=api_config, **kwargs)
        except Exception as error:
            if skip_error:
                return self._make_error_result(
                    f"{self._log_prefix}: {type(error).__name__}: {error}",
                    str(kwargs.get("sample_rate") or "32000"),
                )
            raise

    def _execute_inner(self, api_config=None, **kwargs):
        validation = self.VALIDATE_INPUTS(strict=True, **kwargs)
        if validation is not True:
            raise SeedanceAPIError(validation)
        config = get_config(api_config)
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)

        audio_url = ""
        if kwargs["model"] == MINIMAX_VOICE_CLONE_MODEL:
            audio_url = upload_media(
                audio_to_wav_bytes(kwargs["reference_audio"]),
                "minimax_voice_clone_reference.wav",
                "audio/wav",
                config,
                logger_prefix=self._log_prefix,
            )
        self._update_progress(pbar, 15)
        task_id = submit_audio_task(
            self._build_payload(kwargs, audio_url),
            config,
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 20)
        final_response = poll_audio_task(
            task_id,
            config,
            on_progress=lambda progress: self._update_progress(
                pbar, 20 + progress / 100.0 * 75
            ),
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 95)

        result_text = self._result_text(
            final_response,
            str(kwargs.get("custom_voice_id") or "").strip()
            if kwargs["model"] == MINIMAX_VOICE_CLONE_MODEL else "",
        )
        try:
            result_audio_url = extract_audio_url(final_response)
        except SeedanceAPIError:
            if kwargs["model"] != MINIMAX_VOICE_CLONE_MODEL:
                raise
            result_audio_url = ""

        if result_audio_url:
            audio, audio_path = download_audio(
                result_audio_url,
                output_format=kwargs["output_format"],
                sample_rate=int(kwargs["sample_rate"]),
                logger_prefix=self._log_prefix,
            )
        else:
            audio = make_silent_audio(int(kwargs["sample_rate"]), 1.0)
            audio_path = ""
        self._update_progress(pbar, 100)
        response_str = json.dumps(final_response, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": [result_audio_url, audio_path, result_text, response_str]},
            "result": (
                audio, result_audio_url, audio_path, result_text, task_id, response_str
            ),
        }


# ---------------------------------------------------------------------------
# Mureka BGM generation
# ---------------------------------------------------------------------------

class MurekaBGM:
    """Mureka v8/v9 BGM generation with ordered multi-audio output."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("AUDIO", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("audios", "audio_urls", "audio_paths", "task_id", "response")
    OUTPUT_IS_LIST = (True, False, False, False, False)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": (MUREKA_BGM_MODELS, {
                    "default": MUREKA_BGM_MODELS[0],
                    "tooltip": "Mureka v8 or v9 background-music model. | Mureka v8 或 v9 背景音乐模型。",
                }),
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": "Music description; use either prompt or instrumental_id. | 音乐描述，与 instrumental_id 二选一。",
                }),
                "instrumental_id": ("STRING", {
                    "default": "",
                    "tooltip": "Existing Mureka instrumental ID; use either this or prompt. | 已有 Mureka 伴奏 ID，与 prompt 二选一。",
                }),
                "n": ("INT", {
                    "default": 1, "min": 1, "max": 3, "step": 1,
                    "tooltip": "Number of ordered BGM results, 1 to 3. | 有序背景音乐结果数量，1 到 3。",
                }),
            },
            "optional": {
                "api_config": ("SEEDANCE_CONFIG", {
                    "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
                }),
                "skip_error": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "On failure return one second of silence instead of stopping the workflow. | 失败时输出 1 秒静音。",
                }),
            },
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls, model=None, prompt=None, instrumental_id=None, n=None, strict=False, **kwargs
    ):
        if model not in (None, *MUREKA_BGM_MODELS):
            return f"unsupported Mureka BGM model: {model}"
        if n is not None and not 1 <= int(n) <= 3:
            return "Mureka n must be between 1 and 3"
        has_prompt = bool(str(prompt or "").strip())
        has_id = bool(str(instrumental_id or "").strip())
        if strict and has_prompt == has_id:
            return "provide exactly one of prompt or instrumental_id | prompt 与 instrumental_id 必须且只能填写一个"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Mureka_BGM"

    def _update_progress(self, pbar, value: float):
        if pbar is not None:
            try:
                pbar.update_absolute(int(value), 100)
            except Exception:
                pass

    def _build_payload(
        self, model: str, prompt: str, instrumental_id: str, n: int
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "model": model,
            "metadata": {"n": int(n), "stream": False},
        }
        prompt_text = str(prompt or "").strip()
        if prompt_text:
            payload["prompt"] = prompt_text
        else:
            payload["metadata"]["instrumental_id"] = str(instrumental_id).strip()
        return payload

    def _make_error_result(self, error_msg: str) -> Dict[str, Any]:
        response_str = json.dumps({"error": error_msg}, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": ["[]", "[]", response_str]},
            "result": ([make_silent_audio(44100, 1.0)], "[]", "[]", "", response_str),
        }

    def execute(
        self,
        model: str,
        prompt: str,
        instrumental_id: str,
        n: int,
        api_config=None,
        skip_error: bool = False,
    ):
        try:
            return self._execute_inner(
                model, prompt, instrumental_id, n, api_config
            )
        except Exception as error:
            if skip_error:
                return self._make_error_result(
                    f"{self._log_prefix}: {type(error).__name__}: {error}"
                )
            raise

    def _execute_inner(
        self,
        model: str,
        prompt: str,
        instrumental_id: str,
        n: int,
        api_config=None,
    ):
        validation = self.VALIDATE_INPUTS(
            model=model,
            prompt=prompt,
            instrumental_id=instrumental_id,
            n=n,
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)
        config = get_config(api_config)
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)
        task_id = submit_audio_task(
            self._build_payload(model, prompt, instrumental_id, n),
            config,
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 20)
        final_response = poll_audio_task(
            task_id,
            config,
            on_progress=lambda progress: self._update_progress(
                pbar, 20 + progress / 100.0 * 75
            ),
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 95)

        audio_urls = extract_audio_urls(final_response)
        audios: List[Any] = []
        audio_paths: List[str] = []
        for index, audio_url in enumerate(audio_urls, start=1):
            audio, audio_path = download_audio(
                audio_url,
                output_format="mp3",
                sample_rate=44100,
                logger_prefix=self._log_prefix,
            )
            audios.append(audio)
            audio_paths.append(audio_path)
            self._update_progress(pbar, 95 + index / len(audio_urls) * 5)

        urls_str = json.dumps(audio_urls, ensure_ascii=False)
        paths_str = json.dumps(audio_paths, ensure_ascii=False)
        response_str = json.dumps(final_response, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": [urls_str, paths_str, response_str]},
            "result": (audios, urls_str, paths_str, task_id, response_str),
        }


# ---------------------------------------------------------------------------
# Whisper transcription
# ---------------------------------------------------------------------------

class WhisperTranscription:
    """Synchronous whisper-1 speech transcription via /v1/audio/transcriptions."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("text", "response")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "audio": ("AUDIO", {
                    "tooltip": "Input audio to transcribe; converted to wav before upload. | 需要转写的音频，会先转换为 wav 再上传。",
                }),
                "model": ([WHISPER_TRANSCRIPTION_MODEL], {
                    "default": WHISPER_TRANSCRIPTION_MODEL,
                    "tooltip": "Whisper transcription model. | Whisper 语音转写模型。",
                }),
                "response_format": (WHISPER_RESPONSE_FORMATS, {
                    "default": "json",
                    "tooltip": "API response format: json, verbose_json, srt, text, or vtt. | API 返回格式。",
                }),
            },
            "optional": {
                "api_config": ("SEEDANCE_CONFIG", {
                    "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used.",
                }),
                "skip_error": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "On failure return an empty transcript and JSON error instead of stopping the workflow. | 失败时返回空文本和错误 JSON。",
                }),
            },
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        audio=None,
        model=None,
        response_format=None,
        strict=False,
        **kwargs,
    ):
        if model not in (None, WHISPER_TRANSCRIPTION_MODEL):
            return f"unsupported Whisper model: {model}"
        if response_format not in (None, *WHISPER_RESPONSE_FORMATS):
            return f"unsupported response_format: {response_format}"
        if strict and audio is None:
            return "audio is required for Whisper transcription | Whisper 转写必须连接音频"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Whisper_transcription"

    def _update_progress(self, pbar, value: float):
        if pbar is not None:
            try:
                pbar.update_absolute(int(value), 100)
            except Exception:
                pass

    def _make_error_result(self, error_msg: str) -> Dict:
        response_str = json.dumps({"error": error_msg}, ensure_ascii=False, indent=2)
        return {
            "ui": {"text": ["", response_str]},
            "result": ("", response_str),
        }

    def execute(
        self,
        audio,
        model: str,
        response_format: str,
        api_config=None,
        skip_error: bool = False,
    ):
        try:
            return self._execute_inner(
                audio=audio,
                model=model,
                response_format=response_format,
                api_config=api_config,
            )
        except Exception as e:
            if skip_error:
                err_msg = f"{self._log_prefix}: {e}"
                print(f"[{self._log_prefix}] skip_error=True, returning empty transcript: {e}")
                return self._make_error_result(err_msg)
            raise

    def _execute_inner(
        self,
        audio,
        model: str,
        response_format: str,
        api_config=None,
    ):
        validation = self.VALIDATE_INPUTS(
            audio=audio,
            model=model,
            response_format=response_format,
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        config = get_config(api_config)
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)

        wav_bytes = audio_to_wav_bytes(audio)
        self._update_progress(pbar, 20)

        text, response_str = transcribe_audio(
            wav_bytes,
            "whisper_input.wav",
            "audio/wav",
            model,
            response_format,
            config,
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 100)

        return {
            "ui": {"text": [text, response_str]},
            "result": (text, response_str),
        }


# ---------------------------------------------------------------------------
# Suno music generation and processing
# ---------------------------------------------------------------------------

class SunoMusic:
    """All documented Suno music actions through the dedicated /v1/music API."""

    SEEDANCE_EXPLICIT_CACHE_ONLY_SEED = True

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = (
        "AUDIO",
        "AUDIO",
        "VIDEO",
        "STRING",
        "STRING",
        "STRING",
        "STRING",
        "STRING",
        "STRING",
        "STRING",
        "STRING",
    )
    RETURN_NAMES = (
        "audio1",
        "audio2",
        "video",
        "text",
        "primary_url",
        "result_urls",
        "primary_path",
        "result_paths",
        "task_id",
        "response",
        "model_id",
    )

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {}
        for i in range(1, MAX_SUNO_INSPO_AUDIOS + 1):
            optional[f"audio{i}"] = (
                "AUDIO",
                {
                    "tooltip": (
                        f"Local audio reference {i}; used by upload, create-model, "
                        f"upload-cover, upload-extend, create-voice, or inspo. | "
                        f"本地音频素材 {i}；可用于导入、模型创建、翻唱、续写、"
                        f"音色或参考生成。"
                    )
                },
            )
            optional[f"audio_url{i}"] = (
                "STRING",
                {
                    "default": "",
                    "tooltip": (
                        f"Public audio URL {i}; do not fill together with audio{i}. | "
                        f"公网音频 URL {i}，不能与同槽本地音频同时使用。"
                    ),
                },
            )
        optional["api_config"] = (
            "SEEDANCE_CONFIG",
            {
                "tooltip": (
                    "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used."
                )
            },
        )
        optional["skip_error"] = (
            "BOOLEAN",
            {
                "default": False,
                "tooltip": (
                    "Return placeholders and an error response instead of stopping. | "
                    "失败时返回占位结果和错误信息，不中断批处理。"
                ),
            },
        )
        # Keep the first four audio sockets, api_config, and skip_error in their
        # legacy positions. New model-training sockets are appended afterwards.
        for i in range(MAX_SUNO_INSPO_AUDIOS + 1, MAX_SUNO_REFERENCE_AUDIOS + 1):
            optional[f"audio{i}"] = (
                "AUDIO",
                {
                    "tooltip": (
                        f"Additional create-model audio reference {i}. | "
                        f"创建自定义模型的附加音频素材 {i}。"
                    )
                },
            )
            optional[f"audio_url{i}"] = (
                "STRING",
                {
                    "default": "",
                    "tooltip": (
                        f"Additional public create-model audio URL {i}; do not fill "
                        f"together with audio{i}. | 创建模型公网音频 URL {i}，不能与"
                        f"同槽本地音频同时使用。"
                    ),
                },
            )
        optional.update(
            {
                "custom_model_id": (
                    "STRING",
                    {
                        "default": "",
                        "tooltip": (
                            "Custom model UUID returned by create-model; version and "
                            "persona_id are omitted when used. | 创建模型返回的 UUID；"
                            "使用时不发送 version 和 persona_id。"
                        ),
                    },
                ),
                "gpt_description": (
                    "STRING",
                    {
                        "multiline": True,
                        "default": "",
                        "tooltip": (
                            "Required inspiration description for upload-cover when "
                            "custom is false, up to 3000 characters. | upload-cover "
                            "非自定义模式的灵感描述，最多 3000 字符。"
                        ),
                    },
                ),
                "negative_tags": (
                    "STRING",
                    {
                        "default": "",
                        "tooltip": "Styles to avoid. | 不希望出现的风格。",
                    },
                ),
                "style_weight": (
                    "FLOAT",
                    {
                        "default": 0.5,
                        "min": 0.0,
                        "max": 1.0,
                        "step": 0.05,
                        "tooltip": "Style weight from 0 to 1. | 风格权重，范围 0-1。",
                    },
                ),
                "weirdness": (
                    "FLOAT",
                    {
                        "default": 0.5,
                        "min": 0.0,
                        "max": 1.0,
                        "step": 0.05,
                        "tooltip": "Creativity weight from 0 to 1. | 创意度，范围 0-1。",
                    },
                ),
                "audio_weight": (
                    "FLOAT",
                    {
                        "default": 0.5,
                        "min": 0.0,
                        "max": 1.0,
                        "step": 0.05,
                        "tooltip": "Audio weight from 0 to 1. | 音频权重，范围 0-1。",
                    },
                ),
                "auto_lyrics": (
                    "BOOLEAN",
                    {
                        "default": False,
                        "tooltip": "Rewrite the supplied lyrics. | 对输入歌词进行二次创作。",
                    },
                ),
                "persona_id": (
                    "STRING",
                    {
                        "default": "",
                        "tooltip": (
                            "Optional Persona ID; mutually exclusive with custom_model_id. | "
                            "可选 Persona ID，不能与 custom_model_id 同时使用。"
                        ),
                    },
                ),
                "target_duration_s": (
                    "INT",
                    {
                        "default": 10,
                        "min": 10,
                        "max": 360,
                        "step": 1,
                        "tooltip": "Target duration from 10 to 360 seconds. | 目标时长 10-360 秒。",
                    },
                ),
                "variety": (
                    ["normal", "off", "high", "extra", "max"],
                    {
                        "default": "normal",
                        "tooltip": "V6 style variation level. | V6 风格变化程度。",
                    },
                ),
                "max_mode": (
                    "BOOLEAN",
                    {
                        "default": False,
                        "tooltip": "Enable Max mode where supported. | 在支持的操作中启用 Max 模式。",
                    },
                ),
                "audio_format": (
                    ["mp3", "m4a", "wav"],
                    {
                        "default": "mp3",
                        "tooltip": "Generated audio format. | 生成音频格式。",
                    },
                ),
            }
        )

        # Keep the existing seed/control positions when loading pre-download workflows.
        optional["seed"] = ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff, "step": 1})
        optional["formats"] = (SUNO_DOWNLOAD_FORMATS, {
            "default": "mp3",
            "tooltip": "One track, one or more file formats. All files: result_paths. | 同一首歌可同时下载多种格式，全部路径见 result_paths。",
        })
        return {
            "required": {
                "operation": (
                    SUNO_OPERATIONS,
                    {
                        "default": "suno-generation",
                        "tooltip": "Select one documented Suno action. | 选择 Suno 操作。",
                    },
                ),
                "prompt": (
                    "STRING",
                    {
                        "multiline": True,
                        "default": "",
                        "tooltip": (
                            "Prompt, lyrics, or edit instruction for the selected action. | "
                            "当前操作使用的提示词、歌词或编辑说明。"
                        ),
                    },
                ),
                "version": (
                    SUNO_VERSIONS,
                    {
                        "default": "v6",
                        "tooltip": (
                            "Sent only when the selected action supports this version. | "
                            "仅在当前操作支持时发送。"
                        ),
                    },
                ),
                "custom": (
                    "BOOLEAN",
                    {
                        "default": False,
                        "tooltip": "Generation custom-lyrics mode. | 自定义歌词模式。",
                    },
                ),
                "instrumental": (
                    "BOOLEAN",
                    {
                        "default": False,
                        "tooltip": "Generation without vocals. | 生成纯伴奏。",
                    },
                ),
                "title": (
                    "STRING",
                    {
                        "default": "",
                        "tooltip": "Optional generation title. | 可选曲名。",
                    },
                ),
                "style": (
                    "STRING",
                    {
                        "default": "",
                        "tooltip": "Optional generation style. | 可选音乐风格。",
                    },
                ),
                "vocal_gender": (
                    ["unspecified", "Male", "Female"],
                    {
                        "default": "unspecified",
                        "tooltip": "Optional generation vocal preference. | 可选人声偏好。",
                    },
                ),
                "tags": (
                    "STRING",
                    {
                        "multiline": True,
                        "default": "",
                        "tooltip": "Style tags for upsample-tags. | 需要扩写的风格标签。",
                    },
                ),
                "name": (
                    "STRING",
                    {
                        "default": "",
                        "tooltip": "Persona name. | Persona 名称。",
                    },
                ),
                "task_id": (
                    "STRING",
                    {
                        "default": "",
                        "tooltip": (
                            "Source Suno task id; connect a previous Suno node. | "
                            "源任务 ID，可连接前一个 Suno 节点。"
                        ),
                    },
                ),
                "task_id_2": (
                    "STRING",
                    {
                        "default": "",
                        "tooltip": "Second source task id for mashup. | 混合作品的第二个任务 ID。",
                    },
                ),
                "audio_index": (
                    "INT",
                    {
                        "default": 1,
                        "min": 1,
                        "max": 2147483647,
                        "step": 1,
                        "tooltip": "1-based source track index. | 从 1 开始的音轨序号。",
                    },
                ),
                "continue_at": (
                    "FLOAT",
                    {
                        "default": 30.0,
                        "step": 0.1,
                        "tooltip": "Extend from this second. | 从该秒数开始续写。",
                    },
                ),
                "start_s": (
                    "FLOAT",
                    {
                        "default": 0.0,
                        "step": 0.1,
                        "tooltip": "Start second for range actions. | 时间范围起点。",
                    },
                ),
                "end_s": (
                    "FLOAT",
                    {
                        "default": 30.0,
                        "step": 0.1,
                        "tooltip": "End second for range actions. | 时间范围终点。",
                    },
                ),
                "duration_s": (
                    "FLOAT",
                    {
                        "default": 5.0,
                        "step": 0.1,
                        "tooltip": "Fade duration in seconds. | 淡入或淡出时长。",
                    },
                ),
                "speed": (
                    "FLOAT",
                    {
                        "default": 1.0,
                        "step": 0.05,
                        "tooltip": "Speed multiplier for adjust-speed. | 速度倍率。",
                    },
                ),
            },
            "optional": optional,
        }

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        operation=None,
        version=None,
        custom_model_id=None,
        audio_index=None,
        strict=False,
        **kwargs,
    ):
        if operation not in SUNO_ACTION_SPECS:
            return f"unsupported Suno operation: {operation}"

        spec = SUNO_ACTION_SPECS[operation]
        allowed_versions = spec["allowed_versions"]
        has_custom_model = bool(
            str(custom_model_id or "").strip()
            and "custom_model_id" in spec["allowed_fields"]
        )
        if allowed_versions and not has_custom_model and version not in allowed_versions:
            return (
                f"{operation} does not support version '{version}'; "
                f"allowed: {', '.join(allowed_versions)}"
            )
        if audio_index is not None and int(audio_index) < 1:
            return "audio_index must be at least 1"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Suno_Music"

    def _update_progress(self, pbar, value: float):
        if pbar is not None:
            try:
                pbar.update_absolute(int(value), 100)
            except Exception:
                pass

    @staticmethod
    def _text(value: Any) -> str:
        return str(value or "").strip()

    @staticmethod
    def _audio_duration_seconds(audio: Any) -> Optional[float]:
        if not isinstance(audio, dict):
            return None
        waveform = audio.get("waveform")
        sample_rate = int(audio.get("sample_rate") or 0)
        shape = getattr(waveform, "shape", None)
        if not shape or sample_rate <= 0:
            return None
        try:
            return float(shape[-1]) / float(sample_rate)
        except (TypeError, ValueError, IndexError):
            return None

    def _collect_audio_inputs(
        self,
        operation: str,
        kwargs: Dict[str, Any],
        config: Dict[str, Any],
        progress_cb,
    ) -> List[str]:
        audio_operations = {
            "suno-upload",
            "suno-create-model",
            "suno-upload-cover",
            "suno-upload-extend",
            "suno-create-voice",
            "suno-inspo",
        }
        if operation not in audio_operations:
            return []

        slots: List[Tuple[int, Any, str]] = []
        for i in range(1, MAX_SUNO_REFERENCE_AUDIOS + 1):
            audio = kwargs.get(f"audio{i}")
            url = self._text(kwargs.get(f"audio_url{i}"))
            if audio is not None and url:
                raise SeedanceAPIError(
                    f"audio{i} and audio_url{i} cannot both be used | "
                    f"第 {i} 槽不能同时连接本地音频和填写 URL"
                )
            if url and not url.startswith(("http://", "https://")):
                raise SeedanceAPIError(
                    f"audio_url{i} must be an http(s) URL | "
                    f"audio_url{i} 必须是 http(s) URL"
                )
            if audio is not None or url:
                slots.append((i, audio, url))

        single_audio_operations = {
            "suno-upload",
            "suno-upload-cover",
            "suno-upload-extend",
            "suno-create-voice",
        }
        if operation in single_audio_operations:
            if any(i != 1 for i, _audio, _url in slots):
                raise SeedanceAPIError(
                    f"{operation} only accepts audio slot 1 | "
                    f"{operation} 只接受第 1 个音频槽"
                )
            if len(slots) != 1:
                raise SeedanceAPIError(
                    f"{operation} requires exactly one local audio or URL | "
                    f"{operation} 必须提供一个本地音频或 URL"
                )
        elif operation == "suno-inspo" and (
            not 1 <= len(slots) <= MAX_SUNO_INSPO_AUDIOS
            or any(i > MAX_SUNO_INSPO_AUDIOS for i, _audio, _url in slots)
        ):
            raise SeedanceAPIError(
                "suno-inspo requires 1-4 local audios or URLs | "
                "suno-inspo 必须提供 1-4 个本地音频或 URL"
            )
        elif operation == "suno-create-model" and not 6 <= len(slots) <= 24:
            raise SeedanceAPIError(
                "suno-create-model requires 6-24 local audios or URLs | "
                "suno-create-model 必须提供 6-24 个本地音频或 URL"
            )

        resolved: List[str] = []
        total_uploads = sum(1 for _i, audio, _url in slots if audio is not None)
        uploaded = 0
        for i, audio, url in slots:
            if audio is not None:
                duration = self._audio_duration_seconds(audio)
                if (
                    operation == "suno-upload"
                    and duration is not None
                    and duration < SUNO_UPLOAD_MIN_SECONDS
                ):
                    raise SeedanceAPIError(
                        "suno-upload local audio must be at least 6 seconds | "
                        "suno-upload 本地音频至少需要 6 秒"
                    )
                if (
                    operation == "suno-upload-extend"
                    and duration is not None
                    and float(kwargs.get("continue_at") or 0) >= duration
                ):
                    raise SeedanceAPIError(
                        "continue_at must be shorter than the local source audio | "
                        "continue_at 必须小于本地源音频实际时长"
                    )
                url = upload_media(
                    audio_to_wav_bytes(audio),
                    f"suno_reference_{i}.wav",
                    "audio/wav",
                    config,
                    logger_prefix=self._log_prefix,
                )
                uploaded += 1
                progress_cb(uploaded / max(total_uploads, 1))
            resolved.append(url)
        if total_uploads == 0:
            progress_cb(1.0)
        return resolved

    def _build_payload(
        self,
        operation: str,
        audio_urls: List[str],
        **kwargs,
    ) -> Dict[str, Any]:
        if operation not in SUNO_ACTION_SPECS:
            raise SeedanceAPIError(f"unsupported Suno operation: {operation}")
        spec = SUNO_ACTION_SPECS[operation]
        allowed_fields = set(spec["allowed_fields"])
        payload: Dict[str, Any] = {"model": "suno"}

        custom_model_id = self._text(kwargs.get("custom_model_id"))
        persona_id = self._text(kwargs.get("persona_id"))
        uses_custom_model = bool(
            custom_model_id and "custom_model_id" in allowed_fields
        )
        if uses_custom_model and persona_id:
            raise SeedanceAPIError(
                "custom_model_id and persona_id are mutually exclusive | "
                "custom_model_id 与 persona_id 不能同时使用"
            )
        if uses_custom_model:
            payload["custom_model_id"] = custom_model_id

        version = self._text(kwargs.get("version"))
        allowed_versions = spec["allowed_versions"]
        if allowed_versions and not uses_custom_model:
            if version not in allowed_versions:
                raise SeedanceAPIError(
                    f"{operation} does not support version '{version}'; "
                    f"allowed: {', '.join(allowed_versions)}"
                )
            payload["version"] = version

        if "prompt" in allowed_fields:
            prompt = self._text(kwargs.get("prompt"))
            if prompt:
                payload["prompt"] = prompt
        if "tags" in allowed_fields:
            tags = self._text(kwargs.get("tags"))
            if tags:
                payload["tags"] = tags
        if "name" in allowed_fields:
            name = self._text(kwargs.get("name"))
            if name:
                payload["name"] = name

        if operation == "suno-generation":
            payload["custom"] = bool(kwargs.get("custom", False))
            payload["instrumental"] = bool(kwargs.get("instrumental", False))
            for field in ("title", "style"):
                value = self._text(kwargs.get(field))
                if value:
                    payload[field] = value
            vocal_gender = self._text(kwargs.get("vocal_gender"))
            if vocal_gender in {"Male", "Female"}:
                payload["vocal_gender"] = vocal_gender

        if spec["reference_type"] == "task_audio":
            task_id = self._text(kwargs.get("task_id"))
            if task_id:
                payload["task_id"] = task_id
            payload["audio_index"] = int(kwargs.get("audio_index") or 1)

        if operation == "suno-download":
            formats = kwargs.get("formats", "mp3")
            if formats not in SUNO_DOWNLOAD_FORMATS:
                raise SeedanceAPIError("Choose MP3, M4A, WAV or a download combination")
            payload["formats"] = formats.split("+")

        if spec["reference_type"] == "mashup":
            task_ids = [
                self._text(kwargs.get("task_id")),
                self._text(kwargs.get("task_id_2")),
            ]
            if all(task_ids):
                payload["task_ids"] = task_ids

        if operation == "suno-upload" and audio_urls:
            payload["audioFilePath"] = audio_urls[0]
        elif operation == "suno-create-model" and audio_urls:
            payload["audio_urls"] = audio_urls
        elif operation in {"suno-upload-cover", "suno-upload-extend"} and audio_urls:
            payload["audio_url"] = audio_urls[0]
        elif operation == "suno-create-voice" and audio_urls:
            payload["audio_url"] = audio_urls[0]
        elif operation == "suno-inspo" and audio_urls:
            payload["audio_urls"] = audio_urls

        if operation in {"suno-upload-cover", "suno-upload-extend"}:
            title = self._text(kwargs.get("title"))
            if title:
                payload["title"] = title
            vocal_gender = self._text(kwargs.get("vocal_gender"))
            if vocal_gender in {"Male", "Female"}:
                payload["vocal_gender"] = vocal_gender
            for field in (
                "negative_tags",
                "persona_id",
                "variety",
                "audio_format",
            ):
                value = self._text(kwargs.get(field))
                if value and field in allowed_fields:
                    payload[field] = value

            for field in ("style_weight", "weirdness", "audio_weight"):
                raw_value = kwargs.get(field)
                if raw_value is not None and raw_value != "":
                    payload[field] = float(raw_value)

            if "auto_lyrics" in allowed_fields:
                payload["auto_lyrics"] = bool(kwargs.get("auto_lyrics", False))
            if bool(kwargs.get("max_mode", False)):
                payload["max_mode"] = True

        if operation == "suno-upload-cover":
            custom = bool(kwargs.get("custom", False))
            instrumental = bool(kwargs.get("instrumental", False))
            payload["custom"] = custom
            payload["instrumental"] = instrumental
            if custom:
                payload.pop("gpt_description", None)
                if not instrumental and not self._text(kwargs.get("prompt")):
                    raise SeedanceAPIError(
                        "suno-upload-cover requires prompt when custom=true and "
                        "instrumental=false"
                    )
                payload["duration_s"] = int(kwargs.get("target_duration_s") or 10)
            else:
                description = self._text(kwargs.get("gpt_description"))
                if not description:
                    raise SeedanceAPIError(
                        "suno-upload-cover requires gpt_description when custom=false"
                    )
                payload["gpt_description"] = description
                for field in (
                    "prompt",
                    "tags",
                    "title",
                    "negative_tags",
                    "style_weight",
                    "weirdness",
                    "audio_weight",
                    "auto_lyrics",
                    "persona_id",
                    "max_mode",
                ):
                    payload.pop(field, None)

        if operation == "suno-upload-extend":
            payload["duration_s"] = int(kwargs.get("target_duration_s") or 10)

        numeric_fields = {
            "continue_at": float,
            "start_s": float,
            "end_s": float,
            "duration_s": float,
            "speed": float,
        }
        for field, converter in numeric_fields.items():
            if field in allowed_fields:
                if field == "duration_s" and operation in {
                    "suno-upload-cover",
                    "suno-upload-extend",
                }:
                    continue
                raw_value = kwargs.get(field)
                if raw_value is not None and raw_value != "":
                    payload[field] = converter(raw_value)

        text_limits = {
            "gpt_description": 3000,
            "prompt": 5000,
            "tags": 1000,
            "title": 80,
        }
        for field, limit in text_limits.items():
            value = payload.get(field)
            if isinstance(value, str) and len(value) > limit:
                raise SeedanceAPIError(f"{field} must not exceed {limit} characters")

        for field in ("style_weight", "weirdness", "audio_weight"):
            if field in payload and not 0.0 <= float(payload[field]) <= 1.0:
                raise SeedanceAPIError(f"{field} must be between 0 and 1")
        if "duration_s" in payload and operation in {
            "suno-upload-cover",
            "suno-upload-extend",
        }:
            if not 10 <= int(payload["duration_s"]) <= 360:
                raise SeedanceAPIError("duration_s must be between 10 and 360")
        if operation == "suno-upload-extend" and payload.get("continue_at", 0) < 1:
            raise SeedanceAPIError("continue_at must be at least 1 second")
        if payload.get("max_mode") and operation == "suno-upload-cover":
            if not payload.get("custom"):
                raise SeedanceAPIError(
                    "max_mode requires custom=true for suno-upload-cover"
                )

        missing = [
            field
            for field in spec["required_fields"]
            if field not in payload
            or payload[field] is None
            or payload[field] == ""
            or payload[field] == []
        ]
        if missing:
            raise SeedanceAPIError(
                f"{operation} requires: {', '.join(missing)} | "
                f"{operation} 缺少必填参数：{', '.join(missing)}"
            )

        if "task_ids" in payload and len(payload["task_ids"]) != 2:
            raise SeedanceAPIError("suno-mashup requires exactly two task IDs")
        if (
            operation == "suno-inspo"
            and "audio_urls" in payload
            and not 1 <= len(payload["audio_urls"]) <= 4
        ):
            raise SeedanceAPIError("suno-inspo requires 1-4 audio URLs")
        if (
            operation == "suno-create-model"
            and "audio_urls" in payload
            and not 6 <= len(payload["audio_urls"]) <= 24
        ):
            raise SeedanceAPIError("suno-create-model requires 6-24 audio URLs")
        if "audio_index" in payload and payload["audio_index"] < 1:
            raise SeedanceAPIError("audio_index must be at least 1")
        if "start_s" in payload and "end_s" in payload:
            if payload["end_s"] <= payload["start_s"]:
                raise SeedanceAPIError("end_s must be greater than start_s")

        return {
            key: value
            for key, value in payload.items()
            if key == "model" or key in allowed_fields
        }

    def _make_error_result(self, error_msg: str) -> Dict[str, Any]:
        response_str = json.dumps({"error": error_msg}, ensure_ascii=False, indent=2)
        silence = make_silent_audio(44100, 1.0)
        error_video = make_error_video(error_msg)
        return {
            "ui": {"text": ["", "", "", response_str]},
            "result": (
                silence,
                silence,
                error_video,
                "",
                "",
                "[]",
                "",
                "[]",
                "",
                response_str,
                "",
            ),
        }

    def execute(
        self,
        operation: str,
        prompt: str,
        version: str,
        custom: bool,
        instrumental: bool,
        title: str,
        style: str,
        vocal_gender: str,
        tags: str,
        name: str,
        task_id: str,
        task_id_2: str,
        audio_index: int,
        continue_at: float,
        start_s: float,
        end_s: float,
        duration_s: float,
        speed: float,
        api_config=None,
        skip_error: bool = False,
        **kwargs,
    ):
        all_kwargs = {
            **kwargs,
            "prompt": prompt,
            "version": version,
            "custom": custom,
            "instrumental": instrumental,
            "title": title,
            "style": style,
            "vocal_gender": vocal_gender,
            "tags": tags,
            "name": name,
            "task_id": task_id,
            "task_id_2": task_id_2,
            "audio_index": audio_index,
            "continue_at": continue_at,
            "start_s": start_s,
            "end_s": end_s,
            "duration_s": duration_s,
            "speed": speed,
        }
        try:
            return self._execute_inner(
                operation=operation,
                api_config=api_config,
                **all_kwargs,
            )
        except Exception as e:
            if skip_error:
                error_msg = f"{self._log_prefix}: {e}"
                print(f"[{self._log_prefix}] skip_error=True: {e}")
                return self._make_error_result(error_msg)
            raise

    def _execute_inner(
        self,
        operation: str,
        api_config=None,
        **kwargs,
    ):
        validation = self.VALIDATE_INPUTS(
            operation=operation,
            version=kwargs.get("version"),
            custom_model_id=kwargs.get("custom_model_id"),
            audio_index=kwargs.get("audio_index"),
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        spec = SUNO_ACTION_SPECS[operation]
        config = get_config(api_config)
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)

        audio_urls = self._collect_audio_inputs(
            operation,
            kwargs,
            config,
            lambda fraction: self._update_progress(pbar, fraction * 15),
        )
        self._update_progress(pbar, 15)

        payload = self._build_payload(operation, audio_urls, **kwargs)
        submitted_task_id, submit_response = submit_music_action(
            spec["action"],
            payload,
            config,
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 20)

        final_response = submit_response
        if submitted_task_id:
            poll_config = config
            if operation == "suno-download":
                poll_config = dict(config, poll_interval=2, max_poll_time=60)
            final_response = poll_music_task(
                submitted_task_id,
                poll_config,
                on_progress=lambda progress: self._update_progress(
                    pbar, 20 + progress / 100.0 * 65
                ),
                logger_prefix=self._log_prefix,
            )
        elif not spec["sync"]:
            raise SeedanceAPIError(
                f"{operation} returned no task id in its asynchronous submit response"
            )
        self._update_progress(pbar, 85)

        extracted = extract_music_results(final_response)
        result_task_id = submitted_task_id or extracted["task_id"]
        model_ids = extracted.get("model_ids") or []
        model_id = model_ids[0] if model_ids else ""
        audio_objects: List[Any] = []
        video = None
        result_paths: List[str] = []
        artifacts = extracted.get("artifacts") or []
        if operation == "suno-download":
            artifacts = suno_download_artifacts(extracted["result"], payload["formats"])
        artifact_count = max(1, len(artifacts))

        download_warnings: List[Dict[str, Any]] = []
        successful_downloads = 0

        for index, artifact in enumerate(artifacts, 1):
            url = str(artifact.get("url") or "")
            kind = str(artifact.get("kind") or "file")
            path = ""
            try:
                if kind == "audio":
                    extension = urlparse(url).path.lower().rsplit(".", 1)[-1]
                    fallback_format = artifact.get("format") or (extension if extension in ("wav", "m4a") else "mp3")
                    audio, path = download_audio(
                        url,
                        output_format=fallback_format,
                        sample_rate=44100,
                        logger_prefix=self._log_prefix,
                    )
                    if len(audio_objects) < 2:
                        audio_objects.append(audio)
                elif kind == "video" and video is None:
                    video, path = download_video_with_path(
                        url, logger_prefix=self._log_prefix
                    )
                else:
                    prefix = {
                        "video": "suno_video",
                        "image": "suno_image",
                        "file": "suno_file",
                    }.get(kind, "suno_file")
                    default_extension = {
                        "video": "mp4",
                        "image": "jpg",
                        "file": "bin",
                    }.get(kind, "bin")
                    path = download_file(
                        url,
                        filename_prefix=prefix,
                        default_extension=default_extension,
                        logger_prefix=self._log_prefix,
                    )
                successful_downloads += 1
            except Exception as error:
                if operation == "suno-download" and index <= 2:
                    audio_objects.append(None)  # Keep later formats in their original slots.
                warning = {
                    "artifact_index": index,
                    "kind": kind,
                    "error": type(error).__name__,
                }
                download_warnings.append(warning)
                print(
                    f"[{self._log_prefix}] result artifact "
                    f"{index}/{artifact_count} ({kind}) download failed: "
                    f"{warning['error']}"
                )
            result_paths.append(path)
            self._update_progress(
                pbar,
                85 + min(10, index / artifact_count * 10),
            )

        if artifacts and successful_downloads == 0:
            raise SeedanceAPIError(
                "All music result artifacts failed to download | "
                "音乐结果文件全部下载失败"
            )

        all_urls = [artifact["url"] for artifact in artifacts]
        primary_url = all_urls[0] if all_urls else ""
        primary_path = result_paths[0] if result_paths else ""
        text = extracted["text"]
        if not text and spec["result_family"] == "text":
            text = json.dumps(extracted["result"], ensure_ascii=False, indent=2)
        response_payload = final_response
        if download_warnings:
            response_payload = dict(final_response)
            response_payload["_seedance_local"] = {
                "download_warnings": download_warnings
            }
        response_str = json.dumps(response_payload, ensure_ascii=False, indent=2)
        urls_str = json.dumps(all_urls, ensure_ascii=False)
        paths_str = json.dumps(result_paths, ensure_ascii=False)
        self._update_progress(pbar, 100)

        return {
            "ui": {
                "text": [
                    text,
                    primary_url,
                    primary_path,
                    result_task_id,
                    response_str,
                    model_id,
                ]
            },
            "result": (
                audio_objects[0] if audio_objects else None,
                audio_objects[1] if len(audio_objects) > 1 else None,
                video,
                text,
                primary_url,
                urls_str,
                primary_path,
                paths_str,
                result_task_id,
                response_str,
                model_id,
            ),
        }


# ---------------------------------------------------------------------------
# Flow Music generation and processing
# ---------------------------------------------------------------------------

class FlowMusic:
    """All documented Flow Music actions through the dedicated music API."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = (
        "AUDIO",
        "AUDIO",
        "VIDEO",
        "STRING",
        "STRING",
        "STRING",
        "STRING",
        "STRING",
        "STRING",
        "STRING",
        "STRING",
    )
    RETURN_NAMES = (
        "audio1",
        "audio2",
        "video",
        "text",
        "clip_id",
        "primary_url",
        "result_urls",
        "primary_path",
        "result_paths",
        "task_id",
        "response",
    )

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "operation": (
                    FLOWMUSIC_OPERATIONS,
                    {
                        "default": "flowmusic-generation",
                        "tooltip": "Select one documented Flow Music action. | 选择 Flow Music 操作。",
                    },
                ),
                "version": (
                    FLOWMUSIC_VERSIONS,
                    {
                        "default": "default",
                        "tooltip": (
                            "Lyria 3.5 is documented only for generation, extend, replace, and cover. | "
                            "Lyria 3.5 仅用于生成、续写、替换和 Cover。"
                        ),
                    },
                ),
                "sound_prompt": (
                    "STRING",
                    {
                        "multiline": True,
                        "default": "",
                        "tooltip": "Music style or sound description. | 音乐风格或声音描述。",
                    },
                ),
                "lyrics": (
                    "STRING",
                    {
                        "multiline": True,
                        "default": "",
                        "tooltip": "Lyrics used by music generation. | 音乐生成使用的歌词。",
                    },
                ),
                "prompt": (
                    "STRING",
                    {
                        "multiline": True,
                        "default": "",
                        "tooltip": "Lyric-generation prompt, up to 3000 characters. | 歌词生成提示词，最多 3000 字符。",
                    },
                ),
                "title": (
                    "STRING",
                    {
                        "default": "",
                        "tooltip": "Optional output title. | 可选输出标题。",
                    },
                ),
                "bpm": (
                    "INT",
                    {
                        "default": 120,
                        "min": 1,
                        "step": 1,
                        "tooltip": "Beats per minute; the API requires at least 1. | 每分钟节拍数，至少为 1。",
                    },
                ),
                "length": (
                    "INT",
                    {
                        "default": 60,
                        "min": 1,
                        "max": 240,
                        "step": 1,
                        "tooltip": "Generated duration in seconds, 1 to 240. | 生成时长，1 到 240 秒。",
                    },
                ),
                "clip_id": (
                    "STRING",
                    {
                        "default": "",
                        "tooltip": "Source clip_id from a completed Flow Music node. | 已完成 Flow Music 节点输出的 clip_id。",
                    },
                ),
                "extend_from_s": (
                    "FLOAT",
                    {
                        "default": 0.0,
                        "min": 0.0,
                        "step": 0.1,
                        "tooltip": "Source position where extension begins. | 开始续写的源音频时间点。",
                    },
                ),
                "extend_s": (
                    "INT",
                    {
                        "default": 30,
                        "min": 1,
                        "max": 164,
                        "step": 1,
                        "tooltip": "Extension duration, at most 164 seconds. | 续写时长，最多 164 秒。",
                    },
                ),
                "instruction": (
                    "STRING",
                    {
                        "multiline": True,
                        "default": "",
                        "tooltip": "Edit, extension, or cover instruction. | 编辑、续写或 Cover 指令。",
                    },
                ),
                "start_s": (
                    "FLOAT",
                    {
                        "default": 0.0,
                        "min": 0.0,
                        "step": 0.1,
                        "tooltip": "Replacement range start. | 替换区间起点。",
                    },
                ),
                "end_s": (
                    "FLOAT",
                    {
                        "default": 10.0,
                        "min": 0.0,
                        "step": 0.1,
                        "tooltip": "Replacement range end; must be greater than start_s. | 替换区间终点，必须大于起点。",
                    },
                ),
                "strength": (
                    "FLOAT",
                    {
                        "default": 0.5,
                        "min": 0.0,
                        "max": 1.0,
                        "step": 0.05,
                        "tooltip": "Cover strength from 0 to 1. | Cover 编辑强度，0 到 1。",
                    },
                ),
                "format": (
                    FLOWMUSIC_FORMATS,
                    {
                        "default": "mp3",
                        "tooltip": "Downloaded audio format. | 下载音频格式。",
                    },
                ),
                "preset": (
                    FLOWMUSIC_VIDEO_PRESETS,
                    {
                        "default": "modern",
                        "tooltip": "Video rendering preset. | 音乐视频模板。",
                    },
                ),
                "seed": (
                    "INT",
                    {
                        "default": 0,
                        "min": 0,
                        "max": 0xffffffffffffffff,
                        "step": 1,
                        "tooltip": "Native Flow Music seed for supported generation actions. | Flow Music 原生随机种子。",
                    },
                ),
            },
            "optional": {
                "audio": (
                    "AUDIO",
                    {
                        "tooltip": "Local audio for flowmusic-upload-audio. | flowmusic-upload-audio 使用的本地音频。",
                    },
                ),
                "audio_url": (
                    "STRING",
                    {
                        "default": "",
                        "tooltip": "Public audio URL; do not use with local audio. | 公网音频 URL，不能与本地音频同时使用。",
                    },
                ),
                "api_config": (
                    "SEEDANCE_CONFIG",
                    {
                        "tooltip": "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used."
                    },
                ),
                "skip_error": (
                    "BOOLEAN",
                    {
                        "default": False,
                        "tooltip": "Return placeholders instead of stopping the workflow. | 失败时返回占位结果，不中断工作流。",
                    },
                ),
            },
        }

    @classmethod
    def VALIDATE_INPUTS(cls, operation=None, version=None, strict=False, **kwargs):
        if operation not in FLOWMUSIC_ACTION_SPECS:
            return f"unsupported Flow Music operation: {operation}"
        if version not in FLOWMUSIC_VERSIONS:
            return f"unsupported Flow Music version: {version}"
        return True

    @property
    def _log_prefix(self) -> str:
        return "Flow_Music"

    @staticmethod
    def _text(value: Any) -> str:
        return str(value or "").strip()

    @staticmethod
    def _update_progress(pbar, value: float):
        if pbar is not None:
            try:
                pbar.update_absolute(int(value), 100)
            except Exception:
                pass

    def _resolve_audio_url(
        self,
        operation: str,
        audio: Any,
        audio_url: str,
        config: Dict[str, Any],
    ) -> str:
        if operation != "flowmusic-upload-audio":
            return ""
        url = self._text(audio_url)
        if audio is not None and url:
            raise SeedanceAPIError(
                "audio and audio_url cannot both be used | 本地音频和 URL 不能同时使用"
            )
        if audio is None and not url:
            raise SeedanceAPIError(
                "flowmusic-upload-audio requires local audio or audio_url | 必须提供本地音频或音频 URL"
            )
        if url:
            if not url.startswith(("http://", "https://")):
                raise SeedanceAPIError("audio_url must be an http(s) URL")
            return url
        return upload_media(
            audio_to_wav_bytes(audio),
            "flowmusic_upload.wav",
            "audio/wav",
            config,
            logger_prefix=self._log_prefix,
        )

    def _build_payload(self, operation: str, uploaded_audio_url: str = "", **kwargs):
        if operation not in FLOWMUSIC_ACTION_SPECS:
            raise SeedanceAPIError(f"unsupported Flow Music operation: {operation}")
        spec = FLOWMUSIC_ACTION_SPECS[operation]
        allowed = set(spec["allowed_fields"])
        payload: Dict[str, Any] = {"model": FLOWMUSIC_MODEL}

        if "version" in allowed:
            version = self._text(kwargs.get("version")) or "default"
            if version not in FLOWMUSIC_VERSIONS:
                raise SeedanceAPIError(f"unsupported Flow Music version: {version}")
            if version != "default":
                payload["version"] = version

        for field in (
            "sound_prompt", "lyrics", "prompt", "title", "clip_id", "instruction",
        ):
            if field in allowed:
                value = self._text(kwargs.get(field))
                if value:
                    payload[field] = value

        if operation == "flowmusic-generation":
            if not payload.get("sound_prompt") and not payload.get("lyrics"):
                raise SeedanceAPIError(
                    "sound_prompt and lyrics cannot both be empty | 风格提示词和歌词不能同时为空"
                )
            bpm = int(kwargs.get("bpm") or 0)
            length = int(kwargs.get("length") or 0)
            if bpm < 1:
                raise SeedanceAPIError("bpm must be at least 1")
            if not 1 <= length <= 240:
                raise SeedanceAPIError("length must be between 1 and 240")
            payload.update({"bpm": str(bpm), "length": length, "seed": int(kwargs.get("seed") or 0)})

        if operation == "flowmusic-lyrics":
            prompt = payload.get("prompt", "")
            if not prompt:
                raise SeedanceAPIError("flowmusic-lyrics requires prompt")
            if len(prompt) > 3000:
                raise SeedanceAPIError("flowmusic-lyrics prompt must not exceed 3000 characters")

        if operation == "flowmusic-upload-audio":
            if not uploaded_audio_url:
                raise SeedanceAPIError("flowmusic-upload-audio requires audio_url")
            payload["audio_url"] = uploaded_audio_url

        if operation == "flowmusic-extend":
            extend_from_s = float(kwargs.get("extend_from_s") or 0.0)
            extend_s = int(kwargs.get("extend_s") or 0)
            if extend_from_s < 0:
                raise SeedanceAPIError("extend_from_s must not be negative")
            if not 1 <= extend_s <= 164:
                raise SeedanceAPIError("extend_s must be between 1 and 164")
            payload.update({
                "extend_from_s": extend_from_s,
                "extend_s": extend_s,
                "seed": int(kwargs.get("seed") or 0),
            })

        if operation == "flowmusic-replace":
            start_s = float(kwargs.get("start_s") or 0.0)
            end_s = float(kwargs.get("end_s") or 0.0)
            if start_s < 0 or end_s <= start_s:
                raise SeedanceAPIError("end_s must be greater than start_s")
            payload.update({
                "start_s": start_s,
                "end_s": end_s,
                "seed": int(kwargs.get("seed") or 0),
            })

        if operation == "flowmusic-cover":
            strength = float(kwargs.get("strength"))
            if not 0.0 <= strength <= 1.0:
                raise SeedanceAPIError("strength must be between 0 and 1")
            payload.update({
                "strength": strength,
                "seed": int(kwargs.get("seed") or 0),
            })

        if operation == "flowmusic-download-audio":
            output_format = self._text(kwargs.get("format"))
            if output_format not in FLOWMUSIC_FORMATS:
                raise SeedanceAPIError(f"unsupported Flow Music format: {output_format}")
            payload["format"] = output_format

        if operation == "flowmusic-video-clip":
            preset = self._text(kwargs.get("preset"))
            if preset not in FLOWMUSIC_VIDEO_PRESETS:
                raise SeedanceAPIError(f"unsupported Flow Music preset: {preset}")
            payload["preset"] = preset

        missing = [
            field
            for field in spec["required_fields"]
            if field not in payload or payload[field] in (None, "", [])
        ]
        if missing:
            raise SeedanceAPIError(
                f"{operation} requires: {', '.join(missing)} | 缺少必填参数：{', '.join(missing)}"
            )
        return {
            key: value
            for key, value in payload.items()
            if key == "model" or key in allowed
        }

    def _make_error_result(self, error_msg: str) -> Dict[str, Any]:
        response_str = json.dumps({"error": error_msg}, ensure_ascii=False, indent=2)
        silence = make_silent_audio(44100, 1.0)
        return {
            "ui": {"text": ["", "", "", "", response_str]},
            "result": (
                silence,
                silence,
                make_error_video(error_msg),
                "",
                "",
                "",
                "[]",
                "",
                "[]",
                "",
                response_str,
            ),
        }

    def execute(self, operation: str, api_config=None, skip_error: bool = False, **kwargs):
        try:
            return self._execute_inner(operation, api_config=api_config, **kwargs)
        except Exception as error:
            if skip_error:
                error_msg = f"{self._log_prefix}: {type(error).__name__}: {error}"
                print(f"[{self._log_prefix}] skip_error=True: {type(error).__name__}")
                return self._make_error_result(error_msg)
            raise

    def _execute_inner(self, operation: str, api_config=None, **kwargs):
        validation = self.VALIDATE_INPUTS(
            operation=operation,
            version=kwargs.get("version"),
            strict=True,
        )
        if validation is not True:
            raise SeedanceAPIError(validation)

        config = get_config(api_config)
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)
        uploaded_audio_url = self._resolve_audio_url(
            operation,
            kwargs.get("audio"),
            kwargs.get("audio_url", ""),
            config,
        )
        self._update_progress(pbar, 15)
        payload = self._build_payload(operation, uploaded_audio_url, **kwargs)
        spec = FLOWMUSIC_ACTION_SPECS[operation]
        task_id, submit_response = submit_music_action(
            spec["action"],
            payload,
            config,
            logger_prefix=self._log_prefix,
        )
        if not task_id:
            raise SeedanceAPIError(
                f"{operation} returned no task id in its asynchronous submit response"
            )
        self._update_progress(pbar, 20)
        final_response = poll_music_task(
            task_id,
            config,
            on_progress=lambda progress: self._update_progress(
                pbar, 20 + progress / 100.0 * 65
            ),
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 85)

        extracted = extract_music_results(final_response)
        artifacts = extracted.get("artifacts") or []
        audio_objects: List[Any] = []
        video = None
        paths: List[str] = []
        warnings: List[Dict[str, Any]] = []
        successful_downloads = 0
        artifact_count = max(1, len(artifacts))
        for index, artifact in enumerate(artifacts, 1):
            url = str(artifact.get("url") or "")
            kind = str(artifact.get("kind") or "file")
            if kind == "file" and spec["result_family"] in {"audio", "video"}:
                kind = spec["result_family"]
            path = ""
            try:
                if kind == "audio":
                    output_format = (
                        "wav"
                        if operation == "flowmusic-download-audio" and kwargs.get("format") == "wav"
                        else ("wav" if urlparse(url).path.lower().endswith(".wav") else "mp3")
                    )
                    audio_object, path = download_audio(
                        url,
                        output_format=output_format,
                        sample_rate=44100,
                        logger_prefix=self._log_prefix,
                    )
                    audio_objects.append(audio_object)
                elif kind == "video" and video is None:
                    video, path = download_video_with_path(
                        url, logger_prefix=self._log_prefix
                    )
                else:
                    path = download_file(
                        url,
                        filename_prefix=(
                            "flowmusic_stems" if operation == "flowmusic-stems" else "flowmusic_file"
                        ),
                        default_extension=("zip" if operation == "flowmusic-stems" else "bin"),
                        logger_prefix=self._log_prefix,
                    )
                successful_downloads += 1
            except Exception as error:
                warnings.append({
                    "artifact_index": index,
                    "kind": kind,
                    "error": type(error).__name__,
                })
                print(
                    f"[{self._log_prefix}] artifact {index}/{artifact_count} "
                    f"download failed: {type(error).__name__}"
                )
            paths.append(path)
            self._update_progress(pbar, 85 + min(10, index / artifact_count * 10))

        if artifacts and successful_downloads == 0:
            raise SeedanceAPIError(
                "All Flow Music result artifacts failed to download | Flow Music 结果全部下载失败"
            )

        all_urls = [str(artifact.get("url") or "") for artifact in artifacts]
        clip_ids = extracted.get("clip_ids") or []
        text = extracted.get("text") or ""
        if not text and spec["result_family"] == "text":
            text = json.dumps(extracted.get("result"), ensure_ascii=False, indent=2)
        response_payload = final_response
        if warnings:
            response_payload = dict(final_response)
            response_payload["_seedance_local"] = {"download_warnings": warnings}
        response_str = json.dumps(response_payload, ensure_ascii=False, indent=2)
        primary_url = all_urls[0] if all_urls else ""
        primary_path = paths[0] if paths else ""
        result_clip_id = clip_ids[0] if clip_ids else ""
        self._update_progress(pbar, 100)
        return {
            "ui": {"text": [text, result_clip_id, primary_url, primary_path, response_str]},
            "result": (
                audio_objects[0] if audio_objects else None,
                audio_objects[1] if len(audio_objects) > 1 else None,
                video,
                text,
                result_clip_id,
                primary_url,
                json.dumps(all_urls, ensure_ascii=False),
                primary_path,
                json.dumps(paths, ensure_ascii=False),
                task_id,
                response_str,
            ),
        }


# ---------------------------------------------------------------------------
# Midjourney image and video actions
# ---------------------------------------------------------------------------

class MidjourneyMultiAction:
    """All documented Midjourney actions through /v1/midjourney."""

    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = (
        "IMAGE",
        "IMAGE",
        "IMAGE",
        "IMAGE",
        "IMAGE",
        "VIDEO",
        "VIDEO",
        "VIDEO",
        "VIDEO",
        "STRING",
        "STRING",
        "STRING",
        "STRING",
        "STRING",
        "STRING",
        "STRING",
        "STRING",
    )
    RETURN_NAMES = (
        "image1",
        "image2",
        "image3",
        "image4",
        "grid_image",
        "video1",
        "video2",
        "video3",
        "video4",
        "text",
        "primary_url",
        "result_urls",
        "primary_path",
        "result_paths",
        "task_id",
        "buttons_json",
        "response",
    )

    @classmethod
    def INPUT_TYPES(cls):
        optional: Dict[str, tuple] = {}
        for i in range(1, MAX_MIDJOURNEY_IMAGES + 1):
            optional[f"image{i}"] = (
                "IMAGE",
                {
                    "tooltip": (
                        f"Local image {i}; do not fill image_url{i} together. | "
                        f"本地图片 {i}，不能与同槽 URL 同时使用。"
                    )
                },
            )
        optional["end_image"] = (
            "IMAGE",
            {
                "tooltip": (
                    "Optional local video end frame. | 可选视频结束帧。"
                )
            },
        )
        optional["mask"] = (
            "MASK",
            {
                "tooltip": (
                    "ComfyUI mask for modal region repaint. White is repainted. | "
                    "Modal 局部重绘遮罩，ComfyUI 白色区域会被重绘。"
                )
            },
        )
        optional["api_config"] = (
            "SEEDANCE_CONFIG",
            {
                "tooltip": (
                    "Connect Seedance API Config; otherwise SEEDANCE_API_KEY is used."
                )
            },
        )
        optional["skip_error"] = (
            "BOOLEAN",
            {
                "default": False,
                "tooltip": (
                    "Return placeholders and an error response instead of stopping. | "
                    "失败时返回占位结果和错误信息。"
                ),
            },
        )
        # Append after skip_error: the first 48 saved widget values must not move.
        optional["thinking"] = (
            "BOOLEAN",
            {"default": False, "tooltip": "V9 Imagine only. Can combine with HD. | 仅限 V9 文生图或垫图，可与高清同时开启。"},
        )
        optional["personalize"] = (
            "STRING",
            {"default": "", "tooltip": "Personalization / moodboard codes separated by spaces. | 个性化或情绪板代码，多个用空格分隔。"},
        )
        required: Dict[str, tuple] = {
            "operation": (
                MIDJOURNEY_OPERATION_CHOICES,
                {
                    "default": MIDJOURNEY_OPERATION_LABELS["midjourney-imagine"],
                    "tooltip": (
                        "Imagine and Edits support model selection. Describe extracts text only. "
                        "Actions based on a task ID operate on that task, not on a newly selected MJ version. | "
                        "文生图 / 参考图生成、图片编辑可选择模型版本；图片反推只输出提示词，"
                        "基于 task_id 的后续操作使用原任务结果。"
                    ),
                },
            ),
            "prompt": (
                "STRING",
                {
                    "multiline": True,
                    "default": "",
                    "tooltip": (
                        "Prompt or edit instruction. External STRING inputs are supported. | "
                        "提示词或编辑指令，支持外部 STRING 节点。"
                    ),
                },
            ),
            "speed": (
                MIDJOURNEY_SPEEDS,
                {
                    "default": "relax",
                    "tooltip": "V9 Imagine: fast only. Other versions default to relax. | V9 仅支持 fast，其他版本默认 relax。",
                },
            ),
            "size": (
                MIDJOURNEY_SIZES,
                {
                    "default": "1:1",
                    "tooltip": (
                        "Common aspect ratios; choose custom to enter another w:h ratio. | "
                        "常用画面比例，选择 custom 可手填其他 w:h 比例。"
                    ),
                },
            ),
            "custom_size": (
                "STRING",
                {
                    "default": "",
                    "tooltip": (
                        "Used only when size is custom; enter a positive w:h ratio. | "
                        "仅 size 选择 custom 时使用，请填写正整数比例 w:h。"
                    ),
                },
            ),
            "dimensions": (
                MIDJOURNEY_DIMENSIONS,
                {
                    "default": "SQUARE",
                    "tooltip": "Blend preset ratio; size takes priority. | Blend 预设比例。",
                },
            ),
            "quality": (
                MIDJOURNEY_QUALITIES,
                {
                    "default": "1",
                    "tooltip": "Imagine/Edits quality; default 1. | Imagine/Edits 质量，默认 1。",
                },
            ),
            "style": (
                "STRING",
                {"default": "", "tooltip": "Optional style, for example raw. | 可选风格。"},
            ),
            "version": (
                MIDJOURNEY_VERSIONS,
                {
                    "default": "8.2",
                    "tooltip": (
                        "V9: Imagine only. Edit its output with v8.2. Select Niji 8/7/6 directly or use the legacy toggle. "
                        "Default: v8.2. Use unset if selecting via prompt flags. | "
                        "V9 仅用于 Imagine，编辑结果请用 v8.2。支持直选虹图 8/7/6。默认 v8.2。"
                        "如用提示词指定版本，可选择 unset。"
                    ),
                },
            ),
            "seed": (
                "INT",
                {"default": -1, "min": -1, "max": 4294967295, "step": 1},
            ),
            "negative_prompt": (
                "STRING",
                {"multiline": True, "default": "", "tooltip": "Optional --no content. | 可选负面提示词。"},
            ),
            "stylize": (
                "INT",
                {"default": -1, "min": -1, "max": 1000, "step": 1},
            ),
            "chaos": (
                "INT",
                {"default": -1, "min": -1, "max": 100, "step": 1},
            ),
            "weird": (
                "INT",
                {"default": -1, "min": -1, "max": 3000, "step": 1},
            ),
            "tile": ("BOOLEAN", {"default": False}),
            "niji": ("BOOLEAN", {"default": False, "tooltip": "When enabled with no version, use Niji 8. | 开启后，不指定版本即使用虹图 8。"}),
            "iw": (
                "FLOAT",
                {"default": -1.0, "min": -1.0, "max": 3.0, "step": 0.1},
            ),
            "cw": (
                "INT",
                {"default": -1, "min": -1, "max": 100, "step": 1},
            ),
            "sw": (
                "INT",
                {"default": -1, "min": -1, "max": 1000, "step": 1},
            ),
            "cref": ("STRING", {"default": "", "tooltip": "Character reference URL. | 角色参考图 URL。"}),
            "sref": ("STRING", {"default": "", "tooltip": "Style URLs, numeric codes or random, space-separated. | 风格图 URL、数字代码或 random，多个用空格分隔。"}),
            "dref": ("STRING", {"default": "", "tooltip": "Depth reference URL. | 深度参考图 URL。"}),
            "dw": (
                "FLOAT",
                {"default": -1.0, "min": -1.0, "max": 100.0, "step": 0.1},
            ),
            "repeat": (
                "INT",
                {"default": 0, "min": 0, "max": 40, "step": 1},
            ),
            "raw": ("BOOLEAN", {"default": False}),
            "draft": ("BOOLEAN", {"default": False}),
            "hd": ("BOOLEAN", {"default": False, "tooltip": "V9 HD ratio: 1:4 to 4:1. | V9 高清比例为 1:4 至 4:1。"}),
            "stop": (
                "INT",
                {"default": 0, "min": 0, "max": 100, "step": 1},
            ),
            "extra": (
                "STRING",
                {"default": "", "tooltip": "Optional native MJ flags. | 可选原生 MJ 参数。"},
            ),
            "task_id": (
                "STRING",
                {
                    "default": "",
                    "tooltip": (
                        "Source Midjourney task id; connect a previous node. | "
                        "源 Midjourney 任务 ID，可连接上游节点。"
                    ),
                },
            ),
            "index": (
                "INT",
                {
                    "default": -1,
                    "min": -1,
                    "max": 4,
                    "step": 1,
                    "tooltip": (
                        "Use 1-4 for image actions; Video task mode uses 0-3. | "
                        "图像操作用 1-4，Video 任务模式用 0-3。"
                    ),
                },
            ),
            "custom_id": (
                "STRING",
                {"default": "", "tooltip": "Use an actual customId from buttons_json, not the label. | 填写上游 buttons_json 返回的 customId，不是按钮名称。"},
            ),
            "direction": (
                MIDJOURNEY_DIRECTIONS,
                {"default": "right", "tooltip": "Pan direction. | Pan 平移方向。"},
            ),
            "zoom_ratio": (
                "FLOAT",
                {"default": 2.0, "min": 1.0, "max": 2.0, "step": 0.1},
            ),
            "modal_mode": (
                MIDJOURNEY_MODAL_MODES,
                {
                    "default": "region",
                    "tooltip": "Region uses a mask; outpaint sends no mask. | region 使用遮罩，outpaint 不发送遮罩。",
                },
            ),
            "video_type": (
                MIDJOURNEY_VIDEO_TYPES,
                {"default": "vid_1.1_i2v_480"},
            ),
            "animate_mode": (
                MIDJOURNEY_ANIMATE_MODES,
                {"default": "manual"},
            ),
            "motion": (
                MIDJOURNEY_MOTIONS,
                {"default": "high"},
            ),
            "batch_size": (
                MIDJOURNEY_BATCH_SIZES,
                {"default": 1},
            ),
            "metadata_json": (
                "STRING",
                {
                    "multiline": True,
                    "default": "",
                    "tooltip": "Optional JSON object stored with the task. | 可选任务 metadata JSON。",
                },
            ),
        }
        for i in range(1, MAX_MIDJOURNEY_IMAGES + 1):
            required[f"image_url{i}"] = (
                "STRING",
                {
                    "default": "",
                    "tooltip": (
                        f"Public image URL or image data URL {i}. | "
                        f"公网图片或 data URL {i}。"
                    ),
                },
            )
        required["end_url"] = (
            "STRING",
            {"default": "", "tooltip": "Optional public video end-frame URL. | 可选结束帧 URL。"},
        )
        required["mask_url"] = (
            "STRING",
            {"default": "", "tooltip": "Optional modal mask URL or data URL. | 可选 Modal 遮罩 URL。"},
        )
        return {"required": required, "optional": optional}

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        operation=None,
        speed=None,
        version=None,
        dimensions=None,
        quality=None,
        direction=None,
        modal_mode=None,
        video_type=None,
        animate_mode=None,
        motion=None,
        batch_size=None,
        index=None,
        size=None,
        custom_size=None,
        strict=False,
        **kwargs,
    ):
        operation = _normalize_midjourney_operation(operation)
        if operation not in MIDJOURNEY_ACTION_SPECS:
            return f"unsupported Midjourney operation: {operation}"
        enum_values = {
            "speed": (speed, MIDJOURNEY_SPEEDS),
            "version": (version, MIDJOURNEY_VERSIONS),
            "dimensions": (dimensions, MIDJOURNEY_DIMENSIONS),
            "quality": (quality, MIDJOURNEY_QUALITIES),
            "direction": (direction, MIDJOURNEY_DIRECTIONS),
            "modal_mode": (modal_mode, MIDJOURNEY_MODAL_MODES),
            "video_type": (video_type, MIDJOURNEY_VIDEO_TYPES),
            "animate_mode": (animate_mode, MIDJOURNEY_ANIMATE_MODES),
            "motion": (motion, MIDJOURNEY_MOTIONS),
        }
        for field, (value, allowed) in enum_values.items():
            if value is not None and value not in allowed:
                return f"unsupported {field}: {value}"
        if batch_size is not None and int(batch_size) not in MIDJOURNEY_BATCH_SIZES:
            return "batch_size must be 1, 2, or 4"
        if index is not None and not -1 <= int(index) <= 4:
            return "index must be between -1 and 4"
        supports_size = (
            "size" in MIDJOURNEY_ACTION_SPECS[operation]["allowed_fields"]
        )
        should_validate_size = (
            size is not None
            and (
                str(size).strip() != "custom"
                or strict
                or str(custom_size or "").strip()
            )
        )
        resolved_size = "1:1"
        if supports_size and should_validate_size:
            try:
                resolved_size = cls._resolve_size(size, custom_size)
            except SeedanceAPIError as error:
                return str(error)
        if strict and operation in {"midjourney-imagine", "midjourney-edits"}:
            try:
                cls._check_v9(operation, version, speed, resolved_size, kwargs)
            except SeedanceAPIError as error:
                return str(error)
        return True

    @property
    def _log_prefix(self) -> str:
        return "Midjourney_Multi_Action"

    @staticmethod
    def _text(value: Any) -> str:
        return str(value or "").strip()

    @staticmethod
    def _is_aspect_ratio(value: str) -> bool:
        parts = value.split(":")
        return (
            len(parts) == 2
            and all(part.isdigit() for part in parts)
            and all(int(part) > 0 for part in parts)
        )

    @classmethod
    def _resolve_size(cls, size: Any, custom_size: Any = "") -> str:
        selected = cls._text(size)
        if selected in {"", "unset"}:
            return "1:1"
        resolved = cls._text(custom_size) if selected == "custom" else selected
        if not cls._is_aspect_ratio(resolved):
            raise SeedanceAPIError(
                "size must be a positive w:h ratio, for example 16:9 | "
                "画面比例必须为正整数 w:h 格式，例如 16:9"
            )
        return resolved

    def _update_progress(self, pbar, value: float):
        if pbar is not None:
            try:
                pbar.update_absolute(int(value), 100)
            except Exception:
                pass

    @staticmethod
    def _media_reference(value: Any, field: str) -> str:
        text = str(value or "").strip()
        if not text:
            return ""
        if not text.startswith(("http://", "https://", "data:image/")):
            raise SeedanceAPIError(
                f"{field} must be an http(s) URL or image data URL | "
                f"{field} 必须是 http(s) URL 或图片 data URL"
            )
        return text

    def _collect_materials(
        self,
        operation: str,
        kwargs: Dict[str, Any],
        config: Dict[str, Any],
        progress_cb,
    ) -> Dict[str, Any]:
        direct_image_actions = {
            "midjourney-imagine",
            "midjourney-blend",
            "midjourney-describe",
            "midjourney-edits",
            "midjourney-video",
        }
        local_jobs = 0
        if operation in direct_image_actions:
            local_jobs += sum(
                1
                for i in range(1, MAX_MIDJOURNEY_IMAGES + 1)
                if kwargs.get(f"image{i}") is not None
            )
        if operation == "midjourney-video" and kwargs.get("end_image") is not None:
            local_jobs += 1
        if (
            operation == "midjourney-modal"
            and self._text(kwargs.get("modal_mode")) == "region"
            and kwargs.get("mask") is not None
        ):
            local_jobs += 1

        uploaded = 0
        image_urls: List[str] = []
        if operation in direct_image_actions:
            for i in range(1, MAX_MIDJOURNEY_IMAGES + 1):
                image = kwargs.get(f"image{i}")
                image_url = self._media_reference(
                    kwargs.get(f"image_url{i}"), f"image_url{i}"
                )
                if image is not None and image_url:
                    raise SeedanceAPIError(
                        f"image{i} and image_url{i} cannot both be used | "
                        f"第 {i} 槽不能同时连接本地图片和填写 URL"
                    )
                if image is not None:
                    image_url = upload_media(
                        image_to_png_bytes(image),
                        f"midjourney_image_{i}.png",
                        "image/png",
                        config,
                        logger_prefix=self._log_prefix,
                    )
                    uploaded += 1
                    progress_cb(uploaded / max(local_jobs, 1))
                if image_url:
                    image_urls.append(image_url)

        end_url = ""
        if operation == "midjourney-video":
            end_image = kwargs.get("end_image")
            end_url = self._media_reference(kwargs.get("end_url"), "end_url")
            if end_image is not None and end_url:
                raise SeedanceAPIError(
                    "end_image and end_url cannot both be used | "
                    "结束帧不能同时连接本地图片和填写 URL"
                )
            if end_image is not None:
                end_url = upload_media(
                    image_to_png_bytes(end_image),
                    "midjourney_end_frame.png",
                    "image/png",
                    config,
                    logger_prefix=self._log_prefix,
                )
                uploaded += 1
                progress_cb(uploaded / max(local_jobs, 1))

        mask_url = ""
        if operation == "midjourney-modal":
            modal_mode = self._text(kwargs.get("modal_mode")) or "region"
            mask = kwargs.get("mask")
            if modal_mode == "outpaint":
                mask = None
                supplied_mask_url = ""
            else:
                supplied_mask_url = self._media_reference(
                    kwargs.get("mask_url"), "mask_url"
                )
            if modal_mode != "outpaint" and mask is not None and supplied_mask_url:
                raise SeedanceAPIError(
                    "mask and mask_url cannot both be used | "
                    "遮罩不能同时连接本地 MASK 和填写 URL"
                )
            if mask is not None:
                supplied_mask_url = upload_media(
                    mask_to_midjourney_png_bytes(mask),
                    "midjourney_mask.png",
                    "image/png",
                    config,
                    logger_prefix=self._log_prefix,
                )
                uploaded += 1
                progress_cb(uploaded / max(local_jobs, 1))
            mask_url = supplied_mask_url
            if modal_mode == "region" and not mask_url:
                raise SeedanceAPIError(
                    "midjourney-modal region mode requires a mask | "
                    "midjourney-modal 局部重绘模式必须提供遮罩"
                )

        if local_jobs == 0:
            progress_cb(1.0)
        return {
            "image_urls": image_urls,
            "end_url": end_url,
            "mask_url": mask_url,
        }

    def _metadata(self, raw_value: Any) -> Optional[Dict[str, Any]]:
        text = self._text(raw_value)
        if not text:
            return None
        try:
            value = json.loads(text)
        except (TypeError, ValueError) as error:
            raise SeedanceAPIError(
                f"metadata_json must be valid JSON: {error}"
            ) from error
        if not isinstance(value, dict):
            raise SeedanceAPIError("metadata_json must contain a JSON object")
        return value

    @staticmethod
    def _check_v9(
        operation: str, version: Optional[str], speed: Optional[str], size: str, values: Dict[str, Any]
    ) -> bool:
        """Check structured and native flags before uploads, including concurrent submits."""
        text = f"{values.get('prompt') or ''} {values.get('extra') or ''}"
        versions = set(re.findall(r"(?<!\S)--(?:v|version)(?:\s+|=)(\d+(?:\.\d+)?)(?=\s|$)", text, re.I))
        if version != "9" and "9" not in versions:
            return False
        if operation != "midjourney-imagine":
            raise SeedanceAPIError("V9 requires Imagine; edit the resulting image using v8.2 | V9 仅支持 Imagine，编辑请用 v8.2")
        if version not in (None, "", "unset", "9") or versions - {"9"}:
            raise SeedanceAPIError("Conflicting V9 version flags | 请移除冲突的提示词版本标记，或将版本设为 unset")
        flags = set(re.findall(r"(?<!\S)--([a-z][a-z0-9_-]*)(?=\s|=|$)", text.lower()))
        if speed == "relax" or "relax" in flags:
            raise SeedanceAPIError("V9 requires fast speed | V9 请使用 fast，不支持 relax")
        # The legacy quality widget always supplies a value (default 1). Omit it,
        # but do not silently discard explicit native flags or linked references.
        invalid = flags & {"niji", "draft", "q", "quality", "cref", "cw", "dref", "dw", "stop"}
        invalid.update(k for k in ("niji", "draft") if values.get(k))
        invalid.update(k for k in ("cref", "dref") if str(values.get(k) or "").strip())
        invalid.update(k for k in ("cw", "dw") if values.get(k) is not None and float(values[k]) >= 0)
        if int(values.get("stop") or 0) > 0:
            invalid.add("stop")
        if invalid:
            raise SeedanceAPIError("V9 unsupported options | V9 请移除或关闭：" + ", ".join(sorted(invalid)))
        if values.get("hd") or "hd" in flags:
            w, h = map(int, size.split(":"))
            if max(w, h) > 4 * min(w, h):
                raise SeedanceAPIError("V9 HD aspect ratio must be between 1:4 and 4:1 | V9 高清比例为 1:4 至 4:1")
        return True

    @staticmethod
    def _validate_structured_compatibility(payload: Dict[str, Any], operation: str):
        """Validate documented version gates for structured Imagine flags."""
        if operation not in {"midjourney-imagine", "midjourney-edits"}:
            return
        version = str(payload.get("version") or "").strip()
        niji = bool(payload.get("niji"))
        prompt = str(payload.get("prompt") or "")
        flag_text = prompt + " " + str(payload.get("extra") or "")
        niji8_prompt = bool(re.search(r"(?<!\S)--niji\s+8(?=\s|$)", prompt, re.I))
        if version in MIDJOURNEY_LEGACY_NIJI_CHOICES:
            if niji8_prompt:
                raise SeedanceAPIError("Remove conflicting --niji 8 to use the selected Niji version")
            # The API documents numeric version plus niji=true for these two models.
            payload["version"] = version = MIDJOURNEY_LEGACY_NIJI_CHOICES[version]
            payload["niji"] = niji = True
        explicit_version_flag = re.search(
            r"(?<!\S)--(?:niji|v|version)(?:\s+|=)\d+(?:\.\d+)?(?=\s|$)", flag_text, re.I
        )
        if niji and not version and not explicit_version_flag:
            # The upstream default is Niji 7. Select Niji 8 explicitly for the node's toggle.
            payload["version"] = version = "8"
        niji8 = niji8_prompt or version == MIDJOURNEY_NIJI8 or niji and version == "8"
        flags = set(re.findall(r"(?<!\S)--([a-z][a-z0-9_-]*)(?=\s|=|$)",
                               flag_text, re.I))
        flags = {flag.lower() for flag in flags}
        draft = bool(payload.get("draft") or "draft" in flags)
        hd = bool(payload.get("hd") or "hd" in flags)

        if draft and hd:
            raise SeedanceAPIError("hd and draft cannot be used together | 高清与草图不能同时使用")
        if niji8:
            if niji8_prompt:
                # Structured version otherwise overrides the documented prompt-based selection.
                if flags & {"v", "version"}:
                    raise SeedanceAPIError("Use --niji 8 without a conflicting --v / --version")
                payload.pop("version", None)
                payload.pop("niji", None)
            elif version == MIDJOURNEY_NIJI8:
                payload.pop("niji", None)
            # The required quality widget defaults to 1 for legacy versions; Niji 8 has no quality control.
            payload.pop("quality", None)
            for field in ("cref", "cw", "dref", "dw", "stop"):
                if field in payload or field in flags:
                    raise SeedanceAPIError(f"{field} is not supported on Niji 8 | Niji 8 不支持 {field}")
            if flags & {"q", "quality"}:
                raise SeedanceAPIError("quality is not supported on Niji 8 | Niji 8 不支持质量参数")
            if "size" in payload:
                width, height = map(int, payload["size"].split(":"))
                if max(width, height) > 14 * min(width, height):
                    raise SeedanceAPIError("Niji 8 aspect ratio must be between 1:14 and 14:1")
            if payload.get("iw", 0) > 2:
                raise SeedanceAPIError("Niji 8 image weight (iw) must be between 0 and 2")
            if operation == "midjourney-edits" and draft:
                raise SeedanceAPIError("Niji 8 instruction editing does not support draft; use Imagine")
            return

        if niji and version and version not in {"5", "6", "7"}:
            raise SeedanceAPIError(
                "niji requires version 5, 6, or 7 when version is supplied | "
                "启用 niji 时，version 只能为 5、6 或 7"
            )
        if niji and payload.get("iw", 0) > 2:
            raise SeedanceAPIError("Niji image weight (iw) must be between 0 and 2")
        if payload.get("raw") and version == "5":
            raise SeedanceAPIError(
                "raw requires version 5.1 or newer | raw 需要 version 5.1 或更高"
            )
        if (
            draft
            and (niji or version and version not in {"7", "8.1", "8.2"})
        ):
            raise SeedanceAPIError(
                "draft requires Midjourney 7/8.1/8.2 or Niji 8 | 草图需用支持的版本"
            )
        if hd and (niji or version and version not in {"8.1", "8.2"}):
            raise SeedanceAPIError(
                "hd supports only version 8.1 or 8.2 | "
                "hd 仅支持 version 8.1 或 8.2"
            )
        if "stop" in payload and version:
            supported = {"5", "6"} if niji else {
                "5", "5.1", "5.2", "6", "6.1"
            }
            if version not in supported:
                family = "Niji" if niji else "Midjourney"
                raise SeedanceAPIError(
                    f"stop is not supported by {family} version {version} | "
                    f"{family} version {version} 不支持 stop"
                )

    def _build_payload(
        self,
        operation: str,
        materials: Dict[str, Any],
        **kwargs,
    ) -> Dict[str, Any]:
        operation = _normalize_midjourney_operation(operation)
        if operation not in MIDJOURNEY_ACTION_SPECS:
            raise SeedanceAPIError(
                f"unsupported Midjourney operation: {operation}"
            )
        spec = MIDJOURNEY_ACTION_SPECS[operation]
        allowed = set(spec["allowed_fields"])
        payload: Dict[str, Any] = {}

        prompt = self._text(kwargs.get("prompt"))
        if "prompt" in allowed and prompt:
            payload["prompt"] = prompt
        image_urls = list(materials.get("image_urls") or [])
        if "image_urls" in allowed and image_urls:
            payload["image_urls"] = image_urls

        task_id = self._text(kwargs.get("task_id"))
        if "task_id" in allowed and task_id:
            payload["task_id"] = task_id

        custom_id = self._text(kwargs.get("custom_id"))
        if "custom_id" in allowed and custom_id:
            payload["custom_id"] = custom_id

        raw_index = kwargs.get("index")
        index = int(raw_index) if raw_index is not None else -1
        if "index" in allowed and index >= 0 and not custom_id:
            payload["index"] = index

        speed = self._text(kwargs.get("speed"))
        if "speed" in allowed and speed and speed != "unset":
            payload["speed"] = speed

        if "size" in allowed:
            payload["size"] = self._resolve_size(
                kwargs.get("size"),
                kwargs.get("custom_size"),
            )
        size = self._text(payload.get("size"))
        dimensions = self._text(kwargs.get("dimensions"))
        if "dimensions" in allowed and dimensions and dimensions != "unset" and not size:
            payload["dimensions"] = dimensions

        if "direction" in allowed and not custom_id:
            direction = self._text(kwargs.get("direction"))
            if direction and direction != "unset":
                payload["direction"] = direction
        if "zoom_ratio" in allowed and not custom_id:
            zoom_ratio = float(kwargs.get("zoom_ratio") or 2.0)
            if not 1.0 <= zoom_ratio <= 2.0:
                raise SeedanceAPIError("zoom_ratio must be between 1.0 and 2.0")
            payload["zoom_ratio"] = zoom_ratio

        if "mask_url" in allowed and materials.get("mask_url"):
            payload["mask_url"] = materials["mask_url"]
        if "end_url" in allowed and materials.get("end_url"):
            payload["end_url"] = materials["end_url"]

        if operation == "midjourney-video":
            payload["video_type"] = self._text(kwargs.get("video_type"))
            payload["animate_mode"] = self._text(kwargs.get("animate_mode"))
            payload["motion"] = self._text(kwargs.get("motion"))
            payload["batch_size"] = int(kwargs.get("batch_size") or 1)

        v9 = operation in {"midjourney-imagine", "midjourney-edits"} and self._check_v9(
            operation, kwargs.get("version"), speed, size, kwargs
        )
        if v9:
            payload["speed"] = "fast"
            if kwargs.get("thinking"):
                payload["thinking"] = True

        enum_fields = ("version",) if v9 else ("quality", "version")
        for field in enum_fields:
            if field in allowed:
                value = self._text(kwargs.get(field))
                if value and value != "unset":
                    payload[field] = value
        for field in (
            "style",
            "negative_prompt",
            "cref",
            "sref",
            "personalize",
            "dref",
            "extra",
        ):
            if field not in allowed:
                continue
            value = self._text(kwargs.get(field))
            if value:
                if field == "sref":
                    for ref in value.split():
                        if ref != "random" and not ref.isdecimal():
                            self._media_reference(ref, field)
                elif field in {"cref", "dref"}:
                    value = self._media_reference(value, field)
                payload[field] = value

        sentinel_ints = {
            "seed": -1,
            "stylize": -1,
            "chaos": -1,
            "weird": -1,
            "cw": -1,
            "sw": -1,
            "repeat": 0,
            "stop": 0,
        }
        for field, sentinel in sentinel_ints.items():
            if field in allowed:
                value = int(kwargs.get(field) if kwargs.get(field) is not None else sentinel)
                if value > sentinel:
                    payload[field] = value
        if payload.get("repeat") == 1:
            raise SeedanceAPIError("repeat must be 0 (unset) or 2-40")
        if "stop" in payload and payload["stop"] < 10:
            raise SeedanceAPIError("stop must be 0 (unset) or 10-100")

        for field in ("iw", "dw"):
            if field in allowed:
                value = float(kwargs.get(field) if kwargs.get(field) is not None else -1.0)
                if value >= 0:
                    payload[field] = value
        for field in ("tile", "niji", "raw", "draft", "hd"):
            if field in allowed and bool(kwargs.get(field, False)):
                payload[field] = True

        if not v9:
            self._validate_structured_compatibility(payload, operation)

        if "metadata" in allowed:
            metadata = self._metadata(kwargs.get("metadata_json"))
            if metadata is not None:
                payload["metadata"] = metadata

        if operation == "midjourney-blend" and not 2 <= len(image_urls) <= 4:
            raise SeedanceAPIError(
                "midjourney-blend requires 2-4 images | "
                "midjourney-blend 必须提供 2-4 张图片"
            )
        if operation == "midjourney-describe" and len(image_urls) != 1:
            raise SeedanceAPIError(
                "midjourney-describe requires exactly one image | "
                "midjourney-describe 必须提供一张图片"
            )

        missing = [
            field
            for field in spec["required_fields"]
            if field not in payload
            or payload[field] is None
            or payload[field] == ""
            or payload[field] == []
        ]
        if missing:
            raise SeedanceAPIError(
                f"{operation} requires: {', '.join(missing)} | "
                f"{operation} 缺少必填参数：{', '.join(missing)}"
            )
        for field_group in spec["required_one_of"]:
            if not any(
                field in payload and payload[field] not in ("", None, [])
                for field in field_group
            ):
                fields = " or ".join(field_group)
                raise SeedanceAPIError(
                    f"{operation} requires {fields} | "
                    f"{operation} 必须提供 {fields}"
                )

        if operation == "midjourney-imagine" and len(image_urls) > 4:
            raise SeedanceAPIError("midjourney-imagine accepts at most 4 images")
        if operation == "midjourney-edits" and not 1 <= len(image_urls) <= 4:
            raise SeedanceAPIError(
                "midjourney-edits requires 1-4 images | "
                "midjourney-edits 必须提供 1-4 张图片"
            )

        one_based_actions = {
            "midjourney-upscale",
            "midjourney-variation",
            "midjourney-high-variation",
            "midjourney-low-variation",
            "midjourney-remix-strong",
            "midjourney-remix-subtle",
        }
        if (
            operation in one_based_actions
            and "custom_id" not in payload
            and not 1 <= int(payload.get("index", -1)) <= 4
        ):
            raise SeedanceAPIError(
                f"{operation} index must be 1-4 | {operation} 的 index 必须为 1-4"
            )
        if (
            operation in {"midjourney-zoom", "midjourney-pan", "midjourney-inpaint"}
            and "index" in payload
            and not 1 <= int(payload["index"]) <= 4
        ):
            raise SeedanceAPIError(
                f"{operation} index must be 1-4 when supplied"
            )

        if operation == "midjourney-video":
            has_images = bool(payload.get("image_urls"))
            has_task = bool(payload.get("task_id"))
            if has_images == has_task:
                raise SeedanceAPIError(
                    "midjourney-video requires exactly one source: image or task_id | "
                    "midjourney-video 必须且只能选择首帧图片或任务 ID"
                )
            if has_images and len(payload["image_urls"]) != 1:
                raise SeedanceAPIError(
                    "midjourney-video accepts exactly one start image"
                )
            if has_images and not prompt:
                raise SeedanceAPIError(
                    "midjourney-video direct image mode requires prompt"
                )
            if payload["animate_mode"] == "auto":
                if not has_task or "index" not in payload:
                    raise SeedanceAPIError(
                        "midjourney-video auto mode requires task_id and index 0-3"
                    )
            if has_images and "index" in payload:
                raise SeedanceAPIError(
                    "midjourney-video index is only valid with task_id"
                )
            if has_task and "index" in payload and not 0 <= payload["index"] <= 3:
                raise SeedanceAPIError(
                    "midjourney-video task index must be 0-3"
                )
            if payload["batch_size"] not in MIDJOURNEY_BATCH_SIZES:
                raise SeedanceAPIError(
                    "midjourney-video batch_size must be 1, 2, or 4"
                )
            has_end = bool(payload.get("end_url"))
            is_start_end = "_start_end_" in payload["video_type"]
            if has_end and not is_start_end:
                resolution = "720" if "720" in payload["video_type"] else "480"
                payload["video_type"] = f"vid_1.1_i2v_start_end_{resolution}"
            elif is_start_end and not has_end:
                raise SeedanceAPIError(
                    "start/end video_type requires end_image or end_url"
                )

        return {
            key: value
            for key, value in payload.items()
            if key in allowed
        }

    @staticmethod
    def _response_status(response: Dict[str, Any]) -> str:
        if not isinstance(response, dict):
            return ""
        data = response.get("data")
        if isinstance(data, list):
            data = next((item for item in data if isinstance(item, dict)), {})
        if isinstance(data, dict):
            return str(data.get("status") or "").strip().upper()
        return str(response.get("status") or "").strip().upper()

    def _make_error_result(self, error_msg: str) -> Dict[str, Any]:
        response_str = json.dumps({"error": error_msg}, ensure_ascii=False, indent=2)
        error_image = make_error_image(error_msg)
        error_video = make_error_video(error_msg)
        return {
            "ui": {"text": ["", "", "", "", response_str]},
            "result": (
                error_image,
                None,
                None,
                None,
                None,
                error_video,
                None,
                None,
                None,
                "",
                "",
                "[]",
                "",
                "[]",
                "",
                "[]",
                response_str,
            ),
        }

    def execute(
        self,
        operation: str,
        prompt: str = "",
        api_config=None,
        skip_error: bool = False,
        **kwargs,
    ):
        all_kwargs = {**kwargs, "prompt": prompt}
        try:
            return self._execute_inner(
                operation=operation,
                api_config=api_config,
                **all_kwargs,
            )
        except Exception as error:
            if skip_error:
                error_msg = f"{self._log_prefix}: {error}"
                print(f"[{self._log_prefix}] skip_error=True: {type(error).__name__}")
                return self._make_error_result(error_msg)
            raise

    def _execute_inner(
        self,
        operation: str,
        api_config=None,
        **kwargs,
    ):
        operation = _normalize_midjourney_operation(operation)
        validation = self.VALIDATE_INPUTS(operation=operation, strict=True, **kwargs)
        if validation is not True:
            raise SeedanceAPIError(validation)

        spec = MIDJOURNEY_ACTION_SPECS[operation]
        config = get_config(api_config)
        pbar = _make_progress_bar(100)
        self._update_progress(pbar, 0)

        materials = self._collect_materials(
            operation,
            kwargs,
            config,
            lambda fraction: self._update_progress(pbar, fraction * 15),
        )
        payload = self._build_payload(operation, materials, **kwargs)
        self._update_progress(pbar, 15)

        submitted_task_id, submit_response = submit_midjourney_action(
            spec["action"],
            payload,
            config,
            logger_prefix=self._log_prefix,
        )
        self._update_progress(pbar, 20)

        final_response = submit_response
        submit_extracted = extract_midjourney_results(submit_response)
        submit_status = self._response_status(submit_response)
        submit_is_complete = submit_status in {
            "SUCCESS",
            "SUCCEEDED",
            "COMPLETED",
            "COMPLETE",
        }
        submit_is_modal = submit_status == "MODAL"
        submit_has_sync_result = (
            spec["execution_mode"] == "sync_or_async"
            and bool(self._text(submit_extracted.get("text")))
        )
        if (
            submitted_task_id
            and not submit_is_complete
            and not submit_is_modal
            and not submit_has_sync_result
        ):
            final_response = poll_midjourney_task(
                submitted_task_id,
                config,
                on_progress=lambda progress: self._update_progress(
                    pbar, 20 + progress / 100.0 * 60
                ),
                logger_prefix=self._log_prefix,
                stop_on_modal=spec["execution_mode"] == "modal_stage",
            )
        elif (
            not submitted_task_id
            and spec["execution_mode"] not in {"sync_or_async"}
        ):
            raise SeedanceAPIError(
                f"{operation} returned no task id"
            )
        self._update_progress(pbar, 82)

        extracted = extract_midjourney_results(final_response)
        result_task_id = submitted_task_id or extracted["task_id"]
        if spec["execution_mode"] == "modal_stage":
            final_status = self._response_status(final_response)
            if final_status != "MODAL":
                raise SeedanceAPIError(
                    "midjourney-inpaint did not reach MODAL state"
                )

        image_objects: List[Any] = []
        image_paths: List[str] = []
        video_objects: List[Any] = []
        video_paths: List[str] = []
        download_warnings: List[Dict[str, Any]] = []
        successful_downloads = 0

        image_urls = list(extracted.get("image_urls") or [])
        grid_url = self._text(extracted.get("grid_image_url"))
        video_urls = list(extracted.get("video_urls") or [])
        artifact_count = max(
            1,
            len(image_urls) + (1 if grid_url else 0) + len(video_urls),
        )
        artifact_index = 0

        for url in image_urls:
            artifact_index += 1
            path = ""
            image = None
            try:
                image, path = download_image_with_path(
                    url, logger_prefix=self._log_prefix
                )
                successful_downloads += 1
            except Exception as error:
                download_warnings.append(
                    {
                        "artifact_index": artifact_index,
                        "kind": "image",
                        "error": type(error).__name__,
                    }
                )
            image_objects.append(image)
            image_paths.append(path)
            self._update_progress(
                pbar, 82 + artifact_index / artifact_count * 15
            )

        grid_image = None
        grid_path = ""
        if grid_url:
            artifact_index += 1
            try:
                grid_image, grid_path = download_image_with_path(
                    grid_url, logger_prefix=self._log_prefix
                )
                successful_downloads += 1
            except Exception as error:
                download_warnings.append(
                    {
                        "artifact_index": artifact_index,
                        "kind": "grid_image",
                        "error": type(error).__name__,
                    }
                )
            self._update_progress(
                pbar, 82 + artifact_index / artifact_count * 15
            )

        for url in video_urls:
            artifact_index += 1
            path = ""
            video = None
            try:
                video, path = download_video_with_path(
                    url, logger_prefix=self._log_prefix
                )
                successful_downloads += 1
            except Exception as error:
                download_warnings.append(
                    {
                        "artifact_index": artifact_index,
                        "kind": "video",
                        "error": type(error).__name__,
                    }
                )
            video_objects.append(video)
            video_paths.append(path)
            self._update_progress(
                pbar, 82 + artifact_index / artifact_count * 15
            )

        has_artifacts = bool(image_urls or grid_url or video_urls)
        if has_artifacts and successful_downloads == 0:
            raise SeedanceAPIError(
                "All Midjourney result artifacts failed to download | "
                "Midjourney 结果文件全部下载失败"
            )
        if (
            not has_artifacts
            and spec["result_family"] in {"image", "video"}
        ):
            raise SeedanceAPIError(
                f"{operation} completed without downloadable media"
            )

        text = self._text(extracted.get("text"))
        if spec["result_family"] == "text" and not text:
            raise SeedanceAPIError(
                f"{operation} completed without text output"
            )

        all_urls = [
            *image_urls,
            *([grid_url] if grid_url else []),
            *video_urls,
        ]
        result_paths = [
            *image_paths,
            *([grid_path] if grid_url else []),
            *video_paths,
        ]
        primary_url = all_urls[0] if all_urls else ""
        primary_path = result_paths[0] if result_paths else ""
        response_payload = final_response
        if download_warnings:
            response_payload = dict(final_response)
            response_payload["_seedance_local"] = {
                "download_warnings": download_warnings
            }
        response_str = json.dumps(
            response_payload, ensure_ascii=False, indent=2
        )
        buttons_str = json.dumps(
            extracted.get("buttons") or [], ensure_ascii=False
        )
        urls_str = json.dumps(all_urls, ensure_ascii=False)
        paths_str = json.dumps(result_paths, ensure_ascii=False)
        self._update_progress(pbar, 100)

        padded_images = (image_objects + [None] * 4)[:4]
        padded_videos = (video_objects + [None] * 4)[:4]
        return {
            "ui": {
                "text": [
                    text,
                    primary_url,
                    primary_path,
                    result_task_id,
                    response_str,
                ]
            },
            "result": (
                *padded_images,
                grid_image,
                *padded_videos,
                text,
                primary_url,
                urls_str,
                primary_path,
                paths_str,
                result_task_id,
                buttons_str,
                response_str,
            ),
        }


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------

class AnimaBaseT2I(_ReferenceImageGeneration):
    """Anima Base text-to-image; no upstream seed or references."""

    MAX_REFERENCES = 0
    RATIOS = ["1:1", "2:3", "3:2", "3:4", "4:3", "9:16", "16:9", "21:9"]

    @classmethod
    def controls(cls):
        return {"prompt": ("STRING", {"default": "", "multiline": True}),
                "ratio": (cls.RATIOS, {"default": "1:1"})}

    @classmethod
    def VALIDATE_INPUTS(cls, prompt=None, ratio="1:1", strict=False, **kwargs):
        if prompt is not None and not isinstance(prompt, str) or strict and not (prompt or "").strip():
            return "Anima Base requires a non-empty text prompt"
        if ratio not in cls.RATIOS:
            return "Unsupported Anima Base aspect ratio"
        try:
            preview_models.references(kwargs, 0)
        except SeedanceAPIError:
            return "Anima Base does not accept images"
        return True

    @classmethod
    def build_payload(cls, kwargs, images):
        if images:
            raise SeedanceAPIError("Anima Base does not accept images")
        return {"model": "Anima-base-t2i", "prompt": kwargs["prompt"].strip(),
                "metadata": {"ratio": kwargs.get("ratio", "1:1")}}


class Hunyuan3DV36:
    CATEGORY = "Seedance/3D"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("FILE_3D_GLB", "STRING", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("model_3d", "model_url", "local_path", "task_id", "response", "files_json")
    prepare = staticmethod(dec02_models.hunyuan)

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "model": (dec02_models.H3D, {"default": dec02_models.H3D[0]}),
            "prompt": ("STRING", {"default": "", "multiline": True, "tooltip": "Required for text-to-3D, max 1024 characters"}),
            "generate_type": (["Normal", "Geometry"], {"default": "Normal"}),
            "face_count": ("INT", {"default": 2000000, "min": 1000, "max": 2000000, "step": 1}),
            "face_strict_mode": ("BOOLEAN", {"default": False}),
            "enable_pbr": ("BOOLEAN", {"default": False}),
            "texture_resolution": (dec02_models.TEXTURES, {"default": "4k"}),
            "texture_format": (dec02_models.TEXTURE_FORMATS, {"default": "jpeg"}),
            "seamless_texture": ("BOOLEAN", {"default": False}),
            "style": (dec02_models.STYLES, {"default": "api_default"}),
            "views": ("STRING", {"default": "", "tooltip": "Extra views in socket order: left,right,back,top,bottom,left_front,right_front. image1 is front."}),
            "bake_lighting": ("BOOLEAN", {"default": False}),
            "ao_strength": ("FLOAT", {"default": 0., "min": 0., "max": 1., "step": .01}),
        }, "optional": {**{f"image{i}": ("IMAGE",) for i in range(1, 9)},
                         "api_config": ("SEEDANCE_CONFIG",), "skip_error": ("BOOLEAN", {"default": False})}}

    def execute(self, skip_error=False, **kwargs):
        tag = "Hunyuan3D_v3_6"
        try:
            body, media = self.prepare(kwargs)
            config = get_config(kwargs.get("api_config"))
            _dec02_upload(body, media, config, tag)
            task = submit_3d_task(body, config, logger_prefix=tag)
            bar = _make_progress_bar(100)
            final = poll_3d_task(task, config, logger_prefix=tag, on_progress=(
                lambda progress: bar.update_absolute(int(progress), 100) if bar else None))
            url = extract_3d_url(final)
            path = download_glb(url, logger_prefix=tag)
            exported = dec02_models.content(final).get("file_urls") or []
            response = json.dumps(final, ensure_ascii=False)
            return {"ui": {"text": [url, path, response]},
                    "result": (file3d_from_path(path), url, path, task, response, json.dumps(exported, ensure_ascii=False))}
        except Exception as exc:
            if not skip_error:
                raise
            return {"result": (placeholder_file3d(tag), "", "", "", json.dumps({"error": str(exc)}, ensure_ascii=False), "[]")}


def _dec02_upload(body, media, config, tag):
    for field, name, mime, data in media:
        value = upload_media(data, name, mime, config, logger_prefix=tag)
        if field == "images":
            body.setdefault(field, []).append(value)
        elif field == "video_url":
            body["metadata"][field] = value
        else:
            body["metadata"].setdefault(field, []).append(value)


class _SeedAudio15:
    CATEGORY = "Seedance/Audio"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("AUDIO", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("audio", "audio_url", "audio_path", "task_id", "response")

    @classmethod
    def INPUT_TYPES(cls):
        required, optional = {}, {}
        if cls.MODE == "voice":
            required["model"] = (dec02_models.VOICES, {"default": dec02_models.VOICES[0]})
        if cls.MODE != "dubbing":
            required["prompt"] = ("STRING", {"default": "", "multiline": True,
                "tooltip": "Use the full spoken lines for video voice-over | 视频配音请填写完整台词"})
            formats = dec02_models.AUDIO_FORMATS[:2] if cls.MODE == "separation" else dec02_models.AUDIO_FORMATS
            required["format"] = (formats, {"default": "wav"})
            required["sample_rate"] = (dec02_models.RATES, {"default": "44100", "tooltip": "ogg_opus requires 48000 Hz"})
            if cls.MODE != "separation":
                for name, lo, hi in (("speech_rate", -50, 100), ("loudness_rate", -50, 100), ("pitch_rate", -12, 12)):
                    required[name] = ("INT", {"default": 0, "min": lo, "max": hi})
        if cls.MODE in ("voice", "dubbing"):
            optional["video"] = ("VIDEO",)
            required["video_url"] = ("STRING", {"default": "", "tooltip": "Public MP4/MOV URL instead of a connected VIDEO"})
        if cls.MODE == "dubbing":
            required["target_language"] = (dec02_models.LANGUAGES, {"default": "en"})
            required["dialogue_enhancement"] = (dec02_models.ENHANCEMENTS, {"default": "off"})
            required["custom_subtitle_url"] = ("STRING", {"default": "", "tooltip": "Optional public target-language SRT URL"})
        elif cls.MODE == "separation":
            required = {"audio1": ("AUDIO",), **required}
        else:
            if cls.MODE == "generate":
                optional["reference_image"] = ("IMAGE",)
            optional.update({f"audio{i}": ("AUDIO",) for i in range(1, 7)})
        optional.update(api_config=("SEEDANCE_CONFIG",), skip_error=("BOOLEAN", {"default": False}))
        return {"required": required, "optional": optional}

    def execute(self, skip_error=False, **kwargs):
        tag = "Seed_Audio_1_5_" + self.MODE
        try:
            body, media = dec02_models.seed_audio(self.MODE, kwargs)
            config = get_config(kwargs.get("api_config"))
            _dec02_upload(body, media, config, tag)
            is_video = self.MODE == "dubbing"
            submit = submit_legacy_video_task if is_video else submit_audio_task
            poll = poll_legacy_video_task if is_video else poll_audio_task
            task = submit(body, config, logger_prefix=tag)
            bar = _make_progress_bar(100)
            final = poll(task, config, logger_prefix=tag, on_progress=(
                lambda progress: bar.update_absolute(int(progress), 100) if bar else None))
            response = json.dumps(final, ensure_ascii=False)
            content = dec02_models.content(final)
            if is_video:
                url = extract_legacy_video_url(final)
                video = download_video(url, logger_prefix=tag)
                audio_urls = content.get("audio_urls") or []
                audio = [download_audio(u, logger_prefix=tag)[0] for u in audio_urls]
                return {"ui": {"text": [url, response]},
                        "result": (video, audio, url, json.dumps(audio_urls), task, response)}
            urls = extract_audio_urls(final)
            fmt, rate = body["metadata"]["format"], int(body["metadata"]["sample_rate"])
            if self.MODE == "separation":
                audio, paths = zip(*(download_audio(u, output_format=fmt, sample_rate=rate, logger_prefix=tag) for u in urls))
                stems = content.get("stems") or []
                return {"result": (list(audio), json.dumps(urls), json.dumps(list(paths)),
                                   json.dumps(stems, ensure_ascii=False), task, response)}
            audio, path = download_audio(urls[0], output_format=fmt, sample_rate=rate, logger_prefix=tag)
            return {"ui": {"text": [urls[0], path, response]}, "result": (audio, urls[0], path, task, response)}
        except Exception as exc:
            if not skip_error:
                raise
            error = json.dumps({"error": str(exc)}, ensure_ascii=False)
            silent = make_silent_audio()
            if self.MODE == "dubbing":
                return {"result": (make_error_video(tag), [silent], "", "[]", "", error)}
            if self.MODE == "separation":
                return {"result": ([silent], "[]", "[]", "[]", "", error)}
            return {"result": (silent, "", "", "", error)}


class SeedAudio15Generate(_SeedAudio15):
    MODE = "generate"
    MODEL = dec02_models.SA


class SeedAudio15VoiceOver(_SeedAudio15):
    MODE = "voice"


class SeedAudio15Dubbing(_SeedAudio15):
    MODE = "dubbing"
    MODEL = dec02_models.SA + "-video-dubbing"
    RETURN_TYPES = ("VIDEO", "AUDIO", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("video", "dubbed_audio", "video_url", "audio_urls_json", "task_id", "response")
    OUTPUT_IS_LIST = (False, True, False, False, False, False)


class SeedAudio15Separation(_SeedAudio15):
    MODE = "separation"
    MODEL = dec02_models.SA + "-separation"
    RETURN_TYPES = ("AUDIO", "STRING", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("audio_stems", "audio_urls_json", "audio_paths_json", "stems_json", "task_id", "response")
    OUTPUT_IS_LIST = (True, False, False, False, False, False)


class _Dec06Image(SeedanceImageNodeBase):
    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "task_id", "response")
    ALPHA = False

    @classmethod
    def INPUT_TYPES(cls):
        s = dec06_models
        required, optional = {}, {}
        if cls.MODEL in (*s.ALPHA_LIMITS_MP, *s.UPSCALERS):
            required["image1"] = ("IMAGE",)
        if cls.MODEL not in (*s.UPSCALERS, s.BEN3):
            required["prompt"] = ("STRING", {"default": "", "multiline": True})
        if cls.MODEL in (s.FLUX, s.RECRAFT):
            required["aspect_ratio"] = ((["api_default", *s.FLUX_RATIOS], {"default": "api_default"})
                                        if cls.MODEL == s.FLUX else (s.RECRAFT_RATIOS, {"default": "1:1"}))
        if cls.MODEL in (s.KREA2, s.GUANLAN):
            required["ratio"] = (s.KREA2_RATIOS, {"default": "3:4"})
            required["resolution"] = (s.KREA2_RES, {"default": "1k"})
        if cls.MODEL == s.MOSS:
            required["ratio"] = (s.MOSS_RATIOS, {"default": "3:4"})
        if cls.MODEL in s.UPSCALERS:
            required["resolution"] = (["2k", "4k"], {"default": "2k"})
        if cls.MODEL == s.FLUX:
            required.update(resolution=(["api_default", *s.FLUX_RES], {"default": "api_default"}),
                            quality=(["api_default", "high", "low"], {"default": "api_default"}),
                            output_format=(["api_default", "jpeg", "png"], {"default": "api_default"}),
                            seed=("INT", {"default": -1, "min": -1, "max": 2**53 - 1,
                                          "tooltip": "-1 omits API seed | -1 不传 API 种子"}))
            optional.update({f"image{i}": ("IMAGE",) for i in range(1, 11)})
        optional.update(api_config=("SEEDANCE_CONFIG",), skip_error=("BOOLEAN", {"default": False}))
        return {"required": required, "optional": optional}

    @property
    def _log_prefix(self):
        return self.MODEL

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            dec06_models.image_request(cls.MODEL, kwargs, strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    def _make_error_result(self, message):
        output = super()._make_error_result(message)
        if self.ALPHA:
            image = output["result"][0]
            output["result"] += (image.new_zeros(image.shape[:3]),)
        return output

    def _execute_inner(self, **kwargs):
        body, images = dec06_models.image_request(self.MODEL, kwargs, True)
        encoded = dec06_models.encode_images(self.MODEL, images, body)
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)
        def progress(value):
            if pbar:
                pbar.update_absolute(int(value), 100)
        for index, content in encoded:
            body.setdefault("images", []).append(
                upload_media(content, f"image{index}.png", "image/png", config, logger_prefix=self._log_prefix))
        task = submit_image_task(body, config, logger_prefix=self._log_prefix)
        progress(20)
        final = poll_image_task(task, config, on_progress=lambda value: progress(20 + value * .75),
                                logger_prefix=self._log_prefix)
        url = extract_image_url(final)
        if self.ALPHA:
            image, mask = download_image_with_mask(url, logger_prefix=self._log_prefix)
            suffix = (mask,)
        else:
            image = download_image(url, logger_prefix=self._log_prefix)
            suffix = ()
        progress(100)
        response = json.dumps(final, ensure_ascii=False, indent=2)
        return {"ui": {"text": [url, response]}, "result": (image, url, task, response) + suffix}


class RMBG3BackgroundRemoval(_Dec06Image):
    MODEL = dec06_models.RMBG
    ALPHA = True
    RETURN_TYPES = (*_Dec06Image.RETURN_TYPES, "MASK")
    RETURN_NAMES = (*_Dec06Image.RETURN_NAMES, "mask")


class BEN3BackgroundRemoval(_Dec06Image):
    MODEL = dec06_models.BEN3
    ALPHA = True
    RETURN_TYPES = RMBG3BackgroundRemoval.RETURN_TYPES
    RETURN_NAMES = RMBG3BackgroundRemoval.RETURN_NAMES


class ComfyUIMossKrea2(_Dec06Image):
    MODEL = dec06_models.KREA2


class ComfyUIMossPortrait(_Dec06Image):
    MODEL = dec06_models.MOSS


class ComfyUIWonder35(_Dec06Image):
    MODEL = dec06_models.WONDER


class KandinskyImageSR2(_Dec06Image):
    MODEL = dec06_models.KANDINSKY


class Flux31Image(_Dec06Image):
    MODEL = dec06_models.FLUX


class RecraftV2(_Dec06Image):
    MODEL = dec06_models.RECRAFT


class _Dec06Video(_LegacyReferenceVideo):
    @classmethod
    def INPUT_TYPES(cls):
        s = dec06_models
        optional = {"api_config": ("SEEDANCE_CONFIG",), "skip_error": ("BOOLEAN", {"default": False})}
        if cls.FAMILY == "flash":
            return {"required": {"video1": ("VIDEO", {"tooltip": "MP4/MOV, <=60s and long edge <2560px"})},
                    "optional": optional}
        if cls.FAMILY == "aliyun":
            return {"required": {
                "video1": ("VIDEO", {"tooltip": "MP4/MOV，最大 1024 MB，短边至少 360 像素，宽×高 ≤ 3584000。"}),
                "bitrate": ("INT", {"default": 10, "min": 1, "max": 20, "tooltip": "输出码率 Mbps"}),
            }, "optional": optional}
        if cls.FAMILY == "relay":
            return {"required": {
                "video1": ("VIDEO", {"tooltip": "MP4/MOV, <=30 fps, long edge <=1920px, <=60s; shorter at higher resolutions. | 仅 MP4/MOV，帧率、长边和时长受限。"}),
                "detail": ("FLOAT", {"default": 0.75, "min": 0.5, "max": 1.0, "step": 0.01,
                                     "tooltip": "Controls details, not output dimensions. | 调节细节强度，不改变放大倍数。"}),
            }, "optional": optional}
        vivix = cls.FAMILY == "vivix"
        required = {
            "model": (s.VIVIX if vivix else s.PIXVERSE,),
            "prompt": ("STRING", {"default": "", "multiline": True}),
            "seconds": ("INT", {"default": 5, "min": 5 if vivix else 1, "max": 15}),
            "resolution": (s.VIVIX_RES if vivix else s.PIX_RES,),
            "ratio": (s.VIVIX_RATIOS if vivix else s.PIX_RATIOS,),
        }
        if vivix:
            required.update(generation_type=(s.VIVIX_MODES, {"default": "auto", "tooltip":
                "Auto: 1–2 images are frames. Pick reference to use them as references. | 1–2 张图默认视为首尾帧；当参考图用请选择 reference。"}),
                pe_mode=(["standard", "enhanced"], {"default": "standard"}),
                seed=("INT", {"default": -1, "min": -1, "max": 2147483647}))
            optional = {**{f"{kind}{i}": (kind.upper(),) for kind, cap in s.VIVIX_CAPS.items()
                           for i in range(1, cap + 1)}, **optional}
        else:
            required["generate_audio"] = ("BOOLEAN", {"default": True})
            optional = {"image1": ("IMAGE",), **optional}
        # The workflow generator reads widget option dictionaries for combo presets.
        required = {key: (spec[0], {"default": spec[0][0]}) if len(spec) == 1 else spec
                    for key, spec in required.items()}
        return {"required": required, "optional": optional}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            dec06_models.video_request(cls.FAMILY, kwargs, strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    def prepare(self, kwargs):
        return dec06_models.prepare_video(self.FAMILY, kwargs)


class FlashVSRPlus2K(_Dec06Video):
    FAMILY = "flash"


class AliyunVideoSuperres(_Dec06Video):
    FAMILY = "aliyun"


class RelayVSRX2(_Dec06Video):
    FAMILY = "relay"


class VivixW12Video(_Dec06Video):
    FAMILY = "vivix"


class PixVerseV6MaxVideo(_Dec06Video):
    FAMILY = "pixverse"


def _studio_schema(model):
    def integer(value, minimum, maximum, step=1, hint=""):
        return "INT", {"default": value, "min": minimum, "max": maximum, "step": step, "tooltip": hint}

    def select(values, default=None):
        return values, {"default": default if default is not None else values[0]}

    def flag(hint=""):
        return "BOOLEAN", {"default": False, "tooltip": hint}

    hints = {
        studio.TRYON: "可留空使用默认换装指令；自定义指令最多 300 字符。",
        studio.INPAINT: "描述透明区域要替换的内容，1–300 字符。白色遮罩表示重绘。",
        studio.LOW25: "仅支持文生和参考模式，最多 30 张图、10 段音频，不支持视频和首尾帧。",
        studio.INDEX: "朗读文本 1–48 字符。audio1 音色，audio2 情绪。请仅使用已授权的录音。",
        studio.VOX: "朗读文本 1–48 字符。请仅使用已授权的音色参考。",
    }
    required, optional = {}, {}
    if model in studio.CAPS:
        counts = studio.CAPS[model]
    else:
        counts = (studio.IMAGE_COUNTS.get(model, 0), 0, studio.VOICE_COUNTS.get(model, 0))
    mandatory = studio.required_inputs(model)
    for family, count in zip(("image", "video", "audio"), counts):
        for i in range(1, count + 1):
            name = f"{family}{i}"
            hint = studio.socket_hint(model, family, i)
            (required if name in mandatory else optional)[name] = (family.upper(), {"tooltip": hint})
    if model == studio.INPAINT:
        required["mask"] = ("MASK", {"tooltip": "1024×1024；白色重绘，黑色保留。"})
    if model not in (studio.CARD, studio.ANIME, studio.SWAP, studio.MOTION, studio.DANCE, studio.DEPTH):
        required["prompt"] = ("STRING", {"default": "", "multiline": True, "tooltip": hints.get(model, "1–5000 字符")})
    if model == studio.LOW25:
        required.update(seconds=integer(5, 4, 30), resolution=select(["720p"]), ratio=select(studio.RATIOS[:2]))
    if model in (studio.AUDIO, studio.SCENE):
        scene = model == studio.SCENE
        required.update(start_time=integer(0, 0, 59), end_time=integer(5, 1, 60, hint=(
            "结束时间（秒），不是片段长度。最长 14 秒，1024p 最长 5 秒。" if scene else "结束时间（秒），最长截取 15 秒。")),
            resolution=select(studio.SCENE_RES) if scene else select(studio.PIXELS, "1MP"), ratio=select(studio.RATIOS))
        if not scene:
            required["lip_sync"] = flag("开启纯口播对口型；关闭时生成自然动作。")
    if model in (studio.CONTINUE, studio.PERSON):
        optional["previous_video"] = ("VIDEO", {"tooltip": "上一段视频，4–5.4 秒、24 fps，需有音轨。"})
        required.update(context_enabled=flag("开启时请连接 previous_video，参考视频编号不变。"),
                        resolution=select(studio.PIXELS),
                        duration_seconds=integer(5, 5, 15, 5, "5 / 10 / 15 秒。人物替换须与原视频等长。"))
        if model == studio.CONTINUE:
            required.update(action_enabled=flag("武戏或快速动作"), ratio=select(studio.RATIOS, "9:16"))
        else:
            required["source_compression"] = select(["0.5MP", "0.25MP"])
    if model in (studio.AUDIO, studio.CONTINUE, studio.PERSON):
        required["enhance_prompt"] = flag("由接口优化提示词，默认关闭。")
    if model in (studio.SWAP, studio.MOTION):
        swap = model == studio.SWAP
        required.update(
            reference_resolution=integer(400, 320, 640) if swap else integer(640, 320, 640, 160, "320 / 480 / 640"),
            skip_first_frames=integer(0, 0, 2147483647, hint="按 24 fps 计，24 表示跳过 1 秒。"),
            frame_load_cap=integer(120, 24, 720 if swap else 1080, hint="按 24 fps 计，不能超过跳过后的可用帧数。"))
        if swap:
            for key in ("jitter_model", "jitter_prompt", "landscape", "motion_restore"):
                required[key] = flag()
    optional.update(api_config=("SEEDANCE_CONFIG",), skip_error=("BOOLEAN", {"default": False}))
    return {"required": required, "optional": optional}


class _StudioVideo(_LegacyReferenceVideo):
    REQUIRE_HTTPS_UPLOADS = True
    HTTPS_UPLOAD_ERROR = "Reference uploads must return public HTTPS URLs"

    @classmethod
    def INPUT_TYPES(cls):
        return _studio_schema(cls.MODEL)

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            studio.video_plan(cls.MODEL, kwargs, strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    def _submit_config(self, config):
        # Creation may wait for server-side media checks. Extend only the POST read
        # timeout, never retry an ambiguous creation or slow down polling.
        connect = config.get("timeout", 60)
        read = max(connect, config.get("upload_timeout", 180))
        return {**config, "timeout": (connect, read)}

    def prepare(self, kwargs):
        return studio.prepare_video(self.MODEL, kwargs)


class _StudioSpeech(_AsyncAudioGeneration):
    FORMAT = "flac"

    @classmethod
    def INPUT_TYPES(cls):
        return _studio_schema(cls.MODEL)

    @classmethod
    def payload(cls, kwargs, strict=False):
        return studio.voice_plan(cls.MODEL, kwargs, strict)

    def attach_reference(self, body, kwargs, config):
        encoded = [studio.encode_wav(self.MODEL, kwargs[name], {}) for name in studio.required_inputs(self.MODEL)]
        urls = []
        for i, data in enumerate(encoded, 1):
            url = upload_media(data, f"audio{i}.wav", "audio/wav", config, logger_prefix=self.PREFIX)
            if not nov21_models.public_url(url, https=True):
                raise SeedanceAPIError("Voice reference must be a public HTTPS URL")
            urls.append(url)
        body["metadata"] = {"audio_urls": urls}


class _StudioImage(_Dec06Image):
    @classmethod
    def INPUT_TYPES(cls):
        return _studio_schema(cls.MODEL)

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            studio.image_plan(cls.MODEL, kwargs, strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    def _make_error_result(self, message):
        out = super()._make_error_result(message)
        out["result"] += tuple(out["result"][0] if kind == "IMAGE" else "[]" for kind in self.RETURN_TYPES[4:])
        return out

    def _execute_inner(self, **kwargs):
        body, refs = studio.image_plan(self.MODEL, kwargs, True)
        encoded = [(i, studio.encode_image(self.MODEL, i, pic, kwargs.get("mask"))) for i, pic in refs]
        config = get_config(kwargs.get("api_config"))
        pbar = _make_progress_bar(100)

        def progress(value):
            if pbar:
                pbar.update_absolute(int(value), 100)

        for i, data in encoded:
            url = upload_media(data, f"image{i}.png", "image/png", config, logger_prefix=self._log_prefix)
            if not nov21_models.public_url(url, https=True):
                raise SeedanceAPIError("Image reference must be a public HTTPS URL")
            body.setdefault("images", []).append(url)
        task = submit_image_task(body, config, logger_prefix=self._log_prefix)
        progress(20)
        final = poll_image_task(task, config, on_progress=lambda n: progress(20 + n * .60),
                                logger_prefix=self._log_prefix)
        urls = extract_image_urls(final)
        expected = {studio.ANIME: 7, studio.CARD: 3}.get(self.MODEL, 1)
        if len(urls) != expected:
            raise SeedanceAPIError(f"{self.MODEL}: expected {expected} image URLs, received {len(urls)}")
        pictures = []
        for url in urls:
            pictures.append(download_image(url, logger_prefix=self._log_prefix))
            progress(80 + 20 * len(pictures) / expected)
        response = json.dumps(final, ensure_ascii=False)
        first, extra = pictures[0], ()
        if self.MODEL == studio.CARD:
            extra = (pictures[1], pictures[2], json.dumps(urls))
        elif self.MODEL == studio.ANIME:
            first = torch.cat(pictures[:6], dim=0)
            extra = (pictures[6], json.dumps(urls))
        return {"ui": {"text": [urls[0], response]}, "result": (first, urls[0], task, response) + extra}


class ComfyUIQwen2511TryOn(_StudioImage):
    MODEL = studio.TRYON


class ComfyUIIndexTTS2(_StudioSpeech):
    MODEL = studio.INDEX
    PREFIX = "ComfyUI_IndexTTS2"


class ComfyUIVoxCPM2(_StudioSpeech):
    MODEL = studio.VOX
    PREFIX = "ComfyUI_VoxCPM2"


class Seedance25LowPrice(_StudioVideo):
    MODEL = studio.LOW25


class ComfyUICharacterCard(_StudioImage):
    MODEL = studio.CARD
    RETURN_TYPES = (*_Dec06Image.RETURN_TYPES, "IMAGE", "IMAGE", "STRING")
    RETURN_NAMES = ("card", "image_url", "task_id", "response", "face", "three_views", "urls_json")


class ComfyUIH3SelfLiftAvatar(_StudioVideo):
    MODEL = studio.AVATAR


class ComfyUIH3SelfLiftScene(_StudioVideo):
    MODEL = studio.SCENE


class ComfyUIH3Audio(_StudioVideo):
    MODEL = studio.AUDIO


class ComfyUIH3CharacterSwap(_StudioVideo):
    MODEL = studio.SWAP


class ComfyUIH3Continue(_StudioVideo):
    MODEL = studio.CONTINUE


class ComfyUIH3PersonSwap(_StudioVideo):
    MODEL = studio.PERSON


class ComfyUIH3SelfLiftDual(_StudioVideo):
    MODEL = studio.DUAL


class ComfyUIH3SelfLiftMV(_StudioVideo):
    MODEL = studio.MV


class ComfyUIWanAnimateDance(_StudioVideo):
    MODEL = studio.DANCE


class ComfyUIWanAnimateMotion(_StudioVideo):
    MODEL = studio.MOTION


class ComfyUIAnimeToPhoto(_StudioImage):
    MODEL = studio.ANIME
    RETURN_TYPES = (*_Dec06Image.RETURN_TYPES, "IMAGE", "STRING")
    RETURN_NAMES = ("photos", "image_url", "task_id", "response", "comparison", "urls_json")


class ComfyUIFlux2KleinInpaint(_StudioImage):
    MODEL = studio.INPAINT


class ComfyUIMossGuanlan(_Dec06Image):
    MODEL = dec06_models.GUANLAN


class ComfyUIDepthCrafter(_StudioVideo):
    MODEL = studio.DEPTH


class MAITranscribe25:
    CATEGORY = "Seedance"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("text", "response")

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "audio": ("AUDIO",),
            "response_format": (dec06_models.MAI_FORMATS, {"default": "json"}),
            "language": ("STRING", {"default": "", "tooltip": "Blank: automatic | 留空自动识别语言"}),
            "timestamps": (dec06_models.MAI_TIMESTAMPS, {"default": "none"}),
            "diarize": ("BOOLEAN", {"default": False}),
        }, "optional": {"api_config": ("SEEDANCE_CONFIG",), "skip_error": ("BOOLEAN", {"default": False})}}

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            dec06_models.mai_fields(kwargs)
            if strict and kwargs.get("audio") is None:
                return "Connect one AUDIO input"
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    def execute(self, **kwargs):
        try:
            fmt, fields = dec06_models.mai_fields(kwargs)
            audio = dec06_models.audio_bytes(kwargs.get("audio"))
            result = transcribe_audio(audio, "reference.wav", "audio/wav", dec06_models.MAI, fmt,
                                      get_config(kwargs.get("api_config")), logger_prefix=dec06_models.MAI,
                                      extra_form=fields)
        except Exception as exc:
            if not kwargs.get("skip_error"):
                raise
            result = ("", json.dumps({"error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False))
        return {"ui": {"text": list(result)}, "result": result}


def _media_inputs(required, optional=None):
    return {"required": required, "optional": {**(optional or {}), "api_config": ("SEEDANCE_CONFIG",),
                                               "skip_error": ("BOOLEAN", {"default": False})}}


def _select(values, default=None):
    return (values, {"default": default if default is not None else values[0]})


def _int_range(default, lo, hi):
    return ("INT", {"default": default, "min": lo, "max": hi})


def _multiline(default=""):
    return ("STRING", {"default": default, "multiline": True})


class QwenAudio4TTS:
    FUNCTION = "execute"
    CATEGORY = "Seedance"
    OUTPUT_NODE = True
    RETURN_TYPES = ("AUDIO", "STRING")
    RETURN_NAMES = ("audio", "info")

    @classmethod
    def INPUT_TYPES(cls):
        return _media_inputs({"model": _select([jan.TTS]), "text": _multiline(),
                              "response_format": _select(["wav", "mp3"]),
                              "speed": ("FLOAT", {"default": 1.0, "min": 0.01, "step": 0.05})})

    def execute(self, skip_error=False, **kwargs):
        config = None
        try:
            nov21_models.choice(kwargs, "model", [jan.TTS])
            config = get_config(kwargs.get("api_config"))
            audio = jan.speech(kwargs, config)
            info = {"sample_rate": audio["sample_rate"], "samples": audio["waveform"].shape[-1]}
        except Exception as exc:
            if not skip_error:
                raise
            audio, info = make_silent_audio(24000, 1.0), {"error": llm.safe_error(exc, config)}
        return (audio, json.dumps(info, ensure_ascii=False))


class QwenAudio4ASR(_SpeechTranscription):
    @classmethod
    def INPUT_TYPES(cls):
        return _media_inputs({"model": _select([jan.ASR]), "audio": ("AUDIO",)})

    def execute(self, skip_error=False, **kwargs):
        config = None
        try:
            nov21_models.choice(kwargs, "model", [jan.ASR])
            data = nov21_models.audio_bytes(kwargs.get("audio"))
            config = get_config(kwargs.get("api_config"))
            result = transcribe_audio(data, "input.wav", "audio/wav", jan.ASR, "json", config, logger_prefix=jan.ASR)
        except Exception as exc:
            if not skip_error:
                raise
            result = ("", json.dumps({"error": llm.safe_error(exc, config)}, ensure_ascii=False))
        return {"ui": {"text": list(result)}, "result": result}


class _JanImage(_Dec06Image):
    ALPHA = True
    RETURN_TYPES = (*_Dec06Image.RETURN_TYPES, "MASK")
    RETURN_NAMES = (*_Dec06Image.RETURN_NAMES, "mask")

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            jan.image_plan(cls.MODEL, kwargs, strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    def _execute_inner(self, **kwargs):
        body, refs = jan.image_plan(self.MODEL, kwargs, True)
        images = [(i, nov21_models.image_bytes(value, f"image{i}", 10_000_000)) for i, value in refs]
        model = body["model"]
        config = get_config(kwargs.get("api_config"))
        bar = _make_progress_bar(100)
        for i, data in images:
            url = upload_media(data, f"image{i}.png", "image/png", config, logger_prefix=model)
            if not nov21_models.public_url(url, https=True):
                raise SeedanceAPIError("Expected a public HTTPS image URL")
            body.setdefault("images", []).append(url)
        task = submit_image_task(body, config, logger_prefix=model)
        final = poll_image_task(task, config, logger_prefix=model,
                                on_progress=lambda v: self._update_progress(bar, v * .9))
        urls = extract_image_urls(final)
        pairs = [download_image_with_mask(url, logger_prefix=model) for url in urls]
        if not pairs:
            raise SeedanceAPIError("No image returned")
        images, masks = zip(*pairs)
        self._update_progress(bar, 100)
        response = json.dumps(final, ensure_ascii=False, indent=2)
        return {"ui": {"text": [urls[0], response]},
                "result": (torch.cat(images), "\n".join(urls), task, response, torch.cat(masks))}

    _update_progress = SeedanceVideoNodeBase._update_progress


class QwenImage35(_JanImage):
    MODEL = jan.QWEN[0]

    @classmethod
    def INPUT_TYPES(cls):
        return _media_inputs({
            "model": _select(jan.QWEN), "prompt": _multiline(), "n": _int_range(1, 1, 6),
            "size_mode": _select(jan.SIZES), "ratio": _select(jan.Q_RATIOS), "resolution": _select(["1k", "2k"]),
            "width": _int_range(1024, 512, 2048), "height": _int_range(1024, 512, 2048),
            "prompt_extend": ("BOOLEAN", {"default": True}), "prompt_extend_mode": _select(["agent", "direct"]),
            "enable_thinking": ("BOOLEAN", {"default": True}), "consistent_edit": ("BOOLEAN", {"default": False}),
            "force_rgba": ("BOOLEAN", {"default": False}),
            "seed": ("INT", {"default": -1, "min": -1, "max": 2147483647, "tooltip": "-1 不传接口种子"}),
        }, {f"image{i}": ("IMAGE",) for i in range(1, 11)})


class ComfyUIMJ25D(_JanImage):
    MODEL = jan.MJ

    @classmethod
    def INPUT_TYPES(cls):
        return _media_inputs({"model": _select([jan.MJ]), "prompt": _multiline(), "ratio": _select(jan.RATIOS, "9:16"),
                              "megapixels": ("FLOAT", {"default": 2.0, "min": 0.1, "max": 2.0, "step": 0.1}),
                              "scale_by": ("FLOAT", {"default": 2.0, "min": 1.0, "max": 2.0, "step": 0.1})})


class _StudioReferenceVideo(_StudioVideo):
    @classmethod
    def INPUT_TYPES(cls):
        model = cls.MODEL
        required = {"model": _select([model])}
        optional = {}
        for family, limit in zip(("image", "video", "audio"), jan.CAPS[model]):
            for i in range(1, limit + 1):
                group = required if i == 1 and model != jan.MAGI else optional
                group[f"{family}{i}"] = (family.upper(),)
        if model == jan.DRAMA:
            required.update(voice_language=_select(jan.LANGS), output_language=_select(["zh-CN", "en-US"]),
                            return_pkg=("BOOLEAN", {"default": False}), script_format_instructions=_multiline(),
                            script_format_example=_multiline())
        elif model == jan.ERASE:
            required.update(presets=_select(jan.PRESETS), mode=_select(["auto", "manual"]),
                            erase_hint_rules=_multiline('[{"topLeftX":0,"topLeftY":0.8,"bottomRightX":1,"bottomRightY":1}]'),
                            output_format=_select(["mp4", "mov"]), output_encode_mode=_select(["Quality", "Size"]))
        elif model == jan.ASTRA:
            required["frame_rate"] = _int_range(60, 2, 120)
        else:
            required["prompt"] = _multiline()
            if model == jan.MAGI:
                required.update(seconds=_int_range(5, 4, 30), ratio=_select(jan.MAGI_RATIOS), resolution=_select(["1080p"]))
            elif model == jan.EDIT:
                required.update(duration_seconds=_int_range(5, 5, 15), resolution=_select(["480p", "768p"]),
                                enhance_prompt=("BOOLEAN", {"default": True}), compare=("BOOLEAN", {"default": True}))
            else:
                required["duration_seconds"] = _int_range(20 if model == jan.DASIWA else 15, 5,
                                                           25 if model == jan.SINGULAR else 20)
                if model != jan.EVER:
                    required.update(ratio=_select(jan.RATIOS),
                                    resolution=_select(["0.3MP"] if model == jan.DASIWA else ["0.7MP", "0.3MP"]))
                if model == jan.DASIWA:
                    required["motion_strength"] = _int_range(2, 1, 5)
        return _media_inputs(required, optional)

    @classmethod
    def VALIDATE_INPUTS(cls, strict=False, **kwargs):
        try:
            jan.video_plan(cls.MODEL, kwargs, strict)
        except SeedanceAPIError as exc:
            return str(exc)
        return True

    def prepare(self, kwargs):
        return jan.prepare_video(self.MODEL, kwargs)


class DramaScript(_StudioReferenceVideo):
    MODEL = jan.DRAMA
    RETURN_TYPES = ("STRING",) * 5
    RETURN_NAMES = ("script", "file_urls", "local_paths", "task_id", "response")

    def _download_result(self, final, task, pbar):
        inline = (final.get("data") or {}).get("result_text")
        script = inline if isinstance(inline, str) and inline.strip() else ""
        urls = jan.result_urls(final, "file_urls", allow_empty=bool(script))
        paths = [jan.save_script(script)] if script else []
        for url in urls:
            try:
                paths.append(download_file(url, filename_prefix="drama_script", logger_prefix=self.MODEL))
            except Exception as exc:
                if not script:
                    raise
                print(f"[Drama Script] Saved inline script; attachment unavailable ({type(exc).__name__})")
        if not script:
            script = jan.read_script(paths)
        self._update_progress(pbar, 100)
        result = (script, "\n".join(urls), "\n".join(paths), task, json.dumps(final, ensure_ascii=False))
        return {"ui": {"text": [script, result[2]]}, "result": result}

    def _make_error_result(self, error_msg):
        return {"ui": {"text": [error_msg]}, "result": ("", "", "", "", json.dumps({"error": error_msg}))}


class SmartErase(_StudioReferenceVideo):
    MODEL = jan.ERASE

    def _download_result(self, final, task, pbar):
        url = extract_legacy_video_url(final)
        ext = "mov" if url.split("?")[0].lower().endswith(".mov") else "mp4"
        video, _ = download_video_with_path(url, file_extension=ext, logger_prefix=self.MODEL)
        self._update_progress(pbar, 100)
        return self._make_success_result(video, url, task, final)


class ComfyUIAstraFI(_StudioReferenceVideo):
    MODEL = jan.ASTRA


class ComfyUIDasiwaAvatar(_StudioReferenceVideo):
    MODEL = jan.AVATAR


class ComfyUIEverworldOmni1(_StudioReferenceVideo):
    MODEL = jan.EVER


class ComfyUIDasiwaV6(_StudioReferenceVideo):
    MODEL = jan.DASIWA


class ComfyUISingularityV3(_StudioReferenceVideo):
    MODEL = jan.SINGULAR


class ComfyUIH3VideoEdit(_StudioReferenceVideo):
    MODEL = jan.EDIT
    RETURN_TYPES = (*SeedanceVideoNodeBase.RETURN_TYPES, "VIDEO", "STRING")
    RETURN_NAMES = (*SeedanceVideoNodeBase.RETURN_NAMES, "comparison", "comparison_url")

    def _download_result(self, final, task, pbar):
        urls = jan.result_urls(final, "video_urls")
        result = super()._download_result(final, task, pbar)
        url = next((u for u in urls if u != result["result"][1]), "")
        comparison = download_video(url, logger_prefix=self.MODEL) if url else None
        result["result"] += (comparison, url)
        return result

    def _make_error_result(self, error_msg):
        result = super()._make_error_result(error_msg)
        result["result"] += (None, "")
        return result


class Magi25(_StudioReferenceVideo):
    MODEL = jan.MAGI


class Seedance26DiscountVideo(_SeedanceDiscountVideo):
    VERSION = "2.6"


NODE_CLASS_MAPPINGS = {
    "Qwen_Audio_4_TTS": QwenAudio4TTS,
    "Qwen_Audio_4_ASR": QwenAudio4ASR,
    "Qwen_Image_3_5": QwenImage35,
    "Drama_Script": DramaScript,
    "Smart_Erase": SmartErase,
    "ComfyUI_Astra_FI": ComfyUIAstraFI,
    "ComfyUI_H3_Dasiwa_Avatar": ComfyUIDasiwaAvatar,
    "ComfyUI_EverWorld_Omni_1": ComfyUIEverworldOmni1,
    "ComfyUI_H3_Dasiwa_V6": ComfyUIDasiwaV6,
    "ComfyUI_H3_Singularity_V3": ComfyUISingularityV3,
    "ComfyUI_H3_Video_Edit": ComfyUIH3VideoEdit,
    "ComfyUI_MJ_25D": ComfyUIMJ25D,
    "Magi_2_5": Magi25,
    "Seedance_2_6_Discount_Video": Seedance26DiscountVideo,
    "ComfyUI_Qwen_2511_TryOn": ComfyUIQwen2511TryOn,
    "ComfyUI_IndexTTS2": ComfyUIIndexTTS2,
    "ComfyUI_VoxCPM2": ComfyUIVoxCPM2,
    "Seedance_2_5_LowPrice": Seedance25LowPrice,
    "ComfyUI_Character_Card": ComfyUICharacterCard,
    "ComfyUI_H3_SelfLift_Avatar": ComfyUIH3SelfLiftAvatar,
    "ComfyUI_H3_SelfLift_Scene": ComfyUIH3SelfLiftScene,
    "ComfyUI_H3_Audio": ComfyUIH3Audio,
    "ComfyUI_H3_Character_Swap": ComfyUIH3CharacterSwap,
    "ComfyUI_H3_Continue": ComfyUIH3Continue,
    "ComfyUI_H3_Person_Swap": ComfyUIH3PersonSwap,
    "ComfyUI_H3_SelfLift_Dual": ComfyUIH3SelfLiftDual,
    "ComfyUI_H3_SelfLift_MV": ComfyUIH3SelfLiftMV,
    "ComfyUI_Wan_Animate_Dance": ComfyUIWanAnimateDance,
    "ComfyUI_Wan_Animate_Motion": ComfyUIWanAnimateMotion,
    "ComfyUI_Anime_To_Photo": ComfyUIAnimeToPhoto,
    "ComfyUI_Flux_2_Klein_Inpaint": ComfyUIFlux2KleinInpaint,
    "ComfyUI_Moss_Guanlan": ComfyUIMossGuanlan,
    "ComfyUI_DepthCrafter": ComfyUIDepthCrafter,
    "Seedance_Embeddings": SeedanceEmbeddings,
    "SubQ_Snap_1_3": SubQSnap,
    "Inworld_STT": InworldSTT,
    "Inworld_TTS": InworldTTS,
    "Voxtral_Transcribe": VoxtralTranscribe,
    "Voxtral_TTS": VoxtralTTS,
    "Minimax_H3_Tudou_Drama": MinimaxH3TudouDrama,
    "Aliyun_Video_Superres": AliyunVideoSuperres,
    "ComfyUI_Moss_Krea2": ComfyUIMossKrea2,
    "HappyWan_Video": HappyWanVideo,
    "ComfyUI_RelayVSR_X2": RelayVSRX2,
    "ComfyUI_Miaoshou_Segment_Video": MiaoshouSegmentVideo,
    "ComfyUI_BEN3_Background_Removal": BEN3BackgroundRemoval,
    "ComfyUI_RMBG3_Background_Removal": RMBG3BackgroundRemoval,
    "ComfyUI_FlashVSR_Plus_2K": FlashVSRPlus2K,
    "ComfyUI_Moss_Portrait": ComfyUIMossPortrait,
    "ComfyUI_Wonder_3_5": ComfyUIWonder35,
    "ComfyUI_Kandinsky_ImageSR_2": KandinskyImageSR2,
    "Vivix_W1_2_Video": VivixW12Video,
    "PixVerse_V6_Max_Video": PixVerseV6MaxVideo,
    "Flux_3_1_Image": Flux31Image,
    "Recraft_V2": RecraftV2,
    "MAI_Transcribe_2_5": MAITranscribe25,
    "Hunyuan3D_v3_6": Hunyuan3DV36,
    "Seed_Audio_1_5_Generate": SeedAudio15Generate,
    "Seed_Audio_1_5_Voice_Over": SeedAudio15VoiceOver,
    "Seed_Audio_1_5_Dubbing": SeedAudio15Dubbing,
    "Seed_Audio_1_5_Separation": SeedAudio15Separation,
    "Anima_Base_T2I": AnimaBaseT2I,
    "Magi_2_Video": Magi2Video,
    "Seedance_2_6_Video": Seedance26Video,
    "Seedance_2_6_LowPrice": Seedance26LowPrice,
    "Magi_2_Per_Task": Magi2PerTask,
    "StepAudio3_ASR_Max": StepAudio3ASRMax,
    "StepAudio3_TTS": StepAudio3TTS,
    "Lyria_4": Lyria4,
    "GM_Decision_Latest": GMDecisionLatest,
    "LTX_Subtitle_Watermark_Remove": LTXSubtitleWatermarkRemove,
    "Flux_3_1_Video": Flux31Video,
    "PixVerse_V7_Video": PixVerseV7Video,
    "Kling_V4_5_Preview": Kling45Preview,
    "Zhenzhen_Ideogram_4_6": ZhenzhenIdeogram46,
    "Seedance_2_0_Discount_Video": Seedance20DiscountVideo,
    "Seedance_2_5_Discount_Video": Seedance25DiscountVideo,
    "Kling_V4_Long_Image": Kling4LongImage,
    "Gemini_2_5_TTS": Gemini25TTS,
    "Minimax_H3_ComfyUI_Max_10020_Token": MinimaxH3WFToken,
    "Minimax_H3_ComfyUI_Max_10021_Token": MinimaxH3JYToken,
    "Minimax_H3_ComfyUI_CharSwap_Token": MinimaxH3CharSwapToken,
    "Minimax_H3_ComfyUI_CharSwap_Fast_Token": MinimaxH3CharSwapFastToken,
    "Minimax_H3_ComfyUI_Digital_Human_Token": MinimaxH3DigitalHumanToken,
    "HeyGen_Avatar_6": HeyGenAvatar6,
    "Miora_3D": Miora3D,
    "Kling_V4_Image": Kling4Image,
    "MAI_Image_2_7": MAIImage27,
    "Qwen_Audio_3_1_TTS": QwenAudio31TTS,
    "Doubao_Seed_TTS_2_0": DoubaoSeedTTS20,
    "Seed_TTS_3_0": SeedTTS30,
    "Minimax_H3_ComfyUI_CharSwap": MinimaxH3ComfyUICharSwap,
    "Minimax_H3_ComfyUI_Digital_Human": MinimaxH3ComfyUIDigitalHuman,
    "Minimax_H3_ComfyUI_Wuxi": MinimaxH3ComfyUIWuxi,
    "Minimax_H3_ComfyUI_Max_10020": MinimaxH3ComfyUIWF,
    "Minimax_H3_ComfyUI_Max_10021": MinimaxH3ComfyUISelfLift,
    "Seedance_LLM_API": SeedanceLLMAPI,
    "Minimax_H3_ComfyUI_Max": MinimaxH3ComfyUIMax,
    "Minimax_H3_ComfyUI_Turbo_1MP": MinimaxH3Turbo1MP,
    "Minimax_H3_ComfyUI_Ref_768p": MinimaxH3Ref768p,
    "Minimax_H3_ComfyUI_Wuxia_1440p": MinimaxH3Wuxia1440p,
    "Minimax_H3_Image": MinimaxH3Image,
    "Qwen_Image_2_1_Turbo": QwenImage21Turbo,
    "Seedance_2_5_Draft_To_Video": Seedance25DraftToVideo,
    "Seedream_5_5_Image": Seedream55Image,
    "Ideogram_V4_6": Ideogram46,
    "Ideogram_V4_6_Edit": Ideogram46Edit,
    "Seedream_5_5_Layer_Decomposition": Seedream55LayerDecomposition,
    "Tripo_Generate": TripoGenerate,
    "Tripo_H35": TripoH35Generate,
    "Tripo_Texture": TripoTexture,
    "Tripo_Retopology": TripoRetopology,
    "Tripo_Mesh": TripoMesh,
    "Tripo_Convert": TripoConvert,
    "Tripo_Splat": TripoSplat,
    "Seedance_Save_GIF": SeedanceSaveGIF,
    "Seedance_Config": SeedanceConfig,
    "Kling_V4_Custom_Element": Kling4CustomElement,
    "Kling_V4_Custom_Voice": Kling4CustomVoice,
    "Kling_V4_T2V": Kling4TextToVideo,
    "Kling_V4_I2V": Kling4ImageToVideo,
    "Kling_V4_Omni": Kling4Omni,
    "Zhenzhen_Video_G_Omni_1_2_Flash_Lowprice": ZhenzhenVideoGOmni12FlashLowprice,
    "Zhenzhen_Motion_Video": ZhenzhenMotionVideo,
    "Seedance_TextToVideo": SeedanceTextToVideo,
    "Seedance_ImageToVideo": SeedanceImageToVideo,
    "Seedance_MultimodalVideo": SeedanceMultimodalVideo,
    "Seedance_2_5_Video": Seedance25Video,
    "Seedream_V5_Pro_Image": SeedreamV5ProImage,
    "Seedream_V5_Pro_Layer_Decomposition": SeedreamV5ProLayerDecomposition,
    "Zhenzhen_Image_G2": ZhenzhenImageG2,
    "Zhenzhen_Image_G25_Lowprice": ZhenzhenImageG25Lowprice,
    "Zhenzhen_Image_G25_Official": ZhenzhenImageG25Official,
    "Qwen_Image_3_0": QwenImage30,
    "Qwen_Image_Global_2_1": QwenImageGlobal21,
    "Flux_3_Image": Flux3Image,
    "Flux_3_Image_Variants": Flux3ImageVariants,
    "HY_Image_3_5_Preview": HunyuanImage35Preview,
    "Muse_Image_2": MuseImage2,
    "Muse_Video_2": MuseVideo2,
    "Volc_Subtitle_Erase": VolcSubtitleErase,
    "Muse_Image": MuseImage,
    "Zhenzhen_Image_G26": ZhenzhenImageG26,
    "Z_Image_T2I": ZImageT2I,
    "Anima_V1_T2I": AnimaV1T2I,
    "Krea_V3_Image": KreaV3Image,
    "Muse_Video": MuseVideo,
    "Zhenzhen_Image_GK_V15": ZhenzhenImageGKV15,
    "Zhenzhen_Image_GK_V2": ZhenzhenImageGKV2,
    "Zhenzhen_Image_GK_V2_Edit": ZhenzhenImageGKV2Edit,
    "Zhenzhen_Image_GK_V2_Segment": ZhenzhenImageGKV2Segment,
    "Zhenzhen_Image_GK_V2_Region_Edit": ZhenzhenImageGKV2RegionEdit,
    "Hunyuan3D_V3_1": Hunyuan3DV31,
    "Hitem3D_V2": Hitem3DV2,
    "Hitem3D_Portrait_V2_1": Hitem3DPortrait21,
    "Meshy_6_Global": Meshy6Global,
    "Wan_2_7_Global_Image": Wan27GlobalImage,
    "Zhenzhen_Image_NB": ZhenzhenImageNB,
    "Zhenzhen_Image_NB_2_1": ZhenzhenImageNB21,
    "Zhenzhen_Image_NB_3": ZhenzhenImageNB3,
    "Zhenzhen_Image_NB_3_Lowprice": ZhenzhenImageNB3Lowprice,
    "Zhenzhen_Image_NB_3_Layer_Decomposition": ZhenzhenImageNB3LayerDecomposition,
    "Zhenzhen_Image_NB_3_Layer_Decomposition_Lowprice": ZhenzhenImageNB3LayerDecompositionLowprice,
    "Zhenzhen_Image_NB_Lowprice": ZhenzhenImageNBLowprice,
    "MAI_Image_2_6": MAIImage26,
    "Moss_Image": MossImage,
    "Zhenzhen_Video_G_Omni_Flash": ZhenzhenVideoGOmniFlash,
    "Zhenzhen_Video_G_Omni_Flash_Lowprice": ZhenzhenVideoGOmniFlashLowprice,
    "Zhenzhen_Video_G_Omni_1_1_Flash_Lowprice": ZhenzhenVideoGOmni11FlashLowprice,
    "Zhenzhen_Video_GK_V15": ZhenzhenVideoGKV15,
    "Zhenzhen_Video_V31": ZhenzhenVideoV31,
    "HappyHorse_1_1_Video": HappyHorseVideo,
    "Wan_2_7_Spicy_I2V": Wan27SpicyImageToVideo,
    "Wan_3_0_Video": Wan30Video,
    "Kling_Video": KlingVideo,
    "Kling_Edit_Video": KlingEditVideo,
    "Hailuo_2_3_Video": Hailuo23Video,
    "Hailuo_H3_Video": HailuoH3Video,
    "Hailuo_H3_Max_Video": HailuoH3MaxVideo,
    "Minimax_H3_V2_Video": MinimaxH3V2Video,
    "Minimax_H3_Context_IR": MinimaxH3ContextIR,
    "Flux_3_Video": Flux3Video,
    "Minimax_H3_OW_Video": MinimaxH3OWVideo,
    "Minimax_H3_OW_Fast_Video": MinimaxH3OWFastVideo,
    "Vidu_Q3_Video": ViduQ3Video,
    "Vidu_Q4_Preview_Video": ViduQ4PreviewVideo,
    "Vidu_Q3_ShortPlay": ViduQ3ShortPlay,
    "FashVSR_Video_Upscale": FlashVSRVideoUpscale,
    "VOSR2_Image_Upscale": VOSR2ImageUpscale,
    "VOSR2_Video_Upscale": VOSR2VideoUpscale,
    "Topaz_Video_Upscale": TopazVideoUpscale,
    "Animate_Motion_Transfer": AnimateMotionTransfer,
    "Zhenzhen_Upscaler_Video": ZhenzhenUpscalerVideo,
    "Doubao_Seed_Audio": DoubaoSeedAudio,
    "Doubao_Voice_Clone_ICL": DoubaoVoiceCloneICL,
    "Qwen3_TTS": Qwen3TTS,
    "Minimax_Audio": MinimaxAudio,
    "Mureka_BGM": MurekaBGM,
    "Whisper_Transcription": WhisperTranscription,
    "Suno_Music": SunoMusic,
    "Flow_Music": FlowMusic,
    "Midjourney_Multi_Action": MidjourneyMultiAction,
}


def _install_generation_seed_control(target_class) -> None:
    """Add a standard ComfyUI seed/cache control without changing API contracts."""
    if getattr(target_class, "SEEDANCE_SEED_CONTROL_INSTALLED", False):
        return

    original_input_types = target_class.INPUT_TYPES
    initial_inputs = original_input_types()
    native_seed = any(
        "seed" in initial_inputs.get(group, {})
        for group in ("required", "optional")
    )
    explicit_cache_only_seed = bool(
        getattr(target_class, "SEEDANCE_EXPLICIT_CACHE_ONLY_SEED", False)
    )

    @classmethod
    def input_types(cls):
        inputs = copy.deepcopy(original_input_types())
        for group in ("required", "optional"):
            seed_spec = inputs.get(group, {}).get("seed")
            if seed_spec is None:
                continue
            input_type, options, *rest = seed_spec
            options = dict(options or {})
            options["control_after_generate"] = True
            cache_tooltip = (
                "Fixed reuses the cached result while all inputs stay unchanged; "
                "randomize/increment/decrement starts a new execution. | "
                "Fixed 在输入不变时复用缓存；随机、递增或递减会触发新任务。"
            )
            existing_tooltip = str(options.get("tooltip") or "").strip()
            options["tooltip"] = f"{existing_tooltip} {cache_tooltip}".strip()
            inputs[group]["seed"] = (input_type, options, *rest)
            return inputs

        inputs.setdefault("optional", {})["seed"] = (
            "INT",
            {
                "default": 0,
                "min": 0,
                "max": 0xffffffffffffffff,
                "step": 1,
                "control_after_generate": True,
                "tooltip": (
                    "ComfyUI cache seed. Fixed reuses the cached result while all other "
                    "inputs stay unchanged; randomize/increment/decrement starts a new "
                    "execution. This value is not sent to models without documented seed "
                    "support. | ComfyUI 缓存种子；Fixed 在其他输入不变时复用缓存，随机、"
                    "递增或递减会触发新任务。未声明支持 seed 的模型不会收到此参数。"
                ),
            },
        )
        return inputs

    target_class.INPUT_TYPES = input_types
    target_class.SEEDANCE_SEED_CONTROL_INSTALLED = True
    target_class.SEEDANCE_CACHE_ONLY_SEED = not native_seed or explicit_cache_only_seed

    if native_seed and not explicit_cache_only_seed:
        return

    function_name = str(getattr(target_class, "FUNCTION", "execute"))
    original_function = getattr(target_class, function_name)

    @wraps(original_function)
    def cache_seed_agnostic(self, *args, **kwargs):
        kwargs.pop("seed", None)
        return original_function(self, *args, **kwargs)

    setattr(target_class, function_name, cache_seed_agnostic)


for _node_class in NODE_CLASS_MAPPINGS.values():
    _inputs = _node_class.INPUT_TYPES()
    if "skip_error" in _inputs.get("optional", {}):
        _install_generation_seed_control(_node_class)

NODE_DISPLAY_NAME_MAPPINGS = {
    "Qwen_Audio_4_TTS": "Qwen Audio 4 语音合成",
    "Qwen_Audio_4_ASR": "Qwen Audio 4 语音转写",
    "Qwen_Image_3_5": "Qwen Image 3.5 生成 / 编辑",
    "Drama_Script": "Drama Script 短剧还原剧本",
    "Smart_Erase": "Smart Erase 视频智能擦除",
    "ComfyUI_Astra_FI": "Astra FI 视频插帧",
    "ComfyUI_H3_Dasiwa_Avatar": "H3 Dasiwa 数字人",
    "ComfyUI_EverWorld_Omni_1": "EverWorld Omni 1 参考生视频",
    "ComfyUI_H3_Dasiwa_V6": "H3 Dasiwa V6 参考生视频",
    "ComfyUI_H3_Singularity_V3": "H3 Singularity V3 数字人",
    "ComfyUI_H3_Video_Edit": "H3 视频编辑",
    "ComfyUI_MJ_25D": "MJ 2.5D 文生图",
    "Magi_2_5": "MAGI 2.5 文生 / 多模态参考视频",
    "Seedance_2_6_Discount_Video": "Seedance 2.6 Discount 视频生成（2 合 1）",
    "ComfyUI_Qwen_2511_TryOn": "Qwen 2511 虚拟试衣",
    "ComfyUI_IndexTTS2": "IndexTTS2 音色情绪克隆",
    "ComfyUI_VoxCPM2": "VoxCPM2 单段语音克隆",
    "Seedance_2_5_LowPrice": "Seedance 2.5 特价版",
    "ComfyUI_Character_Card": "角色卡 · 特写与三视图",
    "ComfyUI_H3_SelfLift_Avatar": "H3 SelfLift 音频驱动角色",
    "ComfyUI_H3_SelfLift_Scene": "H3 SelfLift 音乐数字人 V4",
    "ComfyUI_H3_Audio": "H3 音频驱动视频",
    "ComfyUI_H3_Character_Swap": "H3 视频角色替换",
    "ComfyUI_H3_Continue": "H3 视频续写",
    "ComfyUI_H3_Person_Swap": "H3 人物替换",
    "ComfyUI_H3_SelfLift_Dual": "H3 SelfLift 双采样视频",
    "ComfyUI_H3_SelfLift_MV": "H3 SelfLift 三图音乐视频",
    "ComfyUI_Wan_Animate_Dance": "Wan Animate 舞蹈迁移",
    "ComfyUI_Wan_Animate_Motion": "Wan Animate 全身动作",
    "ComfyUI_Anime_To_Photo": "动漫转真人 · 六张效果图和对比图",
    "ComfyUI_Flux_2_Klein_Inpaint": "FLUX.2 Klein 局部重绘",
    "ComfyUI_Moss_Guanlan": "MOSS 观澜融合 文生图",
    "ComfyUI_DepthCrafter": "DepthCrafter 深度视频",
    "Seedance_Embeddings": "Seedance 文本向量 Embeddings",
    "SubQ_Snap_1_3": "SubQ Snap 1.3 图文决策",
    "Inworld_STT": "Inworld STT 1.5 语音转写",
    "Inworld_TTS": "Inworld TTS 2 / Flash 语音合成",
    "Voxtral_Transcribe": "Voxtral 3.1 语音转写",
    "Voxtral_TTS": "Voxtral Mini TTS 3.1 语音合成",
    "Minimax_H3_Tudou_Drama": "MiniMax H3 Turbo 土豆文武短剧",
    "Aliyun_Video_Superres": "Aliyun 视频超分 2×",
    "ComfyUI_Moss_Krea2": "MOSS + Krea 2 文生图",
    "HappyWan_Video": "HappyWan · Standard / Prime · 文生 / 首尾帧 / 参考视频",
    "ComfyUI_RelayVSR_X2": "ComfyUI RelayVSR ×2 视频超分",
    "ComfyUI_Miaoshou_Segment_Video": "ComfyUI 妙手视频镜头切分 / Miaoshou",
    "ComfyUI_BEN3_Background_Removal": "ComfyUI BEN3 抠图 / 透明背景",
    "ComfyUI_RMBG3_Background_Removal": "ComfyUI RMBG 3.0 抠图 / 透明背景",
    "ComfyUI_FlashVSR_Plus_2K": "ComfyUI FlashVSR+ 视频放大 2K",
    "ComfyUI_Moss_Portrait": "ComfyUI MOSS Portrait 人像生成",
    "ComfyUI_Wonder_3_5": "ComfyUI Wonder 3.5 图片放大",
    "ComfyUI_Kandinsky_ImageSR_2": "ComfyUI Kandinsky ImageSR 2 图片放大",
    "Vivix_W1_2_Video": "Vivix W1.2 海外 · 文生 / 首尾帧 / 多模态",
    "PixVerse_V6_Max_Video": "PixVerse V6 Max · 国内 / 海外 · 文生 / 单图",
    "Flux_3_1_Image": "FLUX 3.1 Image 图像生成 / 编辑",
    "Recraft_V2": "Recraft V2 文生图",
    "MAI_Transcribe_2_5": "MAI Transcribe 2.5 语音转写",
    "Hunyuan3D_v3_6": "混元 3D v3.6 文生 / 多视图",
    "Seed_Audio_1_5_Generate": "Seed Audio 1.5 音频生成",
    "Seed_Audio_1_5_Voice_Over": "Seed Audio 1.5 视频配音（输出音频）",
    "Seed_Audio_1_5_Dubbing": "Seed Audio 1.5 视频翻配",
    "Seed_Audio_1_5_Separation": "Seed Audio 1.5 音频分轨",
    "Anima_Base_T2I": "Anima Base 文生图",
    "Magi_2_Video": "MAGI-2 文生 / 首尾帧 / 参考生视频",
    "Seedance_2_6_LowPrice": "Seedance 2.6 LowPrice 文生 / 参考生视频",
    "Seedance_2_6_Video": "Seedance 2.6 文生 / 首尾帧 / 多模态视频",
    "Magi_2_Per_Task": "MAGI-2 按次版 文生 / 参考生视频",
    "StepAudio3_ASR_Max": "StepAudio 3 ASR Max 语音转写",
    "StepAudio3_TTS": "StepAudio 3 TTS 语音合成",
    "Lyria_4": "Lyria 4 音乐生成",
    "GM_Decision_Latest": "Gemini Decision Latest 结构化决策",
    "LTX_Subtitle_Watermark_Remove": "LTX 视频去字幕与水印",
    "Flux_3_1_Video": "FLUX 3.1 文生 / 首帧 / 参考生视频",
    "PixVerse_V7_Video": "PixVerse V7 · 文生 / 首帧 / 混合参考",
    "Kling_V4_5_Preview": "Kling 4.5 Preview · 文生 / 图生 / 样片转正片",
    "Zhenzhen_Ideogram_4_6": "Zhenzhen Ideogram 4.6 · 生成 / 编辑",
    "Kling_V4_Long_Image": "Kling 4.0 长图 · 商品详情 / 网页",
    "Gemini_2_5_TTS": "Gemini 2.5 TTS 语音合成",
    "Minimax_H3_ComfyUI_Max_10020_Token": "MiniMax H3 WF · 固定 768p",
    "Minimax_H3_ComfyUI_Max_10021_Token": "MiniMax H3 JY · 固定 768p",
    "Minimax_H3_ComfyUI_CharSwap_Token": "MiniMax H3 人物替换 · 固定 768p",
    "Minimax_H3_ComfyUI_CharSwap_Fast_Token": "MiniMax H3 人物替换 · 极速版 (Token)",
    "Minimax_H3_ComfyUI_Digital_Human_Token": "MiniMax H3 数字人 · 固定 768p",
    "HeyGen_Avatar_6": "HeyGen Avatar 6 / Turbo 数字人口播",
    "Miora_3D": "Miora 3D 文生 / 多视图生成",
    "Kling_V4_Image": "Kling 4.0 图像生成 / 组图",
    "MAI_Image_2_7": "MAI Image 2.7 / Flash 图像生成与编辑",
    "Qwen_Audio_3_1_TTS": "Qwen Audio 3.1 语音合成",
    "Doubao_Seed_TTS_2_0": "Doubao Seed TTS 2.0 语音合成 / 音色库",
    "Seed_TTS_3_0": "Seed-TTS 3.0 语音合成 / 音色库",
    "Minimax_H3_ComfyUI_CharSwap": "MiniMax H3 ComfyUI 人物替换",
    "Minimax_H3_ComfyUI_Digital_Human": "MiniMax H3 ComfyUI 数字人",
    "Minimax_H3_ComfyUI_Wuxi": "MiniMax H3 ComfyUI 武戏",
    "Minimax_H3_ComfyUI_Max_10020": "MiniMax H3 ComfyUI WF 动态漫（10020）",
    "Minimax_H3_ComfyUI_Max_10021": "MiniMax H3 ComfyUI JY 自举（10021）",
    "Seedance_LLM_API": "Seedance LLM API 文本/图像对话",
    "Minimax_H3_ComfyUI_Max": "MiniMax H3 ComfyUI Max 视频生成",
    "Minimax_H3_ComfyUI_Turbo_1MP": "MiniMax H3 Turbo 1MP 多参考视频",
    "Minimax_H3_ComfyUI_Ref_768p": "MiniMax H3 Ref 768p 多参考视频",
    "Minimax_H3_ComfyUI_Wuxia_1440p": "MiniMax H3 武戏 1440p 多参考视频",
    "Minimax_H3_Image": "MiniMax H3 Image 文生图/图像编辑",
    "Qwen_Image_2_1_Turbo": "Qwen Image 2.1 Turbo 文生图/图像编辑",
    "Seedance_2_5_Draft_To_Video": "Seedance 2.5 样片转高清成片",
    "Seedream_5_5_Image": "Seedream / Dola 5.5 图像生成与编辑",
    "Ideogram_V4_6": "Ideogram 4.6 文生图",
    "Ideogram_V4_6_Edit": "Ideogram 4.6 图像编辑",
    "Seedream_5_5_Layer_Decomposition": "Seedream / Dola 5.5 图像分层",
    "Tripo_Generate": "Tripo 文本 / 单图 / 多视图生成 (15合1)",
    "Tripo_H35": "Tripo H3.5 文本 / 单图 / 多视图生成",
    "Tripo_Texture": "Tripo 重新贴图 (v3.0 / v2.5)",
    "Tripo_Retopology": "Tripo 重拓扑 (v2 / v1)",
    "Tripo_Mesh": "Tripo 网格分割 / 智能分割 / 补全",
    "Tripo_Convert": "Tripo 格式转换",
    "Tripo_Splat": "Tripo 图片转 Splat",
    "Seedance_Save_GIF": "保存 GIF / Save GIF",
    "Kling_V4_Custom_Element": "Kling 4 主体创建",
    "Kling_V4_Custom_Voice": "Kling 4 音色创建",
    "Kling_V4_T2V": "Kling 4 文生视频",
    "Kling_V4_I2V": "Kling 4 首尾帧图生视频",
    "Kling_V4_Omni": "Kling 4 Omni 全能参考视频",
    "Zhenzhen_Video_G_Omni_1_2_Flash_Lowprice": "Zhenzhen Video G Omni 1.2 Flash Lowprice",
    "Zhenzhen_Motion_Video": "Zhenzhen Motion Video 动效视频 (Standard / Pro)",
    "Seedance_Config": "Seedance API Config",
    "Seedance_TextToVideo": "Seedance 文生视频 (Text to Video)",
    "Seedance_ImageToVideo": "Seedance 图生视频 (Image to Video)",
    "Seedance_MultimodalVideo": "Seedance 多模态视频 (Multimodal Video)",
    "Seedance_2_5_Video": "Seedance 2.5 Standard / Flash 视频生成（12 合 1）",
    "Seedance_2_0_Discount_Video": "Seedance 2.0 Discount 视频生成（3 合 1）",
    "Seedance_2_5_Discount_Video": "Seedance 2.5 Discount 视频生成（3 合 1）",
    "Seedream_V5_Pro_Image": "Seedream / Dola Seedream V5 Pro/Flash 图像生成/编辑（8 合 1）",
    "Seedream_V5_Pro_Layer_Decomposition": "Seedream / Dola Seedream V5 Pro/Flash 图层拆分（4 合 1）",
    "Zhenzhen_Image_G2": "Zhenzhen Image G 图像生成/编辑",
    "Zhenzhen_Image_G25_Lowprice": "Zhenzhen Image G v2.5 LowPrice 生成/编辑",
    "Zhenzhen_Image_G25_Official": "Zhenzhen Image G v2.5 Official 生成/编辑（2 合 1）",
    "Qwen_Image_3_0": "Qwen Image 3.0 / Pro 图像生成/编辑（8 合 1）",
    "Qwen_Image_Global_2_1": "Qwen Image Global 2.1 文生图/图像编辑",
    "Flux_3_Image": "FLUX 3 Image 图像生成/编辑",
    "Flux_3_Image_Variants": "FLUX 3 Image / Klein 文生图与编辑（4 合 1）",
    "HY_Image_3_5_Preview": "HY Image 3.5 Preview 图像生成/编辑",
    "Muse_Image_2": "Muse Image 2 图像生成/编辑",
    "Muse_Video_2": "Muse Video 2 文生/首帧/参考生视频",
    "Volc_Subtitle_Erase": "Volc 视频字幕擦除",
    "Muse_Image": "Muse Image 图像生成/合成",
    "Zhenzhen_Image_G26": "Zhenzhen Image G 2.6 图像 / GIF",
    "Z_Image_T2I": "Z-image 文生图",
    "Anima_V1_T2I": "Anima v1 文生图",
    "Krea_V3_Image": "Krea V3 图像生成/编辑",
    "Muse_Video": "Muse Video 文生/参考生视频",
    "Zhenzhen_Image_GK_V15": "Zhenzhen Image GK v1.5 图像生成/编辑",
    "Zhenzhen_Image_GK_V2": "Zhenzhen Image GK v2 文生图",
    "Zhenzhen_Image_GK_V2_Edit": "Zhenzhen Image GK v2 图像编辑（1-3 图）",
    "Zhenzhen_Image_GK_V2_Segment": "Zhenzhen Image GK v2 智能分割",
    "Zhenzhen_Image_GK_V2_Region_Edit": "Zhenzhen Image GK v2 区域编辑",
    "Hunyuan3D_V3_1": "混元 3D v3.1 生成（文生/多视图图生）",
    "Hitem3D_V2": "Hitem3D v2 单图/多图生成 3D",
    "Hitem3D_Portrait_V2_1": "Hitem3D Portrait v2.1 单图/多图生成 3D",
    "Meshy_6_Global": "Meshy 6 Global 文生/图生 3D",
    "Wan_2_7_Global_Image": "Wan 2.7 海外图像生成/编辑（3 合 1）",
    "Zhenzhen_Image_NB": "Zhenzhen Image Nano Banana 生成/编辑",
    "Zhenzhen_Image_NB_2_1": "Zhenzhen Image Nano Banana 2.1 生成/编辑",
    "Zhenzhen_Image_NB_3": "Zhenzhen Image Nano Banana 3 生成/编辑",
    "Zhenzhen_Image_NB_3_Lowprice": "Zhenzhen Image Nano Banana 3 低价版 生成/编辑",
    "Zhenzhen_Image_NB_3_Layer_Decomposition": "Zhenzhen Image Nano Banana 3 图层拆分",
    "Zhenzhen_Image_NB_3_Layer_Decomposition_Lowprice": "Zhenzhen Image Nano Banana 3 图层拆分（低价版）",
    "Zhenzhen_Image_NB_Lowprice": "Zhenzhen Image NB Pro / 2.1 Lowprice 生成/编辑",
    "MAI_Image_2_6": "MAI Image 2.6 / Flash 生成/编辑",
    "Moss_Image": "Moss Image 图像生成/编辑",
    "Zhenzhen_Video_G_Omni_Flash": "Zhenzhen Video G Omni Flash",
    "Zhenzhen_Video_G_Omni_Flash_Lowprice": "Zhenzhen Video G Omni Flash Lowprice（4 模式）",
    "Zhenzhen_Video_G_Omni_1_1_Flash_Lowprice": "Zhenzhen Video G Omni 1.1 Flash Lowprice（4 模式）",
    "Zhenzhen_Video_GK_V15": "Zhenzhen Video GK v1.5",
    "Zhenzhen_Video_V31": "Zhenzhen Video V3.1",
    "HappyHorse_1_1_Video": "HappyHorse 1.1 视频生成",
    "Wan_2_7_Spicy_I2V": "Wan 2.7 Spicy 图生视频",
    "Wan_3_0_Video": "Wan 3.0 图生/参考生视频（8 合 1）",
    "Kling_Video": "Kling 视频生成",
    "Kling_Edit_Video": "Kling O3 视频编辑",
    "Hailuo_2_3_Video": "Hailuo 2.3 视频生成",
    "Hailuo_H3_Video": "Hailuo H3 视频生成",
    "Hailuo_H3_Max_Video": "Hailuo H3 Max 视频生成（4 合 1）",
    "Minimax_H3_V2_Video": "MiniMax-H3 多模态视频生成",
    "Minimax_H3_Context_IR": "MiniMax H3 Context IR 提示词增强（3 合 1）",
    "Flux_3_Video": "FLUX 3 视频生成与草稿增强（8 合 1）",
    "Minimax_H3_OW_Video": "MiniMax H3 OW 视频生成（3 合 1）",
    "Minimax_H3_OW_Fast_Video": "MiniMax H3 OW Fast 视频生成（5 合 1）",
    "Vidu_Q3_Video": "Vidu Q3 视频生成",
    "Vidu_Q4_Preview_Video": "Vidu Q4 Preview 图生/参考视频（4 合 1）",
    "Vidu_Q3_ShortPlay": "Vidu Q3 短剧成片",
    "FashVSR_Video_Upscale": "FlashVSR 480P 视频超分",
    "VOSR2_Image_Upscale": "VOSR2 4K 图片超分",
    "VOSR2_Video_Upscale": "VOSR2 2K 视频超分",
    "Topaz_Video_Upscale": "Topaz 视频高清修复",
    "Animate_Motion_Transfer": "Animate 角色动作迁移",
    "Zhenzhen_Upscaler_Video": "Zhenzhen Upscaler 视频超分",
    "Doubao_Seed_Audio": "Doubao Seed Audio 1.0 音频生成",
    "Doubao_Voice_Clone_ICL": "Doubao 音色克隆 / Seed ICL 2.0 语音合成",
    "Qwen3_TTS": "Qwen3 TTS 语音合成（2 合 1）",
    "Minimax_Audio": "MiniMax 音乐/语音/声音克隆（4 合 1）",
    "Mureka_BGM": "Mureka BGM 背景音乐（2 合 1）",
    "Whisper_Transcription": "Whisper 1 语音转写",
    "Suno_Music": "Suno 音乐生成与处理（35 合 1）",
    "Flow_Music": "Flow Music 音乐生成与处理（9 合 1）",
    "Midjourney_Multi_Action": "Midjourney 图像与视频（16 合 1）",
}
