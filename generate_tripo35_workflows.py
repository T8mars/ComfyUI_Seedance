"""Generate three blank-key H3.5 workflow JSONs without changing legacy ones."""
from generate_kling_v4_workflows import Workflow
from generate_tripo_workflows import image, preview
from ComfyUI_Seedance.core.tripo35 import MODELS

def main():
    for model in MODELS["generate"]:
        w = Workflow()
        values = {"model": model, "face_limit": 5000}
        if "-text-" in model:
            values.update(prompt="A single low-poly wooden treasure chest with a curved lid and iron bands.",
                          negative_prompt="broken mesh", texture="false", pbr="false")
            n = 0
        elif "-image-" in model:
            values.update(texture_quality="fast", geometry_quality="standard")
            n = 1
        else:
            values.update(texture="false", pbr="false")
            n = 4
        node = w.generate("Tripo_H35", values, title=model)
        for index in range(1, n + 1):
            image(w, node, index)
        if n == 4:
            w.config["pos"] = [40,1680]
        preview(w,node)
        save = w.add("SaveGLB",(1080,600),(380,150),
                     [{"name":"mesh","type":"FILE_3D","link":None}],[],["3d/" + model],"保存 GLB")
        w.connect(node,0,save,"mesh")
        w.write(model+".json")

if __name__=="__main__":
    main()
