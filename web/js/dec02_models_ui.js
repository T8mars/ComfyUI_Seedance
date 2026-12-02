import { app } from "../../../scripts/app.js";
import { originalSeedanceNodeName } from "./concurrent_node_ui.js";
import { resizeSeedanceNode, setSeedanceInputVisible, setSeedanceWidgetVisible } from "./dynamic_widget_ui.js";

const KEYS = new Set(["Hunyuan3D_v3_6", "Seed_Audio_1_5_Generate", "Seed_Audio_1_5_Voice_Over"]);
const pending = Symbol("seedanceDec02Frame");
const installed = Symbol("seedanceDec02Ready");

function refresh(node, key) {
    const widget = (name) => node.widgets?.find((w) => w.name === name);
    const linked = (name) => node.inputs?.some((i) => i.name === name && i.link != null);
    const family = (prefix) => (node.inputs ?? []).filter((i) =>
        i.name.startsWith(prefix) && /^[1-9]$/.test(i.name.slice(prefix.length)));
    const progressive = (prefix, slots, enabled) => {
        const index = (input) => Number(input.name.slice(prefix.length));
        const last = Math.max(0, ...slots.filter((i) => i.link != null).map(index));
        for (const slot of slots) setSeedanceInputVisible(node, slot, enabled && index(slot) <= last + 1);
        return last;
    };
    if (key === "Hunyuan3D_v3_6") {
        const image = widget("model")?.value === "hunyuan3d-v3.6-image-to-3d";
        const external = linked("model");
        const last = progressive("image", family("image"), image || external);
        for (const name of ["views", "bake_lighting", "ao_strength"]) {
            setSeedanceWidgetVisible(widget(name), external || image && (name !== "ao_strength" || last > 1));
        }
        setSeedanceWidgetVisible(widget("style"), !image || external);
        const textures = widget("generate_type")?.value !== "Geometry" || linked("generate_type");
        for (const name of ["enable_pbr", "texture_resolution", "texture_format", "seamless_texture"]) {
            setSeedanceWidgetVisible(widget(name), textures);
        }
    } else {
        const image = node.inputs?.find((i) => i.name === "reference_image");
        const audio = family("audio");
        progressive("audio", audio, image?.link == null);
        if (image) setSeedanceInputVisible(node, image, !audio.some((i) => i.link != null));
    }
    resizeSeedanceNode(node, 520);
}

function schedule(node, key) {
    if (node[pending] != null) cancelAnimationFrame(node[pending]);
    node[pending] = requestAnimationFrame(() => {
        node[pending] = null;
        refresh(node, key);
    });
}

app.registerExtension({
    name: "ComfyUI_Seedance.Dec02Models",
    beforeRegisterNodeDef(nodeType, nodeData) {
        const key = originalSeedanceNodeName(nodeData.name);
        if (!KEYS.has(key)) return;
        const proto = nodeType.prototype;
        const created = proto.onNodeCreated;
        proto.onNodeCreated = function (...args) {
            const result = created?.apply(this, args);
            if (!this[installed]) {
                this[installed] = true;
                for (const name of ["model", "generate_type"]) {
                    const widget = this.widgets?.find((item) => item.name === name);
                    if (!widget) continue;
                    const previous = widget.callback;
                    const node = this;
                    widget.callback = function (...args) {
                        const result = previous?.apply(this, args);
                        schedule(node, key);
                        return result;
                    };
                }
            }
            schedule(this, key);
            return result;
        };
        for (const event of ["onConfigure", "onConnectionsChange", "onAfterGraphConfigured"]) {
            const previous = proto[event];
            proto[event] = function (...args) {
                const result = previous?.apply(this, args);
                schedule(this, key);
                return result;
            };
        }
    },
});
