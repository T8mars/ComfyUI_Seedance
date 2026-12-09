"""Generate credential-free Nano Banana 3 text and two-reference workflows."""
from generate_latest_model_workflows import _config, _workflow
from generate_qwen21_animate_workflows import _generator, _save, _source

KEY = "Zhenzhen_Image_NB_3"


def nb3_workflow(edit=False):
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
    nodes.append(_generator(
        gen, KEY, "IMAGE", inputs, output_edge,
        [prompt, "1:1" if edit else "3:2", "1K", False, 0, "fixed"], f"Nano Banana 3 {title}",
    ))
    save = _save(gen + 1, "IMAGE", output_edge, "保存生成图片")
    save["widgets_values"] = [f"seedance/nb3_{'edit' if edit else 'text'}"]
    nodes.append(save)
    links.append([output_edge, gen, 0, gen + 1, 0, "IMAGE"])
    _workflow(f"zhenzhen-image-nb-3{title}.json", nodes, links)


if __name__ == "__main__":
    nb3_workflow()
    nb3_workflow(True)
