import { app } from "../../../scripts/app.js";
import { originalSeedanceNodeName } from "./concurrent_node_ui.js";
import { resizeSeedanceNode, setSeedanceInputVisible, setSeedanceWidgetVisible } from "./dynamic_widget_ui.js";

const KEYS = new Set([
    "Seedance_2_5_LowPrice",
    "ComfyUI_Character_Card",
    "ComfyUI_H3_SelfLift_Scene",
    "ComfyUI_H3_Audio",
    "ComfyUI_H3_Character_Swap",
    "ComfyUI_H3_Continue",
    "ComfyUI_H3_Person_Swap",
    "ComfyUI_H3_SelfLift_MV",
    "ComfyUI_Wan_Animate_Motion",
    "Minimax_H3_Tudou_Drama",
    "Minimax_H3_ComfyUI_CharSwap", "Minimax_H3_ComfyUI_Wuxi", "Minimax_H3_ComfyUI_Max_10020", "Minimax_H3_ComfyUI_Max_10021",
    "Minimax_H3_ComfyUI_Max_10020_Token", "Minimax_H3_ComfyUI_Max_10021_Token",
    "Minimax_H3_ComfyUI_CharSwap_Token", "Minimax_H3_ComfyUI_Digital_Human", "Minimax_H3_ComfyUI_Digital_Human_Token",
    "Minimax_H3_ComfyUI_Turbo_1MP", "Minimax_H3_ComfyUI_Ref_768p", "Minimax_H3_ComfyUI_Wuxia_1440p",
]);
const INSTALLED = Symbol("seedanceH3ComfyUI");

function refresh(node, key) {
    const widget = (name) => node.widgets?.find((item) => item.name === name);
    for (const family of ["image", "video", "audio"]) {
        const inputs = (node.inputs ?? []).filter((input) => new RegExp(`^${family}\\d+$`).test(input.name));
        const last = Math.max(0, ...inputs.filter((input) => input.link != null).map((input) => Number(input.name.slice(family.length))));
        for (const input of inputs) setSeedanceInputVisible(node, input, Number(input.name.slice(family.length)) <= last + 1);
    }
    if (key === "Minimax_H3_ComfyUI_CharSwap" || key === "Minimax_H3_ComfyUI_CharSwap_Token"
        || key === "Minimax_H3_ComfyUI_Digital_Human") {
        const frames = widget("duration_mode")?.value === "frames";
        setSeedanceWidgetVisible(widget("seconds"), !frames);
        setSeedanceWidgetVisible(widget("frames"), frames);
    }
    if (key === "Minimax_H3_ComfyUI_CharSwap") {
        const resolution = widget("resolution")?.value, ratio = widget("ratio");
        const values = resolution === "auto" ? ["auto"] : ["auto", "16:9", "9:16", ...(resolution === "768p" ? ["1:1", "4:3", "3:4", "21:9"] : [])];
        if (ratio) {
            ratio.options ??= {}; ratio.options.values = values;
            if (!values.includes(ratio.value) && !Object.hasOwn(ratio, "origType") && !node.inputs?.some((input) => input.name === "ratio" && input.link != null)) ratio.value = "auto";
        }
    }
    if (key === "ComfyUI_H3_Continue" || key === "ComfyUI_H3_Person_Swap") {
        const link = (name) => node.inputs?.some(i => i.name === name && i.link != null);
        const previous = node.inputs?.find(i => i.name === "previous_video");
        if (previous) setSeedanceInputVisible(node, previous, link("context_enabled") || !!widget("context_enabled")?.value);
        const duration = widget("duration_seconds");
        if (key === "ComfyUI_H3_Person_Swap" && duration && !link("duration_seconds")) {
            const onlyFive = !link("resolution") && ["1.5MP", "2MP"].includes(widget("resolution")?.value);
            duration.options ??= {};
            duration.options.max = onlyFive ? 5 : 15;
            if (onlyFive) duration.value = 5;
        }
    }
    if (key === "ComfyUI_Wan_Animate_Motion") {
        const cap = widget("frame_load_cap");
        if (cap && !node.inputs?.some(i => i.name === "frame_load_cap" && i.link != null)) {
            const linked = node.inputs?.some(i => i.name === "reference_resolution" && i.link != null);
            cap.options ??= {};
            cap.options.max = !linked && widget("reference_resolution")?.value === 640 ? 720 : 1080;
            if (cap.value > cap.options.max) cap.value = cap.options.max;
        }
    }
    resizeSeedanceNode(node, 500);
}

function install(node, key) {
    if (node[INSTALLED]) return;
    node[INSTALLED] = true;
    node.seedanceH3ComfyRefresh = () => {
        if (node.seedanceH3ComfyFrame != null) cancelAnimationFrame(node.seedanceH3ComfyFrame);
        node.seedanceH3ComfyFrame = requestAnimationFrame(() => { node.seedanceH3ComfyFrame = null; refresh(node, key); });
    };
    for (const field of ["duration_mode", "resolution", "context_enabled", "reference_resolution"]) {
        const widget = node.widgets?.find((item) => item.name === field);
        if (!widget) continue;
        const previous = widget.callback;
        widget.callback = function (...args) { const result = previous?.apply(this, args); node.seedanceH3ComfyRefresh(); return result; };
    }
    node.seedanceH3ComfyRefresh();
}

app.registerExtension({
    name: "ComfyUI_Seedance.H3ComfyUI",
    async beforeRegisterNodeDef(nodeType, nodeData) {
        const key = originalSeedanceNodeName(nodeData.name);
        if (!KEYS.has(key)) return;
        const created = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function () { const result = created?.apply(this, arguments); install(this, key); return result; };
        for (const hook of ["onConfigure", "onConnectionsChange", "onAfterGraphConfigured"]) {
            const previous = nodeType.prototype[hook];
            nodeType.prototype[hook] = function () { const result = previous?.apply(this, arguments); this.seedanceH3ComfyRefresh?.(); return result; };
        }
    },
    async nodeCreated(node) {
        const key = originalSeedanceNodeName(node.comfyClass ?? node.constructor?.comfyClass ?? node.type);
        if (KEYS.has(key)) install(node, key);
    },
});
