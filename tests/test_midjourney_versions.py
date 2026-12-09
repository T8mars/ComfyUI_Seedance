from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1].parent))
from ComfyUI_Seedance import NODE_CLASS_MAPPINGS, nodes
from ComfyUI_Seedance.core.client import SeedanceAPIError
from test_midjourney import EXPECTED_OPERATIONS, valid_payload_case

VERSIONS = ("8.2", "7", "niji 8", "niji 7", "niji 6")
SELECTING = ("midjourney-imagine", "midjourney-edits")

class MidjourneyVersionTests(unittest.TestCase):
    def setUp(self):
        self.node = nodes.MidjourneyMultiAction()

    def test_regular_and_concurrent_choices_match(self):
        for key in ("Midjourney_Multi_Action", "SeedanceConcurrent_Midjourney_Image_Submit"):
            choices, options = NODE_CLASS_MAPPINGS[key].INPUT_TYPES()["required"]["version"]
            self.assertTrue(set(VERSIONS).issubset(choices))
            self.assertEqual(options["default"], "8.2")
        key = "SeedanceConcurrent_Midjourney_Video_Submit"
        operations = NODE_CLASS_MAPPINGS[key].INPUT_TYPES()["required"]["operation"][0]
        self.assertEqual(operations, [nodes.MIDJOURNEY_OPERATION_LABELS["midjourney-video"], "midjourney-video"])

    def test_direct_choice_selects_correct_model_for_imagine_and_edits(self):
        for action in SELECTING:
            values, refs = valid_payload_case(action)
            for selection, version, niji in (("8.2", "8.2", None), ("7", "7", None), ("niji 8", "niji 8", None),
                                             ("niji 7", "7", True), ("niji 6", "6", True)):
                with self.subTest(action=action, selection=selection):
                    args = {**values, "version":selection, "niji":False}
                    self.assertIs(self.node.VALIDATE_INPUTS(operation=action, strict=True, **args), True)
                    body = self.node._build_payload(action, refs, **args)
                    self.assertEqual((body["version"], body.get("niji")), (version,niji))
                    self.assertEqual(body.get("image_urls"), refs["image_urls"] or None)

    def test_direct_niji_uses_niji_version_compatibility(self):
        action = "midjourney-imagine"
        values, refs = valid_payload_case(action)
        for selection in ("niji 7", "niji 6"):
            for flags, error in (({"draft":True}, "draft requires"), ({"hd":True}, "hd supports"),
                                 ({"iw":2.1}, "iw"), ({"prompt":"paper boat --niji 8"}, "conflicting")):
                with self.subTest(selection=selection, flags=flags):
                    with self.assertRaisesRegex(SeedanceAPIError,error):
                        self.node._build_payload(action, refs, **{**values,"version":selection,**flags})
        self.assertEqual(self.node._build_payload(action, refs, **{**values,"version":"niji 6","stop":50})["stop"],50)

    def test_other_fourteen_actions_keep_exact_same_request(self):
        for action in EXPECTED_OPERATIONS:
            if action in SELECTING:
                continue
            values, refs = valid_payload_case(action)
            baseline = self.node._build_payload(action, refs, **values)
            with self.subTest(action=action):
                for version in VERSIONS:
                    self.assertEqual(self.node._build_payload(action, refs, **{**values,"version":version,"niji":True}),
                                     baseline)
                self.assertNotIn("version",baseline)
                self.assertNotIn("niji",baseline)
