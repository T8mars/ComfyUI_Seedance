import { app } from "../../../scripts/app.js";
import { originalSeedanceNodeName } from "./concurrent_node_ui.js";
import { resizeSeedanceNode, setSeedanceInputVisible, setSeedanceWidgetVisible } from "./dynamic_widget_ui.js";

const SEEDANCE = "Seedance_2_6_Video";
const LOWPRICE = "Seedance_2_6_LowPrice";
const MAGI = "Magi_2_Per_Task";
const MATERIAL = /^(image|video|audio)(\d+)$/;
const pending = Symbol("seedance26Frame");
const installed = Symbol("seedance26Installed");

function refresh(node, key) {
    const magi = key === MAGI;
    const inputs = node.inputs ?? [];
    const widget = name => node.widgets?.find(w => w.name === name);
    const linked = name => inputs.some(s => s.name === name && s.link != null);
    // A converted model may resolve to any tier. Defer its limits to the server.
    const unknown = !magi && linked("model");
    const model = String(widget("model")?.value ?? "");
    const global = unknown || model.includes("-global-");
    const flash = !unknown && model.includes("-flash-");
    const frames = !unknown && model.endsWith("-i2v");
    const multi = key === LOWPRICE || unknown || model.endsWith("-multi");
    const caps = magi ? { image: 10, video: 5, audio: 3 }
        : frames ? { image: 2, video: 0, audio: 0 }
        : !multi ? { image: 0, video: 0, audio: 0 }
        : flash ? { image: 10, video: 5, audio: 5 }
        : { image: 30, video: 10, audio: 10 };
    const last = { image: 0, video: 0, audio: 0 };
    for (const input of inputs) {
        const match = MATERIAL.exec(input.name);
        if (match && input.link != null) last[match[1]] = Math.max(last[match[1]], Number(match[2]));
    }
    for (const input of inputs) {
        const match = MATERIAL.exec(input.name);
        if (!match) continue;
        const [, family, index] = match;
        input.label = frames && family === "image" && index <= 2
            ? (index === "1" ? "image1 (首帧 / start)" : "image2 (尾帧 / end)") : input.name;
        setSeedanceInputVisible(node, input, index <= Math.min(caps[family], last[family] + 1));
    }
    if (key === SEEDANCE) {
        const choices = (name, values) => {
            const w = widget(name);
            if (!w || linked(name)) return;
            w.options ??= {};
            w.options.values = values;
            if (!values.includes(w.value)) {
                w.value = values[0];
                w.callback?.(w.value);
            }
        };
        choices("resolution", unknown ? ["720p", "1080p", "4k", "native1080p", "native4k", "480p"]
            : global && flash ? ["720p", "480p", "native1080p"]
            : global ? ["720p", "1080p", "4k", "native1080p", "native4k"]
            : flash ? ["720p", "1080p", "480p"] : ["720p", "1080p", "4k"]);
        const type = "omni_reference_task_type";
        choices(type, global ? ["auto", "reference", "extend", "edit"] : ["auto", "reference", "extend"]);
        const task = multi && !unknown && !linked(type) ? widget(type)?.value : null;
        const automatic = global && !unknown && !linked("auto_duration") && widget("auto_duration")?.value === true;
        setSeedanceWidgetVisible(widget(type), multi);
        setSeedanceWidgetVisible(widget("ratio"), !frames && task !== "edit" && task !== "extend");
        setSeedanceWidgetVisible(widget("auto_duration"), global && task !== "edit");
        setSeedanceWidgetVisible(widget("seconds"), task !== "edit" && !automatic);
        setSeedanceWidgetVisible(widget("return_last_frame"), global);
    }
    resizeSeedanceNode(node, 480);
}

function schedule(node, key) {
    if (node[pending] != null) cancelAnimationFrame(node[pending]);
    node[pending] = requestAnimationFrame(() => {
        node[pending] = null;
        refresh(node, key);
    });
}

app.registerExtension({
    name: "ComfyUI_Seedance.Seedance26AndMagiPerTask",
    async beforeRegisterNodeDef(nodeType, nodeData) {
        const key = originalSeedanceNodeName(nodeData.name);
        if (![SEEDANCE, MAGI, LOWPRICE].includes(key)) return;
        for (const hook of ["onNodeCreated", "onConfigure", "onAfterGraphConfigured", "onConnectionsChange"]) {
            const previous = nodeType.prototype[hook];
            nodeType.prototype[hook] = function (...args) {
                const result = previous?.apply(this, args);
                if (key !== MAGI && hook === "onNodeCreated" && !this[installed]) {
                    this[installed] = true;
                    for (const w of this.widgets ?? []) {
                        if (!["model", "omni_reference_task_type", "auto_duration"].includes(w.name)) continue;
                        const callback = w.callback;
                        w.callback = (...values) => {
                            const out = callback?.apply(w, values);
                            schedule(this, key);
                            return out;
                        };
                    }
                }
                schedule(this, key);
                return result;
            };
        }
    },
});
