import { app } from "../../../scripts/app.js";
import { originalSeedanceNodeName } from "./concurrent_node_ui.js";
import { resizeSeedanceNode, setSeedanceInputVisible, setSeedanceWidgetVisible } from "./dynamic_widget_ui.js";

const PIX = "PixVerse_V7_Video", KLING = "Kling_V4_5_Preview", IDEO = "Zhenzhen_Ideogram_4_6";
const keys = new Set([PIX, KLING, IDEO]);
const ref = /^(image|video|audio)(\d+)$/;
const installed = Symbol("dec15UI");
const pending = Symbol("dec15Refresh");

function sync(node, key) {
    const inputs = node.inputs ?? [];
    const widget = name => node.widgets?.find(w => w.name === name);
    const modelField = key === PIX ? "generation_type" : "model";
    const converted = inputs.some(s => s.name === modelField && s.link != null);
    const mode = converted ? null : widget(modelField)?.value;
    const imageModel = converted || String(mode).endsWith("-i2v");
    const generationLinked = inputs.some(s => s.name === "generation_type" && s.link != null);
    const reference = imageModel && (converted || generationLinked || widget("generation_type")?.value === "reference");
    const tail = {image: 0, video: 0, audio: 0};
    const count = {image: 0, video: 0, audio: 0};
    for (const slot of inputs) {
        const match = ref.exec(slot.name);
        if (!match || slot.link == null) continue;
        const [, type, index] = match;
        count[type]++;
        tail[type] = Math.max(tail[type], Number(index));
    }
    for (const slot of inputs) {
        const match = ref.exec(slot.name);
        if (!match) continue;
        const [, type, index] = match;
        let visible = Number(index) <= tail[type] + 1;
        if (key === PIX && mode === "text") visible = false;
        if (key === PIX && mode === "frame") visible = slot.name === "image1";
        if (key === KLING) visible = imageModel && (reference ? visible : Number(index) <= 2);
        setSeedanceInputVisible(node, slot, visible);
    }
    if (key === KLING) {
        const draft = String(mode).endsWith("-draft-to-video");
        for (const name of ["prompt", "seconds", "resolution"])
            setSeedanceWidgetVisible(widget(name), !draft);
        setSeedanceWidgetVisible(widget("watermark"), false);
        setSeedanceWidgetVisible(widget("generation_type"), imageModel);
        const ratio = widget("ratio");
        if (Array.isArray(ratio?.options?.values) && ratio.options.values.includes("adaptive"))
            ratio.options.values = ratio.options.values.filter(v => v !== "adaptive");
        setSeedanceWidgetVisible(ratio, reference || String(mode).endsWith("-t2v"));
        setSeedanceWidgetVisible(widget("draft_task_id"), draft || converted);
    } else if (key === PIX) {
        const inferredFrame = mode === "auto" && count.image === 1 && count.video + count.audio === 0;
        setSeedanceWidgetVisible(widget("ratio"), mode !== "frame" && !inferredFrame);
    }
    resizeSeedanceNode(node, 455);
}

function queue(node, key) {
    if (node[pending] != null) cancelAnimationFrame(node[pending]);
    node[pending] = requestAnimationFrame(() => { node[pending] = null; sync(node, key); });
}

app.registerExtension({
    name: "ComfyUI_Seedance.Dec15",
    async beforeRegisterNodeDef(klass, data) {
        const key = originalSeedanceNodeName(data.name);
        if (!keys.has(key)) return;
        for (const hook of ["onConfigure", "onConnectionsChange", "onAfterGraphConfigured"]) {
            const previous = klass.prototype[hook];
            klass.prototype[hook] = function (...args) {
                const result = previous?.apply(this, args);
                if (key === KLING && hook === "onConfigure") {
                    const seconds = this.widgets?.find(w => w.name === "seconds");
                    if (seconds?.value === 3 && !this.inputs?.some(s => s.name === "seconds" && s.link != null)) {
                        seconds.value = 4;
                        app.extensionManager?.toast?.add?.({severity: "warn", summary: "Kling 4.5 Preview",
                            detail: "新版最低时长为 4 秒，已将旧工作流的 3 秒调整为 4 秒。", life: 6000});
                    }
                }
                queue(this, key);
                return result;
            };
        }
    },
    async nodeCreated(node) {
        const key = originalSeedanceNodeName(node.comfyClass ?? node.constructor?.comfyClass ?? node.type);
        if (!keys.has(key)) return;
        if (!node[installed]) {
            node[installed] = true;
            const watched = key === KLING ? ["model", "generation_type"] : key === PIX ? ["generation_type"] : [];
            for (const w of node.widgets ?? []) {
                if (!watched.includes(w.name)) continue;
                const callback = w.callback;
                w.callback = function (...args) {
                    const result = callback?.apply(this, args);
                    queue(node, key);
                    return result;
                };
            }
        }
        queue(node, key);
    }
});
