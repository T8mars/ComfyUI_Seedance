import { app } from "../../../scripts/app.js";
import { originalSeedanceNodeName } from "./concurrent_node_ui.js";
import {
    resizeSeedanceNode,
    setSeedanceInputVisible as setInputVisible,
    setSeedanceWidgetVisible as setWidgetVisible,
} from "./dynamic_widget_ui.js";

const MIDJOURNEY_NODE_NAME = "Midjourney_Multi_Action";
const MIDJOURNEY_CONCURRENT_IMAGE_NODE_NAME = "SeedanceConcurrent_Midjourney_Image_Submit";
const MIDJOURNEY_CONCURRENT_VIDEO_NODE_NAME = "SeedanceConcurrent_Midjourney_Video_Submit";
const ALWAYS_VISIBLE = new Set(["operation", "skip_error"]);
const OPERATION_LABELS = {
    "midjourney-imagine": "midjourney-imagine｜文生图 / 参考图生成",
    "midjourney-blend": "midjourney-blend｜2-4 张图片融合",
    "midjourney-describe": "midjourney-describe｜图片反推提示词",
    "midjourney-edits": "midjourney-edits｜图片编辑",
    "midjourney-upscale": "midjourney-upscale｜指定图片放大",
    "midjourney-variation": "midjourney-variation｜生成图片变体",
    "midjourney-high-variation": "midjourney-high-variation｜大幅变体",
    "midjourney-low-variation": "midjourney-low-variation｜轻微变体",
    "midjourney-reroll": "midjourney-reroll｜重新生成整组",
    "midjourney-zoom": "midjourney-zoom｜缩放扩图",
    "midjourney-pan": "midjourney-pan｜平移扩图",
    "midjourney-inpaint": "midjourney-inpaint｜进入局部重绘",
    "midjourney-modal": "midjourney-modal｜提交局部重绘",
    "midjourney-video": "midjourney-video｜图生视频 / 首尾帧",
    "midjourney-remix-strong": "midjourney-remix-strong｜强重塑",
    "midjourney-remix-subtle": "midjourney-remix-subtle｜弱重塑",
};
const OPERATION_BY_LABEL = Object.fromEntries(
    Object.entries(OPERATION_LABELS).map(([operation, label]) => [label, operation]),
);
const CONCURRENT_IMAGE_OPERATIONS = Object.keys(OPERATION_LABELS).filter(
    (operation) => ![
        "midjourney-describe",
        "midjourney-inpaint",
        "midjourney-video",
    ].includes(operation),
);
const SIZE_OPTIONS = [
    "1:1", "16:9", "9:16", "4:3", "3:4", "3:2", "2:3", "21:9", "custom",
];
const CUSTOM_SIZE_WIDGET_INDEX = 4;
const SEED_CONTROL_WIDGET_INDEX = 10;
// Historical layout ends at skip_error. New optional controls only append to it.
const LEGACY_WIDGET_VALUE_COUNT = 48;
const LEGACY_DIMENSION_VALUES = new Set(["unset", "SQUARE", "PORTRAIT", "LANDSCAPE"]);
const SEED_CONTROL_VALUES = new Set(["fixed", "increment", "decrement", "randomize"]);
const FRIENDLY_COMBOS = {
    speed: { values: ["relax", "fast", "turbo"], fallback: "relax" },
    dimensions: { values: ["SQUARE", "PORTRAIT", "LANDSCAPE"], fallback: "SQUARE" },
    quality: { values: ["1", "0.25", "0.5", "2"], fallback: "1" },
    direction: { values: ["right", "left", "up", "down"], fallback: "right" },
};
const IMAGE_FIELDS = [
    "image1", "image_url1",
    "image2", "image_url2",
    "image3", "image_url3",
    "image4", "image_url4",
];
const STRUCTURED_FIELDS = [
    "quality", "style", "version", "seed", "negative_prompt",
    "stylize", "chaos", "weird", "tile", "niji", "iw", "cw", "sw",
    "cref", "sref", "dref", "dw", "repeat", "raw", "draft", "hd",
    "stop", "extra", "personalize",
];

const ACTION_FIELDS = {
    "midjourney-imagine": [
        "prompt", "speed", "size", "custom_size", ...STRUCTURED_FIELDS, ...IMAGE_FIELDS,
        "metadata_json", "thinking",
    ],
    "midjourney-blend": [
        "speed", "size", "custom_size", ...IMAGE_FIELDS, "metadata_json",
    ],
    "midjourney-describe": [
        "speed", "image1", "image_url1", "metadata_json",
    ],
    "midjourney-edits": [
        "prompt", "speed", "size", "custom_size", ...STRUCTURED_FIELDS, ...IMAGE_FIELDS,
        "metadata_json",
    ],
    "midjourney-upscale": [
        "task_id", "index", "custom_id", "speed", "metadata_json",
    ],
    "midjourney-variation": [
        "task_id", "index", "custom_id", "speed", "metadata_json",
    ],
    "midjourney-high-variation": [
        "task_id", "index", "custom_id", "speed", "metadata_json",
    ],
    "midjourney-low-variation": [
        "task_id", "index", "custom_id", "speed", "metadata_json",
    ],
    "midjourney-reroll": [
        "task_id", "custom_id", "speed", "metadata_json",
    ],
    "midjourney-zoom": [
        "task_id", "index", "custom_id", "zoom_ratio", "speed",
        "metadata_json",
    ],
    "midjourney-pan": [
        "task_id", "index", "custom_id", "direction", "speed",
        "metadata_json",
    ],
    "midjourney-inpaint": [
        "task_id", "index", "custom_id", "speed", "metadata_json",
    ],
    "midjourney-modal": [
        "task_id", "prompt", "speed", "modal_mode", "mask", "mask_url",
        "metadata_json",
    ],
    "midjourney-video": [
        "prompt", "image1", "image_url1", "task_id", "index",
        "video_type", "animate_mode", "motion", "batch_size",
        "end_image", "end_url",
    ],
    "midjourney-remix-strong": [
        "task_id", "index", "prompt", "speed",
    ],
    "midjourney-remix-subtle": [
        "task_id", "index", "prompt", "speed",
    ],
};

const MANAGED_FIELDS = new Set(
    Object.values(ACTION_FIELDS).flat().concat([...ALWAYS_VISIBLE]),
);

function widgetByName(node, name) {
    return node.widgets?.find((widget) => widget.name === name);
}

function setComboValues(widget, values) {
    if (!widget) {
        return;
    }
    widget.options = widget.options ?? {};
    widget.options.values = [...values];
}

function normalizeOperationWidget(node) {
    const widget = widgetByName(node, "operation");
    if (!widget) {
        return;
    }
    const rawValue = String(widget.value ?? "");
    const allowed = node.seedanceMidjourneyAllowedOperations ?? Object.keys(OPERATION_LABELS);
    const requested = OPERATION_BY_LABEL[rawValue] ?? rawValue;
    const operation = allowed.includes(requested) ? requested : allowed[0];
    widget.value = OPERATION_LABELS[operation];
    setComboValues(widget, allowed.map((name) => OPERATION_LABELS[name]));
}

function normalizeSizeWidget(node) {
    const widget = widgetByName(node, "size");
    const customWidget = widgetByName(node, "custom_size");
    if (!widget) {
        return;
    }
    const rawValue = String(widget.value ?? "").trim();
    if (SIZE_OPTIONS.includes(rawValue)) {
        widget.value = rawValue;
    } else if (/^\d+:\d+$/.test(rawValue)) {
        widget.value = "custom";
        if (customWidget) {
            customWidget.value = rawValue;
        }
    } else {
        widget.value = "1:1";
    }
    setComboValues(widget, SIZE_OPTIONS);
}

function normalizeFriendlyWidgets(node, versionSpec) {
    normalizeOperationWidget(node);
    normalizeSizeWidget(node);
    const version = widgetByName(node, "version");
    if (version) {
        version.label = "模型版本 / Model version";
        // Authoritative list is shared by the ordinary and concurrent backends.
        if (Array.isArray(versionSpec?.[0])) node.seedanceMjVersions = versionSpec[0];
    }
    const niji = widgetByName(node, "niji");
    if (niji) niji.label = "niji (legacy)";
    const thinking = widgetByName(node, "thinking");
    if (thinking) thinking.label = "思考模式 / Thinking (V9)";
    for (const [name, config] of Object.entries(FRIENDLY_COMBOS)) {
        const widget = widgetByName(node, name);
        if (!widget) {
            continue;
        }
        if (!config.values.includes(String(widget.value ?? ""))) {
            widget.value = config.fallback;
        }
        setComboValues(widget, config.values);
    }
}

function migrateLegacyWidgetValues(config) {
    const values = config?.widgets_values;
    if (!Array.isArray(values)) {
        return false;
    }
    const savedCount = values.length;
    const at = (index) => String(values[index] ?? "");
    if (LEGACY_DIMENSION_VALUES.has(at(CUSTOM_SIZE_WIDGET_INDEX))
        || (values.length < LEGACY_WIDGET_VALUE_COUNT && !LEGACY_DIMENSION_VALUES.has(at(CUSTOM_SIZE_WIDGET_INDEX + 1)))) {
        values.splice(CUSTOM_SIZE_WIDGET_INDEX, 0, "");
    }
    if (values.length === LEGACY_WIDGET_VALUE_COUNT - 1 && !SEED_CONTROL_VALUES.has(at(SEED_CONTROL_WIDGET_INDEX))) {
        // Existing examples already have custom_size, but predate the serialized seed control.
        values.splice(SEED_CONTROL_WIDGET_INDEX, 0, "randomize");
    }
    return values.length !== savedCount;
}

function restoreWidgetValues(node, values) {
    // ComfyUI fills the widgets before onConfigure runs, so a repaired list has to be applied again.
    let index = 0;
    for (const widget of node.widgets ?? []) {
        if (widget.serialize === false) {
            continue;
        }
        if (index >= values.length) {
            break;
        }
        widget.value = values[index];
        index += 1;
    }
}

function linked(node, name) {
    return node.inputs?.some(input => input.name === name && input.link != null);
}

function syncV9Controls(node, operation, versionLinked) {
    const version = widgetByName(node, "version");
    const speed = widgetByName(node, "speed");
    const editing = operation === "midjourney-edits";
    if (version && node.seedanceMjVersions) {
        setComboValues(version, editing
            ? node.seedanceMjVersions.filter(value => value !== "9")
            : node.seedanceMjVersions);
        if (editing && !versionLinked && version.value === "9") version.value = "8.2";
    }
    const selection = String(version?.value ?? "");
    const flags = ["prompt", "extra"].map(k => linked(node, k) ? "" : widgetByName(node, k)?.value ?? "").join(" ");
    const nativeV9 = (!selection || selection === "unset") && /(?:^|\s)--(?:v|version)(?:\s+|=)9(?=\s|$)/i.test(flags);
    const v9 = operation === "midjourney-imagine" && !versionLinked && (selection === "9" || nativeV9);
    // Force Fast only on the local selector. Never overwrite an upstream speed.
    if (speed && !linked(node, "speed")) {
        if (v9) {
            node.seedanceMjPreviousSpeed ??= speed.value;
            speed.value = "fast";
            setComboValues(speed, ["fast"]);
        } else if (node.seedanceMjPreviousSpeed != null) {
            speed.value = node.seedanceMjPreviousSpeed;
            delete node.seedanceMjPreviousSpeed;
            setComboValues(speed, FRIENDLY_COMBOS.speed.values);
        }
    }
    return v9;
}

function activeFields(node) {
    const operationWidget = widgetByName(node, "operation");
    const operationValue = String(
        operationWidget?.value ?? OPERATION_LABELS["midjourney-imagine"],
    );
    const operation = OPERATION_BY_LABEL[operationValue] ?? operationValue;
    const fields = new Set(ACTION_FIELDS[operation] ?? []);
    for (const name of ALWAYS_VISIBLE) {
        fields.add(name);
    }

    if (operation === "midjourney-modal") {
        const modeWidget = widgetByName(node, "modal_mode");
        if (String(modeWidget?.value ?? "region") === "outpaint") {
            fields.delete("mask");
            fields.delete("mask_url");
        }
    }
    if (String(widgetByName(node, "size")?.value ?? "1:1") !== "custom") {
        fields.delete("custom_size");
    }
    const versionLinked = linked(node, "version");
    const v9 = syncV9Controls(node, operation, versionLinked);
    if (!v9 && !versionLinked) fields.delete("thinking");
    if (v9) {
        // A user can clear an incompatible saved value without switching models.
        for (const name of ["draft", "niji"]) {
            if (!widgetByName(node, name)?.value) fields.delete(name);
        }
    }
    const version = String(widgetByName(node, "version")?.value ?? "").trim();
    const prompt = String(widgetByName(node, "prompt")?.value ?? "");
    const extra = String(widgetByName(node, "extra")?.value ?? "");
    const explicitVersionFlag = /(?:^|\s)--(?:niji|v|version)(?:\s+|=)\d+(?:\.\d+)?(?=\s|$)/i.test(prompt + " " + extra);
    const niji = widgetByName(node, "niji")?.value && !linked(node, "niji");
    const directNiji = /^niji [678]$/.test(version);
    if (directNiji && !versionLinked) fields.delete("niji");
    const niji8 = version === "niji 8" || (niji && (version === "8" || ((!version || version === "unset") && !explicitVersionFlag)))
        || (!directNiji && /(?:^|\s)--niji\s+8(?=\s|$)/i.test(prompt));
    if ((niji8 || v9) && !versionLinked) {
        fields.delete("quality");
        // Leave any already-set incompatible controls accessible so they can be cleared without losing saved values.
        for (const [name, minimum] of [["cw", -1], ["dw", -1], ["stop", 0]]) {
            if (Number(widgetByName(node, name)?.value ?? minimum) <= minimum) fields.delete(name);
        }
        for (const name of ["cref", "dref"]) {
            if (!String(widgetByName(node, name)?.value ?? "").trim()) fields.delete(name);
        }
    }
    return fields;
}

function refreshMidjourneyNode(node) {
    const fields = activeFields(node);
    for (const widget of node.widgets ?? []) {
        if (MANAGED_FIELDS.has(widget.name)) {
            setWidgetVisible(widget, fields.has(widget.name));
        }
    }

    for (const input of node.inputs ?? []) {
        if (!MANAGED_FIELDS.has(input.name)) {
            continue;
        }
        setInputVisible(node, input, fields.has(input.name));
    }

    resizeSeedanceNode(node, 340);
}

function wrapRefreshWidget(node, name) {
    const widget = node.widgets?.find((candidate) => candidate.name === name);
    if (!widget || widget.seedanceMidjourneyCallback) {
        return;
    }
    const originalCallback = widget.callback;
    widget.callback = (...args) => {
        const callbackResult = originalCallback?.apply(widget, args);
        if (name === "version" && !node.seedanceMidjourneyConfiguring) {
            const choice = String(widget.value ?? "");
            const niji = widgetByName(node, "niji");
            // An explicit menu selection replaces the old toggle, but saved values and input links survive.
            if (choice && choice !== "unset" && niji
                && !linked(node, "niji")) {
                niji.value = false;
            }
        }
        refreshMidjourneyNode(node);
        return callbackResult;
    };
    widget.seedanceMidjourneyCallback = true;
}

app.registerExtension({
    name: "ComfyUI_Seedance.MidjourneyActionUI",
    async beforeRegisterNodeDef(nodeType, nodeData) {
        if (originalSeedanceNodeName(nodeData.name) !== MIDJOURNEY_NODE_NAME) {
            return;
        }
        const allowedOperations = (
            nodeData.name === MIDJOURNEY_CONCURRENT_IMAGE_NODE_NAME
                ? CONCURRENT_IMAGE_OPERATIONS
                : nodeData.name === MIDJOURNEY_CONCURRENT_VIDEO_NODE_NAME
                    ? ["midjourney-video"]
                    : null
        );

        const versionSpec = nodeData.input?.required?.version;
        const originalOnNodeCreated = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function () {
            const result = originalOnNodeCreated?.apply(this, arguments);
            this.seedanceMidjourneyAllowedOperations = allowedOperations;
            normalizeFriendlyWidgets(this, versionSpec);
            wrapRefreshWidget(this, "operation");
            wrapRefreshWidget(this, "modal_mode");
            wrapRefreshWidget(this, "size");
            wrapRefreshWidget(this, "version");
            wrapRefreshWidget(this, "niji");
            wrapRefreshWidget(this, "prompt");
            wrapRefreshWidget(this, "extra");
            wrapRefreshWidget(this, "draft");
            refreshMidjourneyNode(this);
            return result;
        };

        const originalOnConfigure = nodeType.prototype.onConfigure;
        nodeType.prototype.onConfigure = function () {
            this.seedanceMidjourneyAllowedOperations = allowedOperations;
            delete this.seedanceMjPreviousSpeed;
            if (migrateLegacyWidgetValues(arguments[0])) {
                restoreWidgetValues(this, arguments[0].widgets_values);
            }
            this.seedanceMidjourneyConfiguring = true;
            try {
                const result = originalOnConfigure?.apply(this, arguments);
                normalizeFriendlyWidgets(this, versionSpec);
                refreshMidjourneyNode(this);
                return result;
            } finally {
                this.seedanceMidjourneyConfiguring = false;
            }
        };

        const originalOnConnectionsChange = nodeType.prototype.onConnectionsChange;
        nodeType.prototype.onConnectionsChange = function () {
            const result = originalOnConnectionsChange?.apply(this, arguments);
            refreshMidjourneyNode(this);
            return result;
        };
    },
});
