import { app } from "../../../scripts/app.js";
import { originalSeedanceNodeName } from "./concurrent_node_ui.js";
import { resizeSeedanceNode, setSeedanceInputVisible, setSeedanceWidgetVisible } from "./dynamic_widget_ui.js";

const targets = new Set([
    "Qwen_Image_3_5", "Drama_Script", "Smart_Erase", "ComfyUI_H3_Dasiwa_Avatar",
    "ComfyUI_EverWorld_Omni_1", "ComfyUI_H3_Dasiwa_V6", "ComfyUI_H3_Singularity_V3",
    "ComfyUI_H3_Video_Edit", "Magi_2_5",
]);
const material = /^(image|video|audio)(\d+)$/;
const scheduled = Symbol("seedanceStudioFrame");
const installed = Symbol("seedanceStudioControls");

function refresh(node, key) {
    const inputs = node.inputs ?? [];
    const widget = name => node.widgets?.find(w => w.name === name);
    const linked = name => inputs.some(i => i.name === name && i.link != null);
    const is = (name, value) => linked(name) || widget(name)?.value === value;
    const show = (name, flag) => setSeedanceWidgetVisible(widget(name), linked(name) || flag);
    const qwen = key === "Qwen_Image_3_5";
    const edit = qwen && is("model", "qwen-image-3.5-i2i");
    if (qwen) {
        for (const k of ["width", "height"]) show(k, is("size_mode", "custom"));
        for (const k of ["ratio", "resolution"]) show(k, is("size_mode", "ratio"));
        show("prompt_extend_mode", is("prompt_extend", true));
        show("consistent_edit", edit);
    }
    if (key === "Smart_Erase") show("erase_hint_rules", is("mode", "manual"));
    if (key === "ComfyUI_H3_Singularity_V3") {
        const duration = widget("duration_seconds");
        if (duration?.options && !linked("duration_seconds")) {
            duration.options.max = is("resolution", "0.3MP") ? 25 : 15;
            if (duration.value > duration.options.max) duration.value = duration.options.max;
        }
    }
    const last = { image: 0, audio: 0, video: 0 };
    for (const input of inputs) {
        const m = material.exec(input.name);
        if (m && input.link != null) last[m[1]] = Math.max(last[m[1]], Number(m[2]));
    }
    for (const input of inputs) {
        const m = material.exec(input.name);
        if (m) setSeedanceInputVisible(node, input, input.link != null || ((!qwen || edit) && +m[2] <= last[m[1]] + 1));
    }
    resizeSeedanceNode(node, 470);
}

function schedule(node, key) {
    if (node[scheduled] != null) cancelAnimationFrame(node[scheduled]);
    node[scheduled] = requestAnimationFrame(() => {
        node[scheduled] = null;
        refresh(node, key);
    });
}

app.registerExtension({
    name: "ComfyUI_Seedance.JanStudio",
    async beforeRegisterNodeDef(nodeType, data) {
        const key = originalSeedanceNodeName(data.name);
        if (!targets.has(key)) return;
        for (const hook of ["onConfigure", "onConnectionsChange", "onAfterGraphConfigured"]) {
            const previous = nodeType.prototype[hook];
            nodeType.prototype[hook] = function (...args) {
                const out = previous?.apply(this, args);
                schedule(this, key);
                return out;
            };
        }
    },
    async nodeCreated(node) {
        const key = originalSeedanceNodeName(node.comfyClass ?? node.constructor?.comfyClass ?? node.type);
        if (!targets.has(key)) return;
        if (!node[installed]) {
            node[installed] = true;
            for (const w of node.widgets ?? []) {
                if (!["model", "size_mode", "mode", "prompt_extend", "resolution"].includes(w.name)) continue;
                const previous = w.callback;
                w.callback = function (...args) {
                    const result = previous?.apply(this, args);
                    schedule(node, key);
                    return result;
                };
            }
        }
        schedule(node, key);
    },
});
