"""Independent Tripo H3.5 contract; legacy H/P generation is unchanged."""
from . import tripo
from .client import SeedanceAPIError
from .h3_comfy import slots

MODELS = {"generate": [f"tripo-h-v3.5-{mode}-to-3d" for mode in ("text", "image", "multiview")]}
VIEWS = tripo.VIEWS
IMAGE_LIMIT = tripo.IMAGE_LIMIT
BOOL_FIELDS = {"texture", "pbr", "export_uv", "delight", "generate_parts", "auto_size", "enable_image_autofix"}
FAMILY_FIELDS = {"generate": [
    "prompt", "negative_prompt", "texture", "pbr", "texture_quality", "delight",
    "geometry_quality", "face_limit", "generate_parts", "auto_size", "export_uv",
    "texture_alignment", "orientation", "enable_image_autofix", "image_seed", "model_seed", "texture_seed",
]}
FIELDS = {k: tripo.FIELDS[k] for k in FAMILY_FIELDS["generate"] if k in tripo.FIELDS}
FIELDS.update(
    delight=tripo.choice(tripo.BOOLEAN),
    texture_quality=tripo.choice(["api_default", "standard", "fast", "detailed", "extreme"]),
    face_limit=("INT", {"default": 0, "min": 0, "max": 5_000_000,
                        "tooltip": "0: adaptive; standard 5K–2M, detailed 5K–5M | 0 自适应；普通 5000–200万，精细 5000–500万"}),
)


def model_for(family, values):
    options = MODELS[family]
    model = values.get("model", options[0])
    if model not in options:
        raise SeedanceAPIError("Unsupported Tripo H3.5 model")
    return model


def image_roles(family, values):
    model = model_for(family, values)
    count = 4 if "-multiview-" in model else 1 if "-image-" in model else 0
    return {f"image{i}": None for i in range(1, count + 1)}


def active_fields(family, values):
    model = model_for(family, values)
    active = set(FAMILY_FIELDS[family])
    grouping = values.get("generate_parts") == "true"
    textured = not grouping and (values.get("texture") != "false" or values.get("pbr") != "false")
    if "-text-" in model:
        active -= {"texture_alignment", "orientation", "enable_image_autofix"}
    else:
        active -= {"prompt", "negative_prompt", "image_seed"}
    if grouping:
        active -= {"texture", "pbr", "texture_quality"}
    if not textured:
        active -= {"texture_quality", "delight", "auto_size", "orientation"}
    return [key for key in FAMILY_FIELDS[family] if key in active]


def validate(family, values, strict=False):
    roles = image_roles(family, values)
    indices = [index for index, _ in slots(values, "image", 4)]
    if any(f"image{index}" not in roles for index in indices):
        raise SeedanceAPIError("Disconnect images that do not apply to this H3.5 mode")
    if strict and len(roles) == 1 and indices != [1]:
        raise SeedanceAPIError("H3.5 single-image generation requires image1")
    if strict and len(roles) == 4 and indices not in ([1, 2], [1, 2, 3], [1, 2, 3, 4]):
        raise SeedanceAPIError("H3.5 multiview needs 2–4 contiguous images: front, left, back, right")
    for field in active_fields(family, values):
        kind, config = FIELDS[field]
        value = values.get(field, config["default"])
        if isinstance(kind, list):
            if value not in kind:
                raise SeedanceAPIError(f"Unsupported Tripo H3.5 {field}")
        elif kind == "STRING":
            maximum = 1024 if field == "prompt" else 255
            if not isinstance(value, str) or len(value) > maximum or (field == "prompt" and strict and not value.strip()):
                raise SeedanceAPIError(f"{field} must be text with at most {maximum} characters")
        elif type(value) is not int or not config["min"] <= value <= config["max"]:
            raise SeedanceAPIError(f"{field} is outside its supported integer range")
    face = values.get("face_limit", 0)
    maximum = 5_000_000 if values.get("geometry_quality") == "detailed" else 2_000_000
    if face != 0 and not 5_000 <= face <= maximum:
        raise SeedanceAPIError(f"H3.5 face_limit must be 0 (adaptive) or 5000–{maximum}")
    return True


def payload(family, values, uploaded):
    validate(family, values, strict=True)
    model = model_for(family, values)
    result = {"model": model}
    meta = {}
    for field in active_fields(family, values):
        value = values.get(field, FIELDS[field][1]["default"])
        if field == "prompt":
            result["prompt"] = value.strip()
        elif value in ("api_default", "", -1) or field == "face_limit" and value == 0:
            continue
        elif field in BOOL_FIELDS:
            meta[field] = value == "true"
        elif isinstance(value, str):
            if value.strip():
                meta[field] = value.strip()
        else:
            meta[field] = value
    roles = image_roles(family, values)
    images = [uploaded[key] for key in roles if values.get(key) is not None]
    if images:
        result["images"] = images
    if meta:
        result["metadata"] = meta
    return result
