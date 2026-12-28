import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import Image
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from ComfyUI_Seedance import NODE_CLASS_MAPPINGS, concurrent_nodes, nodes
from ComfyUI_Seedance.core import seedream55
from ComfyUI_Seedance.core.client import SeedanceAPIError

KEYS = ("Zhenzhen_Image_NB_3", "Zhenzhen_Image_NB_3_Lowprice")


class NB3BackgroundTests(unittest.TestCase):
    def test_contract_and_widget_order(self):
        for key in KEYS:
            cls = NODE_CLASS_MAPPINGS[key]
            submit = NODE_CLASS_MAPPINGS[f"SeedanceConcurrent_{key}_Submit"]
            spec = cls.INPUT_TYPES()
            self.assertEqual(submit.INPUT_TYPES(), spec)
            self.assertEqual(list(spec["optional"])[-3:], ["skip_error", "seed", "background"])
            self.assertEqual(spec["optional"]["background"][0], ["opaque", "transparent"])
            self.assertEqual(spec["optional"]["background"][1]["default"], "opaque")
            self.assertEqual(cls.RETURN_NAMES, ("image", "image_url", "task_id", "response", "mask", "local_path"))
            self.assertIn("8K", spec["required"]["resolution"][0])
            legacy = cls._request(dict(prompt="mug"), True)
            self.assertEqual(legacy, cls._request(dict(prompt="mug", background="opaque"), True))
            self.assertNotIn("background", legacy[0])
            self.assertIsInstance(cls.VALIDATE_INPUTS(prompt="mug", background="auto", strict=True), str)
            with self.assertRaisesRegex(SeedanceAPIError, "background"):
                submit().submit(prompt="mug", background="bad")
            body, _ = cls._request(dict(prompt="mug", resolution="8k", background="transparent",
                                        output_format="png", seed=123, metadata={"background": "auto"}), True)
            self.assertEqual(body, dict(model=cls.MODEL, prompt="mug", resolution="8K",
                                        aspect_ratio=cls.RATIOS[0], background="transparent"))

    def test_transparent_reference_and_concurrent_rgba(self):
        source = Image.new("RGBA", (3, 1))
        source.putdata([(20, 40, 60, a) for a in (0, 127, 255)])
        buf = io.BytesIO()
        source.save(buf, format="PNG")
        png = buf.getvalue()
        final = {"data": {"status": "SUCCESS", "result_url": "https://example.test/mug.png"}}
        ref = "https://example.test/ref.png"
        for key in KEYS:
            with TemporaryDirectory() as tmp, \
                 patch.object(seedream55, "output_target", return_value=(Path(tmp), Path(tmp) / "out")), \
                 patch.object(seedream55, "_download_and_decode_image",
                              side_effect=lambda url, decode, *_: decode(png)) as download, \
                 patch.object(nodes, "get_config", return_value={}), \
                 patch.object(nodes, "upload_media", return_value=ref), \
                 patch.object(nodes, "submit_image_task", return_value="mock") as submit, \
                 patch.object(nodes, "poll_image_task", return_value=final):
                wrapper = NODE_CLASS_MAPPINGS[f"SeedanceConcurrent_{key}_Submit"]
                handle, = wrapper().submit(prompt="mug", image1=torch.zeros((1, 8, 8, 3)),
                                           background="transparent", seed=5)
                result = handle.future.result(timeout=10)
                collected = concurrent_nodes.SeedanceConcurrentImageAwait().wait_all(future_1=handle)
                image, _, _, _, mask, path = result["result"]
                self.assertEqual(tuple(image.shape), (1, 1, 3, 4))
                self.assertTrue(torch.equal(collected[0], image))
                self.assertTrue(torch.allclose(mask, torch.tensor([[[1., 128/255, 0.]]])))
                self.assertEqual(Path(path).read_bytes(), png)
                self.assertEqual(result["ui"]["images"][0]["filename"], Path(path).name)
                self.assertEqual(submit.call_args.args[0]["images"], [ref])
                self.assertEqual(submit.call_args.args[0]["background"], "transparent")
                self.assertNotIn("seed", submit.call_args.args[0])
                download.assert_called_once()

    def test_reject_missing_transparency_and_preserve_skip_error(self):
        for key in KEYS:
            cls = NODE_CLASS_MAPPINGS[key]
            for channels in (3, 4):
                original = (torch.ones(1, 2, 2, channels), torch.zeros(1, 2, 2), "unused", {})
                with patch.object(nodes, "get_config", return_value={}), \
                     patch.object(nodes, "submit_image_task", return_value="mock"), \
                     patch.object(nodes, "poll_image_task", return_value={"data": {"result_url": "https://example.test/a"}}), \
                     patch.object(seedream55, "download_original", return_value=original):
                    with self.assertRaisesRegex(SeedanceAPIError, "no transparent pixels"):
                        cls().execute(prompt="mug", background="transparent")
                    result = cls().execute(prompt="mug", background="transparent", skip_error=True)["result"]
                    self.assertEqual(len(result), 6)
                    self.assertEqual(result[4].shape, result[0].shape[:3])
                    self.assertEqual(result[5], "")

    def test_examples_save_primary_rgba(self):
        for key in KEYS:
            cls = NODE_CLASS_MAPPINGS[key]
            file = ROOT / "examples" / (cls.MODEL + "透明背景.json")
            graph = json.loads(file.read_text(encoding="utf-8"))
            config, generator, save = graph["nodes"]
            self.assertEqual(config["widgets_values"], ["https://api.seedance.nz", ""])
            self.assertEqual(generator["type"], key)
            self.assertEqual(generator["widgets_values"][1:], ["1:1", "1K", False, 0, "fixed", "transparent"])
            self.assertEqual([p["name"] for p in generator["outputs"]], list(cls.RETURN_NAMES))
            self.assertEqual(save["type"], "SaveImage")
            self.assertEqual(graph["links"][-1][1:], [generator["id"], 0, save["id"], 0, "IMAGE"])
