import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from ComfyUI_Seedance import concurrent_nodes, nodes
from ComfyUI_Seedance.core.client import SeedanceAPIError

KEY = "Zhenzhen_Image_NB_3"
CLS = nodes.ZhenzhenImageNB3
PIXELS = torch.zeros((1, 8, 8, 3))


class NanoBanana3Tests(unittest.TestCase):
    def test_registration_and_controls(self):
        self.assertIs(nodes.NODE_CLASS_MAPPINGS[KEY], CLS)
        self.assertIs(nodes.NODE_CLASS_MAPPINGS["Zhenzhen_Image_NB_2_1"], nodes.ZhenzhenImageNB21)
        spec = CLS.INPUT_TYPES()
        self.assertEqual(list(spec["required"]), ["prompt", "aspect_ratio", "resolution"])
        self.assertEqual(spec["required"]["resolution"][0], ["1K", "2K", "4K", "8K"])
        self.assertEqual(len(spec["required"]["aspect_ratio"][0]), 14)
        self.assertEqual(list(spec["optional"]), [f"image{i}" for i in range(1, 15)] + [
            "api_config", "skip_error", "seed", "background"])
        self.assertTrue(spec["optional"]["seed"][1]["control_after_generate"])
        self.assertTrue(CLS.SEEDANCE_CACHE_ONLY_SEED)
        wrapper = concurrent_nodes.CONCURRENT_NODE_CLASS_MAPPINGS[f"SeedanceConcurrent_{KEY}_Submit"]
        self.assertEqual(wrapper.INPUT_TYPES(), spec)
        self.assertFalse(hasattr(wrapper, "VALIDATE_INPUTS"))

    def test_contract_defaults_and_allowlist(self):
        self.assertEqual(
            CLS._request(dict(prompt="  x ", seed=5, n=4, negative_prompt="x", output_format="png",
                              background="opaque", metadata={"resolution": "8K"}), True),
            (dict(model=CLS.MODEL, prompt="x", resolution="1K", aspect_ratio="1:1"), []))
        for ratio in CLS.RATIOS:
            for resolution in ("1k", "2K", "4K", "8k"):
                body, _ = CLS._request(dict(prompt="x", aspect_ratio=ratio, resolution=resolution), True)
                self.assertEqual((body["aspect_ratio"], body["resolution"]), (ratio, resolution.upper()))

    def test_validation_boundaries(self):
        self.assertIs(CLS.VALIDATE_INPUTS(), True)
        self.assertIs(CLS.VALIDATE_INPUTS(prompt="x" * 10000, strict=True), True)
        for opts in ({"prompt": ""}, {"prompt": " "}, {"prompt": "x"*10001},
                     {"aspect_ratio": "auto"}, {"aspect_ratio": "1024x1024"},
                     {"resolution": "0.5K"}, {"image15": PIXELS}):
            self.assertIsInstance(CLS.VALIDATE_INPUTS(strict=True, **{"prompt": "x", **opts}), str)

    def test_fourteen_references_encoded_before_upload_and_submitted_in_slot_order(self):
        final = {"data": {"status": "SUCCESS", "result_url": "https://cdn.example.org/result"}}
        urls = [f"https://cdn.example.org/{i}.png" for i in range(1, 15)]
        with patch.object(nodes, "get_config", return_value={}), \
             patch.object(nodes, "upload_media", side_effect=urls) as upload, \
             patch.object(nodes, "submit_image_task", return_value="fixture-task") as submit, \
             patch.object(nodes, "poll_image_task", return_value=final) as poll, \
             patch.object(nodes, "download_image", return_value=PIXELS) as download:
            result = CLS().execute(prompt="Merge", seed=93, **{f"image{i}": PIXELS for i in reversed(range(1, 15))})
        self.assertEqual([call.args[1] for call in upload.call_args_list],
                         [f"nb3_reference_{i}.png" for i in range(1, 15)])
        self.assertEqual(submit.call_args.args[0],
                         dict(model=CLS.MODEL, prompt="Merge", resolution="1K", aspect_ratio="1:1", images=urls))
        self.assertEqual(poll.call_args.args[0], "fixture-task")
        self.assertEqual(download.call_args.args[0], final["data"]["result_url"])
        self.assertIs(result["result"][0], PIXELS)
        self.assertEqual(len(result["result"]), 6)

    def test_bad_late_image_or_non_https_upload_never_creates_task(self):
        with patch.object(nodes, "get_config", return_value={}), \
             patch.object(nodes, "upload_media", return_value="http://cdn.example.org/img") as upload, \
             patch.object(nodes, "submit_image_task") as submit:
            with self.assertRaisesRegex(SeedanceAPIError, "image14"):
                CLS().execute(prompt="Merge", image1=PIXELS, image14=PIXELS.repeat(2, 1, 1, 1))
            upload.assert_not_called()
            with self.assertRaisesRegex(SeedanceAPIError, "HTTPS"):
                CLS().execute(prompt="Merge", image1=PIXELS)
            submit.assert_not_called()

    def test_skip_error_returns_all_outputs(self):
        with self.assertRaises(SeedanceAPIError):
            CLS().execute(prompt="")
        result = CLS().execute(prompt="", skip_error=True)["result"]
        self.assertEqual(len(result), 6)
        self.assertEqual(tuple(result[4].shape), (1, 512, 512))
        self.assertEqual(result[5], "")
        self.assertEqual(tuple(result[0].shape), (1, 512, 512, 3))
        self.assertEqual(result[1:3], ("", ""))

    def test_workflows(self):
        for suffix, count in (("文生图", 0), ("图像编辑", 2)):
            data = json.loads((ROOT / "examples" / f"zhenzhen-image-nb-3{suffix}.json").read_text(encoding="utf-8"))
            by_id = {n["id"]: n for n in data["nodes"]}
            gen = next(n for n in by_id.values() if n["type"] == KEY)
            self.assertEqual(by_id[1]["widgets_values"], ["https://api.seedance.nz", ""])
            self.assertEqual(gen["widgets_values"][-5:], ["1K", False, 0, "fixed", "opaque"])
            self.assertEqual([s["name"] for s in gen["inputs"]], [f"image{i}" for i in range(1, 15)] + ["api_config"])
            self.assertEqual(len([s for s in gen["inputs"][:14] if s["link"] is not None]), count)
            for edge, origin, out, target, inp, media in data["links"]:
                self.assertIn(edge, by_id[origin]["outputs"][out]["links"])
                self.assertEqual(by_id[target]["inputs"][inp]["link"], edge)
                self.assertEqual(by_id[target]["inputs"][inp]["type"], media)
            self.assertEqual(sum(n["type"] == "SaveImage" for n in by_id.values()), 1)
