import { app } from "../../../scripts/app.js";
import { originalSeedanceNodeName } from "./concurrent_node_ui.js";
import { resizeSeedanceNode, setSeedanceInputVisible, setSeedanceWidgetVisible } from "./dynamic_widget_ui.js";

const KEYS = new Set(["Vivix_W1_2_Video", "PixVerse_V6_Max_Video", "Flux_3_1_Image", "Zhenzhen_Image_NB_3", "Zhenzhen_Image_NB_3_Lowprice", "MAI_Transcribe_2_5"]);
const NUMBERED = /^(image|video|audio)(\d+)$/;
const INSTALLED = Symbol("seedanceDec06");

function refresh(node, key) {
    const widget = (name) => node.widgets?.find((item) => item.name === name);
    const inputs = node.inputs ?? [];
    const linked = (name) => inputs.some((slot) => slot.name === name && slot.link != null);
    const value = (name) => widget(name)?.value;
    const showWidget = (name, visible) => setSeedanceWidgetVisible(widget(name), visible || linked(name));
    const showInput = (slot, state) => setSeedanceInputVisible(node, slot, state || slot.link != null);

    if (key === "MAI_Transcribe_2_5") {
        const visible = linked("response_format") || value("response_format") === "verbose_json";
        showWidget("timestamps", visible || (value("timestamps") && value("timestamps") !== "none"));
        showWidget("diarize", visible || value("diarize") === true);
        for (const slot of inputs.filter((item) => ["timestamps", "diarize"].includes(item.name))) {
            showInput(slot, visible);
        }
    } else {
        const pix = key === "PixVerse_V6_Max_Video";
        const frame = pix && !linked("model") && String(value("model") ?? "").endsWith("-i2v");
        if (pix) {
            showWidget("ratio", !frame);
            for (const slot of inputs.filter((item) => item.name === "ratio")) showInput(slot, !frame);
        }
        const mode = linked("generation_type") ? "auto" : value("generation_type");
        const knownPix = pix && !linked("model");
        const last = { image: 0, video: 0, audio: 0 };
        for (const slot of inputs) {
            const match = NUMBERED.exec(slot.name);
            if (match && slot.link != null) last[match[1]] = Math.max(last[match[1]], Number(match[2]));
        }
        for (const slot of inputs) {
            const match = NUMBERED.exec(slot.name);
            if (!match) continue;
            const [, family, rawIndex] = match;
            const index = Number(rawIndex);
            const cap = knownPix ? (frame ? 1 : 0) : mode === "text" ? 0 :
                mode === "frame" ? (family === "image" ? 2 : 0) : Infinity;
            slot.label = (frame || mode === "frame") && family === "image" && index <= 2
                ? slot.name + (index === 1 ? " (start)" : " (end)") : slot.name;
            showInput(slot, index <= Math.min(cap, last[family] + 1));
        }
    }
    resizeSeedanceNode(node, 430);
}

app.registerExtension({
    name: "ComfyUI_Seedance.Dec06Models",
    async beforeRegisterNodeDef(nodeType, nodeData) {
        const key = originalSeedanceNodeName(nodeData.name);
        if (!KEYS.has(key)) return;
        const schedule = (node) => {
            if (node.seedanceDec06Frame != null) cancelAnimationFrame(node.seedanceDec06Frame);
            node.seedanceDec06Frame = requestAnimationFrame(() => {
                node.seedanceDec06Frame = null;
                refresh(node, key);
            });
        };
        const created = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function (...args) {
            const result = created?.apply(this, args);
            if (!this[INSTALLED]) {
                this[INSTALLED] = true;
                for (const name of ["generation_type", "model", "response_format", "timestamps", "diarize"]) {
                    const item = this.widgets?.find((w) => w.name === name);
                    if (!item) continue;
                    const prev = item.callback;
                    const node = this;
                    item.callback = function (...params) {
                        const output = prev?.apply(this, params);
                        schedule(node);
                        return output;
                    };
                }
            }
            schedule(this);
            return result;
        };
        for (const hook of ["onConfigure", "onConnectionsChange", "onAfterGraphConfigured"]) {
            const prev = nodeType.prototype[hook];
            nodeType.prototype[hook] = function (...args) {
                const result = prev?.apply(this, args);
                schedule(this);
                return result;
            };
        }
    },
});
