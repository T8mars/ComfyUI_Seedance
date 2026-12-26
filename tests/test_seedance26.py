"""Contract checks for Seedance 2.6, MAGI per-task, StepAudio and GM Decision."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from ComfyUI_Seedance import NODE_CLASS_MAPPINGS, nodes, concurrent_nodes
from ComfyUI_Seedance.core import llm, seedance26 as spec
from ComfyUI_Seedance.core.client import SeedanceAPIError


class VideoContracts(unittest.TestCase):
    image = torch.zeros((1, 8, 8, 3))
    audio = {"waveform": torch.zeros((1, 1, 24000 * 2)), "sample_rate": 24000}

    def test_models_and_concurrent_preflight(self):
        expected = {f"seedance-2.6-{tier}-{mode}" for tier in ("flash", "standard", "global-standard", "global-flash")
                    for mode in ("t2v", "i2v", "multi")}
        self.assertEqual(set(spec.MODELS), expected)
        for name, models in (("Seedance_2_6_Video", expected), ("Magi_2_Per_Task", {"magi-2-per-task"})):
            cls = NODE_CLASS_MAPPINGS[name]
            wrapper = NODE_CLASS_MAPPINGS[f"SeedanceConcurrent_{name}_Submit"]
            self.assertEqual(set(cls.INPUT_TYPES()["required"]["model"][0]), models)
            self.assertFalse(hasattr(wrapper, "VALIDATE_INPUTS"))
            self.assertEqual(wrapper.INPUT_TYPES(), cls.INPUT_TYPES())
            self.assertIs(cls.VALIDATE_INPUTS(), True)
            with self.assertRaises(SeedanceAPIError):
                concurrent_nodes._preflight_original_inputs(cls, {"prompt": " "})

    def test_legacy_video_payloads(self):
        for model in [*spec.MODELS, spec.MAGI]:
            magi = model == spec.MAGI
            global_ = "-global-" in model
            args = dict(model=model, prompt="A blue mug", seconds=4, seed=111, return_last_frame=True)
            if model.endswith("-i2v"):
                args.update(image2=self.image, image1=self.image)
            elif model.endswith("-multi") or magi:
                args.update(image1=self.image, video1="a.mp4", audio1=self.audio)
            obj = nodes.Magi2PerTask() if magi else nodes.Seedance26Video()
            with (
                self.subTest(model=model),
                patch.object(nodes, "get_config", return_value={}),
                patch.object(spec, "video_media", return_value=("mp4", ("video_url", "video1.mp4", "video/mp4", b"x"))),
                patch.object(spec, "probe_video", return_value={"duration": 2}),
                patch.object(nodes, "upload_media", side_effect=lambda data, name, *a, **k: "https://example.test/" + name),
                patch.object(nodes, "submit_legacy_video_task", return_value="fixture") as submit,
                patch.object(nodes, "poll_legacy_video_task", return_value={"result_url": "https://example.test/clip.mp4"}),
                patch.object(nodes, "download_video", return_value="video"),
            ):
                self.assertEqual(obj.execute(**args)["result"][:3], ("video", "https://example.test/clip.mp4", "fixture"))
                expected = {"model": model, "prompt": "A blue mug", "seconds": "4",
                            "metadata": {"resolution": "1080p" if magi else "720p", "ratio": "16:9"}}
                meta = expected["metadata"]
                if not magi:
                    meta["generate_audio"] = True
                if global_:
                    meta.update(seed=111, return_last_frame=True)
                if model.endswith("-i2v"):
                    meta["ratio"] = "adaptive"
                    expected["images"] = ["https://example.test/image1.png", "https://example.test/image2.png"]
                if model.endswith("-multi"):
                    meta["omni_reference_task_type"] = "auto"
                    meta["content"] = [{"type": k, k: {"url": "https://example.test/" + f}} for k, f in
                                       (("image_url", "image1.png"), ("video_url", "video1.mp4"), ("audio_url", "audio1.wav"))]
                if magi:
                    expected["images"] = ["https://example.test/image1.png"]
                    meta.update(video_url=["https://example.test/video1.mp4"], audio_urls=["https://example.test/audio1.wav"])
                self.assertEqual(submit.call_args.args[0], expected)

    def test_caps_and_order(self):
        for model, caps in (("seedance-2.6-flash-multi", (10, 5, 5)), ("seedance-2.6-standard-multi", (30, 10, 10)),
                            ("seedance-2.6-global-flash-multi", (10, 5, 5)),
                            ("seedance-2.6-global-standard-multi", (30, 10, 10)), (spec.MAGI, (10, 5, 3))):
            inputs = dict(model=model, prompt="A mug", seconds=30)
            for family, cap in zip(("image", "video", "audio"), caps):
                for i in reversed(range(1, cap + 1)):
                    inputs[family + str(i)] = i
                _, refs = spec.request(inputs, strict=True, magi=model == spec.MAGI)
                self.assertEqual(refs[family], [(i, i) for i in range(1, cap + 1)])
                with self.assertRaises(SeedanceAPIError):
                    spec.request({**inputs, family + str(cap + 1): 1}, strict=True, magi=model == spec.MAGI)

    def test_temporal_modes(self):
        args = dict(model="seedance-2.6-global-standard-multi", prompt="Change color", video1="v", resolution="native4k")
        for mode in ("edit", "reference", "extend"):
            body, _ = spec.request(dict(args, omni_reference_task_type=mode), strict=True)
            self.assertEqual(body["metadata"]["ratio"], "16:9" if mode == "reference" else "adaptive")
            self.assertEqual(body.get("seconds"), None if mode == "edit" else "5")
            self.assertEqual(body["metadata"].get("duration"), -1 if mode == "edit" else None)
        body, _ = spec.request(dict(args, auto_duration=True), strict=True)
        self.assertNotIn("seconds", body)
        self.assertEqual(body["metadata"]["duration"], -1)
        args.update(model="seedance-2.6-standard-multi", auto_duration=True)
        body, _ = spec.request(args, strict=True)
        self.assertEqual(body["metadata"]["resolution"], "4k")
        self.assertNotIn("duration", body["metadata"])
        self.assertEqual(body["seconds"], "5")

    def test_wrong_tier_or_reference_never_submits(self):
        for suffix, args in [
            ("standard-i2v", {"image2": 1}), ("flash-i2v", {"image1": 1, "image3": 1}),
            ("flash-t2v", {"resolution": "4k"}), ("flash-t2v", {"seconds": 3}),
            ("standard-t2v", {"seconds": 31}), ("standard-t2v", {"image1": 1}),
            ("global-standard-multi", {"omni_reference_task_type": "edit", "image1": 1}),
            ("standard-multi", {"omni_reference_task_type": "extend", "image1": 1}),
            ("flash-multi", {"omni_reference_task_type": "edit", "video1": "v"}),
            ("standard-multi", {}), ("global-standard-t2v", {"seed": True})
        ]:
            with self.subTest(suffix=suffix, args=args), self.assertRaises(SeedanceAPIError):
                spec.request(dict(model="seedance-2.6-" + suffix, prompt="Test", **args), strict=True)
        for args in ({"prompt": "a" * 15001}, {"resolution": "720p"}, {"ratio": "adaptive"}):
            with self.assertRaises(SeedanceAPIError):
                spec.request({"prompt": "A", **args}, strict=True, magi=True)

    def test_reference_duration_and_https(self):
        args = dict(model="seedance-2.6-standard-multi", prompt="Mug", video1="v", audio1=self.audio)
        with patch.object(spec, "video_media", return_value=("mp4", ("video_url", "v", "video/mp4", b"x"))), \
                patch.object(spec, "probe_video", side_effect=[{"duration": 1}, {"duration": 29}, {"duration": 29}]):
            for message in ("2–30", "together"):
                with self.assertRaisesRegex(SeedanceAPIError, message):
                    spec.prepare(args)
            spec.prepare(dict(args, model="seedance-2.6-flash-multi"))
        with patch.object(nodes, "get_config", return_value={}), patch.object(nodes, "upload_media", return_value="http://test.invalid/"), \
                patch.object(nodes, "submit_legacy_video_task") as submit, self.assertRaisesRegex(SeedanceAPIError, "HTTPS"):
            nodes.Magi2PerTask().execute(prompt="Mug", image1=self.image)
        submit.assert_not_called()


class SpeechAndDecision(unittest.TestCase):
    config = {"base_url": "https://api.seedance.nz", "api_key": "example"}

    def test_voice_speed_and_length(self):
        cls = nodes.StepAudio3TTS
        self.assertEqual(len(set(cls.VOICES)), 7)
        for voice in cls.VOICES:
            for speed in (.5, 1, 2):
                body = cls.payload(dict(prompt="a"*5000, voice=voice, speed=speed, seed=123), strict=True)
                self.assertEqual(body, {"model": "stepfun/stepaudio-3-tts", "prompt": "a"*5000,
                                         "metadata": {"voice": voice, "speed": speed}})
        for args in ({"speed": .49}, {"speed": 2.1}, {"voice": "clone"}, {"prompt": " "}, {"prompt": "a"*5001}):
            self.assertIsInstance(cls.VALIDATE_INPUTS(strict=True, **{"prompt": "Test", **args}), str)

    def test_asr_wav_json(self):
        with patch.object(nodes, "get_config", return_value=self.config), patch.object(nodes, "transcribe_audio", return_value=("hello", "{}")) as post:
            self.assertEqual(nodes.StepAudio3ASRMax().execute(audio=VideoContracts.audio, seed=123)["result"][0], "hello")
            self.assertEqual(post.call_args.args[0][:4], b"RIFF")
            self.assertEqual(post.call_args.args[1:], ("reference.wav", "audio/wav", "stepfun/stepaudio-3-asr-max", "json", self.config))

    def test_decision_not_chat(self):
        session = MagicMock()
        response = session.post.return_value.__enter__.return_value
        response.status_code = 200
        answers = {"team": {"choice": "support", "probabilities": {"support": .8, "delivery": .2}}}
        response.json.return_value = {"answers": answers}
        with patch.object(nodes, "get_config", return_value=self.config), patch.object(llm, "_session", return_value=session):
            obj = nodes.GMDecisionLatest()
            result = obj.execute(state="Help", seed=42)["result"]
            self.assertEqual(json.loads(result[0]), answers)
            self.assertEqual(result[1], "support")
            self.assertEqual(session.post.call_args.args[0], "https://api.seedance.nz/v1/decisions")
            self.assertEqual(session.post.call_args.kwargs["json"], {"model": obj.MODEL, "state": "Help",
                                                                     "questions": json.loads(obj.EXAMPLE)})
            response.status_code = 502
            self.assertEqual(obj.execute(state="Help", skip_error=True)["result"][:2], ("", ""))
            self.assertEqual(session.post.call_count, 2)
            with self.assertRaises(SeedanceAPIError):
                obj.execute(state="Help", questions="[]")
            self.assertEqual(session.post.call_count, 2)

    def test_lowprice_example_parity(self):
        modes = {"text": ("文生视频", set()), "image": ("图片参考", {"image1"}),
                 "reference": ("多模态参考", {"image1", "video1", "audio1"})}
        examples = ROOT / "examples"
        for model in (spec.LOWPRICE, spec.FLASH_LOWPRICE):
            self.assertEqual({p.name for p in examples.glob(model + "-*.json")},
                             {f"{model}-{mode}.json" for mode in modes})
            for mode, (title, refs) in modes.items():
                with self.subTest(model=model, mode=mode):
                    graph = json.loads((examples / f"{model}-{mode}.json").read_bytes())
                    node, = [n for n in graph["nodes"] if n["type"] == "Seedance_2_6_LowPrice"]
                    self.assertEqual(node["widgets_values"][0], model)
                    self.assertEqual(node["title"].split(" · ")[-1], title)
                    self.assertEqual({i["name"] for i in node["inputs"] if i["link"] is not None},
                                     refs | {"api_config"})

    def test_workflows(self):
        keys = {"Seedance_2_6_Video", "Magi_2_Per_Task", "StepAudio3_ASR_Max", "StepAudio3_TTS", "GM_Decision_Latest"}
        found = []
        for path in (ROOT / "examples").glob("*.json"):
            graph = json.loads(path.read_bytes())
            for node in graph.get("nodes", []):
                if node["type"] not in keys:
                    continue
                self.assertEqual(graph["nodes"][0]["widgets_values"], ["https://api.seedance.nz", ""])
                found.append(node["widgets_values"][0])
                self.assertIn(found[-1], NODE_CLASS_MAPPINGS[node["type"]].INPUT_TYPES()["required"]["model"][0])
        self.assertEqual(set(found), {*spec.MODELS, spec.MAGI, "stepfun/stepaudio-3-asr-max",
                                      "stepfun/stepaudio-3-tts", "zhenzhen/gm-decision-latest"})
        self.assertEqual(len(found), 19)
