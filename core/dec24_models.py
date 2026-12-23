"""Text vectors, SubQ decisions and speech contracts for the Seedance gateway."""

import base64
import json
import math
from pathlib import Path

from . import llm
from .client import SeedanceAPIError
from .h3_comfy import slots
from .nov21_models import choice, image_bytes, text

EMBEDDINGS = [
    "zhenzhen/pplx-embed-v1-0.6b", "zhenzhen/voyage-4-lite", "baai/bge-m3",
    "qwen/qwen3-embedding-4b", "qwen/qwen3-embedding-8b", "zhenzhen/gm-embedding-001",
    "zhenzhen/gm-embedding-2", "zhenzhen/text-embedding-3-large",
    "zhenzhen/text-embedding-3-small", "zhenzhen/text-embedding-ada-002",
]
INPUT_MODES = ["text", "lines", "json"]
SNAP = "zhenzhen/subq-snap-1.3"
INWORLD_STT = ["inworld-stt-1.5"]
VOXTRAL_STT = ["voxtral-mini-transcribe-3.1", "voxtral-small-transcribe-3.1"]
TRANSCRIPT_FORMATS = ["json", "verbose_json"]
INWORLD = ["inworld-tts-2", "inworld-tts-2-flash"]
VOXTRAL = ["voxtral-mini-tts-3.1"]
VOICES = json.loads((Path(__file__).with_name("data") / "inworld_voxtral_voices.json").read_text("utf8"))


def embedding_request(kwargs):
    model = choice(kwargs, "model", EMBEDDINGS)
    mode = choice(kwargs, "input_mode", INPUT_MODES)
    value = text(kwargs, "text", required=True)
    if mode == "text":
        return {"model": model, "input": value}
    if mode == "lines":
        items = [line.strip() for line in value.splitlines() if line.strip()]
    else:
        try:
            items = json.loads(value)
        except ValueError as exc:
            raise SeedanceAPIError("Expected a JSON array of strings") from exc
    if not isinstance(items, list) or not items or any(not isinstance(x, str) or not x.strip() for x in items):
        raise SeedanceAPIError("Provide a nonempty list of nonblank texts")
    return {"model": model, "input": items}


def ordered_vectors(result, count):
    rows = result.get("data") if isinstance(result, dict) else None
    if not isinstance(rows, list) or len(rows) != count or not rows:
        raise SeedanceAPIError("Embedding count does not match the input")
    vectors = [None] * count
    dimension = None
    for row in rows:
        index = row.get("index") if isinstance(row, dict) else None
        if type(index) is not int or not 0 <= index < count or vectors[index] is not None:
            raise SeedanceAPIError("Invalid or duplicate embedding index")
        vector = row.get("embedding")
        if (not isinstance(vector, list) or not vector or (dimension is not None and len(vector) != dimension)
                or any(type(n) not in (float, int) or not math.isfinite(n) for n in vector)):
            raise SeedanceAPIError("Invalid or inconsistent embedding dimensions or values")
        dimension = len(vector)
        vectors[index] = vector
    return vectors


def snap_questions(value):
    try:
        questions = json.loads(value)
    except (TypeError, ValueError) as exc:
        raise SeedanceAPIError("Expected a questions JSON object") from exc
    if not isinstance(questions, dict) or not questions:
        raise SeedanceAPIError("Provide at least one named question")
    for name, question in questions.items():
        if not name.strip() or not isinstance(question, dict):
            raise SeedanceAPIError("Expected named question objects")
        kind = question.get("type")
        if kind not in ("choice", "score", "noul"):
            raise SeedanceAPIError("SubQ question type must be choice, score or noul")
        text(question, "instructions", required=True)
        required = {"type", "instructions"}
        if kind != "noul":
            required.add("criteria")
        if set(question) != required:
            raise SeedanceAPIError(f"{kind}: expected fields {sorted(required)}")
        if kind == "choice":
            llm.decision_questions(json.dumps({name: question}, ensure_ascii=False))
        elif kind == "score":
            ranks = question["criteria"]
            if not isinstance(ranks, list) or not ranks or any(not isinstance(x, str) or not x.strip() for x in ranks):
                raise SeedanceAPIError("Score criteria must be an ordered list of labels")
    return questions


def snap_request(kwargs, default_questions):
    model = choice(kwargs, "model", [SNAP])
    state = text(kwargs, "state", required=True).strip()
    questions = snap_questions(kwargs.get("questions", default_questions))
    images = slots(kwargs, "image", 16)
    if images:
        state = [state]
        for index, image in images:
            png = image_bytes(image, f"image{index}")
            url = "data:image/png;base64," + base64.b64encode(png).decode("ascii")
            state.append({"type": "image_url", "image_url": {"url": url}})
    return {"model": model, "state": state, "questions": questions}


def transcript_fields(kwargs, models):
    model = choice(kwargs, "model", models)
    fmt = choice(kwargs, "response_format", TRANSCRIPT_FORMATS)
    language = text(kwargs, "language").strip()
    return model, fmt, [("language", language)] if language else []


def speech_request(kwargs, models, strict=False):
    model = choice(kwargs, "model", models)
    inworld = model in INWORLD
    catalog = VOICES["inworld" if inworld else "voxtral"]
    voice = text(kwargs, "voice", default=next(iter(catalog)))
    voice_id = voice.split(" | ", 1)[0]
    if voice_id not in catalog or voice not in (voice_id, voice_id + " | " + catalog[voice_id]):
        raise SeedanceAPIError("Select a voice from this model's catalog")
    meta = {"voice": voice_id}
    prompt = text(kwargs, "prompt", 4000 if inworld else 5000, required=strict).strip()
    if inworld:
        speed = kwargs.get("speed", 1.0)
        if type(speed) not in (int, float) or not 0.5 <= speed <= 1.5:
            raise SeedanceAPIError("Speed must be between 0.5 and 1.5")
        meta["speed"] = speed
        # The Flash UI hides instructions without erasing the user's standard-mode text.
        if model == INWORLD[0]:
            instructions = text(kwargs, "instructions", 1000).strip()
            if instructions:
                meta["instructions"] = instructions
    return {"model": model, "prompt": prompt, "metadata": meta}
