"""Discount request shape, independent contracts, boundary inputs and saved graphs."""
from pathlib import Path
import json
import sys
import unittest
from unittest.mock import patch

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from ComfyUI_Seedance import NODE_CLASS_MAPPINGS, nodes
from ComfyUI_Seedance.core import seedance_discount as spec
from ComfyUI_Seedance.core.client import SeedanceAPIError


class SeedanceDiscount(unittest.TestCase):
    picture = torch.zeros((1, 8, 8, 3))
    audio = {"waveform": torch.zeros((1, 1, 24000 * 3)), "sample_rate": 24000}

    def test_registration_and_wrappers(self):
        for v in ("2.0","2.5"):
            key = "Seedance_" + v.replace(".","_") + "_Discount_Video"
            cls = NODE_CLASS_MAPPINGS[key]
            concurrent = NODE_CLASS_MAPPINGS["SeedanceConcurrent_"+key+"_Submit"]
            self.assertTrue(cls.SEEDANCE_CACHE_ONLY_SEED)
            self.assertFalse(hasattr(concurrent,"VALIDATE_INPUTS"))
            self.assertEqual(concurrent.INPUT_TYPES(), cls.INPUT_TYPES())
            mandatory = cls.INPUT_TYPES()["required"]
            self.assertEqual(mandatory["model"][0],spec.MODELS[v])
            self.assertEqual(mandatory["seconds"][1]["max"],spec.MAX_SECONDS[v])
            self.assertEqual(mandatory["resolution"][0],["480p","720p"])
        self.assertEqual(nodes.Seedance25Video.INPUT_TYPES()["required"]["model"][1]["default"],"seedance-2.5-standard-t2v")

    def test_video_body_send_only_supported_fields(self):
        for version in ("2.0","2.5"):
            for model in spec.MODELS[version]:
                mode = model.rsplit("-",1)[-1]
                cls = NODE_CLASS_MAPPINGS["Seedance_"+version.replace(".","_")+"_Discount_Video"]
                args = {"model":model,"prompt":"A blue mug near a window","seconds":4,"resolution":"480p"}
                if mode != "t2v": args["image1"] = self.picture
                if mode == "i2v": args["image2"] = self.picture
                if mode == "multi": args.update(video1="clip.mp4",audio1=self.audio)
                with self.subTest(model=model), patch.object(nodes,"get_config",return_value={}), \
                     patch.object(spec,"video_media",return_value=("mp4",("video_url","video1.mp4","video/mp4",b"mp4"))), \
                     patch.object(spec,"probe_video",return_value={"duration":3.0}), \
                     patch.object(nodes,"upload_media",side_effect=lambda data,name,*args,**kw: "https://example.test/"+name) as upload, \
                     patch.object(nodes,"submit_legacy_video_task",return_value="fixture") as submit, \
                     patch.object(nodes,"poll_legacy_video_task",return_value={}), \
                     patch.object(nodes,"extract_legacy_video_url",return_value="https://example.test/result.mp4"), \
                     patch.object(nodes,"download_video",return_value="decoded"):
                    self.assertEqual(cls().execute(seed=991,**args)["result"][0],"decoded")
                    body={"model":model,"prompt":args["prompt"],"seconds":"4",
                          "metadata":{"resolution":"480p","ratio":"adaptive" if mode=="i2v" else "16:9"}}
                    if mode=="i2v":
                        body["images"]=["https://example.test/image1.png","https://example.test/image2.png"]
                    if mode=="multi":
                        body["images"]=["https://example.test/image1.png"]
                        body["metadata"].update(video_url=["https://example.test/video1.mp4"],audio_urls=["https://example.test/audio1.wav"])
                    self.assertEqual(submit.call_args.args[0],body)
                    self.assertEqual(upload.call_count,{"t2v":0,"i2v":2,"multi":3}[mode])

    def test_mode_duration_and_count_limits(self):
        def run(v,mode,**kw):
            return spec.request(v,dict(model=f"seedance-{v}-discount-{mode}",prompt="Clean studio",**kw),strict=True)
        for v in ("2.0","2.5"):
            for mode,kw in (
                ("t2v",{"seconds":-1}),("t2v",{"seconds":3}),("t2v",{"seconds":True}),
                ("t2v",{"image1":object()}),("i2v",{"image2":object()}),("i2v",{"image1":object(),"video1":object()}),
                ("multi",{}),("t2v",{"resolution":"1080p"}),("t2v",{"ratio":"adaptive"})):
                with self.subTest(v=v,mode=mode,kw=kw), self.assertRaises(SeedanceAPIError):
                    run(v,mode,**kw)
        for v,mode,kw in (("2.0","t2v",{"seconds":16}),("2.5","multi",{"seconds":21,"video1":object()}),
                          ("2.5","multi",{"image31":object()}),("2.0","multi",{"audio4":object()})):
            with self.subTest(v=v,mode=mode,kw=kw), self.assertRaises(SeedanceAPIError):
                run(v,mode,**kw)
        ref = {"image"+str(i):object() for i in range(1,10)}
        ref.update({f"video{i}":object() for i in range(1,4)})
        self.assertEqual(sum(map(len,run("2.0","multi",**ref)[1].values())),12)
        with self.assertRaisesRegex(SeedanceAPIError,"12 combined"):
            run("2.0","multi",**ref,audio1=object())
        refs25={f"{family}{i}":object() for family,count in spec.LIMITS["2.5"].items() for i in range(1,count+1)}
        self.assertEqual(sum(map(len,run("2.5","multi",seconds=20,**refs25)[1].values())),50)
        self.assertEqual(run("2.5","multi",seconds=30,image1=object())[0]["seconds"],"30")

    def test_invalid_media_before_upload(self):
        def prep(v,mode,**kwargs):
            return spec.prepare(v,dict(model=f"seedance-{v}-discount-{mode}",prompt="Motion",**kwargs))
        with self.assertRaisesRegex(SeedanceAPIError,"same aspect"):
            prep("2.5","i2v",image1=self.picture,image2=torch.zeros((1,8,12,3)))
        with patch.object(spec,"video_media",return_value=("mkv", ("video_url","r.mkv","video/x-matroska",b"x"))):
            with self.assertRaisesRegex(SeedanceAPIError,"MP4 or MOV"):
                prep("2.0","multi",video1="source")
        with patch.object(spec,"video_media",return_value=("mov", ("video_url","r.mov","video/quicktime",b"x"))), \
             patch.object(spec,"probe_video",side_effect=[{"duration":9.0},{"duration":7.0},{"duration":28.0}]):
            with self.assertRaisesRegex(SeedanceAPIError,"15 seconds"):
                prep("2.0","multi",video1="src",video2="src")
            with self.assertRaisesRegex(SeedanceAPIError,"30 seconds total"):
                prep("2.5","multi",video1="src",audio1=self.audio)

    def test_each_model_has_saved_blank_key_graph(self):
        for v,models in spec.MODELS.items():
            for model in models:
                g=json.loads((ROOT/"examples"/(model+".json")).read_bytes())
                n={x["id"]:x for x in g["nodes"]}
                cls=NODE_CLASS_MAPPINGS["Seedance_"+v.replace(".","_")+"_Discount_Video"]
                owner=next(node for node in n.values() if type(cls()) is NODE_CLASS_MAPPINGS.get(node["type"]))
                self.assertEqual(owner["widgets_values"][0],model)
                self.assertEqual(n[1]["widgets_values"],["https://api.seedance.nz",""])
                self.assertEqual(len(g["links"]),{"t2v":2,"i2v":4,"multi":3 if v == "2.0" else 5}[model.rsplit("-",1)[1]])
                self.assertEqual(g["links"][-1][1],owner["id"])
                self.assertEqual(n[g["links"][-1][3]]["type"],"SaveVideo")
