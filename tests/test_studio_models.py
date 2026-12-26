"""Seedance Global Flash, LLM, studio video, image and voice contracts (no network)."""
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import wave

from PIL import Image
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from ComfyUI_Seedance import NODE_CLASS_MAPPINGS as registry, concurrent_nodes, nodes
from ComfyUI_Seedance.core import llm, seedance26, studio_models as s
from ComfyUI_Seedance.core.client import SeedanceAPIError


def audio(seconds=5, rate=24000):
    return {"waveform": torch.zeros(1, 1, seconds * rate), "sample_rate": rate}


class ModelContracts(unittest.TestCase):
    def test_global_flash(self):
        kwargs = dict(model="seedance-2.6-global-flash-t2v", resolution="native1080p",
                      auto_duration=True, prompt="A train")
        body, _ = seedance26.request(kwargs, strict=True)
        self.assertEqual(body["metadata"]["duration"], -1)
        self.assertEqual(body["metadata"]["resolution"], "native1080p")
        self.assertNotIn("seconds", body)
        for bad in ("1080p", "4k", "native4k"):
            with self.assertRaises(SeedanceAPIError):
                seedance26.request(dict(kwargs, resolution=bad), strict=True)
        for model in ("seedance-2.6-flash-t2v", "seedance-2.6-global-flash-t2v"):
            body, _ = seedance26.request(dict(kwargs, model=model, resolution="480p", auto_duration=False),
                                         strict=True)
            self.assertEqual(body["metadata"]["resolution"], "480p")

    def test_llm(self):
        args = dict(prompt="Color?", image1=torch.rand(1, 4, 4, 3))
        with self.assertRaises(SeedanceAPIError):
            llm.payload(dict(args, model="moonshotai/kimi-k3.2-flash"))
        args.update(model="tencent/hy4.1-flash", stream=True, max_tokens=65536)
        req = llm.payload(args)
        self.assertEqual(req["messages"][-1]["content"][1]["type"], "image_url")
        self.assertTrue(req["stream"])
        with self.assertRaises(SeedanceAPIError):
            llm.payload(dict(args, max_tokens=65537))

    def test_wrappers(self):
        expected = set(s.CAPS) | set(s.IMAGE_COUNTS) | {"comfyui-moss-guanlan"}
        found = set()
        for name, cls in registry.items():
            if name.startswith("SeedanceConcurrent_") or getattr(cls, "MODEL", None) not in expected:
                continue
            found.add(cls.MODEL)
            wrapper = registry["SeedanceConcurrent_" + name + "_Submit"]
            self.assertFalse(hasattr(wrapper, "VALIDATE_INPUTS"))
            self.assertEqual(wrapper.INPUT_TYPES(), cls.INPUT_TYPES())
            if cls.MODEL in s.CAPS or cls.MODEL in s.IMAGE_COUNTS:
                if s.required_inputs(cls.MODEL):
                    with self.assertRaises(SeedanceAPIError):
                        concurrent_nodes._preflight_original_inputs(cls, {"prompt": "test"})
        self.assertEqual(found, expected)

    def test_caps(self):
        for model, caps in s.CAPS.items():
            for family, cap in zip(("image", "video", "audio"), caps):
                with self.subTest(model=model, family=family):
                    args = {family + str(i): i for i in range(cap, 0, -1)}
                    _, refs = s.video_plan(model, args)
                    self.assertEqual(refs[family], [(i, i) for i in range(1, cap + 1)])
                    with self.assertRaises(SeedanceAPIError):
                        s.video_plan(model, {family + str(cap + 1): 0})
        self.assertEqual(s.CAPS[s.LOW25], (30, 0, 10))
        self.assertEqual(s.CAPS[s.CONTINUE], (9, 3, 3))

    def test_lowprice(self):
        args = dict(prompt="Boat", seconds=30, ratio="9:16", seed=12, resolution="720p")
        body, media = s.prepare_video(s.LOW25, args)
        self.assertEqual(body, {"model": s.LOW25, "prompt": "Boat", "seconds": "30",
                                "metadata": {"ratio": "9:16", "resolution": "720p"}})
        self.assertFalse(media)
        args.update(image1=torch.zeros(1, 8, 8, 3), audio1=audio(2))
        _, media = s.prepare_video(s.LOW25, args)
        self.assertEqual([m[0] for m in media], ["images", "audio_urls"])

    def test_previous_clip_order(self):
        args = dict(image1=1, prompt="Walk", context_enabled=True, previous_video="last", video1="source")
        with (patch.object(s, "encode_image", return_value=b"test"),
              patch.object(s, "video_part", side_effect=lambda m, src, meta, name: ("video_url", name, "", src))):
            for model, order in ((s.CONTINUE, ["last", "source"]), (s.PERSON, ["source", "last"])):
                body, parts = s.prepare_video(model, args)
                self.assertEqual([item[3] for item in parts[1:]], order)
                self.assertTrue(body["metadata"]["context_enabled"])
                for invalid in (dict(context_enabled=False), dict(previous_video=None)):
                    with self.assertRaises(SeedanceAPIError):
                        s.prepare_video(model, {**args, **invalid})
            with self.assertRaises(SeedanceAPIError):
                s.prepare_video(s.CONTINUE, dict(args, resolution="1MP"))
            with self.assertRaises(SeedanceAPIError):
                s.prepare_video(s.PERSON, dict(args, resolution="2MP", duration_seconds=10))

    def test_slow_submit_does_not_replay_or_change_poll_settings(self):
        from requests.exceptions import ReadTimeout
        from ComfyUI_Seedance.core import client

        config = dict(base_url="https://example.test", api_key="fixture", timeout=60, upload_timeout=180)
        obj = nodes.ComfyUIH3PersonSwap()
        with (patch.object(obj, "prepare", return_value=({"model": s.PERSON}, [])),
              patch.object(nodes, "get_config", return_value=config),
              patch.object(client, "_session") as session):
            post = session.return_value.post
            post.side_effect = ReadTimeout()
            with self.assertRaisesRegex(RuntimeError, "not retried"):
                obj._execute_inner()
            post.assert_called_once()
            self.assertEqual(post.call_args.kwargs["timeout"], (60, 180))
            self.assertEqual(config["timeout"], 60)
            self.assertEqual(obj._submit_config(dict(timeout=300))["timeout"], (300, 300))

    def test_motion_settings(self):
        args = dict(image1=1, video1=2, reference_resolution=480, frame_load_cap=1080)
        body, _ = s.video_plan(s.MOTION, args, True)
        self.assertNotIn("prompt", body)
        with self.assertRaises(SeedanceAPIError):
            s.video_plan(s.MOTION, dict(args, reference_resolution=640), True)
        with self.assertRaises(SeedanceAPIError):
            s.video_plan(s.SWAP, args, True)
        body, _ = s.video_plan(s.SWAP, dict(args, frame_load_cap=24, landscape=True), True)
        self.assertTrue(body["metadata"]["landscape"])
        self.assertFalse(body["metadata"]["jitter_prompt"])

    def test_scene_and_audio(self):
        args = dict(prompt="Sing", image1=1, audio1=1, start_time=3, end_time=17)
        self.assertEqual(s.video_plan(s.SCENE, args, True)[0]["metadata"]["start_time"], 3)
        with self.assertRaises(SeedanceAPIError):
            s.video_plan(s.SCENE, dict(args, resolution="1024p"), True)
        with self.assertRaises(SeedanceAPIError):
            s.encode_wav(s.AUDIO, audio(), args)
        with self.assertRaises(SeedanceAPIError):
            s.encode_wav(s.MV, audio(4), {})
        with wave.open(BytesIO(s.encode_wav(s.AVATAR, audio(), {}))) as f:
            self.assertEqual(f.getparams()[:4], (2, 2, 48000, 240000))

    def test_voice(self):
        sample = audio(3)
        for model, count in ((s.INDEX, 2), (s.VOX, 1)):
            args = dict(prompt="你好", audio1=sample)
            if count == 2:
                with self.assertRaises(SeedanceAPIError):
                    s.voice_plan(model, args, True)
                args["audio2"] = sample
            body = s.voice_plan(model, args, True)
            cls = next(c for c in registry.values() if getattr(c, "MODEL", None) == model)
            urls = [f"https://example.test/{i}.wav" for i in range(count)]
            with patch.object(nodes, "upload_media", side_effect=urls):
                cls().attach_reference(body, args, {})
            self.assertEqual(body["metadata"], {"audio_urls": urls})
            with self.assertRaises(SeedanceAPIError):
                s.voice_plan(model, dict(args, prompt="a"*49), True)
            for bad in (audio(2), audio(9), audio(3, 8000)):
                with self.assertRaises(SeedanceAPIError):
                    s.encode_wav(model, bad, {})

    def test_inpaint(self):
        pic, mask = torch.ones(1, 1024, 1024, 3), torch.zeros(1, 1024, 1024)
        with self.assertRaises(SeedanceAPIError):
            s.encode_image(s.INPAINT, 1, pic, mask)
        mask[0, 0, 0] = 1
        with Image.open(BytesIO(s.encode_image(s.INPAINT, 1, pic, mask))) as png:
            self.assertEqual(png.getpixel((0, 0))[3], 0)
            self.assertEqual(png.getpixel((1, 0))[3], 255)

    def test_image_inputs(self):
        with self.assertRaises(SeedanceAPIError):
            s.image_plan(s.TRYON, {"image1": 1}, True)
        with self.assertRaises(SeedanceAPIError):
            s.image_plan(s.CARD, {"image1": 1, "image7": 1}, True)
        pic = torch.zeros(1, 320, 320, 3)
        for model in (s.TRYON, s.ANIME, s.MV):
            with self.assertRaises(SeedanceAPIError):
                s.encode_image(model, 1, pic)
        self.assertTrue(s.encode_image(s.TRYON, 2, pic).startswith(b"\x89PNG"))

    def test_all_images_and_skip(self):
        for node, n in ((nodes.ComfyUICharacterCard(), 3), (nodes.ComfyUIAnimeToPhoto(), 7)):
            urls = [f"https://example.test/{i}.png" for i in range(n)]
            final = {"data": {"data": {"content": {"image_urls": urls}}}}
            with (patch.object(nodes, "get_config", return_value={}),
                  patch.object(s, "encode_image", return_value=b"picture"),
                  patch.object(nodes, "upload_media", return_value="https://example.test/a.png"),
                  patch.object(nodes, "submit_image_task", return_value="fixture"),
                  patch.object(nodes, "poll_image_task", return_value=final),
                  patch.object(nodes, "download_image",
                               side_effect=[torch.full((1, 2, 2, 3), i) for i in range(n)])):
                result = node.execute(image1=1)["result"]
                self.assertEqual(len(result), len(node.RETURN_TYPES))
                self.assertEqual(json.loads(result[-1]), urls)
                self.assertEqual(result[-2][0, 0, 0, 0], n-1)
                self.assertEqual(result[0][:, 0, 0, 0].tolist(), [0] if n == 3 else list(range(6)))
                urls.pop()
                with self.assertRaises(SeedanceAPIError):
                    node._execute_inner(image1=1)
                self.assertEqual(len(node.execute(image1=1, skip_error=True)["result"]), len(result))


if __name__ == "__main__":
    unittest.main()
