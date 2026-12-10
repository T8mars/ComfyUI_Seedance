"""Write one blank-key workflow for every Seedance Discount model."""
from generate_kling_v4_workflows import Workflow
from generate_seedream55_draft_workflows import save_video
from ComfyUI_Seedance.core.seedance_discount import MODELS

PROMPT = "A red ceramic mug stays centered on a table; a very slow camera push. No words."
IMAGE_REFERENCE_PROMPT = "Animate the red ceramic mug from @Image 1 with a gentle camera push-in. Bright daylight. No text."
MULTI_PROMPT = "Keep the red ceramic mug in @Image 1 and use the slow move in @Video 1. Soft ambience like the supplied sound. No text."


def main():
    for version, models in MODELS.items():
        key = f"Seedance_{version.replace('.', '_')}_Discount_Video"
        for model in models:
            mode = model.rsplit("-", 1)[-1]
            workflow = Workflow()
            workflow.config["pos"] = [40, {"t2v": 40, "i2v": 670, "multi": 970}[mode]]
            mixed = version == "2.5" and mode == "multi"
            prompt = MULTI_PROMPT if mixed else IMAGE_REFERENCE_PROMPT if mode == "multi" else PROMPT
            if mode == "multi" and not mixed:
                workflow.config["pos"] = [40, 350]
            node = workflow.generate(key, {"model": model, "seconds": 4, "resolution": "480p",
                "ratio": "16:9", "prompt": prompt},
                title=f"Seedance {version} Discount · {mode}")
            if mode != "t2v":
                source = workflow.load("IMAGE", 40, "选择首帧图" if mode == "i2v" else "选择参考图", "discount_mug_start.png")
                workflow.connect(source, 0, node, "image1")
            if mode == "i2v":
                workflow.connect(workflow.load("IMAGE", 350, "可选尾帧图（与首帧同宽高比）", "discount_mug_end.png"), 0, node, "image2")
            if mixed:
                workflow.connect(workflow.load("VIDEO", 350, "选择参考视频（MP4/MOV）", "discount_motion.mp4"), 0, node, "video1")
                workflow.connect(workflow.load("AUDIO", 660, "选择参考音频", "discount_roomtone.wav"), 0, node, "audio1")
            save_video(workflow, node, model)
            workflow.write(model + ".json")


if __name__ == "__main__":
    main()
