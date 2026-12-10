"""Lowprice layer node: independent registration, correct model, and no native seed."""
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
from ComfyUI_Seedance import NODE_CLASS_MAPPINGS, nodes
from ComfyUI_Seedance.core import dec09_models as spec, seedream55

KEY = "Zhenzhen_Image_NB_3_Layer_Decomposition_Lowprice"
ORIGINAL = "Zhenzhen_Image_NB_3_Layer_Decomposition"


class NB3LayersLowprice(unittest.TestCase):
    def test_independent_registration_and_seed_controls(self):
        cls = NODE_CLASS_MAPPINGS[KEY]
        original = NODE_CLASS_MAPPINGS[ORIGINAL]
        self.assertIsNot(cls, original)
        self.assertEqual(cls.RETURN_TYPES, original.RETURN_TYPES)
        self.assertEqual(cls.OUTPUT_IS_LIST[:2], (True, True))
        self.assertTrue(cls.SEEDANCE_CACHE_ONLY_SEED)
        self.assertFalse(original.SEEDANCE_CACHE_ONLY_SEED)
        seed = cls.INPUT_TYPES()["required"]["seed"][1]
        self.assertEqual(seed["default"], 0)
        self.assertTrue(seed["control_after_generate"])
        self.assertNotIn("SeedanceConcurrent_" + KEY + "_Submit", NODE_CLASS_MAPPINGS)

    def test_exact_request_and_limits(self):
        cls = NODE_CLASS_MAPPINGS[KEY]
        for seed in (0, 37):
            body = cls._layers_request(dict(seed=seed, resolution="4K", num_layers=6, aspect_ratio="16:9", prompt="Clean edges"))
            self.assertEqual(body, {"model": spec.LAYERS_LOWPRICE, "prompt": "Clean edges",
                                    "metadata": {"resolution": "4K", "num_layers": 6, "aspect_ratio": "16:9"}})
        described = cls._layers_request({"layer_descriptions": "paper\nsun\ntext"})
        self.assertEqual(described["metadata"], {"resolution": "2K", "aspect_ratio": "auto",
                                                 "layers": ["paper", "sun", "text"]})
        self.assertEqual(spec.layers_request({"seed": 37})["seed"], 37)
        for inputs in ({"num_layers": 2}, {"num_layers": 7}, {"resolution": "8K"},
                       {"aspect_ratio": "2.39:1"}, {"prompt": "p"*10001},
                       {"layer_descriptions": "bg\nfg"}, {"layer_descriptions": "bg\n"+"a"*501+"\ntext"}):
            with self.subTest(inputs=inputs):
                self.assertIsInstance(cls.VALIDATE_INPUTS(**inputs), str)

    def test_uses_https_source_and_saves_ordered_original_pngs(self):
        urls = [f"https://example.test/{i}.png" for i in range(3)]
        encoded = []
        for i in range(3):
            img = Image.new("RGBA", (8, 8), (220, 120, 0, 255 if i == 0 else 90 * i))
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            encoded.append(buf.getvalue())
        response = {"data":{"content":{"image_urls":urls}}}
        cls = NODE_CLASS_MAPPINGS[KEY]
        with TemporaryDirectory() as folder, patch.dict("os.environ",{"SEEDANCE_OUTPUT_DIR":folder}), \
                patch.object(nodes,"get_config",return_value={}), \
                patch.object(nodes,"upload_media",return_value="https://example.test/source.png") as upload, \
                patch.object(nodes,"submit_image_task",return_value="fixture") as submit, \
                patch.object(nodes,"poll_image_task",return_value=response), \
                patch.object(seedream55,"_download_and_decode_image",side_effect=lambda url,fn,*_:fn(encoded[urls.index(url)])):
            result = cls().execute(image=torch.zeros((1,8,8,3)), seed=245, num_layers=3)["result"]
            self.assertEqual(upload.call_count, 1)
            self.assertEqual(submit.call_args.args[0], {
                "model":spec.LAYERS_LOWPRICE, "images":["https://example.test/source.png"],
                "metadata":{"resolution":"2K","aspect_ratio":"auto","num_layers":3}})
            self.assertEqual(result[3], 3)
            self.assertEqual([Path(p).read_bytes() for p in json.loads(result[6])], encoded)
            self.assertEqual(float(result[1][0].max()), 0.0)
            self.assertGreater(float(result[1][1].min()), 0.0)
            upload.return_value = "http://example.test/source.png"
            from ComfyUI_Seedance.core.client import SeedanceAPIError
            with self.assertRaisesRegex(SeedanceAPIError, "HTTPS"):
                cls().execute(image=torch.zeros((1,8,8,3)), seed=245, num_layers=3)
            self.assertEqual(submit.call_count, 1)

    def test_workflow_has_blank_key_and_alpha_save(self):
        graph = json.loads((ROOT/"examples"/(spec.LAYERS_LOWPRICE + ".json")).read_text(encoding="utf-8"))
        by_type = {n["type"]:n for n in graph["nodes"]}
        self.assertEqual(by_type["Seedance_Config"]["widgets_values"], ["https://api.seedance.nz",""])
        split = by_type[KEY]["id"]
        join = by_type["JoinImageWithAlpha"]["id"]
        saver = by_type["SaveImage"]["id"]
        self.assertIn((split,0,join,0,"IMAGE"),{tuple(x[1:]) for x in graph["links"]})
        self.assertIn((split,1,join,1,"MASK"),{tuple(x[1:]) for x in graph["links"]})
        self.assertIn((join,0,saver,0,"IMAGE"),{tuple(x[1:]) for x in graph["links"]})
