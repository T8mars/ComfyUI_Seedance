"""Blank-key workflows for RelayVSR and transparent BEN3 PNG output."""
from generate_image26_workflows import save_image
from generate_kling_v4_workflows import Workflow
from generate_nov21_workflows import reference
from ComfyUI_Seedance.core.dec06_models import BEN3, RELAY


def main():
    w = Workflow()
    node = w.generate("ComfyUI_RelayVSR_X2", {"detail": 0.75}, title="RelayVSR ×2 视频超分")
    reference(w, node, "VIDEO", "video1", 30, "选择 MP4/MOV（长边 ≤1920，≤30 fps）")
    w.save_video(node)
    w.nodes[-1]["title"] = "保存 HEVC 视频（auto / auto）"
    w.nodes[-1]["widgets_values"][0] = "seedance/" + RELAY
    w.write(RELAY + ".json")

    w = Workflow()
    node = w.generate("ComfyUI_BEN3_Background_Removal", {}, title="BEN3 透明背景")
    reference(w, node, "IMAGE", "image1", 30, "选择一张待抠图的图片")
    alpha = w.add("JoinImageWithAlpha", (1025, 75), (260, 95),
                  [{"name": "image", "type": "IMAGE", "link": None},
                   {"name": "alpha", "type": "MASK", "link": None}],
                  [("IMAGE", "IMAGE")], [], "将原始透明度合并进 PNG")
    w.connect(node, 0, alpha, "image")
    w.connect(node, 4, alpha, "alpha")
    save_image(w, alpha, "seedance/" + BEN3)
    w.nodes[-1]["pos"] = [1335, 75]
    w.write(BEN3 + ".json")


if __name__ == "__main__":
    main()
