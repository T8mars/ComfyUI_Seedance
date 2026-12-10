"""Write the standalone NB3 Lowprice decomposition workflow."""
from generate_dec09_model_workflows import DESCRIPTIONS
from generate_kling_v4_workflows import Workflow
from generate_seedream55_draft_workflows import save_image
from ComfyUI_Seedance.core.dec09_models import LAYERS_LOWPRICE


def main():
    workflow = Workflow()
    workflow.config["pos"] = [40, 385]
    split = workflow.generate("Zhenzhen_Image_NB_3_Layer_Decomposition_Lowprice", {
        "num_layers": 3, "resolution": "1K", "layer_descriptions": DESCRIPTIONS,
    }, title="Nano Banana 3 低价版图层拆分 · 自下而上")
    source = workflow.load("IMAGE", 55, "选择待分层海报", "nb3_layers_lowprice_source.png")
    workflow.connect(source, 0, split, "image")
    save_image(workflow, split, LAYERS_LOWPRICE, alpha=True)
    workflow.nodes[-2]["properties"] = {"Node name for S&R": "JoinImageWithAlpha", "cnr_id": "comfy-core"}
    workflow.write(LAYERS_LOWPRICE + ".json")


if __name__ == "__main__":
    main()
