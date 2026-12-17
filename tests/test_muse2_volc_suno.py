"""Local contract, transport and compatibility checks for Muse 2, Volc and Suno."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from ComfyUI_Seedance import nodes, NODE_CLASS_MAPPINGS as registry
from ComfyUI_Seedance.core import client, ltx_flux31, preview_models

URL = "https://example.test/asset"
CONFIG = {"base_url": "https://api.seedance.nz", "api_key": "sk-test"}
PIC = torch.zeros((1, 4, 6, 3))


class MuseTwoAndVolc(unittest.TestCase):
    def test_serial_and_concurrent_preflight(self):
        for key, args in (("Muse_Image_2", {"prompt": " "}),
                          ("Muse_Video_2", {"prompt": "test", "generation_type": "reference"}),
                          ("Volc_Subtitle_Erase", {})):
            cls = registry[key]
            wrapper = registry["SeedanceConcurrent_" + key + "_Submit"]
            self.assertFalse(hasattr(wrapper, "VALIDATE_INPUTS"))
            self.assertEqual(wrapper.INPUT_TYPES(), cls.INPUT_TYPES())
            self.assertTrue(cls.SEEDANCE_CACHE_ONLY_SEED)
            with patch.object(nodes, "upload_media") as upload:
                with self.assertRaises((RuntimeError, ValueError)):
                    wrapper().submit(**args)
                upload.assert_not_called()

    def test_muse_order_and_cap_before_upload(self):
        refs = {"image" + str(i): PIC for i in range(10, 0, -1)}
        for cls, family in ((nodes.MuseImage2, "image"), (nodes.MuseVideo2, "legacy_video")):
            self.assertIs(cls.VALIDATE_INPUTS(prompt="x", strict=True, **refs), True)
            self.assertIsNot(cls.VALIDATE_INPUTS(prompt="x", image11=PIC, strict=True, **refs), True)
            with patch.object(nodes, "upload_media", side_effect=lambda data, name, *a, **k: URL + name), \
                    patch.object(nodes, "submit_" + family + "_task", return_value="source") as post, \
                    patch.object(nodes, "poll_" + family + "_task", return_value={"data": {"result_url": URL}}), \
                    patch.object(nodes, "download_" + ("image" if family == "image" else "video"), return_value=PIC):
                cls().execute(prompt="x", size="21:9", api_config=CONFIG, seed=11, **refs)
            payload = post.call_args.args[0]
            self.assertEqual(payload["images"], [URL + f"reference_{i}.png" for i in range(1, 11)])
            self.assertEqual(payload["size"], "21:9")
            self.assertNotIn("seed", payload)
            self.assertEqual(post.call_count, 1)
            self.assertEqual(payload["n"], 1)

    def test_muse_total_size_and_batch(self):
        for cls in (nodes.MuseImage2, nodes.MuseVideo2):
            with patch.object(nodes, "upload_media") as upload, \
                    patch.object(preview_models, "image_to_png_bytes", return_value=b"X" * (11 * 1024 * 512 + 1)):
                with self.assertRaisesRegex(client.SeedanceAPIError, "11 MiB"):
                    cls().execute(prompt="x", image1=PIC, image2=PIC, api_config=CONFIG)
                with self.assertRaisesRegex(client.SeedanceAPIError, "batch"):
                    cls().execute(prompt="x", image1=PIC.repeat(2, 1, 1, 1), api_config=CONFIG)
                upload.assert_not_called()

    def test_muse_image_resolution_and_text(self):
        for resolution in ("1K", "2K", "4MP"):
            self.assertEqual(nodes.MuseImage2.build_payload({"prompt": " x ", "resolution": resolution}, []),
                             {"model": "zhenzhen-image-muse2", "n": 1, "prompt": "x", "size": "auto",
                              "resolution": resolution})
        for bad in ({"prompt": ""}, {"prompt": "x", "size": "512x512"}, {"prompt": "x", "resolution": "4K"}):
            with self.assertRaises(client.SeedanceAPIError):
                nodes.MuseImage2.build_payload(bad, [])

    def test_muse_video_modes(self):
        body, media = nodes.MuseVideo2.prepare({"prompt": "x"})
        self.assertEqual(body, {"model": "zhenzhen-video-muse2", "duration": 10, "resolution": "720p",
                                "audio": True, "size": "auto", "n": 1, "generation_type": "auto", "prompt": "x"})
        self.assertFalse(media)
        for mode in ("frame", "reference", "auto"):
            for duration in (4, 30):
                body, media = nodes.MuseVideo2.prepare(dict(prompt="x", image1=PIC, generation_type=mode, duration=duration))
                self.assertEqual(body["generation_type"], mode)
                self.assertEqual(body["duration"], duration)
                self.assertEqual(len(media), 1)
        for bad in ({"generation_type": "frame"}, {"generation_type": "frame", "image1": PIC, "image2": PIC},
                    {"generation_type": "reference"}, {"generation_type": "bad"}, {"duration": 3},
                    {"duration": 31}, {"duration": 4.5}):
            with self.assertRaises(client.SeedanceAPIError):
                nodes.MuseVideo2.prepare(dict(prompt="x", **bad))

    def test_volc_mode_and_scalar_video_url(self):
        for mode in ("standard", "high_precision"):
            with patch.object(ltx_flux31, "video_to_bytes", return_value=(b"dummy", "webm")), \
                    patch.object(nodes, "upload_media", return_value=URL), \
                    patch.object(nodes, "submit_legacy_video_task", return_value="job") as post, \
                    patch.object(nodes, "poll_legacy_video_task", return_value={"data": {"content": {"video_url": URL}}}), \
                    patch.object(nodes, "download_video", return_value="output"):
                result = nodes.VolcSubtitleErase().execute(video1="input", api_config=CONFIG, mode=mode,
                                                          erase_type="text", encode_mode="quality", seed=42)
                self.assertEqual(result["result"][:3], ("output", URL, "job"))
                meta = {"mode": mode, "video_url": URL}
                if mode == "high_precision":
                    meta.update(erase_type="text", encode_mode="quality")
                self.assertEqual(post.call_args.args[0], {"model": "volc-subtitle-erase", "metadata": meta})

    def test_volc_rejects_invalid_input_locally(self):
        for bad in ({"mode": "invalid"}, {"mode": "high_precision", "encode_mode": "x"}, {"video2": "extra"}):
            self.assertIsNot(nodes.VolcSubtitleErase.VALIDATE_INPUTS(video1="source", strict=True, **bad), True)
        with patch.object(ltx_flux31, "VOLC_MAX_BYTES", 5), patch.object(nodes, "upload_media") as upload:
            for data, ext in ((b"123456", "mp4"), (b"123", "avi")):
                with patch.object(ltx_flux31, "video_to_bytes", return_value=(data, ext)):
                    with self.assertRaises(client.SeedanceAPIError):
                        nodes.VolcSubtitleErase().execute(video1="input", api_config=CONFIG)
            upload.assert_not_called()


class SunoDownload(unittest.TestCase):
    def test_wild_and_download_are_disjoint(self):
        obj = nodes.SunoMusic()
        for formats in nodes.SUNO_DOWNLOAD_FORMATS:
            args = dict(task_id="source", formats=formats, audio_index=2, version="v6.1-wild", prompt="test")
            self.assertEqual(obj._build_payload("suno-download", [], **args), {
                "model": "suno", "task_id": "source", "audio_index": 2, "formats": formats.split("+")})
            payload = obj._build_payload("suno-generation", [], **args)
            self.assertEqual(payload["version"], "v6.1-wild")
            self.assertNotIn("formats", payload)
            self.assertNotIn("task_id", payload)
        for bad in ({"task_id": ""}, {"task_id": "source", "formats": "flac"}):
            with self.assertRaises(client.SeedanceAPIError):
                obj._build_payload("suno-download", [], **bad)

    def test_files_original_formats_and_order(self):
        formats = ["mp3", "m4a", "wav"]
        files = [{"format": f, "url": URL + "?f=" + f} for f in formats]
        args = {k: v[1]["default"] for k, v in nodes.SunoMusic.INPUT_TYPES()["required"].items()}
        args.update(operation="suno-download", task_id="source", audio_index=2, formats="+".join(formats))
        final = {"data": {"result": {"files": files[::-1], "wavUrl": URL + "/alias.wav"}}}
        with patch.object(nodes, "submit_music_action", return_value=("new", {})) as submit, \
                patch.object(nodes, "poll_music_task", return_value=final) as poll, \
                patch.object(nodes, "download_audio", side_effect=lambda url, output_format, **kw:
                             (output_format, "/local." + output_format)) as download:
            result = nodes.SunoMusic().execute(**args, seed=12, api_config=CONFIG)["result"]
        self.assertEqual(submit.call_count, 1)
        self.assertEqual(submit.call_args.args[:2], ("download", {"model": "suno", "task_id": "source",
                                                                 "audio_index": 2, "formats": formats}))
        self.assertEqual(poll.call_args.args[0], "new")
        self.assertEqual(poll.call_args.args[1]["poll_interval"], 2)
        self.assertEqual(poll.call_args.args[1]["max_poll_time"], 60)
        self.assertEqual(result[:2], ("mp3", "m4a"))
        self.assertEqual(result[8], "new")
        self.assertEqual(download.call_count, 3)
        self.assertEqual(json.loads(result[7]), ["/local." + f for f in formats])
        self.assertEqual(json.loads(result[5]), [f["url"] for f in files])
        self.assertEqual(client._guess_audio_extension(URL, "", "m4a"), "m4a")
        with self.assertRaisesRegex(client.SeedanceAPIError, "wav"):
            client.suno_download_artifacts({"files": files[:-1]}, formats)

    def test_linked_workflow_uses_source_task_not_url(self):
        graph = json.loads((ROOT / "examples/suno-download-linked.json").read_bytes())
        gen, export = [n for n in graph["nodes"] if n["type"] == "Suno_Music"]
        link_id = next(i["link"] for i in export["inputs"] if i["name"] == "task_id")
        link = next(l for l in graph["links"] if l[0] == link_id)
        self.assertEqual((link[1], link[2], link[3]), (gen["id"], 8, export["id"]))
        self.assertEqual(gen["widgets_values"][2], "v6.1-wild")
        self.assertEqual(export["widgets_values"][-1], "mp3+m4a+wav")
