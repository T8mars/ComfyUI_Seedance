import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN_ROOT.parent))

import ComfyUI_Seedance


class FrontendExtensionTests(unittest.TestCase):
    def test_vidu_q4_uses_shared_dynamic_helpers_and_concurrent_aliases(self):
        source = (PLUGIN_ROOT / "web" / "js" / "vidu_q4_ui.js").read_text(encoding="utf-8")
        for fragment in (
            'const NODE_NAME = "Vidu_Q4_Preview_Video"',
            'from "./dynamic_widget_ui.js"',
            'originalSeedanceNodeName(nodeData.name)',
            'originalSeedanceNodeName(name)',
            'model.endsWith("-r2v")',
            'highest[family] + 1',
            'family === "image" ? 15 : 3',
            'setInputVisible(node, input, allowed)',
            'setWidgetVisible(widget, referenceMode)',
            'resizeSeedanceNode(node, 440, visibleInputs.length)',
            '"onConfigure", "onConnectionsChange", "onAfterGraphConfigured"',
            'Symbol("seedanceViduQ4Installed")',
        ):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, source)

    def test_dynamic_inputs_survive_in_place_frontend_setters(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is unavailable")
        result = subprocess.run(
            [node, str(PLUGIN_ROOT / "tests" / "dynamic_input_restore.mjs")],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_midjourney_legacy_workflows_restore_every_widget(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is unavailable")
        result = subprocess.run(
            [node, str(PLUGIN_ROOT / "tests" / "midjourney_legacy_widgets_ui.mjs")],
            capture_output=True, text=True, encoding="utf-8", timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_plugin_module_check_follows_the_installed_folder_name(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is unavailable")
        result = subprocess.run(
            [node, str(PLUGIN_ROOT / "tests" / "plugin_module_ui.mjs")],
            capture_output=True, text=True, encoding="utf-8", timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_package_exposes_web_directory(self):
        self.assertEqual(ComfyUI_Seedance.WEB_DIRECTORY, "./web")

    def test_api_key_button_policy_is_generic_and_safe(self):
        source = (
            PLUGIN_ROOT / "web" / "js" / "seedance_api_key_link.js"
        ).read_text(encoding="utf-8")

        required_fragments = (
            'import { belongsToSeedancePlugin } from "./plugin_module.js"',
            'const API_KEY_BUTTON_LABEL = "获取平价版APIKEY"',
            'const API_KEY_SIGNUP_URL = "https://api.seedance.nz/sign-up?aff=5f4w"',
            'new Set(["Seedance_Config", "Seedance_Save_GIF"])',
            "beforeRegisterNodeDef(nodeType, nodeData)",
            "originalOnNodeCreated?.apply(this, arguments)",
            'this.addWidget("button", API_KEY_BUTTON_LABEL',
            'window.open(API_KEY_SIGNUP_URL, "_blank", "noopener,noreferrer")',
            "button.serialize = false",
            "button.seedanceApiKeyLink = true",
        )
        for fragment in required_fragments:
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, source)
        self.assertLess(
            source.index("originalOnNodeCreated?.apply(this, arguments)"),
            source.index('this.addWidget("button", API_KEY_BUTTON_LABEL'),
        )

    def test_seed_control_migrates_legacy_widget_values(self):
        source = (
            PLUGIN_ROOT / "web" / "js" / "seed_control_ui.js"
        ).read_text(encoding="utf-8")
        required_fragments = (
            'const CONTROL_VALUES = new Set(["fixed", "increment", "decrement", "randomize"])',
            'widget.name === "seed"',
            'widget.name === "control_after_generate"',
            "if (CONTROL_VALUES.has(savedControl))",
            'control.value = "randomize"',
            "const legacyIndex = index - 1",
            "widget.value = values[legacyIndex]",
            "seedOptions?.control_after_generate",
            "migrateLegacySeedWidgets(this, info)",
        )
        for fragment in required_fragments:
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, source)

    def test_current_node_registration_keys_remain_compatible(self):
        node_names = set(ComfyUI_Seedance.NODE_CLASS_MAPPINGS)
        expected = {
            "Seedance_Config",
            "Seedance_TextToVideo",
            "Seedance_ImageToVideo",
            "Seedance_MultimodalVideo",
            "Seedance_2_5_Video",
            "Seedream_V5_Pro_Image",
            "Zhenzhen_Image_G2",
            "Zhenzhen_Image_G25_Lowprice",
            "Zhenzhen_Image_G25_Official",
            "Qwen_Image_3_0",
            "Zhenzhen_Image_GK_V15",
            "Zhenzhen_Image_GK_V2",
            "Zhenzhen_Image_GK_V2_Edit",
            "Zhenzhen_Image_NB",
            "Zhenzhen_Video_G_Omni_Flash",
            "Zhenzhen_Video_G_Omni_1_1_Flash_Lowprice",
            "Zhenzhen_Video_GK_V15",
            "Zhenzhen_Video_V31",
            "HappyHorse_1_1_Video",
            "Wan_2_7_Spicy_I2V",
            "Wan_3_0_Video",
            "Kling_Video",
            "Kling_Edit_Video",
            "Hailuo_2_3_Video",
            "Hailuo_H3_Video",
            "Flux_3_Video",
            "Minimax_H3_OW_Video",
            "Minimax_H3_OW_Fast_Video",
            "Vidu_Q3_Video",
            "Vidu_Q3_ShortPlay",
            "FashVSR_Video_Upscale",
            "VOSR2_Image_Upscale",
            "VOSR2_Video_Upscale",
            "Zhenzhen_Upscaler_Video",
            "Doubao_Seed_Audio",
            "Whisper_Transcription",
            "Suno_Music",
            "Flow_Music",
            "Midjourney_Multi_Action",
        }
        self.assertTrue(expected.issubset(node_names))

    def test_seedance_25_model_ui_uses_shared_dynamic_helpers(self):
        source = (
            PLUGIN_ROOT / "web" / "js" / "seedance_api_key_link.js"
        ).read_text(encoding="utf-8")

        required_fragments = (
            'const SEEDANCE25_NODE_NAME = "Seedance_2_5_Video"',
            'from "./dynamic_widget_ui.js"',
            'originalSeedanceNodeName(nodeData.name) === SEEDANCE25_NODE_NAME',
            'model.endsWith("-i2v")',
            'model.endsWith("-multi")',
            'name === "image1" || name === "image2"',
            'const SEEDANCE25_MEDIA_LIMITS = { image: 30, video: 10, audio: 10 }',
            'const SEEDANCE25_MEDIA_INPUT = /^(image|video|audio)([1-9]\\d*)$/',
            'function seedance25NextVisibleSlots(node, limits = SEEDANCE25_MEDIA_LIMITS)',
            'Math.min(highestConnected[family] + 1, limit)',
            'setSeedanceInputVisible(',
            'seedance25InputAllowed(mode, input.name, nextVisible, limits)',
            'input.pos = [10, slotStart + (index + 0.7) * 20]',
            'resizeSeedanceNode(node, 440, visibleInputs.length)',
            'scheduleSeedance25Refresh(this)',
            'originalOnConnectionsChange',
        )
        for fragment in required_fragments:
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, source)

    def test_wan30_model_ui_uses_shared_dynamic_helpers_and_concurrent_aliases(self):
        source = (
            PLUGIN_ROOT / "web" / "js" / "wan30_model_ui.js"
        ).read_text(encoding="utf-8")
        required_fragments = (
            'const WAN30_NODE_NAME = "Wan_3_0_Video"',
            'from "./dynamic_widget_ui.js"',
            'originalSeedanceNodeName(nodeData.name)',
            'model.endsWith("-i2v")',
            'model.endsWith("-r2v")',
            '"wan-3.0-global-i2v"',
            '"wan-3.0-global-r2v"',
            'const supportsThinking = THINKING_MODELS.has(model)',
            'setWidgetVisible(widgetByName(node, "enable_thinking"), supportsThinking)',
            'setWidgetVisible(widgetByName(node, "file_url"), isR2V)',
            'setInputVisible(node, input, inputAllowed(model, input, limits))',
            'scheduleWan30Refresh(this)',
            'originalOnConnectionsChange',
        )
        for fragment in required_fragments:
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, source)

    def test_existing_example_workflows_keep_registered_node_types(self):
        mappings = ComfyUI_Seedance.NODE_CLASS_MAPPINGS
        for workflow_path in sorted((PLUGIN_ROOT / "examples").glob("*.json")):
            workflow = json.loads(workflow_path.read_text(encoding="utf-8"))
            for node in workflow.get("nodes", []):
                node_type = str(node.get("type", ""))
                if node_type.startswith(
                    ("Seedance_", "Seedream_", "HappyHorse_", "Wan_", "Kling_", "Hailuo_", "Minimax_", "Vidu_", "Zhenzhen_", "Qwen_", "Doubao_", "Whisper_", "Suno_", "Midjourney_", "Hunyuan3D_")
                ):
                    with self.subTest(workflow=workflow_path.name, node=node_type):
                        self.assertIn(node_type, mappings)

    def test_suno_action_ui_covers_every_operation_and_preserves_links(self):
        source = (
            PLUGIN_ROOT / "web" / "js" / "suno_action_ui.js"
        ).read_text(encoding="utf-8")

        required_fragments = (
            'const SUNO_NODE_NAME = "Suno_Music"',
            "const ACTION_FIELDS = {",
            "if (nodeData.name !== SUNO_NODE_NAME)",
            'from "./dynamic_widget_ui.js"',
            "setWidgetVisible(widget, fields.has(widget.name))",
            "if (MANAGED_FIELDS.has(widget.name))",
            "setSeedanceInputVisible as setInputVisible",
            "setInputVisible(node, input, fields.has(input.name))",
            "resizeSeedanceNode(node, 320)",
            "originalOnConfigure?.apply(this, arguments)",
            "originalOnConnectionsChange?.apply(this, arguments)",
            "refreshSunoNode(this)",
        )
        for fragment in required_fragments:
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, source)

        operation_keys = set(
            re.findall(r'^\s{4}"(suno-[a-z0-9-]+)": \[', source, re.MULTILINE)
        )
        from ComfyUI_Seedance.nodes import SUNO_OPERATIONS

        self.assertEqual(operation_keys, set(SUNO_OPERATIONS))

    def test_midjourney_action_ui_covers_every_operation_and_preserves_links(self):
        source = (
            PLUGIN_ROOT / "web" / "js" / "midjourney_action_ui.js"
        ).read_text(encoding="utf-8")

        required_fragments = (
            'const MIDJOURNEY_NODE_NAME = "Midjourney_Multi_Action"',
            "const ACTION_FIELDS = {",
            "originalSeedanceNodeName(nodeData.name) !== MIDJOURNEY_NODE_NAME",
            'from "./dynamic_widget_ui.js"',
            "setWidgetVisible(widget, fields.has(widget.name))",
            "if (MANAGED_FIELDS.has(widget.name))",
            "setSeedanceInputVisible as setInputVisible",
            "setInputVisible(node, input, fields.has(input.name))",
            "resizeSeedanceNode(node, 340)",
            'wrapRefreshWidget(this, "operation")',
            'wrapRefreshWidget(this, "modal_mode")',
            'wrapRefreshWidget(this, "size")',
            "normalizeFriendlyWidgets(this, versionSpec)",
            "if (migrateLegacyWidgetValues(arguments[0]))",
            "restoreWidgetValues(this, arguments[0].widgets_values)",
            "values.splice(CUSTOM_SIZE_WIDGET_INDEX, 0, \"\")",
            'fields.delete("custom_size")',
            'widget.value = "custom"',
            "setComboValues(widget, SIZE_OPTIONS)",
            "originalOnConfigure?.apply(this, arguments)",
            "originalOnConnectionsChange?.apply(this, arguments)",
            "refreshMidjourneyNode(this)",
        )
        for fragment in required_fragments:
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, source)

        operation_keys = set(
            re.findall(
                r'^\s{4}"(midjourney-[a-z0-9-]+)": \[',
                source,
                re.MULTILINE,
            )
        )
        from ComfyUI_Seedance.nodes import MIDJOURNEY_OPERATIONS

        self.assertEqual(operation_keys, set(MIDJOURNEY_OPERATIONS))
        label_pairs = dict(re.findall(
            r'^\s{4}"(midjourney-[a-z0-9-]+)": "([^"]+)",$',
            source,
            re.MULTILINE,
        ))
        from ComfyUI_Seedance.nodes import MIDJOURNEY_OPERATION_LABELS

        self.assertEqual(label_pairs, MIDJOURNEY_OPERATION_LABELS)

    def test_zhenzhen_model_ui_enforces_model_specific_controls(self):
        source = (
            PLUGIN_ROOT / "web" / "js" / "zhenzhen_model_ui.js"
        ).read_text(encoding="utf-8")
        required_fragments = (
            'const G2_NODE_NAME = "Zhenzhen_Image_G2"',
            'const G25_OFFICIAL_NODE_NAME = "Zhenzhen_Image_G25_Official"',
            'const NB_NODE_NAME = "Zhenzhen_Image_NB"',
            'const V31_NODE_NAME = "Zhenzhen_Video_V31"',
            'const LOWPRICE_MODEL = "zhenzhen-image-g-v2-lowprice"',
            'from "./dynamic_widget_ui.js"',
            "function refreshG2Node(node)",
            'isLowprice ? ["1k", "2k", "4k"] : ["1k"]',
            'setWidgetVisible(widgetByName(node, "ratio"), !isLowprice)',
            'setWidgetVisible(widgetByName(node, "size"), isLowprice)',
            'widgetByName(node, "custom_size")',
            'String(widgetByName(node, "size")?.value) === "custom"',
            'setWidgetVisible(widgetByName(node, "n"), isLowprice)',
            "normalizeLowpriceSizeWidgets(node)",
            "function refreshG25OfficialNode(node)",
            'const usesExactPixels = size === "custom"',
            'outputFormat === "jpeg" || outputFormat === "webp"',
            '? ["auto", "opaque"]',
            'wrapRefresh(this, refresh, "output_format")',
            "migrateLegacyG2WidgetValues(arguments[0])",
            'wrapRefresh(this, refresh, "size")',
            'values.splice(G2_CUSTOM_SIZE_WIDGET_INDEX, 0, "")',
            'model === "zhenzhen-image-g2-i2i" && index <= 10',
            '"zhenzhen-image-nb-flash": {',
            '"zhenzhen-image-nb-2": {',
            '"zhenzhen-image-nb-2-lite": {',
            '"zhenzhen-image-nb-pro": {',
            'model !== "zhenzhen-video-v31-lite"',
            'model === "zhenzhen-video-v31-quality" && input.name === "image3"',
            "setSeedanceInputVisible as setInputVisible",
            "setInputVisible(node, input, allowed)",
            "resizeSeedanceNode(node, 340)",
            "originalOnConfigure?.apply(this, arguments)",
            "originalOnConnectionsChange?.apply(this, arguments)",
        )
        for fragment in required_fragments:
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, source)

    def test_concurrent_wrappers_share_dynamic_frontend_rules(self):
        helper = (
            PLUGIN_ROOT / "web" / "js" / "concurrent_node_ui.js"
        ).read_text(encoding="utf-8")
        hailuo = (
            PLUGIN_ROOT / "web" / "js" / "hailuo_h3_model_ui.js"
        ).read_text(encoding="utf-8")
        zhenzhen = (
            PLUGIN_ROOT / "web" / "js" / "zhenzhen_model_ui.js"
        ).read_text(encoding="utf-8")
        midjourney = (
            PLUGIN_ROOT / "web" / "js" / "midjourney_action_ui.js"
        ).read_text(encoding="utf-8")
        qwen_minimax = (
            PLUGIN_ROOT / "web" / "js" / "qwen_minimax_model_ui.js"
        ).read_text(encoding="utf-8")

        self.assertIn('const WRAPPER_PREFIX = "SeedanceConcurrent_"', helper)
        self.assertIn('const WRAPPER_SUFFIX = "_Submit"', helper)
        self.assertIn("SeedanceConcurrent_Midjourney_Image_Submit", helper)
        self.assertIn("SeedanceConcurrent_Midjourney_Video_Submit", helper)
        self.assertIn("CONCURRENT_IMAGE_OPERATIONS", midjourney)
        self.assertIn('? ["midjourney-video"]', midjourney.replace("\n", " "))
        self.assertIn("seedanceMidjourneyAllowedOperations", midjourney)
        for source in (hailuo, zhenzhen, midjourney, qwen_minimax):
            self.assertIn(
                'from "./concurrent_node_ui.js"',
                source,
            )
            self.assertIn("originalSeedanceNodeName(nodeData.name)", source)

    def test_qwen_minimax_ui_enforces_model_specific_controls(self):
        source = (
            PLUGIN_ROOT / "web" / "js" / "qwen_minimax_model_ui.js"
        ).read_text(encoding="utf-8")
        required_fragments = (
            'const QWEN_NODE_NAME = "Qwen_Image_3_0"',
            'const MINIMAX_NODE_NAME = "Minimax_H3_OW_Video"',
            'const MINIMAX_FAST_NODE_NAME = "Minimax_H3_OW_Fast_Video"',
            'from "./dynamic_widget_ui.js"',
            'String(model).endsWith("-i2i")',
            'sizingMode === "ratio"',
            'sizingMode === "custom_size"',
            'isQwenI2I(model) && /^image[1-3]$/.test(input.name)',
            'model.endsWith("-r2v-fast")',
            'model.includes("-i2v") || model.includes("-r2v")',
            'Number(imageMatch[1]) <= maxImages',
            'function scheduleQwenMinimaxRefresh(node, refresh)',
            'requestAnimationFrame(() =>',
            "setSeedanceInputVisible as setInputVisible",
            "setInputVisible(node, input, allowed)",
            'wrapRefreshWidget(this, "model"',
            'wrapRefreshWidget(this, "sizing_mode"',
            "resizeSeedanceNode(node, 380)",
            "originalOnConfigure?.apply(this, arguments)",
            "originalOnConnectionsChange?.apply(this, arguments)",
            "originalOnAfterGraphConfigured?.apply(this, arguments)",
            "scheduleQwenMinimaxRefresh(this, refresh)",
        )
        for fragment in required_fragments:
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, source)

    def test_hailuo_h3_ui_enforces_model_specific_inputs(self):
        source = (
            PLUGIN_ROOT / "web" / "js" / "hailuo_h3_model_ui.js"
        ).read_text(encoding="utf-8")
        required_fragments = (
            'const HAILUO_H3_NODE_NAME = "Hailuo_H3_Video"',
            'const T2V_MODEL = "hailuo-h3-t2v"',
            'const HAILUO_MEDIA_INPUT = /^(image[1-9]|video[1-3]|audio[1-3])$/',
            'from "./dynamic_widget_ui.js"',
            'model.endsWith("-i2v")',
            'model.endsWith("-multi")',
            'setWidgetVisible(widgetByName(node, "ratio"), !model.endsWith("-i2v"))',
            'return name === "image1" || name === "image2"',
            '/^(image[1-9]|video[1-3]|audio[1-3])$/.test(name)',
            "setSeedanceInputVisible as setInputVisible",
            "setInputVisible(node, input, inputAllowed(model, input.name))",
            "scheduleHailuoH3Refresh(node)",
            "resizeSeedanceNode(node, 420)",
            "originalOnConfigure?.apply(this, arguments)",
            "originalOnConnectionsChange?.apply(this, arguments)",
        )
        for fragment in required_fragments:
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, source)

    def test_flux3_ui_enforces_model_specific_inputs(self):
        source = (
            PLUGIN_ROOT / "web" / "js" / "flux3_model_ui.js"
        ).read_text(encoding="utf-8")
        required_fragments = (
            'const FLUX3_NODE_NAME = "Flux_3_Video"',
            'const MEDIA_SOCKET_INPUTS = new Set(["input_video", "api_config"])',
            'from "./dynamic_widget_ui.js"',
            'model.endsWith("-draft-enhance")',
            'model.endsWith("-i2v")',
            'model.endsWith("-v2v")',
            'setWidgetVisible(widgetByName(node, "prompt"), mode !== "draft-enhance")',
            'setWidgetVisible(widgetByName(node, "draft_cache"), mode === "draft-enhance")',
            'input.name === "input_video" || input.name === "video_url"',
            'return mode === "i2v" && Number(imageMatch[1]) <= nextImage',
            'setSeedanceInputVisible as setInputVisible',
            'scheduleFlux3Refresh(node)',
            'resizeSeedanceNode(node, 440)',
            'originalOnConfigure?.apply(this, arguments)',
            'originalOnConnectionsChange?.apply(this, arguments)',
        )
        for fragment in required_fragments:
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, source)

    def test_dynamic_widget_helper_uses_frontend_compatible_hidden_type(self):
        helper = (
            PLUGIN_ROOT / "web" / "js" / "dynamic_widget_ui.js"
        ).read_text(encoding="utf-8")
        required_fragments = (
            'const CONVERTED_WIDGET_PREFIX = "converted-widget"',
            '`${CONVERTED_WIDGET_PREFIX}:seedance-hidden`',
            'type !== DYNAMIC_HIDDEN_WIDGET_TYPE',
            'hasOwn(widget, "origType")',
            "widget.type = nextType",
            "widget.computeSize = nextComputeSize",
            "const HIDDEN_INPUT_OFFSET = -100000",
            "setSeedanceInputVisible(node, input, visible)",
            "const shouldShow = Boolean(visible || input.link != null)",
            "input.pos = [HIDDEN_INPUT_OFFSET, HIDDEN_INPUT_OFFSET]",
            "node.getConnectionPos = function (isInput, slotNumber, out)",
            "const visibleInputs = inputs.filter(",
            "originalGetConnectionPos.call(",
            "originalGetConnectionPos.apply(this, arguments)",
            "node.computeSize = function ()",
            "originalComputeSize.apply(this, arguments)",
            "syncSeedanceConcreteInputVisibility(node)",
            "const concreteInputs = node?._concreteInputs",
            "candidate?.name === concreteInput?.name",
            "currentWidget?.name === HIDDEN_INPUT_WIDGET_NAME",
            'concreteInput.widget = { name: HIDDEN_INPUT_WIDGET_NAME }',
            "concreteInput.alwaysVisible = original.hadWidget",
            "node._setConcreteSlots = function ()",
            "node.drawSlots = function ()",
            "setSeedanceRawInputHidden(input, nextHidden)",
            "input.widget = { name: HIDDEN_INPUT_WIDGET_NAME }",
            "node.onSerialize = function (serialized)",
            "delete serializedInput.widget",
            "delete serializedInput.pos",
            "cancelAnimationFrame(node.seedanceDynamicResizeFrame)",
            "resizeSeedanceNode(node, minimumWidth = 320, inputRows = null)",
        )
        for fragment in required_fragments:
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, helper)

        dynamic_sources = [
            (PLUGIN_ROOT / "web" / "js" / name).read_text(encoding="utf-8")
            for name in (
                "zhenzhen_model_ui.js",
                "hailuo_h3_model_ui.js",
                "suno_action_ui.js",
                "flowmusic_action_ui.js",
                "midjourney_action_ui.js",
                "qwen_minimax_model_ui.js",
            )
        ]
        for source in dynamic_sources:
            self.assertIn('from "./dynamic_widget_ui.js"', source)
            self.assertNotIn('widget.type = "hidden"', source)
            self.assertNotIn("input.hidden = !", source)

    def test_hailuo_h3_workflows_cover_all_six_models(self):
        workflow_names = {
            "海螺hailuo-h3文生视频.json": "hailuo-h3-t2v",
            "海螺hailuo-h3图生视频首尾帧.json": "hailuo-h3-i2v",
            "海螺hailuo-h3多模态参考生视频.json": "hailuo-h3-multi",
            "海螺hailuo-h3-global文生视频.json": "hailuo-h3-global-t2v",
            "海螺hailuo-h3-global图生视频首尾帧.json": "hailuo-h3-global-i2v",
            "海螺hailuo-h3-global多模态参考生视频.json": "hailuo-h3-global-multi",
        }
        expected_inputs = (
            [f"image{index}" for index in range(1, 10)]
            + [f"video{index}" for index in range(1, 4)]
            + [f"audio{index}" for index in range(1, 4)]
            + ["api_config"]
        )

        for workflow_name, model in workflow_names.items():
            workflow = json.loads(
                (PLUGIN_ROOT / "examples" / workflow_name).read_text(encoding="utf-8")
            )
            node = next(
                item for item in workflow["nodes"]
                if item["type"] == "Hailuo_H3_Video"
            )
            self.assertEqual(node["widgets_values"][:5], [
                model,
                node["widgets_values"][1],
                "5",
                "768P",
                "16:9",
            ])
            self.assertEqual([item["name"] for item in node["inputs"]], expected_inputs)
            incoming_media = {
                link[5]
                for link in workflow["links"]
                if link[3] == node["id"] and link[5] in {"IMAGE", "VIDEO", "AUDIO"}
            }
            if model.endswith("-t2v"):
                self.assertEqual(incoming_media, set())
            elif model.endswith("-i2v"):
                self.assertEqual(incoming_media, {"IMAGE"})
                self.assertEqual(sum(
                    1 for link in workflow["links"]
                    if link[3] == node["id"] and link[5] == "IMAGE"
                ), 2)
            else:
                self.assertEqual(incoming_media, {"IMAGE", "VIDEO", "AUDIO"})

    def test_zhenzhen_g2_and_lowprice_workflows_match_model_contracts(self):
        workflow_names = (
            "zhenzhen-image-g2文生图.json",
            "zhenzhen-image-g2图像编辑.json",
            "zhenzhen-image-g-v2-lowprice文生图.json",
            "zhenzhen-image-g-v2-lowprice图像编辑.json",
        )
        for workflow_name in workflow_names:
            workflow = json.loads(
                (PLUGIN_ROOT / "examples" / workflow_name).read_text(encoding="utf-8")
            )
            node = next(
                item for item in workflow["nodes"]
                if item["type"] == "Zhenzhen_Image_G2"
            )
            self.assertEqual(
                [item["name"] for item in node["inputs"]],
                [f"image{index}" for index in range(1, 17)] + ["api_config"],
            )
            config_link = next(
                link for link in workflow["links"]
                if link[3] == node["id"] and link[5] == "SEEDANCE_CONFIG"
            )
            self.assertEqual(config_link[4], 16)
            self.assertEqual(len(node["widgets_values"]), 7)
            model, _, resolution, ratio, size, custom_size, n = node["widgets_values"]
            self.assertEqual(size, "1:1" if "图像编辑" in workflow_name else "16:9")
            self.assertEqual(custom_size, "")
            self.assertEqual(n, 1)
            if model == "zhenzhen-image-g-v2-lowprice":
                self.assertEqual(resolution, "2k")
                self.assertEqual(ratio, "adaptive")
            else:
                self.assertEqual(resolution, "1k")

    def test_nano_banana_and_v31_lite_workflows_are_complete(self):
        expected_nb = {
            f"{model}{mode}.json"
            for model in (
                "zhenzhen-image-nb-flash",
                "zhenzhen-image-nb-2",
                "zhenzhen-image-nb-2-lite",
                "zhenzhen-image-nb-pro",
            )
            for mode in ("文生图", "图像编辑")
        }
        actual_nb = {
            path.name
            for path in (PLUGIN_ROOT / "examples").glob("zhenzhen-image-nb-*.json")
            if any(
                item["type"] == "Zhenzhen_Image_NB"
                for item in json.loads(path.read_text(encoding="utf-8"))["nodes"]
            )
        }
        self.assertEqual(actual_nb, expected_nb)

        for workflow_name in sorted(expected_nb):
            workflow = json.loads(
                (PLUGIN_ROOT / "examples" / workflow_name).read_text(encoding="utf-8")
            )
            node = next(
                item for item in workflow["nodes"]
                if item["type"] == "Zhenzhen_Image_NB"
            )
            expected_model = workflow_name.removesuffix("文生图.json").removesuffix("图像编辑.json")
            self.assertEqual(node["widgets_values"][0], expected_model)
            self.assertEqual(
                [item["name"] for item in node["inputs"]],
                [f"image{index}" for index in range(1, 15)] + ["api_config"],
            )
            config_link = next(
                link for link in workflow["links"]
                if link[3] == node["id"] and link[5] == "SEEDANCE_CONFIG"
            )
            self.assertEqual(config_link[4], 14)
            image_links = [
                link for link in workflow["links"]
                if link[3] == node["id"] and link[5] == "IMAGE"
            ]
            self.assertEqual(len(image_links), 1 if "图像编辑" in workflow_name else 0)
            if image_links:
                self.assertEqual(image_links[0][4], 0)

        lite_path = PLUGIN_ROOT / "examples" / "zhenzhen-video-v31-lite文生视频.json"
        workflow = json.loads(lite_path.read_text(encoding="utf-8"))
        node = next(
            item for item in workflow["nodes"]
            if item["type"] == "Zhenzhen_Video_V31"
        )
        self.assertEqual(node["widgets_values"][:5], [
            "zhenzhen-video-v31-lite",
            "a paper airplane gliding through warm sunrise clouds, smooth cinematic camera movement",
            "8",
            "720p",
            "16:9",
        ])
        self.assertEqual(
            [item["name"] for item in node["inputs"]],
            ["image1", "image2", "image3", "api_config"],
        )

        for workflow_path in sorted(
            (PLUGIN_ROOT / "examples").glob("zhenzhen-video-v31-*.json")
        ):
            workflow = json.loads(workflow_path.read_text(encoding="utf-8"))
            node = next(
                item for item in workflow["nodes"]
                if item["type"] == "Zhenzhen_Video_V31"
            )
            self.assertEqual(node["widgets_values"][2], "8")
            self.assertEqual(
                [item["name"] for item in node["inputs"]],
                ["image1", "image2", "image3", "api_config"],
            )
            config_link = next(
                link for link in workflow["links"]
                if link[3] == node["id"] and link[5] == "SEEDANCE_CONFIG"
            )
            self.assertEqual(config_link[4], 3)

    def test_example_workflows_do_not_store_runtime_secrets_or_results(self):
        forbidden_patterns = {
            "api_key": re.compile(r"sk-[A-Za-z0-9_-]{16,}", re.IGNORECASE),
            "task_id": re.compile(r"task_[A-Za-z0-9]{16,}", re.IGNORECASE),
            "signed_url": re.compile(
                r"(?:q-signature|x-amz-signature|x-tos-signature)=",
                re.IGNORECASE,
            ),
        }
        for workflow_path in sorted((PLUGIN_ROOT / "examples").glob("*.json")):
            source = workflow_path.read_text(encoding="utf-8")
            workflow = json.loads(source)
            for name, pattern in forbidden_patterns.items():
                with self.subTest(workflow=workflow_path.name, pattern=name):
                    self.assertIsNone(pattern.search(source))
            for node in workflow.get("nodes", []):
                if node.get("type") != "easy showAnything":
                    continue
                for value in node.get("widgets_values", []):
                    with self.subTest(workflow=workflow_path.name, node=node.get("id")):
                        self.assertFalse(value)


if __name__ == "__main__":
    unittest.main()
