"""Write Niji 8 examples without touching the legacy Midjourney workflows."""
import json
from generate_midjourney_workflows import (
    EXAMPLES_DIR, REQUIRED_WIDGETS, WorkflowBuilder, add_config, add_midjourney, load_image_node, save_image_node,
)

CASES = (
    ("imagine", "文生图", {}),
    ("edits", "指令编辑", {}),
    ("hd", "原生高清", {"hd": True}),
    ("draft", "24 张草图", {"draft": True}),
)


def main():
    for mode, label, flags in CASES:
        name = f"midjourney-niji8-{mode}"
        w = WorkflowBuilder(name)
        config = add_config(w)
        edit = mode == "edits"
        prompt = ("Change the subject's clothing to cobalt blue. Keep the subject and background, soft watercolor anime style."
                  if edit else "Anime illustration of an origami boat on a quiet spring garden pond, pastel watercolor, no text.")
        node = add_midjourney(w, config, "midjourney-edits" if edit else "midjourney-imagine", 410, 80,
                             title="Niji 8 · " + label,
                             overrides={"version": "unset", "niji": True, "speed": "fast", "prompt": prompt, **flags})
        node["widgets_values"].insert(REQUIRED_WIDGETS.index("seed") + 1, "fixed")
        if edit:
            source = w.add(load_image_node(w.node_id(), 25, 70, "选择待编辑参考图（支持 1–4 张）"))
            w.connect(source, "IMAGE", node, "image1", "IMAGE")
        save = w.add(save_image_node(w.node_id(), 1020, 100, "seedance/" + name))
        w.connect(node, "grid_image" if mode == "draft" else "image1", save, "images", "IMAGE")
        path = EXAMPLES_DIR / (name + ".json")
        path.write_text(json.dumps(w.document(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(path)


if __name__ == "__main__":
    main()
