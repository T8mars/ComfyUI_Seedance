"""Offline acceptance for the December 6 Seedance media contracts."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
import ComfyUI_Seedance as plugin
from ComfyUI_Seedance import nodes
from ComfyUI_Seedance.core import client, dec06_models as m, llm


class December6Tests(unittest.TestCase):
    def test_recraft_and_flux_distinct_image_contracts(self):
        recraft, refs = m.image_request(m.RECRAFT, {"prompt": "cup", "seed": 7}, True)
        self.assertEqual(recraft, {"model": m.RECRAFT, "prompt": "cup", "aspect_ratio": "1:1"})
        self.assertFalse(refs)
        flux, refs = m.image_request(m.FLUX, {"prompt": "cup", "seed": 0, "image2": 2, "image1": 1}, True)
        self.assertEqual(flux, {"model": m.FLUX, "prompt": "cup", "seed": 0})
        selected, _ = m.image_request(m.FLUX, {"prompt": "cup", "aspect_ratio": "7:5", "quality": "low",
                                              "resolution": "1.5K", "output_format": "png"}, True)
        self.assertEqual(selected, {"model": m.FLUX, "prompt": "cup", "aspect_ratio": "7:5",
                                    "resolution": "1.5K", "quality": "low", "output_format": "png"})
        self.assertEqual(refs, [(1, 1), (2, 2)])
        for options in ({"prompt": ""}, {"prompt": "x" * 10001}, {"prompt": "a", "resolution": "768sq"},
                        {"prompt": "a", "image11": object()}, {"prompt": "a", "seed": True}):
            with self.subTest(options=options.keys()), self.assertRaises(client.SeedanceAPIError):
                m.image_request(m.FLUX, options, True)

    def test_rmbg_and_kandinsky_size_validation(self):
        image = torch.zeros(1, 256, 320, 3)
        mask, refs = m.image_request(m.RMBG, {"image1": image}, True)
        self.assertEqual(mask, {"model": m.RMBG})
        self.assertTrue(m.encode_images(m.RMBG, refs, mask)[0][1].startswith(b"\x89PNG"))
        body, refs = m.image_request(m.KANDINSKY, {"image1": image, "resolution": "4k"}, True)
        self.assertEqual(body, {"model": m.KANDINSKY, "metadata": {"resolution": "4k"}})
        with patch.object(m, "image_bytes", return_value=b"image"):
            for model, body, invalid in ((m.RMBG, mask, image[:, :128]),
                (m.KANDINSKY, {"metadata": {"resolution": "2k"}}, torch.zeros(1, 1, 2048, 3))):
                with self.assertRaises(client.SeedanceAPIError):
                    m.encode_images(model, [(1, invalid)], body)

    def test_video_mode_switches_validation_and_exact_metadata(self):
        for model in m.PIXVERSE:
            refs = {"image1": object()} if model.endswith("i2v") else {}
            data, _ = m.video_request("pixverse", {"model": model, "prompt": "cup", "seconds": 1,
                                                    "resolution": "360p", "generate_audio": False, **refs}, True)
            expected = {"resolution": "360p", "generate_audio": False}
            if model.endswith("t2v"):
                expected["ratio"] = "16:9"
            self.assertEqual(data["metadata"], expected)
            self.assertEqual(data["seconds"], "1")
        for options in ({"generation_type": "frame", "image2": object()}, {"generation_type": "text", "audio1": object()},
                        {"generation_type": "reference"}, {"seconds": 4}, {"image9": object()}, {"video5": object()},
                        {"audio5": object()}, {"seed": 2147483648}):
            with self.subTest(options=options.keys()), self.assertRaises(client.SeedanceAPIError):
                m.video_request("vivix", {"prompt": "cup", **options}, True)
        data, refs = m.video_request("vivix", {"model": m.VIVIX[-1], "prompt": "cup", "image1": object(),
                             "generation_type": "reference", "pe_mode": "enhanced", "seed": 0}, True)
        self.assertEqual(data["metadata"], {"resolution": "720p", "ratio": "16:9",
                       "peMode": "enhanced", "generation_type": "reference", "seed": 0})
        self.assertEqual(len(refs["image"]), 1)

    def test_flash_video_payload_and_no_extra_fields(self):
        with patch.object(m, "video_to_bytes", return_value=(b"clip", "mov")), \
                patch.object(m, "probe_video", return_value={"width": 1920, "height": 1080, "duration": 60}) as probe:
            body, attachments = m.prepare_video("flash", {"video1": object(), "seed": 17, "prompt": "ignored"})
            self.assertEqual(body, {"model": m.FLASH, "metadata": {}})
            self.assertEqual(attachments, [("video_url", "video1.mov", "video/quicktime", b"clip")])
            probe.return_value["width"] = 2560
            with self.assertRaisesRegex(client.SeedanceAPIError, "2560"):
                m.prepare_video("flash", {"video1": object()})

    def test_mai_fields_repeated_form_and_whisper_unchanged(self):
        audio = {"waveform": torch.zeros(1, 1, 8000), "sample_rate": 8000}
        with patch.object(nodes, "transcribe_audio", return_value=("hello", "{}")) as post, \
                patch.object(nodes, "get_config", return_value={}):
            out = nodes.MAITranscribe25().execute(audio=audio, response_format="verbose_json", timestamps="segment+word",
                                                   language="en", diarize=True, seed=10)
            self.assertEqual(out["result"], ("hello", "{}"))
            self.assertEqual(post.call_args.kwargs["extra_form"], [
                ("language", "en"), ("timestamp_granularities[]", "segment"),
                ("timestamp_granularities[]", "word"), ("diarize", "true")])
            with self.assertRaises(client.SeedanceAPIError):
                nodes.MAITranscribe25().execute(audio=audio, response_format="json", diarize=True)
            self.assertEqual(post.call_count, 1)
        self.assertEqual(nodes.WhisperTranscription.INPUT_TYPES()["required"]["model"][0], ["whisper-1"])

    def test_llm_no_duplicates_and_workflow_links(self):
        self.assertTrue(set(m.CHAT).issubset(llm.MODELS))
        self.assertEqual(len(llm.MODELS), len(set(llm.MODELS)))
        names = [m.RMBG, m.FLASH, m.KANDINSKY, *m.PIXVERSE, *m.VIVIX, m.FLUX,
                 m.FLUX + "-edit", m.RECRAFT, m.MAI, *(x.replace("/", "-") for x in m.CHAT)]
        self.assertEqual(len(names), 18)
        for name in names:
            with self.subTest(name=name):
                graph = json.loads((ROOT / "examples" / (name + ".json")).read_text(encoding="utf-8"))
                mapping = {node["id"]: node for node in graph["nodes"]}
                self.assertEqual(mapping[1]["widgets_values"], ["https://api.seedance.nz", ""])
                for link, source, output, target, slot, kind in graph["links"]:
                    src, dst = mapping[source]["outputs"][output], mapping[target]["inputs"][slot]
                    self.assertIn(link, src["links"])
                    self.assertEqual(dst["link"], link)
                    self.assertEqual(src["type"], kind)
                    self.assertIn(dst["type"], (kind, "*"))

    def test_all_wrappers_preserve_seed_and_strip_validator(self):
        for base in ("ComfyUI_RMBG3_Background_Removal", "ComfyUI_Kandinsky_ImageSR_2", "Flux_3_1_Image",
                     "Recraft_V2", "ComfyUI_FlashVSR_Plus_2K", "Vivix_W1_2_Video", "PixVerse_V6_Max_Video"):
            target = plugin.NODE_CLASS_MAPPINGS[base]
            wrapper = plugin.NODE_CLASS_MAPPINGS[f"SeedanceConcurrent_{base}_Submit"]
            self.assertFalse(hasattr(wrapper, "VALIDATE_INPUTS"))
            schema = target.INPUT_TYPES()
            group = "required" if "seed" in schema["required"] else "optional"
            self.assertTrue(wrapper.INPUT_TYPES()[group]["seed"][1]["control_after_generate"])
