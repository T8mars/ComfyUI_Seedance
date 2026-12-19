"""Blank-key MOSS Portrait, Wonder 3.5, Seedance 2.6 LowPrice and GM Helium examples."""
from generate_kling_v4_workflows import Workflow
from generate_llm_workflows import preview
from generate_seedream55_draft_workflows import save_image, save_video
from generate_seedance26_workflows import START, VIDEO, AUDIO
from ComfyUI_Seedance.core import dec06_models, seedance26


def main():
    w = Workflow()
    node = w.generate("ComfyUI_Moss_Portrait", {
        "prompt": "Studio portrait of an adult man in his mid-thirties wearing a navy suit, soft window light, "
                  "light gray background, no text.", "ratio": "3:4"}, title="MOSS Portrait · 人像生成")
    node["size"] = [510, 390]
    save_image(w, node, dec06_models.MOSS)
    w.write(dec06_models.MOSS + ".json")

    w = Workflow()
    node = w.generate("ComfyUI_Wonder_3_5", {"resolution": "2k"}, title="Wonder 3.5 · 图片放大")
    node["size"] = [510, 290]
    w.connect(w.load("IMAGE", 40, "选择一张 RGB 图片", START), 0, node, "image1")
    save_image(w, node, dec06_models.WONDER)
    w.write(dec06_models.WONDER + ".json")

    for reference in (False, True):
        w = Workflow()
        name = seedance26.LOWPRICE + ("-reference" if reference else "-text")
        prompt = ("Show the red ceramic mug in the reference image on a table in soft daylight. "
                  "Match the reference camera motion and ambient sound." if reference else
                  "A lighthouse at dusk, slow pan over the ocean.")
        node = w.generate("Seedance_2_6_LowPrice", {"prompt": prompt, "seconds": 4},
                          title="Seedance 2.6 LowPrice · " + ("多模态参考" if reference else "文生视频"))
        if reference:
            for index, (kind, label, source) in enumerate([
                ("IMAGE", "参考图（不是首帧）", START), ("VIDEO", "动作参考视频", VIDEO),
                ("AUDIO", "环境参考音频", AUDIO),
            ]):
                w.connect(w.load(kind, 40 + 320 * index, label, source), 0, node, kind.lower() + "1")
            w.config["pos"] = [40, 1000]
        save_video(w, node, name)
        w.write(name + ".json")

    for vision in (False, True):
        w = Workflow()
        prompt = ("What color is the mug? Answer with just one English color word." if vision else
                  "请为一只红色陶瓷杯写一句不超过 20 个字的产品介绍。")
        node = w.generate("Seedance_LLM_API", {"model": "zhenzhen/gm-helium", "prompt": prompt, "stream": vision},
                          title="GM Helium · " + ("流式识图" if vision else "文本对话"))
        node["size"] = [560, 720]
        if vision:
            w.connect(w.load("IMAGE", 40, "选择要分析的图片", START), 0, node, "image1")
            w.config["pos"] = [40, 400]
        preview(w, node, (1100, 80))
        w.write("llm-zhenzhen-gm-helium-" + ("vision" if vision else "text") + ".json")


if __name__ == "__main__":
    main()
