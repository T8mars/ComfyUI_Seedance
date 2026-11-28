"""Backend registration, H3 request boundaries, prepared media and workflow checks."""

import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from ComfyUI_Seedance import NODE_CLASS_MAPPINGS, nodes
from ComfyUI_Seedance.core import h3_multiref as contract
from ComfyUI_Seedance.core.client import SeedanceAPIError


NAMES = {"turbo": "Turbo_1MP", "ref": "Ref_768p", "wuxia": "Wuxia_1440p"}
IMAGE = torch.full((1, 5, 7, 3), 0.5)
AUDIO = {"waveform": torch.ones(1, 1, 384), "sample_rate": 24000}


class H3MultiReferenceTests(unittest.TestCase):
    def test_schema_base_and_submit(self):
        for kind, suffix in NAMES.items():
            name = "Minimax_H3_ComfyUI_" + suffix
            profile = contract.PROFILES[kind]
            for key in (name, "SeedanceConcurrent_" + name + "_Submit"):
                cls = NODE_CLASS_MAPPINGS[key]
                schema = cls.INPUT_TYPES()
                req, optional = schema["required"], schema["optional"]
                fields = req | optional
                self.assertEqual(req["resolution"], (list(profile.resolutions), {"default": "768p"}))
                self.assertEqual("image1" in req, kind == "wuxia")
                self.assertEqual("wuxia" in req, kind == "wuxia")
                self.assertEqual(sum(k.startswith("image") for k in fields), profile.images)
                self.assertEqual(sum(k.startswith("audio") for k in fields), 3)
                self.assertFalse(any(k.startswith("video") for k in fields))
                self.assertTrue(optional["seed"][1]["control_after_generate"])
                self.assertFalse(optional["skip_error"][1]["default"])

    def test_resolution_ratio_seconds_and_wuxia(self):
        for kind, profile in contract.PROFILES.items():
            values = {"prompt": "A blue toy turns.", **({"image1": IMAGE} if kind == "wuxia" else {})}
            for size in profile.resolutions:
                body, _, _ = contract.plan(kind, {**values, "seconds": "15", "resolution": size,
                                                   "ratio": "2:3", "seed": 71}, strict=True)
                self.assertEqual(body["seconds"], "15")
                self.assertEqual(body["model"], profile.model)
                self.assertEqual(body["metadata"], {"ratio": "2:3", "resolution": size,
                                                   **({"wuxia": False} if kind == "wuxia" else {})})
            for extra in ({"seconds": "2"}, {"seconds": 5}, {"seconds": "16"}, {"ratio": "21:9"},
                          {"resolution": "2160p"}, {"video_url": ["https://example.test/clip.mp4"]},
                          {"video1": object()}, {"prompt": ""}):
                with self.subTest(kind=kind, extra=tuple(extra)), self.assertRaises(SeedanceAPIError):
                    contract.plan(kind, {**values, **extra}, strict=True)
        for kind, unsupported in (("turbo", "480p"), ("ref", "1440p"), ("wuxia", "736p")):
            with self.assertRaises(SeedanceAPIError):
                contract.plan(kind, {"prompt": "A test.", "image1": IMAGE, "resolution": unsupported}, strict=True)
        with self.assertRaisesRegex(SeedanceAPIError, "boolean"):
            contract.plan("wuxia", {"prompt": "A test.", "image1": IMAGE, "wuxia": "true"}, strict=True)

    def test_slots_tags_and_image_requirement(self):
        for kind, p in contract.PROFILES.items():
            refs = {f"image{i}": IMAGE for i in reversed(range(1, p.images + 1))}
            refs.update({f"audio{i}": AUDIO for i in (3, 1, 2)})
            prompt = f"<Picture {p.images}> moves to <Audio 3>."
            _, images, audio = contract.plan(kind, {**refs, "prompt": prompt}, strict=True)
            self.assertEqual([index for index, _ in images], list(range(1, p.images + 1)))
            self.assertEqual([index for index, _ in audio], [1, 2, 3])
            for more in ({f"image{p.images + 1}": IMAGE}, {"audio4": AUDIO},
                         {"prompt": "<Audio 4>"}, {"prompt": "<Picture 0>"}):
                with self.assertRaises(SeedanceAPIError):
                    contract.plan(kind, {"prompt": prompt, **refs, **more}, strict=True)
        self.assertEqual(contract.plan("ref", {"prompt": "Test"}, strict=True)[1:], ([], []))
        self.assertEqual(contract.plan("turbo", {"prompt": "<Audio 1>", "audio1": AUDIO}, strict=True)[1], [])
        with self.assertRaisesRegex(SeedanceAPIError, "at least one"):
            contract.plan("wuxia", {"prompt": "A test."}, strict=True)

    def test_invalid_media_fails_before_api_and_10mib_guards(self):
        self.assertEqual(contract.MAX_FILE_BYTES, 10485760)
        with patch.object(nodes, "upload_media") as upload, patch.object(nodes, "submit_legacy_video_task") as submit:
            with self.assertRaises(SeedanceAPIError):
                nodes.MinimaxH3Turbo1MP().execute(prompt="A test", image1=IMAGE, image2=IMAGE.repeat(2, 1, 1, 1))
            with patch.object(contract, "MAX_FILE_BYTES", 32):
                for inputs in ({"image1": IMAGE}, {"audio1": AUDIO}):
                    with self.assertRaises(SeedanceAPIError):
                        nodes.MinimaxH3Ref768p().execute(prompt="A test", **inputs)
            upload.assert_not_called()
            submit.assert_not_called()

    def test_reference_payloads_go_to_documented_locations(self):
        image_url, audio_url, video_url = ("https://example.test/" + v for v in ("one.png", "one.wav", "out.mp4"))
        result = {"data": {"status": "SUCCESS", "result_url": video_url}}
        with patch.object(nodes, "get_config", return_value={}), \
                patch.object(nodes, "upload_media", side_effect=[image_url, audio_url]) as upload, \
                patch.object(nodes, "submit_legacy_video_task", return_value="mock") as submit, \
                patch.object(nodes, "poll_legacy_video_task", return_value=result), \
                patch.object(nodes, "download_video", return_value="out.mp4"):
            got = nodes.MinimaxH3Wuxia1440p().execute(
                prompt="<Picture 1> moves to <Audio 1>.", wuxia=True, resolution="1440p",
                image1=IMAGE, audio1=AUDIO, seed=5)
        self.assertEqual([call.args[1:3] for call in upload.call_args_list],
                         [("image1.png", "image/png"), ("audio1.wav", "audio/wav")])
        self.assertEqual(submit.call_args.args[0], {
            "model": "minimax-h3-comfyui-wuxia-1440p", "seconds": "5",
            "prompt": "<Picture 1> moves to <Audio 1>.", "images": [image_url],
            "metadata": {"ratio": "16:9", "resolution": "1440p", "audio_urls": [audio_url], "wuxia": True},
        })
        self.assertEqual(got["result"][:3], ("out.mp4", video_url, "mock"))

    def test_examples_links_and_blank_keys(self):
        for kind, group in {"turbo": (("", True, True), ("-text", False, False)),
                            "ref": (("", False, False), ("-mixed", True, True)),
                            "wuxia": (("", True, False),)}.items():
            for suffix, image, audio in group:
                filename = contract.PROFILES[kind].model + suffix + ".json"
                doc = json.loads((ROOT / "examples" / filename).read_text(encoding="utf-8"))
                table = {node["id"]: node for node in doc["nodes"]}
                self.assertEqual(table[1]["widgets_values"], ["https://api.seedance.nz", ""])
                self.assertEqual(table[2]["type"], "Minimax_H3_ComfyUI_" + NAMES[kind])
                for field, expected in (("image1", image), ("audio1", audio), ("api_config", True)):
                    self.assertEqual(next(n["link"] for n in table[2]["inputs"] if n["name"] == field) is not None,
                                     expected, filename)
                for link, src, out, dest, slot, type_ in doc["links"]:
                    output, input_ = table[src]["outputs"][out], table[dest]["inputs"][slot]
                    self.assertEqual(output["type"], type_)
                    self.assertEqual(input_["type"], type_)
                    self.assertIn(link, output["links"])
                    self.assertEqual(input_["link"], link)
