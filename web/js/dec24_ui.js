import { app } from "../../../scripts/app.js";
import { resizeSeedanceNode, setSeedanceInputVisible, setSeedanceWidgetVisible } from "./dynamic_widget_ui.js";

const INSTALLED = Symbol("seedanceSpeechDecisionUI");

function refresh(node, key) {
    const inputs = node.inputs ?? [];
    if (key === "SubQ_Snap_1_3") {
        const images = inputs.filter(i => /^image\d+$/.test(i.name));
        const last = Math.max(0, ...images.filter(i => i.link != null).map(i => Number(i.name.slice(5))));
        for (const input of images) {
            setSeedanceInputVisible(node, input, Number(input.name.slice(5)) <= last + 1);
        }
    } else {
        const model = node.widgets?.find(w => w.name === "model");
        const instructions = node.widgets?.find(w => w.name === "instructions");
        const linked = inputs.some(i => i.name === "model" && i.link != null);
        setSeedanceWidgetVisible(instructions, linked || model?.value !== "inworld-tts-2-flash");
    }
    resizeSeedanceNode(node, 510);
}

function install(node, key) {
    if (node[INSTALLED]) return;
    node[INSTALLED] = true;
    let frame;
    node.seedanceSpeechDecisionRefresh = () => {
        if (frame != null) cancelAnimationFrame(frame);
        frame = requestAnimationFrame(() => { frame = null; refresh(node, key); });
    };
    const model = node.widgets?.find(w => w.name === "model");
    if (model) {
        const previous = model.callback;
        model.callback = function (...args) {
            const result = previous?.apply(this, args);
            node.seedanceSpeechDecisionRefresh();
            return result;
        };
    }
    node.seedanceSpeechDecisionRefresh();
}

app.registerExtension({
    name: "ComfyUI_Seedance.SpeechDecisionUI",
    async beforeRegisterNodeDef(nodeType, nodeData) {
        const key = nodeData.name;
        if (key !== "Inworld_TTS" && key !== "SubQ_Snap_1_3") return;
        const created = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function (...args) {
            const result = created?.apply(this, args);
            install(this, key);
            return result;
        };
        for (const hook of ["onConfigure", "onConnectionsChange", "onAfterGraphConfigured"]) {
            const previous = nodeType.prototype[hook];
            nodeType.prototype[hook] = function (...args) {
                const result = previous?.apply(this, args);
                this.seedanceSpeechDecisionRefresh?.();
                return result;
            };
        }
    },
});
