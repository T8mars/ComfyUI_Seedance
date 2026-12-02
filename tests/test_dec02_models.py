"""Contract checks for the Dec 2 node and model additions."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from ComfyUI_Seedance import NODE_CLASS_MAPPINGS, nodes
from ComfyUI_Seedance.core import dec02_models as m, llm
from ComfyUI_Seedance.core.client import SeedanceAPIError

PROMPT = "A single ceramic teapot."
IMG = torch.zeros(1, 320, 320, 3)
AUDIO = {"waveform": torch.full((1, 1, 48000), 0.2), "sample_rate": 24000}
CHANNEL = "https://api.seedance.nz"
URL = "https://example.test/test.mp4"
AUD = "https://example.test/audio.wav"
CHAT = ("zhenzhen/muse-spark-open", "minimax/minimax-m3", "minimax/minimax-m3.1-flash")


class Dec02Tests(unittest.TestCase):
    def test_hunyuan_text_flags_and_geometry(self):
        body, media = m.hunyuan(dict(prompt=PROMPT, style="qinghuaci", generate_type="Geometry", seed=8, n=9,
                                     texture_resolution="8k", enable_pbr=True))
        self.assertEqual(body, {"model": m.H3D[0], "prompt": PROMPT, "generate_type": "Geometry",
                                "face_count": 2000000, "face_strict_mode": False, "style": "qinghuaci"})
        self.assertEqual(media, [])
        body, _ = m.hunyuan(dict(prompt=PROMPT, texture_resolution="8k", texture_format="webp", face_count=1000,
                                 enable_pbr=True, seamless_texture=True, face_strict_mode=True))
        self.assertTrue(body["enable_pbr"] and body["face_strict_mode"] and body["seamless_texture"])
        self.assertEqual((body["texture_resolution"], body["texture_format"]), ("8k", "webp"))
        for invalid in ({"prompt": ""}, {"prompt": "x"*1025}, {"face_count": 999}, {"face_count": 2000001},
                        {"image1": IMG}, {"texture_format": "gif"}):
            with self.assertRaises(SeedanceAPIError):
                m.hunyuan({"prompt": PROMPT, **invalid})

    def test_hunyuan_multiview_order_and_validation(self):
        body, inputs = m.hunyuan({"model": m.H3D[1], "image1": IMG, "image2": IMG,
                                  "views": "back", "bake_lighting": True, "ao_strength": .4, "style": "cartoon"})
        self.assertEqual((body["views"], body["ao_strength"], body["bake_lighting"]), ("back", .4, True))
        self.assertTrue(all(key not in body for key in ("prompt", "style", "seed")))
        self.assertEqual([entry[:3] for entry in inputs],
                         [("images", "hunyuan_front.png", "image/png"), ("images", "hunyuan_view2.png", "image/png")])
        for invalid in ({"image2": None, "image3": IMG}, {"views": "front"}, {"views": "left,left"},
                        {"image1": torch.zeros(1, 100, 320, 3)}, {"image9": IMG},
                        {"ao_strength": 1.01}):
            with self.assertRaises(SeedanceAPIError):
                m.hunyuan({"model": m.H3D[1], "image1": IMG, "image2": IMG, **invalid})

    def test_seed_audio_generation_fields_and_caps(self):
        b, media = m.seed_audio("generate", dict(prompt=PROMPT, audio3=AUDIO, audio1=AUDIO, format="ogg_opus",
                                                 sample_rate="48000", speech_rate=-50, pitch_rate=12))
        self.assertEqual(b, {"model": m.SA, "prompt": PROMPT, "metadata": {"format": "ogg_opus",
                          "sample_rate": "48000", "speech_rate": -50, "loudness_rate": 0, "pitch_rate": 12}})
        self.assertEqual([call[1] for call in media], ["seed_audio_ref1.wav", "seed_audio_ref3.wav"])
        for invalid in ({"prompt": "x"*5001}, {"format": "ogg_opus"}, {"audio7": AUDIO},
                        {"audio1": AUDIO, "reference_image": IMG}, {"pitch_rate": 13},
                        {"audio1": {"waveform": torch.zeros(1, 1, 9), "sample_rate": 24000}}):
            with self.assertRaises(SeedanceAPIError):
                m.seed_audio("generate", {"prompt": PROMPT, **invalid})

    def test_video_audio_operation_split(self):
        b, refs = m.seed_audio("dubbing", dict(video_url=URL, target_language="pt-BR", custom_subtitle_url="https://example.test/sub.srt"))
        self.assertEqual(b, {"model": m.SA + "-video-dubbing", "metadata": {"video_url": URL, "target_language": "pt-BR",
                                "dialogue_enhancement": "off", "custom_subtitle_url": "https://example.test/sub.srt"}})
        self.assertEqual(refs, [])
        with self.assertRaises(SeedanceAPIError):
            m.seed_audio("dubbing", dict(video_url=URL, video=object()))
        for model in m.VOICES:
            b, _ = m.seed_audio("voice", dict(model=model, video_url=URL, prompt="Hello, everyone."))
            self.assertEqual(b["model"], model)
            self.assertEqual(b["metadata"]["video_url"], URL)
        with self.assertRaises(SeedanceAPIError):
            m.seed_audio("voice", dict(video_url=URL, prompt=""))
        with self.assertRaises(SeedanceAPIError):
            m.seed_audio("separation", dict(prompt="Speech.", audio1=AUDIO, format="pcm"))

    def test_separation_downloads_each_track_and_keeps_labels(self):
        final = {"data": {"result_url": AUD, "data": {"content": {"audio_urls": [AUD, AUD + "?2"],
                 "stems": [{"audio_url": AUD, "role": "speaker", "label": "speech"}]}}}}
        with patch.object(nodes, "get_config", return_value={}), patch.object(nodes, "upload_media", return_value=AUD), \
                patch.object(nodes, "submit_audio_task", return_value="mock") as submit, \
                patch.object(nodes, "poll_audio_task", return_value=final), \
                patch.object(nodes, "download_audio", side_effect=[(AUDIO, "stem1"), (AUDIO, "stem2")]) as download:
            result = nodes.SeedAudio15Separation().execute(prompt="Speech and background.", audio1=AUDIO, seed=9)["result"]
        self.assertEqual(download.call_count, 2)
        self.assertEqual(json.loads(result[1]), [AUD, AUD + "?2"])
        self.assertEqual(json.loads(result[2]), ["stem1", "stem2"])
        self.assertEqual(json.loads(result[3])[0]["role"], "speaker")
        self.assertNotIn("seed", submit.call_args.args[0]["metadata"])

    def test_anima_separate_and_chat_allowlist(self):
        base = NODE_CLASS_MAPPINGS["Anima_Base_T2I"]
        self.assertEqual(base.build_payload({"prompt": PROMPT}, []),
                         {"model": "Anima-base-t2i", "prompt": PROMPT, "metadata": {"ratio": "1:1"}})
        self.assertIsNot(base.VALIDATE_INPUTS(prompt=PROMPT, image1=IMG), True)
        with self.assertRaises(SeedanceAPIError):
            base.build_payload({"prompt": PROMPT}, ["https://example.test/ref.png"])
        self.assertEqual(NODE_CLASS_MAPPINGS["Anima_V1_T2I"].MODEL, "Anima-v1-t2i")
        for model in CHAT:
            self.assertIn(model, llm.MODELS)
            self.assertEqual(llm.payload({"model": model, "prompt": PROMPT})["model"], model)

    def test_all_eleven_workflows_have_blank_key_and_expected_links(self):
        filenames = [*m.H3D, m.SA, m.SA + "-separation", m.SA + "-video-dubbing",
                     *m.VOICES, *(model.replace("/", "-") for model in CHAT), "Anima-base-t2i"]
        for model in filenames:
            graph = json.loads((ROOT / "examples" / (model + ".json")).read_text(encoding="utf-8"))
            by_id = {n["id"]: n for n in graph["nodes"]}
            self.assertEqual(by_id[1]["widgets_values"], [CHANNEL, ""])
            self.assertIn(by_id[2]["type"], NODE_CLASS_MAPPINGS)
            for link, source, slot, target, port, type_ in graph["links"]:
                self.assertEqual(by_id[source]["outputs"][slot]["type"], type_)
                self.assertIn(link, by_id[source]["outputs"][slot]["links"])
                self.assertEqual(link, by_id[target]["inputs"][port]["link"])
            self.assertTrue(any(edge[1] == 2 and edge[2] == 0 for edge in graph["links"]))
