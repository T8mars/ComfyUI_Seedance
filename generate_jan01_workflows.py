"""Regenerate the January gateway workflows. No local credentials or result URLs."""
from generate_dec24_workflows import example, text_preview
from generate_seedream55_draft_workflows import save_image, save_video
from ComfyUI_Seedance.core import jan01_models as j, seedance_discount

PHOTO = ("image1", "IMAGE", "选择参考图", "reference.png")
VOICE = ("audio1", "AUDIO", "选择至少 5 秒的语音", "speech.wav")
CLIP = ("video1", "VIDEO", "选择源视频", "source.mp4")
PROMPT = "A ceramic teapot on a sunny windowsill, soft daylight, slow camera push."
TALK = "The adult presenter speaks naturally while facing the camera."


def build(key, model, values, sources=()):
    return example(key, model, {"model": model, **values}, sources)


def main():
    w, node = build("Qwen_Audio_4_TTS", j.TTS, {"text": "大家好，欢迎来到今天的创意演示。让我们一起看看窗边的小茶壶。"})
    save = w.add("SaveAudio", (1090, 80), (340, 220), [{"name": "audio", "type": "AUDIO", "link": None}],
                 [], ["seedance/" + j.TTS], "保存合成语音")
    w.connect(node, 0, save, "audio")
    w.write(j.TTS + ".json")
    w, node = build("Qwen_Audio_4_ASR", j.ASR, {}, [("audio", "AUDIO", "选择待转写的录音", "speech.wav")])
    text_preview(w, node, "语音转写结果")
    w.write(j.ASR + ".json")

    for model in j.QWEN:
        edit = model.endswith("i2i")
        opts = {"prompt": "Keep the teapot and soften the light." if edit else "A blue teapot icon, clean outline.",
                "consistent_edit": edit, "size_mode": "ratio", "ratio": "1:1"}
        w, node = build("Qwen_Image_3_5", model, opts, [PHOTO] if edit else [])
        join = w.add("JoinImageWithAlpha", (1040, 80), (270, 100), [
            {"name": "image", "type": "IMAGE", "link": None}, {"name": "alpha", "type": "MASK", "link": None}],
            [("image", "IMAGE")], [], "保留透明通道")
        w.connect(node, 0, join, "image")
        w.connect(node, 4, join, "alpha")
        save_image(w, join, model)
        w.nodes[-1]["pos"] = [1380, 80]
        w.write(model + ".json")
    w, node = build("ComfyUI_MJ_25D", j.MJ, {"prompt": "A blue ceramic teapot on a yellow cloth, stylized illustration."})
    save_image(w, node, j.MJ)
    w.write(j.MJ + ".json")

    w, node = build("Drama_Script", j.DRAMA, {}, [("video1", "VIDEO", "选择带硬字幕的真人短剧", "episode.mp4")])
    text_preview(w, node, "剧本预览")
    text_preview(w, node, "本地文件路径", 2)
    w.nodes[-1]["pos"] = [1090, 480]
    w.write(j.DRAMA + ".json")

    jobs = [
        ("Smart_Erase", j.ERASE, {"presets": "subtitle"}, [CLIP]),
        ("ComfyUI_Astra_FI", j.ASTRA, {"frame_rate": 60}, [("video1", "VIDEO", "选择 5–45 秒低于 60 fps 的视频", "source.mp4")]),
        ("ComfyUI_H3_Dasiwa_Avatar", j.AVATAR, {"prompt": TALK, "duration_seconds": 5, "resolution": "0.3MP"}, [PHOTO, VOICE]),
        ("ComfyUI_H3_Singularity_V3", j.SINGULAR, {"prompt": TALK, "duration_seconds": 5, "resolution": "0.3MP"}, [PHOTO, VOICE]),
        ("ComfyUI_EverWorld_Omni_1", j.EVER, {"prompt": "The presenter waves and smiles.", "duration_seconds": 5}, [PHOTO]),
        ("ComfyUI_H3_Dasiwa_V6", j.DASIWA, {"prompt": "The presenter waves and smiles.", "duration_seconds": 5}, [PHOTO]),
        ("ComfyUI_H3_Video_Edit", j.EDIT, {"prompt": "Replace the background with the scene from image 1. Keep the motion."},
         [PHOTO, ("video1", "VIDEO", "选择至少 5 秒的 MP4", "source.mp4")]),
        ("Magi_2_5", j.MAGI, {"prompt": PROMPT, "seconds": 4}, []),
    ]
    for model in seedance_discount.MODELS["2.6"]:
        jobs.append(("Seedance_2_6_Discount_Video", model, {"prompt": PROMPT, "seconds": 4},
                     [("image1", "IMAGE", "选择首帧", "discount_mug_start.png"),
                      ("image2", "IMAGE", "选择同比例尾帧（可断开）", "discount_mug_end.png")] if model.endswith("i2v") else []))
    for key, model, opts, sources in jobs:
        w, node = build(key, model, opts, sources)
        save_video(w, node, model)
        if model == j.EDIT:
            text_preview(w, node, "对比视频链接（开启 compare 时）", 5)
            w.nodes[-1]["pos"] = [1090, 420]
        w.write(model + ".json")


if __name__ == "__main__":
    main()
