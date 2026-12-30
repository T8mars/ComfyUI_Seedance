"""Build V9 examples without rewriting any pre-V9 workflow."""
import json

from generate_midjourney_workflows import (
    EXAMPLES_DIR, WorkflowBuilder, add_config, add_midjourney, load_image_node, save_image_node,
)


CASES = {
    "imagine": "文生图",
    "reference": "参考图生成",
    "hd": "原生高清",
    "thinking": "思考模式",
    "hd-thinking": "高清与思考",
}


def build(mode):
    name = f"midjourney-v9-{mode}"
    builder = WorkflowBuilder(name)
    config = add_config(builder)
    prompt = ("Use the reference image as inspiration for a watercolor landscape in morning light."
              if mode == "reference" else
              "Two red cranes on opposite banks of a misty river, one on the left and one on the right, watercolor landscape.")
    node = add_midjourney(
        builder, config, "midjourney-imagine", 390, 60, title="Midjourney V9 · " + CASES[mode],
        overrides={"version": "9", "speed": "fast", "prompt": prompt, "size": "16:9",
                   "hd": mode in ("hd", "hd-thinking"), "thinking": mode in ("thinking", "hd-thinking")},
    )
    if mode == "reference":
        source = builder.add(load_image_node(builder.node_id(), 20, 70, "选择参考图"))
        builder.connect(source, "IMAGE", node, "image1", "IMAGE")
    for i in range(4):
        save = builder.add(save_image_node(
            builder.node_id(), 970 + (i % 2) * 340, 60 + (i // 2) * 380, f"{name}-{i + 1}"
        ))
        builder.connect(node, f"image{i + 1}", save, "images", "IMAGE")
    return builder.document()


if __name__ == "__main__":
    for mode in CASES:
        path = EXAMPLES_DIR / f"midjourney-v9-{mode}.json"
        path.write_text(json.dumps(build(mode), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(path)
