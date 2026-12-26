import { app } from "../../../scripts/app.js";
import { api } from "../../../scripts/api.js";
import { resizeSeedanceNode, setSeedanceInputVisible, setSeedanceWidgetVisible } from "./dynamic_widget_ui.js";

const KEY = "Seedance_LLM_API";
const INSTALLED = Symbol("seedanceLLMUI");
const DECISION = "typesafe/jev-1.14";
const TEXT_ONLY = new Set(["moonshotai/kimi-k3.2-flash", "glm-5.3", "zhenzhen/g6.3-astra-lowprice", "zhenzhen/solar-mini-4.5",
    "zhenzhen/ergo-1.0", "zhenzhen/nemotron-3-ultra", DECISION]);

function refresh(node) {
    const widget = (name) => node.widgets?.find((item) => item.name === name);
    const linked = (node.inputs ?? []).some(input => input.name === "model" && input.link != null);
    const model = linked ? null : widget("model")?.value;
    const decision = model === DECISION;
    const effort = ["zhenzhen-sn-5.6", "zhenzhen-op-5.6"].includes(model);
    setSeedanceWidgetVisible(widget("reasoning_effort"), effort || linked);
    const budget = widget("max_tokens");
    if (budget?.options) {
        const max = linked || model === "zhenzhen/muse-glimmer-1.5" ? 943718
            : effort ? 128000
            : ["zhenzhen/gm-helium", "tencent/hy4.1-flash"].includes(model) ? 65536 : 32768;
        budget.options.max = max;
        if (budget.value > max) budget.value = max;
    }
    setSeedanceWidgetVisible(widget("temperature"), !decision && widget("temperature_mode")?.value === "custom");
    setSeedanceWidgetVisible(widget("decision_questions"), decision || linked);
    for (const name of ["history", "system_prompt", "max_tokens", "stream", "temperature_mode"])
        setSeedanceWidgetVisible(widget(name), !decision);
    for (const input of node.inputs ?? []) {
        if (/^image[1-4]$/.test(input.name)) setSeedanceInputVisible(node, input, !TEXT_ONLY.has(model));
    }
    resizeSeedanceNode(node, 520);
}

function install(node) {
    if (node[INSTALLED]) return;
    node[INSTALLED] = true;
    node.seedanceLLMRefresh = () => {
        if (node.seedanceLLMFrame != null) cancelAnimationFrame(node.seedanceLLMFrame);
        node.seedanceLLMFrame = requestAnimationFrame(() => { node.seedanceLLMFrame = null; refresh(node); });
    };
    for (const name of ["model", "temperature_mode"]) {
        const widget = node.widgets?.find((item) => item.name === name);
        if (!widget) continue;
        const previous = widget.callback;
        widget.callback = function (...args) { const result = previous?.apply(this, args); node.seedanceLLMRefresh(); return result; };
    }
    const button = node.addWidget("button", "Refresh LLM Models", null, async () => {
        if (button.seedanceBusy) return;
        button.seedanceBusy = true;
        button.name = "Refreshing...";
        try {
            const input = node.inputs?.find((item) => item.name === "api_config");
            const body = {};
            if (input?.link != null) {
                const link = node.graph?.links?.[input.link];
                const config = node.graph?.getNodeById(link?.origin_id);
                if (config?.comfyClass !== "Seedance_Config") throw new Error("Connect Seedance API Config directly to refresh models.");
                body.api_config = {
                    base_url: config.widgets?.find((item) => item.name === "base_url")?.value,
                    api_key: config.widgets?.find((item) => item.name === "api_key")?.value,
                };
            }
            const response = await api.fetchApi("/seedance/llm/models", {
                method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
            });
            const result = await response.json();
            if (!response.ok || !Array.isArray(result.models) || result.models.length === 0) throw new Error(result.error || "No LLM models returned");
            const model = node.widgets?.find((item) => item.name === "model");
            if (model && !String(model.type).startsWith("converted-widget") && !Object.hasOwn(model, "origType")) {
                model.options ??= {};
                model.options.values = [...new Set(result.models)];
            }
            button.tooltip = `${result.models.length} chat models from api.seedance.nz`;
        } catch (error) {
            button.tooltip = String(error.message);
            app.extensionManager?.toast?.add?.({ severity: "error", summary: "LLM model refresh", detail: String(error.message), life: 5000 });
        } finally {
            button.seedanceBusy = false;
            button.name = "Refresh LLM Models";
            node.seedanceLLMRefresh();
        }
    });
    button.serialize = false;
    button.tooltip = "Refresh documented chat models from api.seedance.nz using the connected API Config.";
    node.seedanceLLMRefresh();
}

app.registerExtension({
    name: "ComfyUI_Seedance.LLMUI",
    async beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData.name !== KEY) return;
        const created = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function () { const result = created?.apply(this, arguments); install(this); return result; };
        for (const hook of ["onConfigure", "onConnectionsChange", "onAfterGraphConfigured"]) {
            const previous = nodeType.prototype[hook];
            nodeType.prototype[hook] = function () { const result = previous?.apply(this, arguments); this.seedanceLLMRefresh?.(); return result; };
        }
    },
    async nodeCreated(node) {
        if ((node.comfyClass ?? node.constructor?.comfyClass ?? node.type) === KEY) install(node);
    },
});
