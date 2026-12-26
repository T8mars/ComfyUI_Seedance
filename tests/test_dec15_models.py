"""Focused tests for December 15 documented contracts and compatibility."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch, MagicMock

import torch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from ComfyUI_Seedance import NODE_CLASS_MAPPINGS as registry, nodes, concurrent_nodes
from ComfyUI_Seedance.core import dec15_models as m, llm
from ComfyUI_Seedance.core.client import SeedanceAPIError

PIC=torch.zeros((1,320,480,3))
SMALL=torch.zeros((1,8,8,3))
SOUND={"waveform":torch.zeros((1,1,4*16000)),"sample_rate":16000}
QUESTIONS={"team":{"type":"choice","instructions":"Where?","criteria":{"billing":"payments","support":"devices"}}}
CONF={"base_url":"https://api.seedance.nz","api_key":"fake"}


class Dec15ContractTests(unittest.TestCase):
    def test_nodes_and_concurrent_registrations(self):
        for name in ("PixVerse_V7_Video","Zhenzhen_Ideogram_4_6","Kling_V4_5_Preview","ComfyUI_Miaoshou_Segment_Video"):
            cls=registry[name]
            concurrent=registry["SeedanceConcurrent_"+name+"_Submit"]
            self.assertTrue(cls.SEEDANCE_CACHE_ONLY_SEED)
            self.assertEqual(concurrent.INPUT_TYPES(),cls.INPUT_TYPES())
            self.assertFalse(hasattr(concurrent,"VALIDATE_INPUTS"))
        self.assertEqual(registry["Suno_Music"].INPUT_TYPES()["required"]["version"][1]["default"],"v6")
        self.assertEqual(len(llm.DEC15_MODELS), 12)
        self.assertTrue(set(llm.DEC15_MODELS).issubset(llm.MODELS))

    def test_pix_explicit_and_auto_modes(self):
        body,refs=m.pix_request({"image1":SMALL},strict=True)
        self.assertEqual(body,{"model":m.PIX,"seconds":"5","metadata":{"resolution":"720p","generate_audio":False,"nsfw_check":False}})
        self.assertEqual(len(refs["image"]),1)
        payload,_=m.pix_request({"image1":SMALL,"generation_type":"reference","prompt":"@image1 waves","ratio":"auto","resolution":"2k","seconds":60},True)
        self.assertEqual(payload["metadata"]["generation_type"],"reference")
        self.assertEqual(payload["metadata"]["ratio"],"auto")
        self.assertEqual(payload["seconds"],"60")
        for args in ({"image1":SMALL,"generation_type":"text","prompt":"x"},{"audio1":SOUND,"prompt":"x"},
                     {"image31":SMALL,"prompt":"x"},{"seconds":61,"prompt":"x"},{"seconds":True,"prompt":"x"},
                     {"generation_type":"frame","image2":SMALL},{"image1":SMALL,"image2":SMALL},
                     {"prompt":"x"*5001}):
            with self.subTest(args=list(args)), self.assertRaises(SeedanceAPIError):
                m.pix_request(args,True)

    def test_pix_prepare_media_and_independent_limits(self):
        params={"prompt":"A scene","image1":SMALL,"video1":"x","audio1":SOUND}
        item=("video_url","video1.mp4","video/mp4",b"mp4")
        with patch.object(m,"video_media",return_value=("mp4",item)), \
                patch.object(m,"probe_video",return_value={"duration":29,"width":1920,"height":1080}) as probe:
            _,media=m.pix_prepare(params)
            self.assertEqual([x[0] for x in media],["images","video_url","audio_urls"])
            probe.return_value={"duration":29,"width":1921,"height":1080}
            with self.assertRaisesRegex(SeedanceAPIError,"1920"):m.pix_prepare(params)
            probe.return_value={"duration":16,"width":1920,"height":1080}
            with self.assertRaisesRegex(SeedanceAPIError,"total"):m.pix_prepare(dict(params,video2="x"))

    def test_kling_draft_first_last_and_model_specific_metadata(self):
        d,refs=m.kling_request({"model":m.KLING[2],"draft_task_id":"task_fixture",
                                "prompt":"omitted","ratio":"16:9","watermark":True,"seconds":5},True)
        self.assertEqual(d,{"model":m.KLING[2],"metadata":{"draft_task_id":"task_fixture"}})
        self.assertFalse(refs)
        cls = registry["Kling_V4_5_Preview"]
        self.assertIs(cls.VALIDATE_INPUTS(model=m.KLING[2],draft_task_id=None), True)
        with self.assertRaises(SeedanceAPIError):
            concurrent_nodes._preflight_original_inputs(cls,dict(model=m.KLING[2],draft_task_id=None))
        frame = {"model":m.KLING[1], "prompt":"Pan left", "image1":PIC, "image2":PIC, "ratio":"1:1"}
        body,parts=m.kling_prepare(frame)
        self.assertEqual(body["metadata"], {"generation_type":"frame", "resolution":"1080p"})
        self.assertEqual([p[:2] for p in parts], [("images","image1.png"),("images","image2.png")])
        for args in ({"model":m.KLING[2],"draft_task_id":"https://invalid.test/draft"},
                     {"model":m.KLING[2],"draft_task_id":"abc","image1":PIC}, dict(frame, image1=None),
                     dict(frame, prompt=" "), dict(frame,image3=PIC), dict(frame,seconds=3),
                     {"model":m.KLING[0],"seconds":46,"prompt":"x"},{"model":m.KLING[0],"prompt":"汉"*22001}):
            with self.subTest(args=list(args)),self.assertRaises(SeedanceAPIError):
                m.kling_prepare(args)
        self.assertEqual(m.pix_request({"prompt":"still", "seconds":3}, True)[0]["seconds"], "3")

    def test_kling_reference_order_slots_and_metadata(self):
        cls = registry["Kling_V4_5_Preview"]
        optional = cls.INPUT_TYPES()["optional"]
        self.assertEqual(list(optional)[:7], ["image1","image2","api_config","skip_error","draft_task_id","seed","generation_type"])
        self.assertEqual(optional["generation_type"][1]["default"], "frame")
        self.assertEqual([k for k in optional if k.startswith("image")], [f"image{i}" for i in range(1,10)])
        for n in (1, 2, 3, 9):
            args=dict(model=m.KLING[1],prompt=f"图1 + Image {n}",generation_type="reference",
                      seconds=4,resolution="480p",ratio="9:16",watermark=True,seed=12)
            args.update({f"image{i}":SMALL for i in range(n,0,-1)})
            concurrent_nodes._preflight_original_inputs(cls,args)
            with (patch.object(nodes,"get_config",return_value=CONF),
                  patch.object(nodes,"upload_media",side_effect=lambda data,name,*a,**kw: "https://example.test/"+name),
                  patch.object(nodes,"submit_legacy_video_task",return_value="fixture") as submit,
                  patch.object(nodes,"poll_legacy_video_task",return_value={"result_url":"https://example.test/out.mp4"}),
                  patch.object(nodes,"download_video",return_value="video")):
                cls().execute(**args)
                self.assertEqual(submit.call_args.args[0], {
                    "model":m.KLING[1], "prompt":args["prompt"], "seconds":"4",
                    "images":[f"https://example.test/image{i}.png" for i in range(1,n+1)],
                    "metadata":{"generation_type":"reference", "resolution":"480p","ratio":"9:16"}})

    def test_kling_reference_rejections_before_upload(self):
        cls=registry["Kling_V4_5_Preview"]
        valid=dict(model=m.KLING[1],generation_type="reference",image1=PIC,prompt="图1",seconds=45)
        for update in (dict(image1=None),dict(image3=PIC),dict(prompt="图2"),dict(prompt="Image 0"),
                       dict(prompt="Image 10"),dict(image10=PIC),dict(prompt=""),dict(generation_type="other")):
            with self.subTest(fields=list(update)),self.assertRaises(SeedanceAPIError):
                concurrent_nodes._preflight_original_inputs(cls, {**valid, **update})
        self.assertIs(cls.VALIDATE_INPUTS(model=m.KLING[1],generation_type="reference",prompt="图9"), True)
        with patch.object(nodes,"upload_media") as upload:
            with self.assertRaisesRegex(SeedanceAPIError,"32 million"):
                cls()._execute_inner(**dict(valid,image2=torch.zeros(1,1,1,3).expand(1,4001,8000,3)))
            upload.assert_not_called()

    def test_ideogram_edit_uses_distinct_model_and_preserves_order(self):
        image=registry["Zhenzhen_Ideogram_4_6"]()
        with patch.object(nodes,"get_config",return_value=CONF), \
             patch.object(nodes,"upload_media",side_effect=["https://example.test/1","https://example.test/2"]), \
             patch.object(nodes,"submit_image_task",return_value="task_fixture") as submit, \
             patch.object(nodes,"poll_image_task",return_value={}),patch.object(nodes,"extract_image_url",return_value="https://example.test/output"), \
             patch.object(nodes,"download_image",return_value=SMALL):
            image.execute(prompt="Edit", image1=SMALL,image2=SMALL,seed=17)
            body=submit.call_args.args[0]
            self.assertEqual(body,{"model":m.IDEOGRAM,"prompt":"Edit","metadata":{"ratio":"3:4","resolution":"1k"},
                     "images":["https://example.test/1","https://example.test/2"]})
        with self.assertRaises(SeedanceAPIError):m.ideogram_request({"prompt":"x","image7":SMALL},True)

    def test_suno_v61_supported_existing_actions_only(self):
        for key,spec in nodes.SUNO_ACTION_SPECS.items():
            if spec["allowed_versions"]:
                self.assertIn("v6.1",spec["allowed_versions"],key)
                self.assertIn("v6.1-wild",spec["allowed_versions"],key)
        obj=registry["Suno_Music"]()
        self.assertEqual(obj._build_payload("suno-generation",[],version="v6.1",prompt="Music")["version"],"v6.1")

    def test_jev_real_endpoint_and_normal_chat_filter(self):
        args={"model":llm.DECISION_MODEL,"prompt":"Duplicate charge","decision_questions":json.dumps(QUESTIONS)}
        response=MagicMock()
        response.__enter__.return_value=response
        response.status_code=200
        response.json.return_value={"answers":{"team":{"choice":"billing","probabilities":{"billing":1}}}}
        with patch.object(llm,"_session") as api:
            api.return_value.post.return_value=response
            text,reason,history,_=llm.complete(CONF,args)
            self.assertEqual(api.return_value.post.call_args.args[0],"https://api.seedance.nz/v1/decisions")
            self.assertEqual(api.return_value.post.call_args.kwargs["json"],{"model":llm.DECISION_MODEL,"state":"Duplicate charge","questions":QUESTIONS})
            self.assertEqual(json.loads(text)["team"]["choice"],"billing")
            self.assertEqual((reason,history),("","[]"))
        for extra in ({"stream":True},{"image1":SMALL},{"decision_questions":"[]"}):
            with self.assertRaises(SeedanceAPIError):
                llm.payload(dict(args,**extra))
        with self.assertRaisesRegex(SeedanceAPIError,"text-only"):
            llm.payload({"model":"zhenzhen/g6.3-astra-lowprice","prompt":"look","image1":SMALL})
        self.assertIsInstance(llm.payload({"model":"zhenzhen/g6.3-astra","prompt":"look","image1":SMALL})["messages"][-1]["content"],list)

    def test_examples_are_credential_free_and_jev_choice_is_parseable(self):
        models = llm.DEC15_MODELS
        names=[f"llm-{name.replace('/','-')}.json" for name in models]
        names.extend([model+".json" for model in m.KLING])
        names.extend([model+"-reference.json" for model in m.KLING[1:]])
        names.extend(["pixverse-v7-text.json","pixverse-v7-frame.json","pixverse-v7-reference.json",
                      "zhenzhen-ideogram-4.6-text.json","zhenzhen-ideogram-4.6-edit.json","suno-v6.1-generation.json"])
        names.append("comfyui-miaoshou-segment-video.json")
        for name in names:
            g=json.loads((ROOT/"examples"/name).read_bytes())
            by_id={n["id"]:n for n in g["nodes"]}
            self.assertEqual(by_id[1]["widgets_values"],["https://api.seedance.nz",""])
            for link,o,oi,t,ti,type_ in g["links"]:
                port=by_id[t]["inputs"][ti]
                self.assertEqual(port["link"],link)
                self.assertIn(port["type"],(type_,"*"))
                self.assertIn(link,by_id[o]["outputs"][oi]["links"])
        self.assertEqual(len(names),24)

    def test_segment_validate_before_upload(self):
        cls = nodes.MiaoshouSegmentVideo
        self.assertEqual(list(cls.INPUT_TYPES()["required"]), ["video1"])
        self.assertTrue(cls.VALIDATE_INPUTS() is True)
        self.assertNotEqual(cls.VALIDATE_INPUTS(strict=True), True)
        self.assertNotEqual(cls.VALIDATE_INPUTS(video1="one", video2="two", strict=True), True)
        media = ("video_url", "video1.mov", "video/quicktime", b"video")
        with patch.object(m, "video_media", return_value=("mov", media)) as read, \
                patch.object(m, "probe_video") as probe, patch.object(nodes, "upload_media") as upload:
            probe.return_value = {"duration": 120}
            self.assertEqual(m.segment_prepare({"video1": "x", "seed": 42}),
                             ({"model": "comfyui-miaoshou-segment-video", "metadata": {}}, [media]))
            for value in (0, 120.01, float("nan")):
                probe.return_value = {"duration": value}
                with self.assertRaisesRegex(SeedanceAPIError, "120"):
                    cls().execute(video1="x")
            read.return_value = ("avi", media)
            with self.assertRaisesRegex(SeedanceAPIError, "MP4 or MOV"):
                cls().execute(video1="x")
            upload.assert_not_called()

    def test_segment_full_response_not_first_clip_or_sorted(self):
        urls = ["https://example.org/z.mp4", "https://example.org/b.mp4", "https://example.org/a.mp4"]
        content = {"video_url": urls[0], "video_urls": urls}
        task = {"status": "SUCCESS", "result_url": urls[0], "data": {"content": content}}
        self.assertEqual(m.segment_urls(task), urls)
        self.assertEqual(m.segment_urls({"data": task}), urls)
        for invalid in ([], urls[0], [urls[0], None], ["file:///tmp/a.mp4"]):
            with self.assertRaises(SeedanceAPIError):
                m.segment_urls({"result_url": urls[0], "data": {"content": {"video_urls": invalid}}})
        with self.assertRaises(SeedanceAPIError):
            m.segment_urls({"result_url": urls[0]})
        media = ("video_url", "video1.mp4", "video/mp4", b"input")
        with patch.object(m, "video_media", return_value=("mp4", media)), \
                patch.object(m, "probe_video", return_value={"duration": 6}), \
                patch.object(nodes, "get_config", return_value=CONF), \
                patch.object(nodes, "upload_media", return_value="https://example.org/in.mp4"), \
                patch.object(nodes, "submit_legacy_video_task", return_value="example") as post, \
                patch.object(nodes, "poll_legacy_video_task", return_value={"data": task}), \
                patch.object(nodes, "download_video_with_path", side_effect=[("a", "1"), ("b", "2"), ("c", "3")]) as download:
            result = nodes.MiaoshouSegmentVideo().execute(video1="sample", seed=11)["result"]
            self.assertEqual(post.call_count, 1)
            self.assertEqual(post.call_args.args[0], {"model": m.MIAOSHOU, "metadata": {"video_url": ["https://example.org/in.mp4"]}})
            self.assertEqual([call.args[0] for call in download.call_args_list], urls)
            self.assertEqual(result[:3], (["a", "b", "c"], urls, "example"))
            self.assertEqual(result[4:], (["1", "2", "3"], 3))
            self.assertEqual(nodes.MiaoshouSegmentVideo.OUTPUT_IS_LIST, (True, True, False, False, True, False))

    def test_segment_skip_error_has_list_shape(self):
        with patch.object(nodes, "make_error_video", return_value="blocked"):
            out = nodes.MiaoshouSegmentVideo().execute(skip_error=True)["result"]
        self.assertEqual((out[0], out[1], out[4], out[5]), (["blocked"], [""], [""], 0))

    def test_segment_collector_preserves_all_clips_and_legacy_siblings(self):
        from ComfyUI_Seedance import concurrent_nodes as parallel
        submit = registry["SeedanceConcurrent_ComfyUI_Miaoshou_Segment_Video_Submit"]()
        collect = registry["SeedanceConcurrent_Video_Await"]()
        self.assertEqual(collect.OUTPUT_IS_LIST, (True,) * 10 + (False,))
        with self.assertRaises(SeedanceAPIError):
            submit.submit()
        with patch.object(nodes.MiaoshouSegmentVideo, "_execute_inner", return_value={"result": (["one", "two", "three"],)}), \
                patch.object(nodes.RelayVSRX2, "_execute_inner", return_value={"result": ("old",)}), \
                patch.object(parallel, "make_error_video", return_value="blocked"):
            handle = submit.submit(video1="video")[0]
            old = registry["SeedanceConcurrent_ComfyUI_RelayVSR_X2_Submit"]().submit(video1="video")[0]
            bad = submit.submit(skip_error=True)[0]
            out = getattr(collect, collect.FUNCTION)(future_1=old, future_2=bad, future_10=handle)
        self.assertEqual((out[0], out[1], out[9]), (["old"], ["blocked"], ["one", "two", "three"]))
        self.assertEqual(json.loads(out[-1])["completed"], 2)
        self.assertEqual(json.loads(out[-1])["failed"], 1)
