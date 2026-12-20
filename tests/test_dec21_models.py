"""Glimmer, Flash LowPrice and Lyria contracts. No external requests."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from ComfyUI_Seedance import NODE_CLASS_MAPPINGS as REGISTRY, concurrent_nodes, nodes
from ComfyUI_Seedance.core import llm, seedance26 as video
from ComfyUI_Seedance.core.client import SeedanceAPIError


class GlimmerAndFlash(unittest.TestCase):
    def test_glimmer_chat_and_limits(self):
        model = "zhenzhen/muse-glimmer-1.5"
        self.assertEqual(llm.MODELS.count(model), 1)
        self.assertIs(nodes.SeedanceLLMAPI.VALIDATE_INPUTS(max_tokens=943718), True)
        for vision in (False, True):
            image = torch.zeros((1, 64, 64, 3)) if vision else None
            data = llm.payload(dict(prompt="Color?", model=model, stream=vision, image1=image,
                                    max_tokens=943718, seed=42))
            self.assertEqual((data["model"], data["max_tokens"]), (model, 943718))
            self.assertNotIn("seed", data)
            content = data["messages"][-1]["content"]
            if vision:
                self.assertEqual(content[-1]["type"], "image_url")
            else:
                self.assertEqual(content, "Color?")
        for name, value in [(model, 943719), ("zhenzhen/gm-helium", 65537), (llm.MODELS[0], 32769)]:
            with self.assertRaises(SeedanceAPIError):
                llm.payload(dict(prompt="Hello", model=name, max_tokens=value))

    def test_flash_default_and_ranges(self):
        cls = REGISTRY["Seedance_2_6_LowPrice"]
        submit = REGISTRY["SeedanceConcurrent_Seedance_2_6_LowPrice_Submit"]
        self.assertEqual(cls.INPUT_TYPES(), submit.INPUT_TYPES())
        self.assertFalse(hasattr(submit, "VALIDATE_INPUTS"))
        selector, options = cls.INPUT_TYPES()["required"]["model"]
        self.assertEqual(selector, ["seedance-2.6-lowprice", "seedance-2.6-flash-lowprice"])
        self.assertEqual(options["default"], selector[0])
        args = dict(prompt=" Clip ", model=selector[1], seed=89)
        for seconds, resolution in [(4, "720p"), (30, "1080p")]:
            body, media = video.prepare_lowprice(dict(args, seconds=seconds, resolution=resolution))
            self.assertEqual(body, dict(model=selector[1], prompt="Clip", seconds=str(seconds),
                                        metadata={"resolution": resolution, "ratio": "16:9"}))
            self.assertEqual(media, [])
        for invalid in [dict(seconds=3), dict(seconds=31), dict(prompt=" "), dict(resolution="4k"),
                        dict(image11=1), dict(video6=1), dict(audio6=1)]:
            with self.assertRaises(SeedanceAPIError):
                concurrent_nodes._preflight_original_inputs(cls, {**args, **invalid})

    def test_flash_caps_do_not_reduce_original(self):
        for model, caps in [(video.FLASH_LOWPRICE, (10, 5, 5)), (video.LOWPRICE, (30, 10, 10))]:
            inputs = {}
            for kind, count in zip(("image", "video", "audio"), caps):
                inputs.update({kind + str(i): i for i in range(count, 0, -1)})
            _, refs = video.lowprice_request(dict(prompt="Clip", model=model, **inputs), True)
            for kind, count in zip(("image", "video", "audio"), caps):
                self.assertEqual(refs[kind], [(i, i) for i in range(1, count + 1)])


class LyriaMusic(unittest.TestCase):
    cls = REGISTRY["Lyria_4"]
    clip = {"waveform": torch.zeros((1, 2, 24000)), "sample_rate": 8000}
    url = "https://example.test/clip.wav"

    def test_lyria_prompt_and_url(self):
        self.assertTrue(self.cls.SEEDANCE_CACHE_ONLY_SEED)
        optional = self.cls.INPUT_TYPES()["optional"]
        self.assertFalse(optional["skip_error"][1]["default"])
        self.assertTrue(optional["seed"][1]["control_after_generate"])
        self.assertEqual(self.cls.payload(dict(prompt=" Piano ", seed=1), True),
                         {"model": "zhenzhen/lyria-4", "prompt": "Piano"})
        data = self.cls.payload(dict(prompt="a" * 5000, audio_url=self.url), True)
        self.assertEqual(data["metadata"], {"audio_urls": [self.url]})
        for bad in [dict(prompt=" "), dict(prompt="a" * 5001), dict(model="other"),
                    dict(audio_url="http://example.test/file.wav"), dict(audio2=self.clip),
                    dict(audio1=self.clip, audio_url=self.url)]:
            with self.assertRaises(SeedanceAPIError):
                self.cls.payload({"prompt": "Jazz", **bad}, True)

    def test_lyria_local_audio_to_music(self):
        with (patch.object(nodes, "get_config", return_value={}),
              patch.object(nodes, "upload_media", return_value=self.url) as upload,
              patch.object(nodes, "submit_audio_task", return_value="fixture") as submit,
              patch.object(nodes, "poll_audio_task", return_value={"data": {"result_url": self.url}}),
              patch.object(nodes, "download_audio", return_value=(self.clip, "local.mp3")) as download):
            result = self.cls().execute(prompt="Jazz", audio1=self.clip, seed=417)["result"]
            self.assertEqual(result[:4], (self.clip, self.url, "local.mp3", "fixture"))
            self.assertEqual(upload.call_args.args[0][:4], b"RIFF")
            self.assertEqual(submit.call_args.args[0], {"model": "zhenzhen/lyria-4", "prompt": "Jazz",
                                                       "metadata": {"audio_urls": [self.url]}})
            download.assert_called_once_with(self.url, output_format="mp3", sample_rate=48000, logger_prefix="Lyria_4")

    def test_lyria_size_limit_and_upload_url(self):
        with (patch.object(self.cls, "MAX_BYTES", 128),
              patch.object(nodes, "audio_to_mp3_bytes", return_value=b"mp3") as encode,
              patch.object(nodes, "upload_media", return_value=self.url) as upload):
            body = {}
            self.cls().attach_reference(body, dict(audio1=self.clip), {})
            self.assertEqual(body, {"metadata": {"audio_urls": [self.url]}})
            self.assertEqual(upload.call_args.args[:3], (b"mp3", "instrumental.mp3", "audio/mpeg"))
            upload.return_value = "http://example.test/file.mp3"
            with self.assertRaises(SeedanceAPIError):
                self.cls().attach_reference({}, dict(audio1=self.clip), {})
            encode.return_value = b"x" * 129
            with self.assertRaises(SeedanceAPIError):
                self.cls().attach_reference({}, dict(audio1=self.clip), {})
            self.assertEqual(upload.call_count, 2)

    def test_lyria_invalid_local_clip_and_skip(self):
        with patch.object(nodes, "upload_media") as upload, patch.object(nodes, "get_config", return_value={}):
            for wave in [torch.zeros(1, 1, 23999), torch.zeros(2, 1, 24000), torch.zeros(1, 3, 24000),
                         torch.full((1, 1, 24000), float("nan")), torch.zeros(1).expand(1, 1, 2400001)]:
                with self.assertRaises(SeedanceAPIError):
                    self.cls().execute(prompt="Jazz", audio1=dict(waveform=wave, sample_rate=8000))
            result = self.cls().execute(prompt="Jazz", audio1={}, skip_error=True)["result"]
            self.assertEqual(result[0]["sample_rate"], 48000)
            self.assertEqual(result[1:4], ("", "", ""))
            self.assertIn("error", json.loads(result[4]))
            upload.assert_not_called()

    def test_speech_defaults_unchanged(self):
        for cls in (nodes.StepAudio3TTS, nodes.Gemini25TTS):
            self.assertEqual((cls.FORMAT, cls.SAMPLE_RATE), ("wav", 24000))


class SavedExamples(unittest.TestCase):
    def test_seven_workflows(self):
        for prefix, modes, key, sink in [
            ("zhenzhen-lyria-4", ["text", "reference"], "Lyria_4", "PreviewAudio"),
            ("llm-zhenzhen-muse-glimmer-1.5", ["text", "vision"], "Seedance_LLM_API", "PreviewAny"),
            ("seedance-2.6-flash-lowprice", ["text", "image", "reference"], "Seedance_2_6_LowPrice", "SaveVideo"),
        ]:
            for mode in modes:
                graph = json.loads((ROOT / "examples" / f"{prefix}-{mode}.json").read_bytes())
                by_type = {n["type"]: n for n in graph["nodes"]}
                self.assertEqual(by_type["Seedance_Config"]["widgets_values"], ["https://api.seedance.nz", ""])
                self.assertTrue(any(link[1:5] == [by_type[key]["id"], 0, by_type[sink]["id"], 0]
                                    for link in graph["links"]))
                if mode == "reference":
                    refs = {"audio1"} if key == "Lyria_4" else {"image1", "video1", "audio1"}
                    self.assertEqual({i["name"] for i in by_type[key]["inputs"] if i["link"]}, refs | {"api_config"})
