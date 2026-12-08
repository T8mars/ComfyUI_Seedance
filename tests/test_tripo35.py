"""Tripo H3.5's distinct request profiles and checked example graphs."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from ComfyUI_Seedance import nodes
from ComfyUI_Seedance.core import tripo35 as m
from ComfyUI_Seedance.core.client import SeedanceAPIError

TEXT,IMG,MULTI=m.MODELS["generate"]
F="generate"

class TripoH35Tests(unittest.TestCase):
    def test_legacy_and_h35_use_distinct_controls(self):
        old=nodes.TripoGenerate.INPUT_TYPES()
        new=nodes.TripoH35Generate.INPUT_TYPES()
        self.assertEqual(len(old["required"]["model"][0]),15)
        self.assertEqual(new["required"]["model"][0],[TEXT,IMG,MULTI])
        self.assertEqual(new["required"]["texture_quality"][0],
                         ["api_default","standard","fast","detailed","extreme"])
        self.assertTrue({"quad","smart_low_poly","compress","input_mode","export_orientation"}.isdisjoint(new["required"]))
        self.assertTrue(nodes.TripoH35Generate.SEEDANCE_CACHE_ONLY_SEED)
        self.assertEqual(new["optional"]["seed"][1]["control_after_generate"],True)

    def test_text_includes_supported_metadata_only(self):
        args=dict(prompt="  A wooden box. ",negative_prompt="broken",texture_quality="extreme",
                  delight="true",image_seed=0,model_seed=19,texture_seed=5,export_uv="false",
                  orientation="align_image",quad="true",input_mode="multiviewTaskId",seed=27,n=2)
        self.assertEqual(m.payload(F,args,{}),{"model":TEXT,"prompt":"A wooden box.",
                         "metadata":{"negative_prompt":"broken","texture_quality":"extreme","delight":True,
                                     "image_seed":0,"model_seed":19,"texture_seed":5,"export_uv":False}})
        for patch_values in ({"prompt":" "},{"prompt":"x"*1025},{"negative_prompt":"z"*256},
                             {"image_seed":2**31},{"model_seed":True},{"texture_quality":"ultra"}):
            with self.assertRaises(SeedanceAPIError):
                m.payload(F,{**args,**patch_values},{})

    def test_multiview_roles_are_contiguous_and_ordered(self):
        args=dict(model=MULTI,image1=1,image2=2,image3=3,image4=4,
                  enable_image_autofix="true",texture_alignment="geometry",orientation="align_image",
                  prompt="ignored",image_seed=123)
        sent={"image4":"right","image1":"front","image3":"back","image2":"left"}
        body=m.payload(F,args,sent)
        self.assertEqual(body,{"model":MULTI,"images":["front","left","back","right"],"metadata":{
            "enable_image_autofix":True,"texture_alignment":"geometry","orientation":"align_image"}})
        for opts in ({"image1":1}, {"image1":1,"image3":3}, {"image1":1,"image2":2,"image5":5}):
            with self.assertRaises(SeedanceAPIError):
                m.validate(F,{"model":MULTI,**opts},strict=True)

    def test_face_bounds_and_texture_gating(self):
        base=dict(model=IMG,image1=1)
        for cap in (5000,2_000_000):
            self.assertEqual(m.payload(F,{**base,"face_limit":cap},{"image1":"one"})["metadata"]["face_limit"],cap)
        for cap in (1,4999,2_000_001):
            with self.assertRaises(SeedanceAPIError):
                m.validate(F,{**base,"face_limit":cap},strict=True)
        self.assertTrue(m.validate(F,{**base,"geometry_quality":"detailed","face_limit":5_000_000},strict=True))
        result=m.payload(F,{**base,"generate_parts":"true","pbr":"true","texture":"true","texture_quality":"extreme",
                            "delight":"true","auto_size":"true","orientation":"align_image"},{"image1":"one"})
        self.assertEqual(result["metadata"],{"generate_parts":True})
        result=m.payload(F,{**base,"texture":"false","pbr":"false","delight":"true",
                            "orientation":"align_image","auto_size":"true"},{"image1":"one"})
        self.assertEqual(result["metadata"],{"texture":False,"pbr":False})

    def test_preflight_rejects_invalid_inputs_before_network(self):
        with patch.object(nodes,"upload_media") as upload,patch.object(nodes,"submit_3d_task") as submit:
            for args in ({"model":IMG}, {"model":TEXT,"prompt":"test","image1":object()},
                         {"model":MULTI,"image2":object(),"image3":object()}):
                with self.assertRaises(SeedanceAPIError):
                    nodes.TripoH35Generate().execute(**args)
            upload.assert_not_called()
            submit.assert_not_called()

    def test_examples_are_blank_key_with_preview_and_save(self):
        for model,count in ((TEXT,0),(IMG,1),(MULTI,4)):
            g=json.loads((ROOT/"examples"/(model+".json")).read_text(encoding="utf-8"))
            entries={n["id"]:n for n in g["nodes"]}
            self.assertEqual(entries[1]["widgets_values"],["https://api.seedance.nz",""])
            self.assertEqual(entries[2]["type"],"Tripo_H35")
            self.assertEqual(entries[2]["widgets_values"][0],model)
            self.assertEqual(sum(n["type"]=="LoadImage" for n in entries.values()),count)
            self.assertTrue({"Preview3D","SaveGLB"}.issubset({n["type"] for n in entries.values()}))
            for lid,source,out,target,slot,kind in g["links"]:
                a,b=entries[source]["outputs"][out],entries[target]["inputs"][slot]
                self.assertEqual((a["type"],b["type"]),(kind,kind))
                self.assertEqual(b["link"],lid)
                self.assertIn(lid,a["links"])
