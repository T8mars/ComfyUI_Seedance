"""Write blank-key LTX cleanup and three FLUX 3.1 Video workflows."""
from generate_kling_v4_workflows import Workflow
from generate_seedream55_draft_workflows import save_video
from ComfyUI_Seedance.core.ltx_flux31 import FLUX, LTX

REFERENCE_PROMPT = ("A glossy red ceramic mug on a quiet wooden table. Keep its rounded shape and red glaze "
                    "from the reference image. A slow camera push based on the reference clip. "
                    "Soft neutral room ambience inspired by the sound reference. No text or overlays.")


def main():
    w=Workflow()
    w.config["pos"]=[40,365]
    node=w.generate("LTX_Subtitle_Watermark_Remove",{},title="LTX 视频去字幕与水印")
    w.connect(w.load("VIDEO",65,"选择自己有权处理的 5–20 秒视频","ltx_overlay_source.mp4"),0,node,"video1")
    save_video(w,node,LTX)
    w.write(LTX+".json")

    prompts={
        "text":"A red ceramic mug on a wooden table. A slow camera push, soft daylight, quiet room ambience.",
        "frame":"From this first frame, slowly push toward the red mug. Keep the cup still with quiet room ambience.",
        "reference":REFERENCE_PROMPT,
    }
    for mode in ("text","frame","reference"):
        w=Workflow()
        w.config["pos"]=[40,([50,350,975][("text","frame","reference").index(mode)])]
        node=w.generate("Flux_3_1_Video",{"generation_type":mode,"prompt":prompts[mode],"quality":"low",
                          "ratio":"api_default" if mode=="frame" else "16:9"},title=f"FLUX 3.1 Video · {mode}")
        if mode!="text":
            w.connect(w.load("IMAGE",30,"选择参考图" if mode=="reference" else "选择首帧图","flux_mug.png"),0,node,"image1")
        if mode=="reference":
            w.connect(w.load("VIDEO",335,"选择视频参考","flux_motion.mp4"),0,node,"video1")
            w.connect(w.load("AUDIO",640,"选择音频参考","flux_roomtone.wav"),0,node,"audio1")
        save_video(w,node,f"{FLUX}-{mode}")
        w.write(f"{FLUX}-{mode}.json")


if __name__=="__main__":
    main()
