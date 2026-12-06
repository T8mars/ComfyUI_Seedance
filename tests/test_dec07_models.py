"""Documented BEN3 and RelayVSR validation and workflow contract."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
import ComfyUI_Seedance as plugin
from ComfyUI_Seedance import nodes
from ComfyUI_Seedance.core import client, dec06_models as m


class Dec07Tests(unittest.TestCase):
    def test_ben3_has_no_prompt_and_one_input(self):
        image = torch.zeros(1,256,256,3)
        spec = nodes.BEN3BackgroundRemoval.INPUT_TYPES()
        self.assertEqual(set(spec["required"]), {"image1"})
        self.assertEqual(nodes.BEN3BackgroundRemoval.RETURN_TYPES[-1], "MASK")
        body, refs = m.image_request(m.BEN3, {"image1": image, "seed": 8, "prompt": "ignored"}, True)
        self.assertEqual(body, {"model": m.BEN3})
        self.assertEqual(len(refs),1)
        self.assertTrue(m.encode_images(m.BEN3,refs,body)[0][1].startswith(b"\x89PNG"))
        for options in ({}, {"image2": image}, {"image1": image, "image2": image}):
            with self.assertRaises(client.SeedanceAPIError):
                m.image_request(m.BEN3,options,True)

    def test_two_mask_models_keep_distinct_pixel_limits_before_encoding(self):
        maximum = SimpleNamespace(shape=(1,8000,8000,3))
        oversized = SimpleNamespace(shape=(1,8001,8000,3))
        too_short = SimpleNamespace(shape=(1,255,640,3))
        with patch.object(m,"image_bytes", return_value=b"image") as encode:
            self.assertEqual(m.encode_images(m.BEN3,[(1,maximum)],{}),[(1,b"image")])
            for model, image, limit in ((m.BEN3,oversized,64),(m.BEN3,too_short,64),(m.RMBG,maximum,50)):
                with self.assertRaisesRegex(client.SeedanceAPIError, str(limit)):
                    m.encode_images(model,[(1,image)],{})
            encode.assert_called_once()

    def test_relay_exact_payload_and_absolute_caps(self):
        valid = {"duration":60,"width":854,"height":480,"fps":30}
        with patch.object(m,"video_to_bytes",return_value=(b"video","mp4")), \
                patch.object(m,"probe_video",return_value=valid) as probe:
            body, refs = m.prepare_video("relay",{"video1":object(),"seed":13})
            self.assertEqual(body,{"model":m.RELAY,"metadata":{"detail":.75}})
            self.assertEqual(refs,[("video_url","video1.mp4","video/mp4",b"video")])
            probe.assert_called_once_with(b"video","mp4",include_fps=True)
            for detail in (.5,1.):
                self.assertEqual(m.video_request("relay",{"detail":detail},False)[0]["metadata"]["detail"], detail)
            for value in (.49,1.01,True,float("nan"),"0.75"):
                with self.assertRaisesRegex(client.SeedanceAPIError,"detail"):
                    m.prepare_video("relay",{"video1":object(),"detail":value})
            for invalid in ({"fps":31},{"width":1921},{"duration":60.01},{"fps":0}):
                probe.return_value = {**valid,**invalid}
                with self.assertRaisesRegex(client.SeedanceAPIError,"<=60s"):
                    m.prepare_video("relay",{"video1":object()})
            with self.assertRaisesRegex(client.SeedanceAPIError,"MP4 or MOV"):
                m.validate_relay_source(b"video","mkv")

    def test_relay_high_resolution_duration_table(self):
        with patch.object(m,"probe_video") as probe:
            for width,height,fps,limit in ((1920,1080,24,26),(1920,1080,30,21),
                                           (1280,720,24,60),(1280,720,30,48)):
                probe.return_value = {"width":width,"height":height,"fps":fps,"duration":limit}
                m.validate_relay_source(b"video","mov")
                probe.return_value["duration"] = limit + 0.1
                with self.assertRaises(client.SeedanceAPIError):
                    m.validate_relay_source(b"video","mov")

    def test_no_existing_schema_changed_and_concurrency_registration(self):
        self.assertIn("prompt",nodes.RMBG3BackgroundRemoval.INPUT_TYPES()["required"])
        self.assertNotIn("detail",nodes.FlashVSRPlus2K.INPUT_TYPES()["required"])
        for name in ("ComfyUI_BEN3_Background_Removal","ComfyUI_RelayVSR_X2"):
            node = plugin.NODE_CLASS_MAPPINGS["SeedanceConcurrent_"+name+"_Submit"]
            self.assertFalse(hasattr(node,"VALIDATE_INPUTS"))
            self.assertTrue(node.INPUT_TYPES()["optional"]["seed"][1]["control_after_generate"])

    def test_workflows_preserve_alpha_and_original_video_codec(self):
        for model in (m.BEN3,m.RELAY):
            graph = json.loads((ROOT/"examples"/(model+".json")).read_text(encoding="utf-8"))
            mapping = {node["id"]:node for node in graph["nodes"]}
            self.assertEqual(mapping[1]["widgets_values"],["https://api.seedance.nz",""])
            for link,source,output,target,slot,kind in graph["links"]:
                start,end = mapping[source]["outputs"][output],mapping[target]["inputs"][slot]
                self.assertIn(link,start["links"])
                self.assertEqual(end["link"],link)
                self.assertEqual((start["type"],end["type"]),(kind,kind))
            if model == m.BEN3:
                self.assertIn("JoinImageWithAlpha",{node["type"] for node in mapping.values()})
                self.assertIn([2,4,"MASK"],[[item[1],item[2],item[5]] for item in graph["links"]])
            else:
                save = next(node for node in mapping.values() if node["type"]=="SaveVideo")
                self.assertEqual(save["widgets_values"][1:],["auto","auto"])
