import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from ComfyUI_Seedance import NODE_CLASS_MAPPINGS, nodes
from ComfyUI_Seedance.core.client import SeedanceAPIError
from test_midjourney import EXPECTED_OPERATIONS, valid_payload_case


IMAGINE = "midjourney-imagine"
CONCURRENT = "SeedanceConcurrent_Midjourney_Image_Submit"


class MidjourneyV9Tests(unittest.TestCase):
    def setUp(self):
        self.node = nodes.MidjourneyMultiAction()
        self.args, self.refs = valid_payload_case(IMAGINE)
        self.args.update(version="9", speed="fast")

    def body(self, **changes):
        return self.node._build_payload(IMAGINE, self.refs, **{**self.args, **changes})

    def test_legacy_layout_and_defaults(self):
        for name in ("Midjourney_Multi_Action", CONCURRENT):
            spec = NODE_CLASS_MAPPINGS[name].INPUT_TYPES()
            version, options = spec["required"]["version"]
            self.assertIn("9", version)
            self.assertEqual(options["default"], "8.2")
            self.assertEqual(list(spec["optional"])[-3:], ["skip_error", "thinking", "personalize"])
            self.assertFalse(spec["optional"]["thinking"][1]["default"])

    def test_v9_minimal_and_optional_fields(self):
        for speed in (None, "fast", "turbo", "unset"):
            self.assertEqual(self.body(speed=speed), {
                "version": "9", "prompt": self.args["prompt"], "size": "1:1", "speed": "fast",
            })
        self.refs["image_urls"] = ["https://example.test/photo.png"]
        for size in ("1:4", "4:1", "16:9", "3:12"):
            args = dict(size="custom", custom_size=size, thinking=True, hd=True, quality="2",
                        sref="random 123 https://example.test/style.png", sw=300, personalize="a b")
            body = self.body(**args)
            self.assertEqual(body["size"], size)
            self.assertEqual(body["image_urls"], self.refs["image_urls"])
            self.assertNotIn("quality", body)
            for k in ("thinking", "hd", "sref", "sw", "personalize"):
                self.assertEqual(body[k], args[k])
        self.assertEqual(self.body(size="5:1")["size"], "5:1")

    def test_v9_conflicts_blocked_before_upload_and_on_payload_build(self):
        cases = [
            {"speed": "relax"}, {"niji": True}, {"draft": True}, {"cw": 0}, {"dw": 0},
            {"cref": "https://example.test/a.jpg"}, {"dref": "https://example.test/b.jpg"},
            {"stop": 50}, {"hd": True, "size": "custom", "custom_size": "1:5"},
            {"size": "5:1", "extra": "--hd"}, {"prompt": "boat --v 8.2"},
            {"version": "unset", "prompt": "boat --v 9 --q 2"},
            *[{"extra": flag} for flag in ("--relax", "--draft", "--niji 8", "--cw 10", "--dw=1",
                                          "--cref xyz", "--dref xyz", "--STOP 20", "--quality=1")],
        ]
        with patch.object(self.node, "_collect_materials") as upload:
            for changes in cases:
                with self.subTest(changes=changes):
                    with self.assertRaises(SeedanceAPIError):
                        self.body(**changes)
                    with self.assertRaises(SeedanceAPIError):
                        self.node.execute(operation=IMAGINE, **{**self.args, **changes})
            upload.assert_not_called()

    def test_native_v9_and_no_leakage_to_other_actions(self):
        body = self.body(version="unset", extra="--v 9", thinking=True, speed="turbo")
        self.assertNotIn("quality", body)
        self.assertTrue(body["thinking"])
        self.assertEqual(body["speed"], "fast")
        self.assertNotIn("thinking", self.body(version="8.2", thinking=True))
        for action in EXPECTED_OPERATIONS:
            if action == IMAGINE:
                continue
            values, refs = valid_payload_case(action)
            if action == "midjourney-edits":
                with self.assertRaisesRegex(SeedanceAPIError, "8.2"):
                    self.node._build_payload(action, refs, **{**values, "version": "9"})
                continue
            expected = self.node._build_payload(action, refs, **values)
            stale = {**values, "version": "9", "thinking": True, "personalize": "ignored"}
            self.assertEqual(self.node._build_payload(action, refs, **stale), expected, action)

    def test_concurrent_result_and_invalid_sibling(self):
        submit = NODE_CLASS_MAPPINGS[CONCURRENT]()
        final = {"data": {"status": "SUCCESS", "image_urls": [f"https://example.test/{i}.png" for i in range(4)],
                          "grid_image_url": "https://example.test/grid.png"}}
        with (
            patch.object(nodes, "get_config", return_value={}),
            patch.object(nodes, "submit_midjourney_action", return_value=("fixture", {})) as post,
            patch.object(nodes, "poll_midjourney_task", return_value=final),
            patch.object(nodes, "download_image_with_path", side_effect=lambda url, **_: (object(), url)),
        ):
            with self.assertRaisesRegex(SeedanceAPIError, "draft"):
                submit.submit(operation=IMAGINE, **{**self.args, "draft": True})
            failed, = submit.submit(operation=IMAGINE, skip_error=True, **{**self.args, "draft": True})
            handle, = submit.submit(operation=IMAGINE, thinking=True, **{**self.args, "hd": True})
            self.assertTrue(failed.skip_error and failed.future.done())
            results = handle.future.result(timeout=10)["result"]
            self.assertTrue(all(img is not None for img in results[:5]))
            self.assertEqual(post.call_count, 1)
            self.assertEqual(post.call_args.args[:2], ("imagine", self.body(hd=True, thinking=True)))

    def test_v9_workflows_and_blank_credentials(self):
        spec = self.node.INPUT_TYPES()
        fields = list(spec["required"])
        fields.insert(fields.index("seed") + 1, "control_after_generate")
        fields.extend(["skip_error", "thinking", "personalize"])
        for mode in ("imagine", "reference", "hd", "thinking", "hd-thinking"):
            graph = json.loads((ROOT / "examples" / f"midjourney-v9-{mode}.json").read_text(encoding="utf8"))
            cfg, mj = graph["nodes"][:2]
            self.assertEqual(cfg["widgets_values"], ["https://api.seedance.nz", ""])
            self.assertEqual(len(mj["widgets_values"]), len(fields))
            args = dict(zip(fields, mj["widgets_values"]))
            self.assertEqual(args.pop("control_after_generate"), "fixed")
            self.assertFalse(args["skip_error"])
            self.assertEqual(args.pop("operation"), IMAGINE)
            self.assertEqual(mj["inputs"][0]["link"] is not None, mode == "reference")
            self.assertIs(self.node.VALIDATE_INPUTS(operation=IMAGINE, strict=True, **args), True)
            body = self.node._build_payload(IMAGINE, self.refs, **args)
            self.assertEqual((body["version"], body["speed"]), ("9", "fast"))
            self.assertEqual(body.get("hd", False), "hd" in mode)
            self.assertEqual(body.get("thinking", False), "thinking" in mode)
            self.assertEqual([link[2] for link in graph["links"] if link[1] == mj["id"]], [0, 1, 2, 3])
