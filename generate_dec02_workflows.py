"""Write eleven credential-free Dec 2 workflow examples."""

from generate_image26_workflows import save_image
from generate_kling_v4_workflows import Workflow
from generate_llm_workflows import preview
from generate_nov21_workflows import reference, video_example
from ComfyUI_Seedance.core.dec02_models import H3D, SA, VOICES


CHAT = ("zhenzhen/muse-spark-open", "minimax/minimax-m3", "minimax/minimax-m3.1-flash")


def main():
    for model in H3D:
        w = Workflow()
        values = {"model": model, "generate_type": "Geometry", "face_count": 10000}
        if model == H3D[0]:
            values["prompt"] = "A single round ceramic teapot with a lid, a spout and one curved handle."
        node = w.generate("Hunyuan3D_v3_6", values, title=model)
        if model == H3D[1]:
            reference(w, node, "IMAGE", "image1", 30, "选择正面参考图", "example_front.png")
        preview3d = w.add("Preview3D", (1050, 60), (430, 400),
            [{"name": "model_file", "type": "FILE_3D", "link": None}], [], [], "预览 GLB")
        save = w.add("SaveGLB", (1050, 520), (360, 150),
            [{"name": "mesh", "type": "FILE_3D", "link": None}], [], ["3d/" + model], "保存 GLB")
        w.connect(node, 0, preview3d, "model_file")
        w.connect(node, 0, save, "mesh")
        w.write(model + ".json")
    for model in CHAT:
        w = Workflow()
        node = w.generate("Seedance_LLM_API", {"model": model, "max_tokens": 2048,
            "prompt": "Explain in one sentence how a ceramic teapot is glazed.", "stream": False}, title=model)
        preview(w, node, (1050, 70))
        w.write(model.replace("/", "-") + ".json")
    for mode, suffix, model in (
        ("generate", "Generate", SA), ("separation", "Separation", SA + "-separation"),
        ("dubbing", "Dubbing", SA + "-video-dubbing"),
        *[("voice", "Voice_Over", m) for m in VOICES],
    ):
        w = Workflow()
        values = {}
        if mode == "generate":
            values["prompt"] = "A soft doorbell followed by the line: Welcome to the pottery studio."
        elif mode == "separation":
            values["prompt"] = "Separate the speaking voice and background music into individual tracks."
        elif mode == "voice":
            values.update(model=model, prompt="Welcome to our pottery studio. This is a little blue ceramic teapot.")
        else:
            values["target_language"] = "zh"
        node = w.generate("Seed_Audio_1_5_" + suffix, values, title=model)
        if mode in ("voice", "dubbing"):
            reference(w, node, "VIDEO", "video", 30, "选择符合限制的 MP4/MOV；翻配视频需有清楚人声")
        elif mode == "separation":
            reference(w, node, "AUDIO", "audio1", 30, "选择混合音频（WAV/MP3）")
        if mode == "dubbing":
            video_example(w, node, model)
        else:
            audio = w.add("PreviewAudio", (1050, 70), (330, 180),
                          [{"name": "audio", "type": "AUDIO", "link": None}], [], [], "试听生成音频")
            w.connect(node, 0, audio, "audio")
            w.write(model + ".json")
    w = Workflow()
    node = w.generate("Anima_Base_T2I", {"prompt": "Hand-painted pastel illustration of a blue teapot and a sleepy cat beside a sunny window."},
                      title="Anima Base 文生图")
    save_image(w, node, "seedance/anima-base")
    w.write("Anima-base-t2i.json")


if __name__ == "__main__":
    main()
