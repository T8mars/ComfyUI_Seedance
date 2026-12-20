"""Reproduce the Flash LowPrice, Muse Glimmer 1.5 and Lyria 4 examples."""
from generate_kling_v4_workflows import Workflow
from generate_llm_workflows import preview
from generate_seedance26_workflows import START, VIDEO, AUDIO
from generate_seedream55_draft_workflows import save_video
from ComfyUI_Seedance.core.seedance26 import FLASH_LOWPRICE


def main():
    for mode, label, prompt, count in [
        ("text", "文生视频", "A lighthouse at dusk, slow pan over the ocean.", 0),
        ("image", "图片参考", "Show the red mug from the reference image on a table in soft daylight. "
         "Slow camera push in, no text.", 1),
        ("reference", "混合参考", "Show the red ceramic mug from the reference image, "
         "matching the camera movement and ambient sound of the supplied clips.", 3),
    ]:
        w = Workflow()
        name = FLASH_LOWPRICE + "-" + mode
        node = w.generate("Seedance_2_6_LowPrice", {"model": FLASH_LOWPRICE, "prompt": prompt, "seconds": 4},
                          title="Seedance 2.6 Flash LowPrice · " + label)
        sources = [("IMAGE", "外观参考（不是首帧）", START), ("VIDEO", "动作参考", VIDEO), ("AUDIO", "声音参考", AUDIO)]
        for index, (kind, title, file) in enumerate(sources[:count]):
            w.connect(w.load(kind, 40 + index * 320, title, file), 0, node, kind.lower() + "1")
        w.config["pos"] = [40, 40 + 320 * count]
        save_video(w, node, name)
        w.write(name + ".json")

    for vision in (False, True):
        w = Workflow()
        prompt = ("What color is the mug? Answer with just one English color word." if vision else
                  "写一句介绍海边灯塔的短句，不超过 20 个字。")
        node = w.generate("Seedance_LLM_API", {"model": "zhenzhen/muse-glimmer-1.5", "prompt": prompt, "stream": vision},
                          title="Muse Glimmer 1.5 · " + ("流式识图" if vision else "文本对话"))
        node["size"] = [560, 720]
        if vision:
            w.connect(w.load("IMAGE", 40, "选择要分析的图片", START), 0, node, "image1")
            w.config["pos"] = [40, 400]
        preview(w, node, (1100, 80))
        w.write("llm-zhenzhen-muse-glimmer-1.5-" + ("vision" if vision else "text") + ".json")

    for reference in (False, True):
        w = Workflow()
        prompt = ("An original 45-second instrumental track inspired by the reference. Warm piano, gentle upright "
                  "bass and brushed drums. No singing or speech." if reference else
                  "A 45-second instrumental jazz trio, warm piano, brushed drums and upright bass, 90 BPM.")
        node = w.generate("Lyria_4", {"prompt": prompt}, title="Lyria 4 · " + ("器乐参考" if reference else "文本生成音乐"))
        node["size"] = [530, 460]
        if reference:
            w.connect(w.load("AUDIO", 40, "选择不含人声的器乐参考", "lyria_instrumental.wav"), 0, node, "audio1")
            w.config["pos"] = [40, 400]
        player = w.add("PreviewAudio", (1050, 100), (330, 190),
                       [{"name": "audio", "type": "AUDIO", "link": None}], [], [], "试听音乐（原始 MP3 已保存）")
        w.connect(node, 0, player, "audio")
        w.write("zhenzhen-lyria-4-" + ("reference" if reference else "text") + ".json")


if __name__ == "__main__":
    main()
