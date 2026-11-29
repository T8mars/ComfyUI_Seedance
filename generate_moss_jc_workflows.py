"""Generate the blank-key Moss Image JC workflow without rewriting legacy examples."""

from generate_image26_workflows import save_image
from generate_kling_v4_workflows import Workflow


def main():
    w = Workflow()
    node = w.generate("Moss_Image", {
        "model": "moss-image-jc", "ratio": "3:4", "resolution": "1k",
        "prompt": "A tiny cobalt-blue ceramic teapot on a pale wooden desk, soft morning light, clean product photograph, no text.",
    }, title="Moss Image JC 文生图")
    node["size"] = [480, 390]
    save_image(w, node, "seedance/moss-image-jc")
    w.write("moss-image-jc.json")


if __name__ == "__main__":
    main()
