"""Generate the Muse 2, Volc subtitle erase and Suno download examples."""
from generate_kling_v4_workflows import Workflow
from generate_seedream55_draft_workflows import save_image, save_video


def suno(kind):
    w = Workflow()
    if kind != "existing":
        source = w.generate("Suno_Music", {
            "operation": "suno-generation", "version": "v6.1-wild", "instrumental": True,
            "prompt": "Instrumental only, a short gentle jazz piano theme with brushed drums and soft upright bass.",
        }, title="Suno V6.1 Wild 纯音乐")
    if kind == "wild":
        for i in range(2):
            preview = w.add("PreviewAudio", (1080, 60 + 280 * i), (335, 210),
                            [{"name": "audio", "type": "AUDIO", "link": None}], [], [], f"试听第 {i + 1} 首")
            w.connect(source, i, preview, "audio")
        w.write("suno-v6.1-wild-generation.json")
        return

    linked = kind == "linked"
    x = 1060 if linked else 440
    download = w.generate("Suno_Music", {"operation": "suno-download", "formats": "mp3+m4a+wav"},
                          pos=(x, 60), title="Suno 下载第 1 首" if linked else "Suno 下载：填写已完成的源任务 task_id")
    if linked:
        w.connect_widget(source, 8, download, "task_id")
    # Suno already saves the original files. SaveAudio would re-encode them.
    paths = w.add("PreviewAny", (x + 600, 340), (430, 260),
                  [{"name": "source", "type": "*", "link": None}], [("STRING", "STRING")], [], "全部原格式文件路径")
    w.connect(download, 7, paths, "source")
    audio = w.add("PreviewAudio", (x + 600, 60), (335, 210),
                  [{"name": "audio", "type": "AUDIO", "link": None}], [], [], "试听下载的音频")
    w.connect(download, 0, audio, "audio")
    w.write("suno-download-" + kind + ".json")


def main():
    for kind in ("wild", "existing", "linked"):
        suno(kind)
    for video, modes in ((False, ("text", "edit")), (True, ("text", "frame", "reference"))):
        for mode in modes:
            w = Workflow()
            name = ("zhenzhen-video-muse2-" if video else "zhenzhen-image-muse2-") + mode
            values = {"prompt": "A red ceramic mug on a wooden table, warm morning light, soft window shadows, no text.",
                      "size": "16:9"}
            if video:
                values.update(generation_type="auto" if mode == "text" else mode, duration=4,
                              prompt="The red ceramic mug rests on a wooden table. A gentle camera push toward the mug. Quiet birdsong, no speech.")
            node = w.generate("Muse_Video_2" if video else "Muse_Image_2", values, title=name)
            if mode != "text":
                title = "选择首帧" if mode == "frame" else "选择参考图"
                w.connect(w.load("IMAGE", 30, title, "discount_mug_start.png"), 0, node, "image1")
            (save_video if video else save_image)(w, node, name)
            w.write(name + ".json")

    for mode in ("standard", "high_precision"):
        w = Workflow()
        name = "volc-subtitle-erase-" + mode.replace("_", "-")
        node = w.generate("Volc_Subtitle_Erase", {"mode": mode}, title=name)
        w.connect(w.load("VIDEO", 30, "选择带字幕的视频", "volc_demo.mp4"), 0, node, "video1")
        save_video(w, node, name)
        w.write(name + ".json")


if __name__ == "__main__":
    main()
