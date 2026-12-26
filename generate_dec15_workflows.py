"""Generate blank-key examples for the December 15 release candidate."""
import json

from generate_kling_v4_workflows import Workflow
from generate_llm_workflows import preview
from generate_seedream55_draft_workflows import save_image, save_video
from ComfyUI_Seedance.core import dec15_models as spec, llm

START = "discount_mug_start.png"
END = "discount_mug_end.png"
PROMPT = "A red ceramic mug on a table, soft daylight, subtle camera push, no words."
K_KEY = "Kling_V4_5_Preview"
I_KEY = "Zhenzhen_Ideogram_4_6"
QUESTIONS = {"team":{"type":"choice","instructions":"Choose who should review it.",
            "criteria":{"billing":"Handles payments","support":"Handles device problems"}}}


def segment_workflow():
    w = Workflow()
    w.config["pos"] = [40, 380]
    node = w.generate("ComfyUI_Miaoshou_Segment_Video", {}, title="妙手视频镜头切分 · 按顺序输出无声片段")
    node["size"] = [510, 300]
    w.connect(w.load("VIDEO", 40, "选择 MP4/MOV（最长 120 秒）", "miaoshou_shots.mp4"), 0, node, "video1")
    save_video(w, node, spec.MIAOSHOU)
    w.nodes[-1]["title"] = "逐段保存所有镜头（无声 MP4）"
    w.write(spec.MIAOSHOU + ".json")


def kling_workflows():
    for name, mode, convert in (
        (spec.KLING[0], "text", False), (spec.KLING[1], "frame", False),
        (spec.KLING[2], "text", True), (spec.KLING[1] + "-reference", "reference", False),
        (spec.KLING[2] + "-reference", "reference", True),
    ):
        w = Workflow()
        reference = mode == "reference"
        model = spec.KLING[0] if mode == "text" else spec.KLING[1]
        label = {"text": "文生视频", "frame": "首尾帧", "reference": "多图参考"}[mode]
        prompt = ("The performer in Image 1 holds the mug from Image 2, wearing the shirt from Image 3. Slow push-in."
                  if reference else PROMPT)
        start = w.generate(K_KEY, {"model": model, "prompt": prompt, "seconds": 4,
            "resolution": "480p", "ratio": "16:9", "generation_type": "reference" if reference else "frame"},
            title=f"Kling 4.5 Preview · {label} · 480p 样片")
        refs = [("人物 · 图1", "studio_actor.png"), ("杯子 · 图2", START), ("服装 · 图3", "studio_shirt.png")] if reference else (
            [("选择首帧", START), ("选择尾帧", END)] if mode == "frame" else [])
        w.config["pos"] = [40, 40 + 310 * len(refs)]
        for i, (title, filename) in enumerate(refs, 1):
            w.connect(w.load("IMAGE", 40 + 310 * (i - 1), title, filename), 0, start, f"image{i}")
        target = start
        if convert:
            target = w.generate(K_KEY, {"model": spec.KLING[2]}, pos=(1070, 60), title="继承样片 · task_id 转 1080p")
            w.connect_widget(start, 2, target, "draft_task_id")
        save_video(w, target, name, pos=(1710, 80) if convert else (1080, 80))
        w.write(name + ".json")


def main():
    segment_workflow()
    for mode in ("text","frame","reference"):
        w = Workflow()
        node = w.generate("PixVerse_V7_Video", {
            "generation_type":mode,"seconds":3,"resolution":"480p","prompt":(
              "" if mode=="frame" else PROMPT if mode=="text" else
              "@image1 is the red ceramic mug; follow the motion in @video1. Use the soft sound in @audio1.")},
            title=f"PixVerse V7 · {mode}")
        if mode != "text":
            w.config["pos"]=[40,350 if mode=="frame" else 960]
            w.connect(w.load("IMAGE",40,"选择首帧或参考图",START),0,node,"image1")
        if mode == "reference":
            w.connect(w.load("VIDEO",350,"选择参考视频","discount_motion.mp4"),0,node,"video1")
            w.connect(w.load("AUDIO",650,"选择参考音频","discount_roomtone.wav"),0,node,"audio1")
        save_video(w,node,f"pixverse-v7-{mode}")
        w.write(f"pixverse-v7-{mode}.json")

    kling_workflows()

    for mode in ("text","edit"):
        w = Workflow()
        node=w.generate(I_KEY,{"prompt":PROMPT if mode=="text" else
            "Keep the red mug shape. Change the studio background to pale blue."},title=f"Zhenzhen Ideogram 4.6 · {mode}")
        if mode=="edit":
            w.connect(w.load("IMAGE",40,"选择待编辑素材",START),0,node,"image1")
        save_image(w,node,f"zhenzhen-ideogram-4.6-{mode}")
        w.write(f"zhenzhen-ideogram-4.6-{mode}.json")

    w=Workflow()
    node=w.generate("Suno_Music",{"operation":"suno-generation","version":"v6.1","prompt":
        "Instrumental music only: sparse and gentle piano notes with a soft brushed drum groove.",
        "instrumental":True},title="Suno V6.1 纯音乐")
    for i in range(2):
        saver=w.add("SaveAudio",(1090,70+i*300),(335,250),[{"name":"audio","type":"AUDIO","link":None}],
                    [("audio","AUDIO")],[f"seedance/suno-v6.1-{i+1}"],f"保存第 {i+1} 首")
        w.connect(node,i,saver,"audio")
    w.write("suno-v6.1-generation.json")

    for model in llm.DEC15_MODELS:
        w=Workflow()
        args={"model":model, "prompt":"What is 2 + 2? Reply with only the number.",
              "max_tokens":768,"stream":model.endswith("-lowprice")}
        if model == llm.DECISION_MODEL:
            args.update(prompt="The customer was billed twice.",decision_questions=json.dumps(QUESTIONS,ensure_ascii=False))
        node=w.generate("Seedance_LLM_API",args,title=model)
        preview(w,node,(1080,80))
        w.write("llm-"+model.replace("/","-")+".json")


if __name__=="__main__":
    main()
