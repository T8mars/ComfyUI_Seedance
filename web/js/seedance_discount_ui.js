import { app } from "../../../scripts/app.js";
import { originalSeedanceNodeName } from "./concurrent_node_ui.js";
import { resizeSeedanceNode, setSeedanceInputVisible, setSeedanceWidgetVisible } from "./dynamic_widget_ui.js";

const KEYS = new Map([["Seedance_2_0_Discount_Video", 12], ["Seedance_2_5_Discount_Video", 50], ["Seedance_2_6_Discount_Video", 2]]);
const MATERIAL = /^(image|video|audio)(\d+)$/;
const installed = Symbol("seedanceDiscountRefresh");
const pending = Symbol("seedanceDiscountFrame");

function refresh(node, cap) {
    const inputs = node.inputs ?? [];
    const widget = (name) => node.widgets?.find((item) => item.name === name);
    const linkedModel = inputs.some(s => s.name === "model" && s.link != null);
    // With a converted model input the value is not known on the frontend.
    const mode = linkedModel ? "multi" : String(widget("model")?.value).split("-").at(-1);
    const last = { image: 0, video: 0, audio: 0 };
    let count = 0;
    for (const input of inputs) {
        const match = MATERIAL.exec(input.name);
        if (match && input.link != null) {
            count++;
            last[match[1]] = Math.max(last[match[1]], Number(match[2]));
        }
    }
    for (const input of inputs) {
        const match = MATERIAL.exec(input.name);
        if (!match) continue;
        const [, family, raw] = match;
        const index = Number(raw);
        let visible = false;
        if (mode === "i2v") visible = family === "image" && index <= Math.min(2, last.image + 1);
        if (mode === "multi") visible = count < cap && index <= last[family] + 1;
        input.label = mode === "i2v" && family === "image" && index <= 2
            ? (index === 1 ? "image1 (首帧 / start)" : "image2 (尾帧 / end)") : input.name;
        setSeedanceInputVisible(node, input, visible);
    }
    setSeedanceWidgetVisible(widget("ratio"), mode !== "i2v");
    resizeSeedanceNode(node, 450);
}

function schedule(node, cap) {
    if (node[pending] != null) cancelAnimationFrame(node[pending]);
    node[pending] = requestAnimationFrame(() => {
        node[pending] = null;
        refresh(node, cap);
    });
}

app.registerExtension({
    name: "ComfyUI_Seedance.DiscountVideo",
    async beforeRegisterNodeDef(nodeType, nodeData) {
        const cap = KEYS.get(originalSeedanceNodeName(nodeData.name));
        if (!cap) return;
        for (const hook of ["onConfigure", "onConnectionsChange", "onAfterGraphConfigured"]) {
            const previous = nodeType.prototype[hook];
            nodeType.prototype[hook] = function (...args) {
                const out = previous?.apply(this, args);
                schedule(this, cap);
                return out;
            };
        }
    },
    async nodeCreated(node) {
        const cap = KEYS.get(originalSeedanceNodeName(node.comfyClass ?? node.constructor?.comfyClass ?? node.type));
        if (!cap) return;
        if (!node[installed]) {
            node[installed] = true;
            const w = node.widgets?.find(item => item.name === "model");
            if (w) {
                const previous = w.callback;
                w.callback = function (...args) {
                    const result = previous?.apply(this, args);
                    schedule(node, cap);
                    return result;
                };
            }
        }
        schedule(node, cap);
    },
});
