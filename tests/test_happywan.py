"""HappyWan contracts and examples; no network calls."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import torch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
import ComfyUI_Seedance as plugin
from ComfyUI_Seedance import nodes
from ComfyUI_Seedance.core import happywan as m
from ComfyUI_Seedance.core.client import SeedanceAPIError

IMAGE = torch.zeros(1,16,24,3)
PROMPT = "A cup on a table."


class HappyWanTests(unittest.TestCase):
    def test_all_modes_build_exact_fixed_metadata(self):
        for model in m.MODELS:
            mode=model.rsplit("-",1)[1]
            media = {"image1":IMAGE} if mode!="t2v" else {}
            body, refs = m.request(dict(model=model,prompt=PROMPT,seconds=2,resolution="480p",
                                        generate_audio=False,ratio="21:9",seed=17,**media),True)
            expected={"resolution":"480p","generate_audio":False,"ratio":"21:9"}
            if mode=="r2v":
                expected["reference_task_type"]="reference"
            self.assertEqual(body,dict(model=model,prompt=PROMPT,seconds="2",metadata=expected))
            self.assertEqual(len(refs["image"]),int(mode!="t2v"))

    def test_edit_extend_and_automatic_duration(self):
        for model,task in (("happywan-standard-r2v","edit"),("happywan-global-prime-r2v","edit"),
                           ("happywan-prime-r2v","extend")):
            body, _ = m.request(dict(model=model,prompt=PROMPT,reference_task_type=task,video1="clip",
                                     seconds=3,ratio="9:16"),True)
            self.assertEqual(body["metadata"]["ratio"],"adaptive")
            if task=="edit":
                self.assertEqual(body["metadata"]["duration"],-1)
                self.assertNotIn("seconds",body)
            else:
                self.assertEqual(body["seconds"],"3")
        for suffix,media in (("t2v",{}),("i2v",{"image1":IMAGE}),("r2v",{"image1":IMAGE})):
            with self.subTest(suffix=suffix):
                body,_ = m.request(dict(model="happywan-global-prime-"+suffix,prompt=PROMPT,duration_mode="auto",**media),True)
                self.assertNotIn("seconds",body)
                self.assertEqual(body["metadata"]["duration"],-1)

    def test_reject_wrong_mode_counts_durations_and_task(self):
        invalid = [
            {"prompt":""},{"prompt":"s"*20001},{"seconds":1},{"seconds":46},
            {"seconds":True},{"image1":IMAGE},{"generate_audio":"false"},
            {"model":"happywan-standard-t2v","duration_mode":"auto"},
            {"model":"happywan-standard-i2v","image2":IMAGE},
            {"model":"happywan-standard-i2v","image1":IMAGE,"image3":IMAGE},
            {"model":"happywan-standard-i2v","image1":IMAGE,"video1":object()},
            {"model":"happywan-standard-r2v"},
            {"model":"happywan-standard-r2v","video1":object(),"reference_task_type":"extend"},
            {"model":"happywan-prime-r2v","image1":IMAGE,"reference_task_type":"edit"},
            {"model":"happywan-prime-r2v","image1":IMAGE,"reference_task_type":"extend"},
            {"model":"happywan-prime-r2v","image51":IMAGE},
            {"model":"happywan-prime-r2v","video11":object()},
            {"model":"happywan-prime-r2v","audio11":object()},
        ]
        with patch.object(nodes,"upload_media") as upload,patch.object(nodes,"submit_legacy_video_task") as submit:
            for o in invalid:
                with self.subTest(options=tuple(o)),self.assertRaises(SeedanceAPIError):
                    nodes.HappyWanVideo().execute(**{"prompt":PROMPT,**o})
            upload.assert_not_called()
            submit.assert_not_called()

    def test_order_caps_and_encoded_size(self):
        a={"sample_rate":8000,"waveform":torch.zeros(1,1,2*8000)}
        refs={**{f"image{i}":IMAGE for i in range(50,0,-1)},
              **{f"video{i}":object() for i in range(10,0,-1)},
              **{f"audio{i}":a for i in range(10,0,-1)}}
        valid={"fps":24,"duration":2.0}
        with patch.object(m,"image_bytes",return_value=b"png") as img, \
                patch.object(m,"audio_bytes",return_value=b"wav") as wave, \
                patch.object(m,"video_to_bytes",return_value=(b"clip","mov")) as video, \
                patch.object(m,"probe_video",return_value=valid) as probe:
            _, media=m.prepare(dict(model="happywan-prime-r2v",prompt=PROMPT,**refs))
            self.assertEqual([row[0] for row in media],["images"]*50+["video_url"]*10+["audio_urls"]*10)
            self.assertEqual([row[1] for row in media],
                             [f"image{i}.png" for i in range(1,51)]
                             +[f"video{i}.mov" for i in range(1,11)]
                             +[f"audio{i}.wav" for i in range(1,11)])
            self.assertEqual(wave.call_args.kwargs["maximum"],15_000_000)
            m.prepare(dict(model="happywan-prime-i2v",prompt=PROMPT,image1=IMAGE))
            self.assertEqual(img.call_args.args[-1],30_000_000)
            for sample in ({"fps":23.9},{"fps":60.1},{"duration":46},{"duration":1.9},{"duration":4.51}):
                probe.return_value={**valid,**sample}
                with self.assertRaises(SeedanceAPIError):
                    m.prepare(dict(model="happywan-prime-r2v",prompt=PROMPT,**refs))
            video.return_value=(b"clip","avi")
            with self.assertRaisesRegex(SeedanceAPIError,"MP4/MOV"):
                m.prepare(dict(model="happywan-prime-r2v",prompt=PROMPT,video1=object()))
            with self.assertRaisesRegex(SeedanceAPIError,"Total.*audio"):
                m.check_durations("audio",[23,23])

    def test_wrapper_preserves_schema_and_standard_cache_seed(self):
        key="SeedanceConcurrent_HappyWan_Video_Submit"
        wrapper=plugin.NODE_CLASS_MAPPINGS[key]
        self.assertFalse(hasattr(wrapper,"VALIDATE_INPUTS"))
        i=wrapper.INPUT_TYPES()
        self.assertTrue(i["optional"]["seed"][1]["control_after_generate"])
        self.assertTrue(nodes.HappyWanVideo.SEEDANCE_CACHE_ONLY_SEED)
        for kind,limit in m.CAPS.items():
            self.assertEqual([k for k in i["optional"] if k.startswith(kind)],
                             [f"{kind}{idx}" for idx in range(1,limit+1)])

    def test_every_workflow_loads_ports_and_has_blank_key(self):
        names=m.MODELS+["happywan-global-standard-r2v-edit","happywan-global-prime-r2v-extend"]
        self.assertEqual(len(names),14)
        for name in names:
            with self.subTest(name=name):
                path=ROOT/"examples"/(name+".json")
                graph=json.loads(path.read_text(encoding="utf-8"))
                nodes_by_id={n["id"]:n for n in graph["nodes"]}
                self.assertEqual(nodes_by_id[1]["widgets_values"],["https://api.seedance.nz",""])
                self.assertEqual(nodes_by_id[2]["type"],"HappyWan_Video")
                self.assertEqual(nodes_by_id[2]["widgets_values"][0],name.removesuffix("-edit").removesuffix("-extend"))
                for link, source, output, target, slot, kind in graph["links"]:
                    src,dst=nodes_by_id[source]["outputs"][output],nodes_by_id[target]["inputs"][slot]
                    self.assertEqual((src["type"],dst["type"]),(kind,kind))
                    self.assertIn(link,src["links"])
                    self.assertEqual(dst["link"],link)
