"""Create blank-key examples of supported H3 generation modes."""

from generate_kling_v4_workflows import Workflow
from generate_nov21_workflows import reference, video_example
from ComfyUI_Seedance.core.h3_multiref import PROFILES


MODES = (
    ("turbo", "Turbo_1MP", "", "672p", True, True),
    ("turbo", "Turbo_1MP", "-text", "768p", False, False),
    ("ref", "Ref_768p", "", "768p", False, False),
    ("ref", "Ref_768p", "-mixed", "768p", True, True),
    ("wuxia", "Wuxia_1440p", "", "1440p", True, False),
)


def main():
    for kind, key, suffix, resolution, image, audio in MODES:
        profile = PROFILES[kind]
        w = Workflow()
        if kind == "wuxia":
            prompt = "<Picture 1> performs a graceful solo martial arts routine on a garden stage. Gentle tracking shot."
        elif audio:
            prompt = "<Picture 1> turns slowly on the platform in time with <Audio 1>. Fixed camera, pastel studio."
        else:
            prompt = "A tiny blue toy robot waves in a pastel workshop. Fixed camera, subtle room ambience."
        values = {"prompt": prompt, "seconds": "3", "resolution": resolution}
        if kind == "wuxia":
            values["wuxia"] = True
        node = w.generate("Minimax_H3_ComfyUI_" + key, values, title=profile.model + suffix)
        if image:
            reference(w, node, "IMAGE", "image1", 30, "选择参考图")
        if audio:
            reference(w, node, "AUDIO", "audio1", 410, "选择一段短参考音频")
        video_example(w, node, profile.model + suffix)


if __name__ == "__main__":
    main()
