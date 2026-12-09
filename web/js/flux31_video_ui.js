import { app } from "../../../scripts/app.js";
import { originalSeedanceNodeName } from "./concurrent_node_ui.js";
import { resizeSeedanceNode, setSeedanceInputVisible } from "./dynamic_widget_ui.js";

const KEY = "Flux_3_1_Video";
const MATERIAL = /^(image|video|audio)(\d+)$/;
const MAX = 8;
const frame = Symbol("seedanceFlux31Frame");
const installed = Symbol("seedanceFlux31ModelHook");

function refresh(node) {
    const inputs = node.inputs ?? [];
    const choice = node.widgets?.find(w => w.name === "generation_type");
    const linkedMode = inputs.some(s => s.name === "generation_type" && s.link != null);
    const mode = linkedMode ? "auto" : choice?.value;
    const last = { image: 0, video: 0, audio: 0 };
    let total = 0;
    for (const slot of inputs) {
        const match = MATERIAL.exec(slot.name);
        if (match && slot.link != null) {
            total++;
            last[match[1]] = Math.max(last[match[1]], Number(match[2]));
        }
    }
    for (const slot of inputs) {
        const match = MATERIAL.exec(slot.name);
        if (!match) continue;
        const [, type, raw] = match;
        const index = Number(raw);
        let visible = total < MAX && index <= last[type] + 1;
        if (mode === "text") visible = false;
        if (mode === "frame") visible = type === "image" && index === 1;
        slot.label = mode === "frame" && slot.name === "image1" ? "image1 (首帧 / start)" : slot.name;
        // The shared helper keeps already connected slots visible even in an incompatible mode.
        setSeedanceInputVisible(node, slot, visible);
    }
    resizeSeedanceNode(node, 480);
}

function schedule(node) {
    if (node[frame] != null) cancelAnimationFrame(node[frame]);
    node[frame] = requestAnimationFrame(() => {
        node[frame] = null;
        refresh(node);
    });
}

app.registerExtension({
    name: "ComfyUI_Seedance.Flux31Video",
    async beforeRegisterNodeDef(nodeType, nodeData) {
        if (originalSeedanceNodeName(nodeData.name) !== KEY) return;
        for (const hook of ["onConfigure", "onConnectionsChange", "onAfterGraphConfigured"]) {
            const previous = nodeType.prototype[hook];
            nodeType.prototype[hook] = function (...args) {
                const out = previous?.apply(this, args);
                schedule(this);
                return out;
            };
        }
    },
    async nodeCreated(node) {
        if (originalSeedanceNodeName(node.comfyClass ?? node.constructor?.comfyClass ?? node.type) !== KEY) return;
        if (!node[installed]) {
            node[installed] = true;
            const widget = node.widgets?.find(w => w.name === "generation_type");
            if (widget) {
                const previous = widget.callback;
                widget.callback = function (...args) {
                    const out = previous?.apply(this, args);
                    schedule(node);
                    return out;
                };
            }
        }
        schedule(node);
    },
});
