import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import torch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from ComfyUI_Seedance import NODE_CLASS_MAPPINGS, nodes
from ComfyUI_Seedance.core import ltx_flux31 as spec
from ComfyUI_Seedance.core.client import SeedanceAPIError

LTX="LTX_Subtitle_Watermark_Remove"
FLUX="Flux_3_1_Video"
TEST_IMAGE=torch.zeros((1,8,8,3))


class VideoContractTest(unittest.TestCase):
    def test_registrations_and_cache_only_seeds(self):
        for key,expected in ((LTX,nodes.LTXSubtitleWatermarkRemove),(FLUX,nodes.Flux31Video)):
            self.assertIs(NODE_CLASS_MAPPINGS[key],expected)
            self.assertTrue(expected.SEEDANCE_CACHE_ONLY_SEED)
            info=expected.INPUT_TYPES()
            self.assertTrue(info["optional"]["seed"][1]["control_after_generate"])
            wrapper=NODE_CLASS_MAPPINGS["SeedanceConcurrent_"+key+"_Submit"]
            self.assertEqual(wrapper.INPUT_TYPES(),info)
            self.assertFalse(hasattr(wrapper,"VALIDATE_INPUTS"))
        self.assertEqual(list(nodes.LTXSubtitleWatermarkRemove.INPUT_TYPES()["required"]),["video1"])
        self.assertNotIn("generate_audio",nodes.Flux31Video.INPUT_TYPES()["required"])

    def test_ltx_source_only_and_duration(self):
        for ext,mime in (("MP4","video/mp4"),("MOV","video/quicktime")):
            for seconds in (5,20):
                with patch.object(spec,"video_to_bytes",return_value=(b"data",ext)), \
                     patch.object(spec,"probe_video",return_value={"duration":seconds}):
                    body,media=spec.ltx_prepare({"video1":"fixture","seconds":10,"prompt":"not sent"})
                self.assertEqual(body,{"model":spec.LTX,"metadata":{}})
                self.assertEqual(media,[("video_url",f"video1.{ext.lower()}",mime,b"data")])
        with patch.object(spec,"video_to_bytes",return_value=(b"data","mp4")):
            for seconds in (4.99,20.01,float("nan")):
                with patch.object(spec,"probe_video",return_value={"duration":seconds}):
                    with self.assertRaisesRegex(SeedanceAPIError,"5–20"):
                        spec.ltx_prepare({"video1":"fixture"})
            with patch.object(spec,"probe_video",side_effect=RuntimeError("bad stream")):
                with self.assertRaisesRegex(SeedanceAPIError,"Cannot read"):
                    spec.ltx_prepare({"video1":"fixture"})
        for args in ({},{"video1":"a","video2":"b"}):
            with self.assertRaises(SeedanceAPIError):
                spec.ltx_prepare(args)

    def test_flux_distinct_modes_and_payload_whitelist(self):
        prompt="red mug"
        common={"prompt":prompt,"seed":9,"negative_prompt":"not sent","generate_audio":False}
        body,refs=spec.flux_request(common,strict=True)
        self.assertEqual(body,{"model":spec.FLUX,"prompt":prompt,"seconds":"5","metadata":{"resolution":"720p","quality":"high"}})
        self.assertEqual(sum(map(len,refs.values())),0)
        body,refs=spec.flux_request({**common,"image1":TEST_IMAGE,"generation_type":"frame"},strict=True)
        self.assertEqual(body["metadata"],{"generation_type":"frame","resolution":"720p","quality":"high"})
        self.assertEqual([i for i,_ in refs["image"]],[1])
        body,_=spec.flux_request({**common,"image1":TEST_IMAGE,"generation_type":"reference","seconds":20,
                                  "quality":"low","resolution":"4K","ratio":"9:21"},strict=True)
        self.assertEqual(body["seconds"],"20")
        self.assertEqual(body["metadata"],{"generation_type":"reference","resolution":"4K","quality":"low","ratio":"9:21"})
        for args in (dict(generation_type="text",image1=TEST_IMAGE),dict(generation_type="frame"),
                     dict(generation_type="frame",image1=TEST_IMAGE,image2=TEST_IMAGE),dict(generation_type="reference"),
                     dict(seconds=True),dict(seconds=4),dict(seconds=21),dict(resolution="480p"),dict(ratio="auto"),
                     dict(prompt=" "),dict(prompt="x"*10001)):
            with self.subTest(args=args),self.assertRaises(SeedanceAPIError):
                spec.flux_request({**common,**args},strict=True)

    def test_combined_cap_and_prepared_media_order(self):
        refs={f"image{i}":TEST_IMAGE for i in range(1,8)}
        _, typed=spec.flux_request({"prompt":"ok","video1":"path",**refs},strict=True)
        self.assertEqual(sum(map(len,typed.values())),8)
        with self.assertRaisesRegex(SeedanceAPIError,"eight"):
            spec.flux_request({"prompt":"ok","video1":"path","audio1":{},"generation_type":"reference",**refs},strict=True)
        with patch.object(spec,"video_to_bytes",return_value=(b"mp4","mp4")), \
             patch.object(spec,"audio_bytes",return_value=b"wav"):
            body,media=spec.flux_prepare({"prompt":"ok","image2":TEST_IMAGE,"image1":TEST_IMAGE,
                                          "video1":"path","audio1":{},"generation_type":"reference"})
        self.assertEqual(body["metadata"]["generation_type"],"reference")
        self.assertEqual([x[:3] for x in media],[("images","image1.png","image/png"),("images","image2.png","image/png"),
                         ("video_url","video1.mp4","video/mp4"),("audio_urls","audio1.wav","audio/wav")])

    def test_flux_refuses_non_https_upload_before_submit(self):
        with patch.object(nodes,"get_config",return_value={}), \
             patch.object(nodes,"upload_media",return_value="http://example.test/asset.png"), \
             patch.object(nodes,"submit_legacy_video_task") as submit:
            with self.assertRaisesRegex(SeedanceAPIError,"HTTPS"):
                nodes.Flux31Video().execute(prompt="ok",image1=TEST_IMAGE)
            submit.assert_not_called()

    def test_workflow_links_and_empty_credentials(self):
        for name,node_class,bound in ((spec.LTX,LTX,3),(spec.FLUX+"-text",FLUX,2),
              (spec.FLUX+"-frame",FLUX,3),(spec.FLUX+"-reference",FLUX,5)):
            doc=json.loads((ROOT/"examples"/(name+".json")).read_text(encoding="utf-8"))
            ids={n["id"]:n for n in doc["nodes"]}
            self.assertEqual(next(n for n in ids.values() if n["type"]=="Seedance_Config")["widgets_values"][1],"")
            self.assertIn(node_class,{n["type"] for n in ids.values()})
            self.assertIn("SaveVideo",{n["type"] for n in ids.values()})
            self.assertEqual(len(doc["links"]),bound)
            for link,source,out,target,inp,kind in doc["links"]:
                self.assertIn(link,ids[source]["outputs"][out]["links"])
                self.assertEqual((ids[target]["inputs"][inp]["link"],ids[target]["inputs"][inp]["type"]),(link,kind))
