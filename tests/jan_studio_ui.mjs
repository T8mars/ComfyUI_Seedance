import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import { originalSeedanceNodeName } from "../web/js/concurrent_node_ui.js";
import { setSeedanceInputVisible, setSeedanceWidgetVisible } from "../web/js/dynamic_widget_ui.js";

let extension, id = 0;
const frames = new Map();
const context = vm.createContext({ app: { registerExtension(value) { extension = value; } }, originalSeedanceNodeName,
    setSeedanceInputVisible, setSeedanceWidgetVisible, resizeSeedanceNode() {},
    requestAnimationFrame(callback) { frames.set(++id, callback); return id; }, cancelAnimationFrame(frame) { frames.delete(frame); } });
vm.runInContext(fs.readFileSync(new URL("../web/js/jan_studio_ui.js", import.meta.url), "utf8").replace(/^import[\s\S]*?;\r?\n/gm, ""), context);
function flush() { for (const [key, callback] of [...frames]) { frames.delete(key); callback(); } }
for (const [name, caps] of Object.entries({
    Qwen_Image_3_5: [10, 0, 0], ComfyUI_H3_Dasiwa_V6: [9, 0, 0],
    ComfyUI_H3_Dasiwa_Avatar: [3, 0, 1], ComfyUI_H3_Singularity_V3: [3, 0, 1],
    ComfyUI_EverWorld_Omni_1: [2, 0, 0], ComfyUI_H3_Video_Edit: [4, 1, 0],
    Magi_2_5: [50, 10, 10], Drama_Script: [0, 100, 0], Smart_Erase: [0, 1, 0],
})) {
    for (const key of name === "Drama_Script" ? [name] : [name, "SeedanceConcurrent_" + name + "_Submit"]) {
        class Node {}
        await extension.beforeRegisterNodeDef(Node, {name: key});
        const node = new Node();
        node.comfyClass = key;
        const names = ["model", "mode", "erase_hint_rules", "prompt_extend", "prompt_extend_mode",
            "consistent_edit", "resolution", "duration_seconds", "size_mode", "width", "height", "ratio"];
        node.widgets = names.map(name => ({name, value: "", type: "text", options: {}}));
        const families = ["image", "video", "audio"];
        node.inputs = caps.flatMap((cap, j) => Array.from({length: cap}, (_, i) => ({name: families[j]+(i+1), link:null})));
        const w = name => node.widgets.find(item => item.name === name);
        const show = name => !w(name).type.includes("seedance-hidden");
        const set = (name, value) => { w(name).value = value; w(name).callback?.(value); flush(); };
        await extension.nodeCreated(node); flush();
        if (name === "Qwen_Image_3_5") {
            set("model", "qwen-image-3.5-t2i"); assert.ok(node.inputs[0].hidden);
            set("model", "qwen-image-3.5-i2i"); assert.ok(show("consistent_edit"));
            set("size_mode", "custom"); assert.ok(show("width") && !show("resolution"));
            set("size_mode", "ratio"); assert.ok(!show("height") && show("resolution"));
            set("prompt_extend", false); assert.ok(!show("prompt_extend_mode"));
        }
        if (name === "Smart_Erase") {
            set("mode", "manual"); assert.ok(show("erase_hint_rules"));
            set("mode", "auto"); assert.ok(!show("erase_hint_rules"));
        }
        if (name === "ComfyUI_H3_Singularity_V3") {
            set("resolution", "0.3MP"); assert.equal(w("duration_seconds").options.max,25);
            set("duration_seconds", 22); set("resolution", "0.7MP"); assert.equal(w("duration_seconds").value,15);
        }
        for (const family of families) {
            const ports = node.inputs.filter(i => i.name.startsWith(family));
            for (const [index, input] of ports.entries()) {
                assert.ok(!input.hidden && !input.widget, key+" "+input.name);
                if (ports[index+1]) assert.ok(ports[index+1].hidden);
                input.link = ++id;
                node.onConnectionsChange(); flush();
            }
        }
        node.onConfigure(); node.onAfterGraphConfigured(); flush();
        if (name === "Qwen_Image_3_5") set("model", "qwen-image-3.5-t2i");
        assert.ok(node.inputs.every(i => !i.hidden && i.link != null));
    }
}
console.log("January studio controls: progressive ports, limits and connected inputs OK");
