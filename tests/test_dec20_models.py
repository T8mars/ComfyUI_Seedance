"""Contracts for MOSS Portrait, Wonder 3.5, Seedance LowPrice and GM Helium."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from ComfyUI_Seedance import NODE_CLASS_MAPPINGS as REGISTRY, concurrent_nodes, nodes
from ComfyUI_Seedance.core import dec06_models as images, llm, seedance26 as video
from ComfyUI_Seedance.core.client import SeedanceAPIError


class ModelContracts(unittest.TestCase):
    image = torch.zeros((1, 64, 96, 3))

    def test_generation_contracts(self):
        for key in ("ComfyUI_Moss_Portrait", "ComfyUI_Wonder_3_5", "Seedance_2_6_LowPrice"):
            cls, submit = REGISTRY[key], REGISTRY["SeedanceConcurrent_" + key + "_Submit"]
            self.assertEqual(cls.INPUT_TYPES(), submit.INPUT_TYPES())
            self.assertFalse(hasattr(submit, "VALIDATE_INPUTS"))
            self.assertTrue(cls.SEEDANCE_CACHE_ONLY_SEED)
            optional = cls.INPUT_TYPES()["optional"]
            self.assertFalse(optional["skip_error"][1]["default"])
            self.assertTrue(optional["seed"][1]["control_after_generate"])
            self.assertIs(cls.VALIDATE_INPUTS(), True)
            with self.assertRaises(SeedanceAPIError):
                concurrent_nodes._preflight_original_inputs(cls, {"prompt": " "})

    def test_portrait(self):
        req = nodes.ComfyUIMossPortrait.INPUT_TYPES()["required"]
        self.assertEqual(set(req), {"prompt", "ratio"})
        self.assertEqual(req["ratio"][1]["default"], "3:4")
        self.assertEqual(set(req["ratio"][0]), {"3:4", "4:3", "1:1", "2:3", "3:2", "9:16", "16:9", "21:9"})
        body, refs = images.image_request(images.MOSS, dict(prompt=" x ", seed=47), True)
        self.assertEqual(body, {"model": "comfyui-moss-portrait", "prompt": "x", "metadata": {"ratio": "3:4"}})
        self.assertEqual(refs, [])
        images.image_request(images.MOSS, dict(prompt="中" * 4000, ratio="21:9"), True)
        for bad in (dict(prompt=""), dict(prompt="x" * 4001), dict(image1=self.image), dict(ratio="auto")):
            with self.assertRaises(SeedanceAPIError):
                images.image_request(images.MOSS, {"prompt": "x", **bad}, True)

    def test_wonder(self):
        req = nodes.ComfyUIWonder35.INPUT_TYPES()["required"]
        self.assertEqual(set(req), {"image1", "resolution"})
        self.assertEqual(req["resolution"][1]["default"], "2k")
        for res in ("2k", "4k"):
            body, refs = images.image_request(images.WONDER, dict(image1=self.image, resolution=res, seed=4), True)
            self.assertEqual(body, {"model": "comfyui-wonder-3.5", "metadata": {"resolution": res}})
            self.assertTrue(images.encode_images(images.WONDER, refs, body)[0][1].startswith(b"\x89PNG"))
        for bad in ({}, dict(image1=1, image2=2), dict(image1=1, resolution="8k")):
            with self.assertRaises(SeedanceAPIError):
                images.image_request(images.WONDER, bad, True)

    def test_wonder_rejects_invalid_input_before_upload(self):
        with patch.object(nodes, "upload_media") as upload:
            for shape in [(1, 64, 64, 4), (2, 64, 64, 3), (1, 63, 65, 3), (1, 64, 641, 3),
                          (1, 8193, 1000, 3), (1, 4001, 8000, 3)]:
                with self.subTest(shape=shape), self.assertRaises(SeedanceAPIError):
                    nodes.ComfyUIWonder35().execute(image1=torch.tensor(0.).expand(*shape))
            with patch("ComfyUI_Seedance.core.nov21_models.image_to_png_bytes", return_value=b"x" * (20 * 1024**2 + 1)):
                with self.assertRaises(SeedanceAPIError):
                    nodes.ComfyUIWonder35().execute(image1=self.image)
            upload.assert_not_called()

    def test_lowprice_text_and_limits(self):
        body, media = video.prepare_lowprice(dict(prompt="Mug", seed=88))
        self.assertEqual(body, {"model": "seedance-2.6-lowprice", "prompt": "Mug", "seconds": "5",
                                "metadata": {"resolution": "720p", "ratio": "16:9"}})
        self.assertEqual(media, [])
        for bad in (dict(prompt=" "), dict(prompt="a" * 15001), dict(seconds=3), dict(seconds=31), dict(seconds=4.0),
                    dict(resolution="4k"), dict(ratio="adaptive"), dict(model=video.MODELS[0]),
                    dict(image31=1), dict(video11=1), dict(audio11=1)):
            with self.assertRaises(SeedanceAPIError):
                video.lowprice_request({"prompt": "X", **bad}, True)
        for kind, cap in [("image", 30), ("audio", 10), ("video", 10)]:
            values = {kind + str(i): i for i in range(cap, 0, -1)}
            _, refs = video.lowprice_request(dict(prompt="X" * 15000, **values), True)
            self.assertEqual(refs[kind], [(i, i) for i in range(1, cap + 1)])

    def test_lowprice_mixed_upload_and_separate_durations(self):
        audio = {"waveform": torch.zeros((1, 1, 8000 * 30)), "sample_rate": 8000}
        args = dict(prompt="Mug", image3=self.image, image1=self.image, video1="v", audio1=audio,
                    seconds=30, resolution="1080p", ratio="9:16", seed=9)
        with (patch.object(nodes, "get_config", return_value={}),
              patch.object(video, "video_media", return_value=("mp4", ("video_url", "clip.mp4", "video/mp4", b"x"))),
              patch.object(video, "probe_video", return_value={"duration": 30}) as probe,
              patch.object(nodes, "upload_media", side_effect=lambda data, name, *a, **k: "https://example.test/" + name),
              patch.object(nodes, "submit_legacy_video_task", return_value="fixture") as submit,
              patch.object(nodes, "poll_legacy_video_task", return_value={"result_url": "https://example.test/video.mp4"}),
              patch.object(nodes, "download_video", return_value="video")):
            self.assertEqual(nodes.Seedance26LowPrice().execute(**args)["result"][0], "video")
            self.assertEqual(submit.call_args.args[0], {
                "model": "seedance-2.6-lowprice", "prompt": "Mug", "seconds": "30",
                "images": ["https://example.test/image1.png", "https://example.test/image3.png"],
                "metadata": {"ratio": "9:16", "resolution": "1080p", "video_url": ["https://example.test/clip.mp4"],
                             "audio_urls": ["https://example.test/audio1.wav"]}})
            for extra in (dict(video2="v"), dict(audio2=audio),
                          dict(audio1={"waveform": torch.zeros((1, 1, 15999)), "sample_rate": 8000})):
                with self.assertRaises(SeedanceAPIError):
                    video.prepare_lowprice({**args, **extra})
            probe.return_value = {"duration": 1.99}
            with self.assertRaises(SeedanceAPIError):
                video.prepare_lowprice(args)
            submit.assert_called_once()

    def test_helium(self):
        model = "zhenzhen/gm-helium"
        self.assertEqual(llm.MODELS.count(model), 1)
        self.assertIs(nodes.SeedanceLLMAPI.VALIDATE_INPUTS(max_tokens=65536), True)
        with self.assertRaises(SeedanceAPIError):
            llm.payload(dict(prompt="Hi", max_tokens=32769))
        for vision in (False, True):
            data = llm.payload(dict(model=model, prompt="Mug", image1=self.image if vision else None,
                                    max_tokens=65536, stream=vision, seed=2))
            self.assertEqual(data["model"], model)
            self.assertEqual(data["max_tokens"], 65536)
            self.assertNotIn("seed", data)
            parts = data["messages"][-1]["content"]
            if vision:
                self.assertEqual(parts[-1]["type"], "image_url")
            else:
                self.assertEqual(parts, "Mug")
        for key, limit in [(model, 65537), (llm.MODELS[0], 32769)]:
            with self.assertRaises(SeedanceAPIError):
                llm.payload(dict(model=key, max_tokens=limit, prompt="Hi"))

    def test_workflow_outputs(self):
        for prefix, key, sink, suffixes in [
            ("comfyui-moss-portrait", "ComfyUI_Moss_Portrait", "SaveImage", [""]),
            ("comfyui-wonder-3.5", "ComfyUI_Wonder_3_5", "SaveImage", [""]),
            ("seedance-2.6-lowprice", "Seedance_2_6_LowPrice", "SaveVideo", ["-text", "-image", "-reference"]),
            ("llm-zhenzhen-gm-helium", "Seedance_LLM_API", "PreviewAny", ["-text", "-vision"]),
        ]:
            for suffix in suffixes:
                graph = json.loads((ROOT / "examples" / (prefix + suffix + ".json")).read_bytes())
                by_type = {n["type"]: n for n in graph["nodes"]}
                self.assertEqual(by_type["Seedance_Config"]["widgets_values"], ["https://api.seedance.nz", ""])
                self.assertTrue(any(link[1:5] == [by_type[key]["id"], 0, by_type[sink]["id"], 0]
                                    for link in graph["links"]))
                if suffix == "-reference":
                    self.assertEqual({i["name"] for i in by_type[key]["inputs"] if i["link"]},
                                     {"api_config", "image1", "video1", "audio1"})
