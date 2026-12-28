import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from PIL import Image
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from ComfyUI_Seedance import NODE_CLASS_MAPPINGS, nodes
from ComfyUI_Seedance.core.client import SeedanceAPIError

KEY = "Zhenzhen_Image_NB_3_Lowprice"
CLS = nodes.ZhenzhenImageNB3Lowprice
PIXELS = torch.zeros((1,8,8,3))


class NB3LowpriceTests(unittest.TestCase):
    def test_independent_node_wrapper_and_standard_contract(self):
        self.assertIs(NODE_CLASS_MAPPINGS[KEY],CLS)
        self.assertIs(NODE_CLASS_MAPPINGS["Zhenzhen_Image_NB_3"],nodes.ZhenzhenImageNB3)
        self.assertIs(NODE_CLASS_MAPPINGS["Zhenzhen_Image_NB_3_Layer_Decomposition"],nodes.ZhenzhenImageNB3LayerDecomposition)
        inputs = CLS.INPUT_TYPES()
        self.assertEqual(inputs["required"]["resolution"][0],["1K","2K","4K","8K"])
        self.assertEqual(inputs["required"]["aspect_ratio"][0],["auto",*nodes.ZhenzhenImageNB3.RATIOS])
        self.assertEqual(inputs["required"]["aspect_ratio"][1]["default"],"auto")
        self.assertEqual(list(inputs["optional"]),[f"image{i}" for i in range(1,15)]+["api_config","skip_error","seed","background"])
        self.assertTrue(inputs["optional"]["seed"][1]["control_after_generate"])
        self.assertTrue(CLS.SEEDANCE_CACHE_ONLY_SEED)
        wrapper=NODE_CLASS_MAPPINGS["SeedanceConcurrent_"+KEY+"_Submit"]
        self.assertEqual(wrapper.INPUT_TYPES(),inputs)
        self.assertFalse(hasattr(wrapper,"VALIDATE_INPUTS"))

    def test_payload_and_prompt_boundaries(self):
        expected=dict(model="zhenzhen-image-nb-3-lowprice",prompt="x",aspect_ratio="auto",resolution="1K")
        self.assertEqual(CLS._request(dict(prompt=" x ",seed=5,n=2,output_format="png"),True),(expected,[]))
        self.assertEqual(CLS._request(dict(prompt="x",resolution="8k"),True)[0],{**expected,"resolution":"8K"})
        for allowed in (1,5000):
            self.assertIs(CLS.VALIDATE_INPUTS(prompt="x"*allowed,strict=True),True)
        for changes in (dict(prompt=""),dict(prompt="   "),dict(prompt="x"*5001),dict(resolution="0.5K"),
                        dict(aspect_ratio="1024x1024"),dict(image15=PIXELS)):
            self.assertIsInstance(CLS.VALIDATE_INPUTS(**{"prompt":"x",**changes},strict=True),str)

    def test_encoded_size_is_checked_before_any_upload(self):
        cls=CLS()
        original=Image.Image.save
        counter=[0]
        def dummy_save(self,sink,*args,**kwargs):
            counter[0]+=1
            if counter[0]==2:
                sink.write(b"x"*10_000_001)
            else:
                original(self,sink,*args,**kwargs)
        with patch.object(Image.Image,"save",new=dummy_save), \
             patch.object(nodes,"upload_media") as upload,patch.object(nodes,"submit_image_task") as submit:
            with self.assertRaisesRegex(SeedanceAPIError,"image14 exceeds"):
                cls.execute(prompt="x",image1=PIXELS,image14=PIXELS)
            upload.assert_not_called()
            submit.assert_not_called()

    def test_fourteen_ordered_https_references_with_cache_only_seed(self):
        urls=[f"https://example.test/{i}.png" for i in range(1,15)]
        result_url="https://example.test/generated.png"
        with patch.object(nodes,"get_config",return_value={}), \
             patch.object(nodes,"upload_media",side_effect=urls) as upload, \
             patch.object(nodes,"submit_image_task",return_value="fixture-task") as submit, \
             patch.object(nodes,"poll_image_task",return_value={"data":{"status":"SUCCESS","result_url":result_url}}), \
             patch.object(nodes,"download_image",return_value=PIXELS):
            result=CLS().execute(prompt="Merge the references",seed=33,**{f"image{i}":PIXELS for i in reversed(range(1,15))})
        self.assertEqual([p.args[1] for p in upload.call_args_list],[f"nb3_reference_{i}.png" for i in range(1,15)])
        self.assertEqual(submit.call_args.args[0], dict(model=CLS.MODEL,prompt="Merge the references",
                                                       resolution="1K",aspect_ratio="auto",images=urls))
        self.assertIs(result["result"][0],PIXELS)
        self.assertEqual(result["result"][1:3],(result_url,"fixture-task"))

    def test_invalid_reference_url_never_creates_task(self):
        with patch.object(nodes,"get_config",return_value={}), \
             patch.object(nodes,"upload_media",return_value="http://example.test/file.png"), \
             patch.object(nodes,"submit_image_task") as submit:
            with self.assertRaisesRegex(SeedanceAPIError,"HTTPS"):
                CLS().execute(prompt="edit",image1=PIXELS)
            submit.assert_not_called()

    def test_examples_only_use_blank_key_and_correct_link_order(self):
        for suffix,count in (("文生图",0),("图像编辑",2)):
            g=json.loads((ROOT/"examples"/f"{CLS.MODEL}{suffix}.json").read_text(encoding="utf-8"))
            by_id={n["id"]:n for n in g["nodes"]}
            node=next(n for n in g["nodes"] if n["type"]==KEY)
            self.assertEqual(by_id[1]["widgets_values"],["https://api.seedance.nz",""])
            self.assertEqual(node["widgets_values"][1:],["auto","1K",False,0,"fixed","opaque"])
            self.assertEqual(sum(s["link"] is not None for s in node["inputs"][:14]),count)
            self.assertEqual(sum(n["type"]=="SaveImage" for n in g["nodes"]),1)
            for edge,origin,out,target,inp,media in g["links"]:
                self.assertIn(edge,by_id[origin]["outputs"][out]["links"])
                self.assertEqual((by_id[target]["inputs"][inp]["type"],by_id[target]["inputs"][inp]["link"]),(media,edge))
