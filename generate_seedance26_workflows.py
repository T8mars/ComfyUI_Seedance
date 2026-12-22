"""Credential-free Seedance 2.6, MAGI, StepAudio and Decision examples."""

from generate_kling_v4_workflows import Workflow
from generate_llm_workflows import preview
from generate_seedream55_draft_workflows import save_video
from ComfyUI_Seedance.core import seedance26

PROMPT = "A red ceramic mug on a table, soft daylight, subtle camera push, no words."
START = "discount_mug_start.png"
END = "discount_mug_end.png"
VIDEO = "discount_motion.mp4"
AUDIO = "discount_roomtone.wav"


def lowprice_modes(reference_prompt):
    """Shared file suffix, title, prompt and number of reference loaders for both LowPrice models."""
    return (
        ("text", "文生视频", "A lighthouse at dusk, slow pan over the ocean.", 0),
        ("image", "图片参考", "Show the red mug from the reference image on a table in soft daylight. "
         "Slow camera push in, no text.", 1),
        ("reference", "多模态参考", reference_prompt, 3),
    )


def video_example(model, mode):
    w = Workflow()
    magi = model == seedance26.MAGI
    name = model + ("-" + mode if magi or mode in ("edit", "extend") else "")
    fields = {"model": model, "prompt": PROMPT, "seconds": 4}
    refs = []
    if mode == "i2v":
        refs = [("image1", "选择首帧", START), ("image2", "可选尾帧", END)]
    elif mode in ("extend", "edit"):
        fields.update(omni_reference_task_type=mode, ratio="adaptive", auto_duration=mode == "edit",
                      prompt="Change the mug color to blue and preserve camera motion." if mode == "edit" else
                             "Continue the same camera movement, keeping the red mug in focus.")
        refs = [("video1", "选择原视频", VIDEO)]
    elif mode == "multi":
        fields.update(omni_reference_task_type="reference",
                      prompt="Show the mug in @Image 1, match the motion in @Video 1 and ambience of @Audio 1.")
        refs = [("image1", "选择外观参考图", START), ("video1", "选择动作参考视频", VIDEO),
                ("audio1", "选择参考音频", AUDIO)]
    elif mode == "reference":
        fields.update(prompt="Show the red mug in @Image1 on a light wooden table in warm sunlight. Slow push in.")
        refs = [("image1", "选择参考图（非首帧）", START)]
    node = w.generate("Magi_2_Per_Task" if magi else "Seedance_2_6_Video", fields, title=name)
    for index, (slot, title, filename) in enumerate(refs):
        w.connect(w.load(slot[:-1].upper(), 40 + 310 * index, title, filename), 0, node, slot)
    w.config["pos"] = [40, 40 + 310 * len(refs)]
    save_video(w, node, name)
    w.write(name + ".json")


def main():
    for model in seedance26.MODELS:
        video_example(model, model.rsplit("-", 1)[-1])
    video_example("seedance-2.6-standard-multi", "extend")
    video_example("seedance-2.6-global-standard-multi", "edit")
    for mode in ("text", "reference"):
        video_example(seedance26.MAGI, mode)

    w = Workflow()
    node = w.generate("StepAudio3_TTS", {"prompt": "早上好，今天的天气很适合散步。"}, title="StepAudio 3 · 语音合成")
    save = w.add("SaveAudio", (1080, 60), (335, 250), [{"name": "audio", "type": "AUDIO", "link": None}],
                 [("audio", "AUDIO")], ["seedance/stepaudio-3-tts"], "试听并保存音频")
    w.connect(node, 0, save, "audio")
    w.write("stepfun-stepaudio-3-tts.json")

    w = Workflow()
    node = w.generate("StepAudio3_ASR_Max", {}, title="StepAudio 3 ASR Max · 转写")
    node["size"] = [510, 260]
    w.connect(w.load("AUDIO", 30, "选择要转写的语音", "stepaudio_speech.wav"), 0, node, "audio")
    preview(w, node, (1050, 60))
    w.nodes[-1]["title"] = "转写文本"
    w.write("stepfun-stepaudio-3-asr-max.json")

    w = Workflow()
    node = w.generate("GM_Decision_Latest", {"state": "My device does not turn on. I need technical help."},
                      title="Gemini Decision · 工单分类")
    preview(w, node, (1050, 60))
    w.nodes[-1]["title"] = "决策结果及概率"
    w.write("zhenzhen-gm-decision-latest.json")


if __name__ == "__main__":
    main()
