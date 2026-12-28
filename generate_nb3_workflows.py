"""Generate credential-free Nano Banana 3 text and two-reference workflows, including transparent PNG for both profiles."""
from generate_latest_model_workflows import _config, _workflow
from generate_qwen21_animate_workflows import _generator, _save, _source

KEY = "Zhenzhen_Image_NB_3"
LOWPRICE_KEY = "Zhenzhen_Image_NB_3_Lowprice"


def nb3_workflow(edit=False, *, lowprice=False, transparent=False):
    key = LOWPRICE_KEY if lowprice else KEY
    model = "zhenzhen-image-nb-3-lowprice" if lowprice else "zhenzhen-image-nb-3"
    prefix = "nb3_lowprice" if lowprice else "nb3"
    label = "Nano Banana 3 低价版" if lowprice else "Nano Banana 3"
    count = 2 if edit else 0
    gen = count + 2
    config_edge = count + 1
    output_edge = count + 2
    config, link = _config(config_edge, gen, 14)
    config["pos"] = [40, 60]
    config["title"] = "API 配置：填写自己的密钥"
    nodes, links = [config], [link]
    for i in range(1, count + 1):
        ref = _source(i + 1, "IMAGE", i, 180 + (i - 1) * 350)
        ref["title"] = f"选择参考图 {i}"
        ref["widgets_values"][0] = f"nb3_reference_{i}.png"
        nodes.append(ref)
        links.append([i, i + 1, 0, gen, i - 1, "IMAGE"])
    inputs = [
        {"name": f"image{i}", "type": "IMAGE", "shape": 7, "link": i if i <= count else None}
        for i in range(1, 15)
    ] + [{"name": "api_config", "type": "SEEDANCE_CONFIG", "shape": 7, "link": config_edge}]
    title = "图像编辑" if edit else "文生图"
    prompt = (
        "Place the red ceramic mug from image 1 on the blue wooden table in image 2, preserve the handle and table texture. No writing."
        if edit else "A red ceramic mug on a blue wooden table, one mug only, soft studio daylight, no writing."
    )
    if transparent:
        title = "透明背景"
        prompt = "An isolated glossy red enamel teapot with a round handle, centered, clean product cutout, no text, no floor, no shadows."
    background = "transparent" if transparent else "opaque"
    ratio = "auto" if lowprice else "1:1" if edit else "3:2"
    generator = _generator(
        gen, key, "IMAGE", inputs, output_edge,
        [prompt, "1:1" if transparent else ratio, "1K", False, 0, "fixed", background], f"{label} {title}",
    )
    generator["outputs"].extend([
        {"name": "mask", "type": "MASK", "links": None},
        {"name": "local_path", "type": "STRING", "links": None},
    ])
    nodes.append(generator)
    save = _save(gen + 1, "IMAGE", output_edge, "保存生成图片")
    save["widgets_values"] = [f"seedance/{prefix}_{'edit' if edit else 'text'}"]
    if transparent:
        save["title"] = "保存透明 PNG（RGBA）"
        save["widgets_values"] = [f"seedance/{prefix}_transparent"]
    nodes.append(save)
    links.append([output_edge, gen, 0, gen + 1, 0, "IMAGE"])
    _workflow(f"{model}{title}.json", nodes, links)


if __name__ == "__main__":
    nb3_workflow()
    nb3_workflow(True)
    nb3_workflow(lowprice=True)
    nb3_workflow(True, lowprice=True)
    nb3_workflow(transparent=True)
    nb3_workflow(lowprice=True, transparent=True)
