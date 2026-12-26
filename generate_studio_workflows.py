"""Rebuild examples for Global Flash, Kimi, Hy and hosted ComfyUI workflows."""

from generate_kling_v4_workflows import Workflow
from generate_llm_workflows import preview
from generate_seedance26_workflows import video_example, START
from generate_seedream55_draft_workflows import save_video
from ComfyUI_Seedance import nodes

ACTOR = "studio_actor.png"
SQUARE = "studio_square.png"
VOICE = "studio_voice.wav"
SOURCE = "studio_motion.mp4"
SPEECH = "stepaudio_speech.wav"
MUSIC = "studio_music.wav"
PERFORMANCE = "The performer in the teal jacket waves to the camera. Minimal movement, steady shot."
MUG = "A red ceramic mug on an oak table, soft light, slow camera push-in."


def build(name, key, title, values, refs):
    w = Workflow()
    n = w.generate(key, values, title=title)
    for i, (port, filename, label) in enumerate(refs):
        kind = next(x["type"] for x in n["inputs"] if x["name"] == port)
        loader = w.load(kind, 40 + 325*i, label, filename)
        w.connect(loader, 0, n, port)
        if key == "ComfyUI_Flux_2_Klein_Inpaint":
            w.connect(loader, 1, n, "mask")
    w.config["pos"] = [40, 40 + 325*len(refs)]
    output = nodes.NODE_CLASS_MAPPINGS[key].RETURN_TYPES[0]
    if output == "VIDEO":
        save_video(w, n, name)
    elif output == "AUDIO":
        listen = w.add("PreviewAudio", (1080, 80), (325, 200), [{"name": "audio", "type": "AUDIO", "link": None}],
                       [], [], "试听合成语音 · 原始 FLAC 已保存")
        w.connect(n, 0, listen, "audio")
    elif output == "IMAGE":
        captions = {
            "comfyui-character-card": [(0, "角色卡"), (4, "面部特写"), (5, "角色三视图")],
            "comfyui-anime-to-photo": [(0, "六张写实效果图"), (4, "对比图")],
        }.get(name, [(0, "图片")])
        for i, (slot, caption) in enumerate(captions):
            prefix = f"seedance/{name}/{n['outputs'][slot]['name']}"
            dest = w.add("SaveImage", (1080, 65 + 325*i), (335, 250),
                         [{"name": "images", "type": "IMAGE", "link": None}], [], [prefix], "保存" + caption)
            w.connect(n, slot, dest, "images")
    else:
        n["size"] = [560, 740]
        preview(w, n, (1100, 80))
    w.write(name + ".json")


def example(key, values, *refs, suffix="", mode=""):
    model = nodes.NODE_CLASS_MAPPINGS[key].MODEL
    title = nodes.NODE_DISPLAY_NAME_MAPPINGS[key]
    build(model + suffix, key, title + (" · " + mode if mode else ""), values, refs)


def main():
    for mode in ("t2v", "i2v", "multi"):
        video_example("seedance-2.6-global-flash-" + mode, mode)
    for model in ("moonshotai/kimi-k3.2-flash", "tencent/hy4.1-flash"):
        name = "llm-" + model.replace("/", "-")
        build(name + "-text", "Seedance_LLM_API", model + " · 文本对话",
              {"model": model, "prompt": "用一句中文描写晴天的天空。"}, [])
    build("llm-tencent-hy4.1-flash-vision", "Seedance_LLM_API", "Hy4.1 Flash · 流式识图",
          {"model": "tencent/hy4.1-flash", "stream": True, "prompt": "What color is the mug?"},
          [("image1", START, "选择待分析图片")])
    mug = ("image1", START, "选择参考图（非首帧）")
    music = ("audio1", MUSIC, "5 秒音乐参考")
    example("Seedance_2_5_LowPrice", {"prompt": "A red train crosses a bridge."}, suffix="-text", mode="文生视频")
    example("Seedance_2_5_LowPrice", {"prompt": MUG}, mug, suffix="-image", mode="图片参考")
    example("Seedance_2_5_LowPrice", {"prompt": MUG, "seconds": 4}, mug, music, suffix="-reference", mode="多模态参考")
    actor = ("image1", ACTOR, "选择 640×360 角色图")
    square = ("image1", SQUARE, "选择 1024×1024 角色图")
    voice = ("audio1", VOICE, "选择驱动音频")
    source = ("video1", SOURCE, "选择单人动作视频")
    portrait = ("image1", "studio_photo.png", "选择清晰的角色正脸图，避免遮挡")
    example("ComfyUI_Qwen_2511_TryOn", {}, ("image1", "studio_portrait.png", "选择 3:4 人物照"),
            ("image2", "studio_shirt.png", "选择服装参考图"))
    speech = ("audio1", SPEECH, "选择已授权音色 · 3–8 秒")
    example("ComfyUI_IndexTTS2", {"prompt": "你好，今天的阳光真好。"}, speech, ("audio2", SPEECH, "选择情绪参考 · 3–8 秒"))
    example("ComfyUI_VoxCPM2", {"prompt": "你好，今天的阳光真好。"}, speech)
    example("ComfyUI_Character_Card", {}, square)
    example("ComfyUI_H3_SelfLift_Avatar", {"prompt": PERFORMANCE}, actor, voice)
    example("ComfyUI_H3_SelfLift_Scene", {"prompt": PERFORMANCE, "end_time": 2}, actor, voice)
    example("ComfyUI_H3_Audio", {"prompt": PERFORMANCE, "end_time": 2, "resolution": "0.5MP"}, actor, voice)
    example("ComfyUI_H3_Character_Swap", {"landscape": True, "frame_load_cap": 24, "reference_resolution": 320},
            portrait, source)
    example("ComfyUI_H3_Continue", {"prompt": PERFORMANCE}, actor, suffix="-standalone", mode="独立生成")
    example("ComfyUI_H3_Continue", {"prompt": PERFORMANCE, "context_enabled": True}, actor,
            ("previous_video", SOURCE, "上一段有声视频（上下文）"), mode="续写")
    example("ComfyUI_H3_Person_Swap", {"prompt": "Keep the movements of the source performer."}, actor, source)
    example("ComfyUI_H3_SelfLift_Dual", {"prompt": PERFORMANCE}, actor)
    example("ComfyUI_H3_SelfLift_MV", {"prompt": "The performer dances to the music."}, actor,
            ("image2", "studio_actor2.png", "第二张 640×360"), ("image3", "studio_actor3.png", "第三张 640×360"), music)
    example("ComfyUI_Wan_Animate_Dance", {}, square, ("video1", "studio_dance.mp4", "选择 512×512 舞蹈视频 · 49 帧"))
    example("ComfyUI_Wan_Animate_Motion", {"frame_load_cap": 24, "reference_resolution": 320}, portrait, source)
    example("ComfyUI_Anime_To_Photo", {}, square)
    example("ComfyUI_Flux_2_Klein_Inpaint", {"prompt": "A red apple on a wooden table"},
            ("image1", "studio_mask.png", "选择 1024×1024 透明 PNG 或绘制遮罩"))
    example("ComfyUI_Moss_Guanlan", {"prompt": "A red ceramic mug on a wooden table. Minimalist product photo."})
    example("ComfyUI_DepthCrafter", {}, ("video1", "discount_motion.mp4", "选择 16:9 视频 · 24 fps"))


if __name__ == "__main__":
    main()
