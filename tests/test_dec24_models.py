"""Gateway contract regression checks; no network or user config required."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from ComfyUI_Seedance import NODE_CLASS_MAPPINGS as reg, concurrent_nodes, nodes
from ComfyUI_Seedance.core import dec06_models as media, dec24_models as spec, h3_multiref as drama, llm
from ComfyUI_Seedance.core.client import SeedanceAPIError


class MediaContracts(unittest.TestCase):
    def test_concurrent_preflight(self):
        for name, bad in (("Minimax_H3_Tudou_Drama", {"prompt": "<Audio 1>"}),
                          ("ComfyUI_Moss_Krea2", {"prompt": "x", "ratio": "21:9"}),
                          ("Aliyun_Video_Superres", {"video1": "video", "bitrate": 0})):
            cls, sub = reg[name], reg["SeedanceConcurrent_" + name + "_Submit"]
            self.assertEqual(cls.INPUT_TYPES(), sub.INPUT_TYPES())
            self.assertFalse(hasattr(sub, "VALIDATE_INPUTS"))
            self.assertIs(cls.VALIDATE_INPUTS(), True)
            with self.assertRaises(SeedanceAPIError):
                concurrent_nodes._preflight_original_inputs(cls, bad)

    def test_krea2_no_cache_seed_or_reference(self):
        for res in ("1k", "2k", "4k"):
            body, refs = media.image_request(media.KREA2, dict(prompt=" photo ", seed=7, resolution=res), True)
            self.assertEqual(body, {"model": "comfyui-moss-krea2", "prompt": "photo",
                                    "metadata": {"resolution": res, "ratio": "3:4"}})
            self.assertFalse(refs)
        for bad in (dict(image1=1), dict(prompt="a"*4001), dict(resolution="8k"), dict(ratio="2:3")):
            with self.assertRaises(SeedanceAPIError):
                media.image_request(media.KREA2, {"prompt": "x", **bad}, True)

    def test_aliyun(self):
        opts = dict(video1="one", seed=28)
        with patch.object(media, "video_to_bytes", return_value=(b"x", "mov")) as convert, \
                patch.object(media, "probe_video", return_value=dict(width=2240, height=1600)) as probe:
            body, files = media.prepare_video("aliyun", opts)
            self.assertEqual(body, {"model": "aliyun-video-superres", "metadata": {"bitrate": 10}})
            self.assertEqual(files[0][:2], ("video_url", "video1.mov"))
            for width, height in ((2241, 1600), (359, 640)):
                probe.return_value = dict(width=width, height=height)
                with self.assertRaises(SeedanceAPIError):
                    media.prepare_video("aliyun", opts)
            convert.return_value = (b"x", "webm")
            with self.assertRaises(SeedanceAPIError):
                media.prepare_video("aliyun", opts)
        for bad in (dict(video1=None), dict(video2=2), dict(bitrate=21), dict(bitrate=1.5)):
            with self.assertRaises(SeedanceAPIError):
                media.video_request("aliyun", {**opts, **bad}, True)

    def test_drama_native_seed_and_tags(self):
        body, files = drama.prepare_tudou({"prompt": "scene"})
        self.assertEqual(body, {"model": "minimax-h3-turbo/se-tudou-drama", "prompt": "scene", "seconds": "5",
                                "metadata": {"ratio": "16:9", "resolution": "480p"}})
        self.assertFalse(files)
        opts = {**{f"image{i}": i for i in range(1, 10)}, **{f"audio{i}": i for i in range(1, 4)}}
        body, pics, clips = drama.tudou_request(dict(opts, prompt="<Picture 9> <Audio 3>", seed=0,
                                                     resolution="1088p", seconds=15), True)
        self.assertEqual((len(pics), len(clips), body["metadata"]["seed"], body["seconds"]), (9, 3, 0, "15"))
        for bad in (dict(image10=3), dict(audio4=1), dict(video1=1), dict(seed=2147483648), dict(seed=-2),
                    dict(seconds=2), dict(seconds=16), dict(seconds=5.0), dict(resolution="720p"),
                    dict(prompt="中"*3334), dict(prompt="<Picture 10>"), dict(prompt="<Audio 4>")):
            with self.assertRaises(SeedanceAPIError):
                drama.tudou_request({"prompt": "x", **opts, **bad}, True)

    def test_drama_combined_audio_and_media_fields(self):
        audio = dict(waveform=torch.zeros((1, 1, 80000)), sample_rate=16000)
        args = dict(prompt="<Picture 1> <Audio 1>", image1=torch.zeros((1, 64, 64, 3)),
                    audio1=audio, audio2=audio, audio3=audio)
        _, media_parts = drama.prepare_tudou(args)
        self.assertEqual([p[0] for p in media_parts], ["images"] + ["audio_urls"]*3)
        args["audio3"] = dict(waveform=torch.zeros((1, 1, 80001)), sample_rate=16000)
        with self.assertRaises(SeedanceAPIError):
            drama.prepare_tudou(args)


class TextContracts(unittest.TestCase):
    def test_embedding_inputs(self):
        self.assertEqual(len(set(spec.EMBEDDINGS)), 10)
        self.assertTrue(set(spec.EMBEDDINGS).isdisjoint(llm.MODELS))
        for model in spec.EMBEDDINGS:
            self.assertEqual(spec.embedding_request(dict(model=model, text="a\nb")), {"model": model, "input": "a\nb"})
        self.assertEqual(spec.embedding_request(dict(input_mode="lines", text="a\n\n b "))["input"], ["a", "b"])
        self.assertEqual(spec.embedding_request(dict(input_mode="json", text='["a\\nb","c"]'))["input"], ["a\nb", "c"])
        for invalid in ("{}", "[]", "bad", '[""]', '["a",42]'):
            with self.assertRaises(SeedanceAPIError):
                spec.embedding_request(dict(input_mode="json", text=invalid))

    def test_embedding_order_and_endpoint(self):
        reply = {"data": [{"index": 1, "embedding": [2, 3, 4]}, {"index": 0, "embedding": [1, 2, 3]}]}
        with patch.object(nodes, "get_config", return_value={}), patch.object(llm, "post_json", return_value=reply) as post:
            result = reg["Seedance_Embeddings"]().execute(input_mode="lines", text="a\nb")["result"]
            self.assertEqual(post.call_args.args[1], "/v1/embeddings")
            self.assertEqual(json.loads(result[0]), [[1, 2, 3], [2, 3, 4]])
            self.assertEqual(result[1:3], (3, 2))
            post.return_value = {}
            self.assertEqual(reg["Seedance_Embeddings"]().execute(text="a", skip_error=True)["result"][:3], ("[]", 0, 0))

    def test_invalid_embedding_response(self):
        a = {"index": 0, "embedding": [1]}
        for bad in ([], [a], [a, a], [a, None], [a, dict(index=2, embedding=[1])],
                    *([a, dict(index=1, embedding=x)] for x in ([], [1, 2], [True], [float("nan")], ["1"]))):
            with self.assertRaises(SeedanceAPIError):
                spec.ordered_vectors({"data": bad}, 2)

    def test_56_models(self):
        for name in ("zhenzhen-sn-5.6", "zhenzhen-op-5.6"):
            opts = dict(model=name, prompt="test", max_tokens=128000, stream=True)
            self.assertNotIn("reasoning_effort", llm.payload(opts))
            for effort in ("low", "medium", "high"):
                self.assertEqual(llm.payload(dict(opts, reasoning_effort=effort))["reasoning_effort"], effort)
            for bad in (dict(max_tokens=128001), dict(reasoning_effort="off")):
                with self.assertRaises(SeedanceAPIError):
                    llm.payload({**opts, **bad})
        self.assertNotIn("reasoning_effort", llm.payload(dict(model=llm.MODELS[0], prompt="x", reasoning_effort="high")))

    def test_snap(self):
        qs = dict(color=dict(type="choice", criteria={"a": "Red", "b": "Blue"}, instructions="Color?"),
                  mug=dict(type="noul", instructions="Mug?"),
                  light=dict(type="score", instructions="Bright?", criteria=["low", "high"]))
        opts = dict(state="Photo", questions=json.dumps(qs))
        self.assertEqual(spec.snap_request(opts, "")["state"], "Photo")
        with patch.object(spec, "image_bytes", return_value=b"x"):
            body = spec.snap_request(dict(opts, image16=16, image1=1), "")
            self.assertEqual(body["questions"], qs)
            self.assertTrue(body["state"][1]["image_url"]["url"].startswith("data:image/png;base64,"))
            with self.assertRaises(SeedanceAPIError):
                spec.snap_request(dict(opts, image17=1), "")
        with patch.object(nodes, "get_config", return_value={}), patch.object(llm, "post_json", return_value={"answers": {}}) as post:
            with self.assertRaises(SeedanceAPIError):
                reg["SubQ_Snap_1_3"]().execute(**opts)
            self.assertEqual(post.call_args.args[1], "/v1/decisions")

    def test_snap_invalid_questions(self):
        for kind, criteria in (("noul", []), ("score", {}), ("choice", ["a"]), ("unknown", {})):
            with self.assertRaises(SeedanceAPIError):
                spec.snap_questions(json.dumps({"q": dict(type=kind, instructions="test", criteria=criteria)}))

    def test_no_post_replay_or_redirect(self):
        with patch.object(llm, "_session") as session:
            post = session.return_value.post
            post.return_value.__enter__.return_value.status_code = 302
            with self.assertRaises(SeedanceAPIError):
                llm.post_json(dict(api_key="local", base_url=llm.BASE_URL), "/v1/embeddings", {}, "Test")
            post.assert_called_once()
            self.assertFalse(post.call_args.kwargs["allow_redirects"])


class SpeechContracts(unittest.TestCase):
    def test_tts_voices(self):
        for key, count, default in (("Inworld_TTS", 499, "Mei"), ("Voxtral_TTS", 66, "voice_3142")):
            cls = reg[key]
            voices = cls.INPUT_TYPES()["required"]["voice"][0]
            self.assertEqual(len(set(voices)), count)
            self.assertEqual(cls.payload(dict(prompt="text"), True)["metadata"]["voice"], default)
            for voice in voices:
                meta = cls.payload(dict(prompt="test", voice=voice, seed=123), True)["metadata"]
                self.assertEqual(meta["voice"], voice.split(" | ")[0])
                self.assertNotIn("seed", meta)

    def test_speech_model_isolation(self):
        opts = dict(prompt="hi", instructions="Warm", speed=1.1)
        for model in spec.INWORLD + spec.VOXTRAL:
            cls = reg["Inworld_TTS" if model in spec.INWORLD else "Voxtral_TTS"]
            meta = cls.payload(dict(opts, model=model), True)["metadata"]
            self.assertEqual("instructions" in meta, model == "inworld-tts-2")
            self.assertEqual("speed" in meta, model in spec.INWORLD)
        for bad in (dict(speed=.49), dict(speed=1.51), dict(voice="voice_3142"), dict(prompt="a"*4001),
                    dict(instructions="a"*1001)):
            with self.assertRaises(SeedanceAPIError):
                reg["Inworld_TTS"].payload({**opts, **bad}, True)
        with self.assertRaises(SeedanceAPIError):
            reg["Voxtral_TTS"].payload(dict(prompt="a"*5001), True)

    def test_transcribe_fields(self):
        for models in (spec.INWORLD_STT, spec.VOXTRAL_STT):
            for model in models:
                self.assertEqual(spec.transcript_fields({"model": model}, models), (model, "json", []))
                args = dict(model=model, language=" zh ", response_format="verbose_json")
                self.assertEqual(spec.transcript_fields(args, models), (model, "verbose_json", [("language", "zh")]))
                with self.assertRaises(SeedanceAPIError):
                    spec.transcript_fields(dict(args, response_format="srt"), models)


if __name__ == "__main__":
    unittest.main()
