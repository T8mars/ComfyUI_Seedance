"""Offline checks for the January media contracts and workflow serialization."""
import gzip
import io
import json
import os
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import Mock, patch

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from ComfyUI_Seedance import NODE_CLASS_MAPPINGS as reg, concurrent_nodes, nodes
from ComfyUI_Seedance.core import jan01_models as m, seedance_discount as discount

IMAGE = torch.ones((1, 4, 4, 3))
AUDIO = {"waveform": torch.zeros(1, 1, 80000), "sample_rate": 16000}
Error = m.Error


class ImageAndAudioTests(unittest.TestCase):
    def test_qwen_limits_and_modes(self):
        base = dict(model=m.QWEN[1], prompt="test", n=6, size_mode="custom", width=512, height=2048,
                    prompt_extend=False, enable_thinking=False, seed=0)
        refs = {f"image{i}": IMAGE for i in range(10, 0, -1)}
        body, images = m.image_plan(m.QWEN[0], {**base, **refs}, True)
        self.assertEqual(body["size"], "512*2048")
        self.assertEqual(body["metadata"], dict(force_rgba=False, consistent_edit=False, seed=0,
                                                prompt_extend=False, enable_thinking=False))
        self.assertEqual([i for i, _ in images], list(range(1, 11)))
        for bad in (dict(image11=IMAGE), dict(model=m.QWEN[0]), dict(n=7), dict(width=511), dict(seed=-2),
                    dict(force_rgba=True, consistent_edit=True), dict(prompt="a"*3001)):
            with self.assertRaises(Error):
                m.image_plan(m.QWEN[0], {**base, **refs, **bad}, True)
        with self.assertRaises(Error):
            m.image_plan(m.QWEN[0], base, True)
        body, _ = m.image_plan(m.QWEN[0], {"prompt": "ok", "force_rgba": True}, True)
        self.assertNotIn("size", body)
        self.assertNotIn("consistent_edit", body["metadata"])
        self.assertNotIn("seed", body["metadata"])
        for key in ("prompt_extend", "enable_thinking", "force_rgba"):
            self.assertTrue(body["metadata"][key])
        body, _ = m.image_plan(m.QWEN[0], dict(prompt="x", size_mode="ratio", ratio="3:2", resolution="2k"), True)
        self.assertEqual(body["metadata"]["ratio"], "3:2")
        self.assertEqual(body["metadata"]["resolution"], "2k")

    def test_qwen_batch_and_mask(self):
        urls = ["https://example.org/a.png", "https://example.org/b.png"]
        final = {"data": {"data": {"content": {"image_urls": urls}}}}
        with (patch.object(nodes, "submit_image_task", return_value="test") as submit,
              patch.object(nodes, "poll_image_task", return_value=final),
              patch.object(nodes, "get_config", return_value={}),
              patch.object(nodes, "download_image_with_mask", return_value=(IMAGE, IMAGE[..., 0]))):
            result = nodes.QwenImage35().execute(prompt="a", n=2, seed=99)["result"]
        self.assertEqual(submit.call_args.args[0]["metadata"]["seed"], 99)
        self.assertEqual(result[1].splitlines(), urls)
        self.assertEqual((result[0].shape[0], result[4].shape[0]), (2, 2))

    def test_mj_25d_not_midjourney(self):
        body, refs = m.image_plan(m.MJ, {"prompt": "x", "seed": 10}, True)
        self.assertEqual(body, dict(prompt="x", model=m.MJ, metadata=dict(ratio="9:16", megapixels=2, scale_by=2)))
        self.assertFalse(refs)
        for bad in [dict(image1=IMAGE), dict(scale_by=0), dict(megapixels=2.1), dict(prompt="x"*4001)]:
            with self.assertRaises(Error):
                m.image_plan(m.MJ, {"prompt": "ok", **bad}, True)

    def test_tts_binary_and_asr_multipart(self):
        fake = Mock(status_code=200, content=b"binary", headers={"Content-Type": "audio/wav"})
        cfg = {"api_key": "offline", "base_url": "https://example.org"}
        with (patch.object(m.client, "_session") as session, patch.object(m.client, "_decode_audio_file", return_value=AUDIO),
              patch.object(nodes, "get_config", return_value=cfg)):
            session.return_value.post.return_value = fake
            audio, _ = nodes.QwenAudio4TTS().execute(text="hello", seed=10)
            self.assertIs(audio, AUDIO)
            call = session.return_value.post.call_args
            self.assertEqual(call.args[0], cfg["base_url"] + "/v1/audio/speech")
            self.assertEqual(call.kwargs["json"], {"model": m.TTS, "input": "hello", "speed": 1., "response_format": "wav"})
            self.assertFalse(call.kwargs["allow_redirects"])
            for invalid in ({"text": ""}, {"text": "x"*2001}, {"text": "a", "speed": -1}):
                with self.assertRaises(Error):
                    m.speech(invalid, cfg)
            fake.json.return_value = {"text": "hello"}
            fake.text = '{"text":"hello"}'
            result = nodes.QwenAudio4ASR().execute(audio=AUDIO, seed=75)
            self.assertEqual(result["result"][0], "hello")
            call = session.return_value.post.call_args
            self.assertEqual(call.args[0], cfg["base_url"] + "/v1/audio/transcriptions")
            self.assertEqual(call.kwargs["data"], {"model": m.ASR, "response_format": "json"})
            self.assertEqual(call.kwargs["files"]["file"][1][:4], b"RIFF")


class VideoTests(unittest.TestCase):
    def test_seedance26_discount(self):
        for v in ["2.0", "2.5"]:
            self.assertEqual(discount.request(v, {"prompt": "x"}, True)[0]["metadata"]["resolution"], "480p")
        t2v, i2v = discount.MODELS["2.6"]
        self.assertTrue(t2v.endswith("-t2v"))
        for res in ["720p", "1080p", "2k", "4k"]:
            body, media = discount.prepare("2.6", dict(model=i2v, prompt="a", image1=IMAGE, image2=IMAGE, resolution=res, seconds=30))
            self.assertEqual(len(media), 2)
            self.assertEqual(body["metadata"], {"resolution": res, "ratio": "adaptive"})
            self.assertEqual(body["seconds"], "30")
        for invalid in [dict(image1=IMAGE), dict(model=i2v), dict(model=i2v, image2=IMAGE), dict(seconds=31),
                        dict(resolution="480p"), dict(model=i2v, image1=IMAGE, image2=IMAGE[:, :2]), dict(video1="a")]:
            with self.assertRaises(Error):
                discount.prepare("2.6", {"prompt": "a", **invalid})

    def test_avatar_profiles(self):
        args = dict(prompt="x", image1=IMAGE, audio1=AUDIO, duration_seconds=5)
        for model in (m.SINGULAR, m.AVATAR):
            body, files = m.prepare_video(model, args)
            self.assertEqual([part[0] for part in files], ["images", "audio_url"])
            self.assertEqual(body["metadata"]["resolution"], "0.7MP")
            with self.assertRaises(Error):
                m.prepare_video(model, {**args, "duration_seconds": 6})
            with self.assertRaises(Error):
                m.video_plan(model, {**args, "image4": IMAGE}, True)
        for model, res, cap in [(m.SINGULAR, "0.3MP", 25), (m.SINGULAR, "0.7MP", 15),
                                (m.AVATAR, "0.3MP", 20), (m.AVATAR, "0.7MP", 20)]:
            m.video_plan(model, {**args, "resolution": res, "duration_seconds": cap}, True)
            with self.assertRaises(Error):
                m.video_plan(model, {**args, "resolution": res, "duration_seconds": cap+1}, True)

    def test_dasiwa_everworld(self):
        for model, cap in ((m.EVER, 2), (m.DASIWA, 9)):
            opts = {f"image{i+1}": IMAGE for i in range(cap)}
            body, parts = m.prepare_video(model, dict(opts, prompt="x"))
            self.assertEqual(len(parts), cap)
            expected = {"duration_seconds": 15} if model == m.EVER else dict(
                duration_seconds=20, motion_strength=2, resolution="0.3MP", ratio="16:9")
            self.assertEqual(body["metadata"], expected)
            with self.assertRaises(Error):
                m.video_plan(model, dict(opts, prompt="x", **{f"image{cap+1}": IMAGE}), True)

    def test_magi25_many_references(self):
        sources = {f"{kind}{i}": object() for kind, cap in zip(("image", "video", "audio"), (50, 10, 10))
                   for i in range(1, cap+1)}
        body, refs = m.video_plan(m.MAGI, dict(sources, prompt="x", seed=9), True)
        self.assertEqual(body, dict(model=m.MAGI, prompt="x", seconds="5", metadata={"resolution":"1080p","ratio":"16:9"}))
        self.assertEqual(list(map(len, refs.values())), [50, 10, 10])
        for key in ("image51", "video11", "audio11"):
            with self.assertRaises(Error):
                m.video_plan(m.MAGI, {key: object()})
        with self.assertRaises(Error):
            m.prepare_video(m.MAGI, dict(prompt="x", audio1={**AUDIO, "sample_rate": 80000}))
        self.assertEqual(m.prepare_video(m.MAGI, dict(prompt="x", audio1=AUDIO))[1][0][0], "audio_urls")

    def test_erase_rules(self):
        times = {"startTime": 0, "endTime": 4}
        box = dict(topLeftX=0, topLeftY=.8, bottomRightX=1, bottomRightY=1)
        for rule in [times, box, {**times, **box}]:
            body, _ = m.video_plan(m.ERASE, dict(mode="manual", presets="subtitle+watermark",
                                               erase_hint_rules=json.dumps([rule])))
            self.assertEqual(body["metadata"]["erase_hint_rules"], [rule])
            self.assertEqual(body["metadata"]["presets"], ["subtitle", "watermark"])
        for bad in ([], [{}], [{"startTime": 0}], [{**box, "bottomRightX": 0}], [{**box, "topLeftY": -1}],
                    [{**times, "endTime": 0}], [times]*401, [{**times, "startTime": False}]):
            with self.assertRaises(Error):
                m.erase_rules(json.dumps(bad))
        self.assertNotIn("erase_hint_rules", m.video_plan(m.ERASE, {})[0]["metadata"])

    def test_clip_checks_before_upload(self):
        info = {"duration": 5, "width": 640, "height": 480, "fps": 24}
        with (patch.object(m, "video_media", return_value=("mp4", ("video_url", "x", "video/mp4", b"a"))),
              patch.object(m, "probe_video", return_value=info) as probe):
            body, _ = m.prepare_video(m.ASTRA, dict(video1="x"))
            self.assertEqual(body["metadata"], {"frame_rate": 60})
            for bad in [dict(duration=46), dict(width=1921), dict(height=1081, width=1920), dict(fps=60)]:
                probe.return_value = {**info, **bad}
                with self.assertRaises(Error):
                    m.prepare_video(m.ASTRA, dict(video1="x"))
            probe.return_value = info
            opts = dict(prompt="edit", video1="v", image1=IMAGE)
            body, _ = m.prepare_video(m.EDIT, opts)
            self.assertEqual(body["metadata"], dict(duration_seconds=5, compare=True, enhance_prompt=True, resolution="480p"))
            for bad in [dict(duration_seconds=6), dict(resolution="0.3MP"), dict(image5=IMAGE)]:
                with self.assertRaises(Error):
                    m.prepare_video(m.EDIT, {**opts, **bad})
            probe.side_effect = [info, dict(info, width=1280)]
            with self.assertRaises(Error):
                m.prepare_video(m.DRAMA, dict(video1="x",video2="y"))

    def test_inline_drama_and_files(self):
        payload = {"data": {"result_text": "# 片段", "result_url": "https://example.org/v1/videos/test/content",
                            "data": {"content": {"file_url": ""}}}}
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, {"SEEDANCE_OUTPUT_DIR": temp}), \
                patch.object(nodes, "download_file") as download:
            out = nodes.DramaScript()._download_result(payload, "test", None)["result"]
            download.assert_not_called()
            self.assertEqual(Path(out[2]).read_text("utf8"), out[0])
            self.assertEqual(out[0], "# 片段")
            path = Path(temp) / "sample.gz"
            path.write_bytes(gzip.compress(b'{"scene":1}'))
            self.assertEqual(m.read_script([path]), '{"scene":1}')
            with tarfile.open(path, "w:gz") as archive:
                entry = tarfile.TarInfo("script.md")
                entry.size = 3
                archive.addfile(entry, io.BytesIO(b"abc"))
            self.assertEqual(m.read_script([path]), "abc")
        for bad in [dict(video101="x"), dict(output_language="xx"), dict(script_format_instructions="a"*4097)]:
            with self.assertRaises(Error):
                m.video_plan(m.DRAMA, bad)

    def test_comparison(self):
        urls = ["https://example.org/a.mp4", "https://example.org/b.mp4"]
        with patch.object(nodes, "download_video", side_effect=["first", "second"]):
            data = {"data": {"result_url": urls[0], "data": {"content": {"video_urls": urls}}}}
            out = nodes.ComfyUIH3VideoEdit()._download_result(data, "test", None)["result"]
            self.assertEqual((out[0], out[4], out[5]), ("first", "second", urls[1]))


class Workflows(unittest.TestCase):
    def test_all_examples_and_concurrent(self):
        keys = set()
        for model in (m.TTS, m.ASR, *m.QWEN, m.MJ, *m.CAPS, *discount.MODELS["2.6"]):
            graph = json.loads((ROOT / "examples" / (model + ".json")).read_bytes())
            config, node = graph["nodes"][:2]
            self.assertEqual(config["widgets_values"], ["https://api.seedance.nz", ""])
            self.assertEqual(node["widgets_values"][0], model)
            key = node["type"]
            keys.add(key)
            cls = reg[key]
            inputs = cls.INPUT_TYPES()
            self.assertIn("seed", {**inputs["required"], **inputs["optional"]})
            self.assertEqual(node["widgets_values"][-1], "fixed" if model not in m.QWEN else False)
            self.assertFalse(inputs["optional"]["skip_error"][1]["default"])
            if cls.RETURN_TYPES[0] in ("VIDEO", "IMAGE"):
                wrapper = reg["SeedanceConcurrent_" + key + "_Submit"]
                self.assertEqual(wrapper.INPUT_TYPES(), inputs)
                self.assertFalse(hasattr(wrapper, "VALIDATE_INPUTS"))
                self.assertIs(cls.VALIDATE_INPUTS(), True)
        self.assertEqual(len(keys), 14)
        with self.assertRaises(Error):
            concurrent_nodes._preflight_original_inputs(nodes.QwenImage35, {"model": m.QWEN[1], "prompt": "test"})
