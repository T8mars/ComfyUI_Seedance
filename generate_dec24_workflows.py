"""Regenerate blank-key video, image, speech, embedding and decision examples."""

import json

from generate_kling_v4_workflows import Workflow
from generate_seedance26_workflows import START, VIDEO
from generate_seedream55_draft_workflows import save_image, save_video
from ComfyUI_Seedance.core import dec24_models as spec

SPEECH = "stepaudio_speech.wav"


def example(key, title, values, sources=()):
    w = Workflow()
    n = w.generate(key, values, title=title)
    for i, (name, kind, caption, filename) in enumerate(sources):
        w.connect(w.load(kind, 40 + 320 * i, caption, filename), 0, n, name)
    w.config["pos"] = [40, 40 + 320 * len(sources)]
    return w, n


def text_preview(w, node, title, slot=0):
    out = w.add("PreviewAny", (1090, 80), (440, 350), [{"name": "source", "type": "*", "link": None}],
                [("STRING", "STRING")], [], title)
    w.connect(node, slot, out, "source")


def media_examples():
    for reference in (False, True):
        inputs = [("image1", "IMAGE", "选择道具参考图", START), ("audio1", "AUDIO", "选择参考语音", SPEECH)]
        prompt = ("桌上放着 <Picture 1> 中的红色杯子。快递员拿起杯子，用 <Audio 1> 中的声音说："
                  "早上好，今天的天气很适合散步。" if reference else
                  "A courier catches a falling letter and whispers: Just in time.")
        name = "minimax-h3-turbo-se-tudou-drama-" + ("reference" if reference else "text")
        w, n = example("Minimax_H3_Tudou_Drama", "土豆文武短剧 · " + ("图像和声音参考" if reference else "文生视频"),
                       {"prompt": prompt, "seconds": 5 if reference else 3}, inputs if reference else ())
        save_video(w, n, name)
        w.write(name + ".json")

    name = "comfyui-moss-krea2"
    w, n = example("ComfyUI_Moss_Krea2", "MOSS + Krea 2 · 文生图", {
        "prompt": "A red ceramic mug by a sunlit window. Minimalist still life photograph, no text."})
    save_image(w, n, name)
    w.write(name + ".json")

    name = "aliyun-video-superres"
    w, n = example("Aliyun_Video_Superres", "阿里云 · 视频超分 2×", {"bitrate": 10},
                   [("video1", "VIDEO", "选择待放大视频", VIDEO)])
    save_video(w, n, name)
    w.write(name + ".json")


def speech_examples():
    for model in spec.INWORLD + spec.VOXTRAL:
        key = "Inworld_TTS" if model in spec.INWORLD else "Voxtral_TTS"
        values = {"model": model, "prompt": "你好，欢迎收听今天的节目。"}
        if model == "inworld-tts-2":
            values.update(instructions="Warm and welcoming", speed=1.1)
        w, n = example(key, model + " · 语音合成", values)
        out = w.add("PreviewAudio", (1090, 80), (330, 190), [{"name": "audio", "type": "AUDIO", "link": None}],
                    [], [], "试听语音（原始 WAV 已保存）")
        w.connect(n, 0, out, "audio")
        w.write(model + ".json")
    for model in spec.INWORLD_STT + spec.VOXTRAL_STT:
        key = "Inworld_STT" if model in spec.INWORLD_STT else "Voxtral_Transcribe"
        w, n = example(key, model + " · 语音转写", {"model": model, "response_format": "verbose_json"},
                       [("audio", "AUDIO", "选择语音文件", SPEECH)])
        text_preview(w, n, "转写文本 · 时间戳见 response")
        w.write(model + ".json")


def language_examples():
    for model in spec.EMBEDDINGS:
        single = model.startswith(("zhenzhen/pplx-", "zhenzhen/voyage-"))
        values = {"model": model, "input_mode": "text" if single else "json",
                  "text": "A mountain lake at dawn." if single else '["red bicycle","blue bicycle"]'}
        w, n = example("Seedance_Embeddings", model + " · " + ("单段向量" if single else "批量向量"), values)
        text_preview(w, n, "模型 · 数量 × 维度（完整数据见 vectors_json）", 4)
        w.write("embedding-" + model.replace("/", "-") + ".json")

    photo = [("image1", "IMAGE", "选择待分析图片", START)]
    for vision in (False, True):
        state = "A red mug is on a table. See the photo." if vision else "My parcel has not arrived."
        values = {"state": state}
        if vision:
            values["questions"] = json.dumps({
                "color": {"type": "choice", "instructions": "What color is the mug?",
                          "criteria": {"red": "Red", "blue": "Blue"}},
                "mug": {"type": "noul", "instructions": "Is there a mug?"},
                "brightness": {"type": "score", "instructions": "How bright is the image?",
                               "criteria": ["low", "medium", "high"]}}, indent=2)
        w, n = example("SubQ_Snap_1_3", "SubQ Snap 1.3 · " + ("多题图片判断" if vision else "工单分流"),
                       values, photo if vision else ())
        text_preview(w, n, "结构化决策")
        w.write("zhenzhen-subq-snap-1.3-" + ("vision" if vision else "text") + ".json")

    for model in ("zhenzhen-sn-5.6", "zhenzhen-op-5.6"):
        for vision in (False, True):
            prompt = ("What color is the mug? Answer with one English color word." if vision else
                      "用一句话描述清晨的海面。")
            values = {"model": model, "prompt": prompt, "stream": vision and model == "zhenzhen-sn-5.6"}
            w, n = example("Seedance_LLM_API", model + (" · 识图" if vision else " · 文本对话"),
                           values, photo if vision else ())
            n["size"] = [560, 740]
            text_preview(w, n, "预览回答")
            w.write("llm-" + model + ("-vision" if vision else "-text") + ".json")


def main():
    media_examples()
    speech_examples()
    language_examples()


if __name__ == "__main__":
    main()
