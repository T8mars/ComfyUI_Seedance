"""One blank-key workflow per HappyWan SKU, plus the edit/extend modes."""
from generate_kling_v4_workflows import Workflow
from generate_nov21_workflows import reference, video_example
from ComfyUI_Seedance.core.happywan import MODELS

PROMPT = "A small blue ceramic mug on a warm wooden table, lit by late-afternoon sun. Slow, stable camera."


def generate(model, task="reference"):
    w = Workflow()
    opts = {"model":model, "prompt":PROMPT, "seconds":2, "resolution":"480p",
            "ratio":"16:9", "generate_audio":False, "reference_task_type":task}
    if model == "happywan-prime-r2v" and task == "reference":
        opts["generate_audio"] = True
    if task == "edit":
        opts.update(prompt="Make the original clip look like a warm pastel illustration. Keep its motion and length.",
                    ratio="adaptive", duration_mode="auto")
    elif task == "extend":
        opts.update(prompt="Continue the original movement and lighting for a short natural closing shot.",
                    ratio="adaptive")
    node = w.generate("HappyWan_Video",opts,title=model + ("" if task=="reference" else " / "+task))
    if task in {"edit","extend"}:
        reference(w,node,"VIDEO","video1",35,"选择一段源视频（MP4/MOV，2–45 秒，24–60 fps）")
    elif model.endswith("-i2v"):
        reference(w,node,"IMAGE","image1",35,"选择首帧图")
        if model == "happywan-global-prime-i2v":
            reference(w,node,"IMAGE","image2",365,"选择可选尾帧图","example_end.png")
    elif model.endswith("-r2v"):
        reference(w,node,"IMAGE","image1",35,"选择参考图")
        if model == "happywan-prime-r2v":
            reference(w,node,"VIDEO","video1",365,"选择参考视频")
            reference(w,node,"AUDIO","audio1",695,"选择参考音频")
    video_example(w,node,model + ("" if task=="reference" else "-"+task))


def main():
    for model in MODELS:
        generate(model)
    generate("happywan-global-standard-r2v","edit")
    generate("happywan-global-prime-r2v","extend")


if __name__ == "__main__":
    main()
