"""Create the Dec 6 workflows with blank keys; retain the existing Muse Spark Open graph."""
from generate_image26_workflows import save_image
from generate_kling_v4_workflows import Workflow
from generate_llm_workflows import preview
from generate_nov21_workflows import reference, video_example
from ComfyUI_Seedance.core import dec06_models as m

IMAGE = "A flat illustration of a little ceramic cup beside a bright window."
VIDEO = "A locked shot of a little ceramic cup by a window, with soft curtains moving."


def main():
    for model in m.CHAT[:2]:
        w = Workflow()
        node = w.generate("Seedance_LLM_API", {"model": model, "prompt": "Explain how a ceramic cup is glazed in one sentence.",
                                               "max_tokens": 2048, "stream": False}, title=model)
        preview(w, node, (1050, 70))
        w.write(model.replace("/", "-") + ".json")
    for model, key in ((m.RMBG, "ComfyUI_RMBG3_Background_Removal"),
                       (m.KANDINSKY, "ComfyUI_Kandinsky_ImageSR_2")):
        w = Workflow()
        node = w.generate(key, {}, title=model)
        reference(w, node, "IMAGE", "image1", 30, "选择一张待处理图片")
        if model == m.RMBG:
            merge = w.add("JoinImageWithAlpha", (1025, 75), (260, 95),
                          [{"name": "image", "type": "IMAGE", "link": None},
                           {"name": "alpha", "type": "MASK", "link": None}],
                          [("IMAGE", "IMAGE")], [], "合并原始透明度")
            w.connect(node, 0, merge, "image")
            w.connect(node, 4, merge, "alpha")
            save_image(w, merge, "seedance/" + model)
            w.nodes[-1]["pos"] = [1335, 75]
        else:
            save_image(w, node, "seedance/" + model)
        w.write(model + ".json")
    w = Workflow()
    node = w.generate("ComfyUI_FlashVSR_Plus_2K", {}, title=m.FLASH)
    reference(w, node, "VIDEO", "video1", 30, "选择 60 秒内、长边小于 2560 的 MP4/MOV")
    video_example(w, node, m.FLASH)
    for model in m.PIXVERSE:
        w = Workflow()
        node = w.generate("PixVerse_V6_Max_Video", {"model": model, "prompt": VIDEO}, title=model)
        if model.endswith("-i2v"):
            reference(w, node, "IMAGE", "image1", 30, "选择首帧图")
        video_example(w, node, model)
    for idx, model in enumerate(m.VIVIX):
        w = Workflow()
        mode = ("text", "frame", "reference", "auto")[idx]
        node = w.generate("Vivix_W1_2_Video", {"model": model, "prompt": VIDEO, "generation_type": mode}, title=model)
        if mode in ("frame", "reference"):
            reference(w, node, "IMAGE", "image1", 30, "选择首帧或参考图")
            if mode == "frame":
                reference(w, node, "IMAGE", "image2", 360, "选择尾帧", "example_end.png")
            else:
                reference(w, node, "AUDIO", "audio1", 360, "选择参考音频")
        video_example(w, node, model)
    for model, key, edit in ((m.FLUX, "Flux_3_1_Image", False), (m.FLUX, "Flux_3_1_Image", True),
                             (m.RECRAFT, "Recraft_V2", False)):
        w = Workflow()
        name = model + ("-edit" if edit else "")
        values = {"prompt": IMAGE}
        if model == m.FLUX:
            values = ({"prompt": "Make the mug in the image a deep green.", "resolution": "2K"} if edit else
                      {"prompt": "Product photo of a ceramic mug on a marble counter, soft morning light",
                       "aspect_ratio": "4:3", "quality": "high", "resolution": "2K"})
        node = w.generate(key, values, title=name)
        if edit:
            reference(w, node, "IMAGE", "image1", 30, "选择要编辑的图片（可逐个接入更多参考图）")
        save_image(w, node, "seedance/" + name)
        w.write(name + ".json")
    w = Workflow()
    node = w.generate("MAI_Transcribe_2_5", {"response_format": "verbose_json", "timestamps": "segment"}, title=m.MAI)
    reference(w, node, "AUDIO", "audio", 30, "选择要转写的音频")
    preview(w, node, (1050, 70))
    detail = w.add("PreviewAny", (1050, 430), (425, 300), [{"name": "source", "type": "*", "link": None}],
                   [("STRING", "STRING")], [], "时间戳 / 响应 JSON")
    w.connect(node, 1, detail, "source")
    w.write(m.MAI + ".json")


if __name__ == "__main__":
    main()
