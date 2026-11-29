import { app } from "../../../scripts/app.js";
import { originalSeedanceNodeName } from "./concurrent_node_ui.js";
import {
    resizeSeedanceNode, setSeedanceInputVisible, setSeedanceWidgetVisible,
} from "./dynamic_widget_ui.js";

const frame = Symbol("seedanceMossFrame");
const installed = Symbol("seedanceMossModelHook");

function schedule(node) {
    if (node[frame] != null) cancelAnimationFrame(node[frame]);
    node[frame] = requestAnimationFrame(() => {
        node[frame] = null;
        const widget = (name) => node.widgets?.find((item) => item.name === name);
        const input = (name) => node.inputs?.find((item) => item.name === name);
        const modelLinked = input("model")?.link != null;
        const jc = widget("model")?.value === "moss-image-jc";
        const image = input("image1");
        // Keep an existing link visible so users can disconnect it after the explicit validation error.
        setSeedanceInputVisible(node, image, !jc || modelLinked);
        setSeedanceWidgetVisible(widget("resolution"), jc || modelLinked || input("resolution")?.link != null);
        resizeSeedanceNode(node, 480);
    });
}

app.registerExtension({
    name: "ComfyUI_Seedance.MossImageModel",
    beforeRegisterNodeDef(nodeType, nodeData) {
        if (originalSeedanceNodeName(nodeData.name) !== "Moss_Image") return;
        const proto = nodeType.prototype;
        const created = proto.onNodeCreated;
        proto.onNodeCreated = function (...args) {
            const result = created?.apply(this, args);
            if (!this[installed]) {
                this[installed] = true;
                const widget = this.widgets?.find((item) => item.name === "model");
                if (widget) {
                    const previous = widget.callback;
                    const node = this;
                    widget.callback = function (...args) {
                        const result = previous?.apply(this, args);
                        schedule(node);
                        return result;
                    };
                }
            }
            schedule(this);
            return result;
        };
        for (const event of ["onConfigure", "onConnectionsChange", "onAfterGraphConfigured"]) {
            const previous = proto[event];
            proto[event] = function (...args) {
                const result = previous?.apply(this, args);
                schedule(this);
                return result;
            };
        }
    },
});
