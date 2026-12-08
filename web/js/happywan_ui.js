import { app } from "../../../scripts/app.js";
import { originalSeedanceNodeName } from "./concurrent_node_ui.js";
import { resizeSeedanceNode, setSeedanceInputVisible, setSeedanceWidgetVisible } from "./dynamic_widget_ui.js";

const KEY = "HappyWan_Video";
const MATERIAL = /^(image|video|audio)(\d+)$/;
const installed = Symbol("seedanceHappyWan");
const wrapping = Symbol("seedanceHappyWanRefresh");
const TASKS = ["reference", "edit", "extend"];

function refresh(node) {
    const inputs = node.inputs ?? [];
    const widget = (name) => node.widgets?.find((item) => item.name === name);
    const connected = (name) => inputs.some((slot) => slot.name === name && slot.link != null);
    const knownModel = !connected("model");
    const model = String(widget("model")?.value ?? "");
    const mode = knownModel ? model.split("-").at(-1) : "unknown";
    const prime = !knownModel || model.includes("-prime-");
    const applicable = mode === "r2v" || mode === "unknown";
    const action = applicable && !connected("reference_task_type") ? widget("reference_task_type")?.value : undefined;
    const edit = action === "edit" && mode === "r2v";
    const extend = action === "extend" && mode === "r2v" && prime;
    const actionWidget = widget("reference_task_type");
    if (actionWidget?.options) actionWidget.options.values = prime ? [...TASKS] : TASKS.slice(0,2);
    const duration = widget("duration_mode")?.value;
    const show = (name, enabled) => {
        setSeedanceWidgetVisible(widget(name), enabled || connected(name));
        for (const slot of inputs.filter(s => s.name === name)) setSeedanceInputVisible(node, slot, enabled);
    };
    show("reference_task_type", applicable);
    show("duration_mode", !edit && (prime || duration === "auto"));
    show("seconds", !edit && (connected("duration_mode") || duration !== "auto"));
    show("ratio", !(edit || extend));

    const occupied = {image:0,video:0,audio:0};
    for (const slot of inputs) {
        const match = MATERIAL.exec(slot.name);
        if (match && slot.link != null) occupied[match[1]] = Math.max(occupied[match[1]], Number(match[2]));
    }
    for (const slot of inputs) {
        const match = MATERIAL.exec(slot.name);
        if (!match) continue;
        const [, family, raw] = match;
        const index = Number(raw);
        const cap = mode === "t2v" ? 0 : mode === "i2v" ? (family === "image" ? 2 : 0) : Infinity;
        if (mode === "i2v" && family === "image" && index <= 2) {
            slot.label = index === 1 ? "image1 (首帧 / start)" : "image2 (尾帧 / end)";
        } else if ((edit || extend) && slot.name === "video1") {
            slot.label = "video1 (源视频 / source)";
        } else {
            slot.label = slot.name;
        }
        setSeedanceInputVisible(node,slot,index <= Math.min(cap,occupied[family]+1));
    }
    resizeSeedanceNode(node,480);
}

function schedule(node) {
    if (node[wrapping] != null) cancelAnimationFrame(node[wrapping]);
    node[wrapping] = requestAnimationFrame(() => {
        node[wrapping] = null;
        refresh(node);
    });
}

function install(node) {
    if (node[installed]) return;
    node[installed] = true;
    for (const name of ["model","reference_task_type","duration_mode"]) {
        const item = node.widgets?.find(w => w.name === name);
        if (!item) continue;
        const last = item.callback;
        item.callback = function (...args) {
            const out = last?.apply(this,args);
            if (name === "model" && !String(item.value).includes("-prime-")) {
                const selected = node.widgets.find(w => w.name === "reference_task_type");
                if (selected?.value === "extend") selected.value = "reference";
                const duration = node.widgets.find(w => w.name === "duration_mode");
                if (duration?.value === "auto") duration.value = "fixed";
            }
            schedule(node);
            return out;
        };
    }
    schedule(node);
}

app.registerExtension({
    name: "ComfyUI_Seedance.HappyWan",
    async beforeRegisterNodeDef(nodeType, nodeData) {
        if (originalSeedanceNodeName(nodeData.name) !== KEY) return;
        for (const name of ["onConfigure","onConnectionsChange","onAfterGraphConfigured"]) {
            const prev = nodeType.prototype[name];
            nodeType.prototype[name] = function (...args) {
                const out = prev?.apply(this,args);
                schedule(this);
                return out;
            };
        }
    },
    async nodeCreated(node) {
        if (originalSeedanceNodeName(node.comfyClass ?? node.constructor?.comfyClass ?? node.type) === KEY) install(node);
    },
});
