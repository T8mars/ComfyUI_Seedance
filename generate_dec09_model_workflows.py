"""Build two blank-key workflows for the new December 9 models."""
from generate_kling_v4_workflows import Workflow
from generate_seedream55_draft_workflows import save_image, save_video
from ComfyUI_Seedance.core.dec09_models import FAST, LAYERS

DESCRIPTIONS = "Cream paper background and thin inset border\nOrange sun and layered mountain illustration\nDAYBREAK headline text"


def main():
    w = Workflow()
    w.config["pos"] = [40, 690]
    fast = w.generate("Minimax_H3_ComfyUI_CharSwap_Fast_Token", {"seconds": "5"},
                      title="MiniMax H3 人物替换极速版 · 单人 / 无提示词")
    w.connect(w.load("IMAGE", 40, "选择单人参考图", "charswap_reference.png"), 0, fast, "image1")
    w.connect(w.load("VIDEO", 365, "选择单人源视频（MP4，至少 5 秒）", "charswap_source.mp4"), 0, fast, "video1")
    save_video(w, fast, FAST)
    w.write(FAST + ".json")

    w = Workflow()
    w.config["pos"] = [40, 385]
    layer = w.generate("Zhenzhen_Image_NB_3_Layer_Decomposition", {
        "num_layers": 3, "resolution": "1K", "layer_descriptions": DESCRIPTIONS,
    }, title="Nano Banana 3 图层拆分 · 自下而上")
    w.connect(w.load("IMAGE", 55, "选择待分层海报", "nb3_layers_source.png"), 0, layer, "image")
    save_image(w, layer, LAYERS, alpha=True)
    w.nodes[-2]["properties"] = {"Node name for S&R": "JoinImageWithAlpha", "cnr_id": "comfy-core"}
    w.write(LAYERS + ".json")


if __name__ == "__main__":
    main()
