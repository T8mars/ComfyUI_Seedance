import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import { originalSeedanceNodeName } from "../web/js/concurrent_node_ui.js";
import { setSeedanceInputVisible, setSeedanceWidgetVisible } from "../web/js/dynamic_widget_ui.js";

const extensions = {};
const load = (file) => vm.runInNewContext(
    fs.readFileSync(new URL(`../web/js/${file}`, import.meta.url), "utf8").replace(/^import[\s\S]*?;\r?\n/gm, ""),
    {
        app: { registerExtension(ext) { extensions[file] = ext; } },
        originalSeedanceNodeName, setInputVisible: setSeedanceInputVisible,
        setWidgetVisible: setSeedanceWidgetVisible, resizeSeedanceNode() {},
    },
);
const FILES = ["midjourney_action_ui.js", "seed_control_ui.js"];
FILES.forEach(load);

// Widget order comes from the backend; every value is unique enough to show a one-slot shift.
const example = JSON.parse(fs.readFileSync(new URL("../examples/midjourney-imagine文生图.json", import.meta.url), "utf8"));
const saved = example.nodes.find((node) => node.type === "Midjourney_Multi_Action").widgets_values;
const NAMES = [
    "operation", "prompt", "speed", "size", "custom_size", "dimensions", "quality", "style", "version", "seed",
    "control_after_generate", "negative_prompt", "stylize", "chaos", "weird", "tile", "niji", "iw", "cw", "sw",
    "cref", "sref", "dref", "dw", "repeat", "raw", "draft", "hd", "stop", "extra", "task_id", "index", "custom_id",
    "direction", "zoom_ratio", "modal_mode", "video_type", "animate_mode", "motion", "batch_size", "metadata_json",
    "image_url1", "image_url2", "image_url3", "image_url4", "end_url", "mask_url", "skip_error",
];
assert.equal(saved.length, NAMES.length);
const current = [...saved];
current[NAMES.indexOf("negative_prompt")] = "blurry";
current[NAMES.indexOf("stylize")] = 250;
current[NAMES.indexOf("seed")] = 1234;
current[NAMES.indexOf("extra")] = "--exp 5";
const without = (values, ...names) => values.filter((_, index) => !names.includes(NAMES[index]));
const LAYOUTS = [
    ["current", current, "fixed"],
    ["no seed control", without(current, "control_after_generate"), "randomize"],
    ["no custom size", without(current, "custom_size"), "fixed"],
    ["no custom size and no seed control", without(current, "custom_size", "control_after_generate"), "randomize"],
];

for (const order of [FILES, [...FILES].reverse()]) {
    for (const name of ["Midjourney_Multi_Action", "SeedanceConcurrent_Midjourney_Image_Submit"]) {
        class Node {
            constructor() {
                this.inputs = [];
                this.widgets = NAMES.map((key) => ({ name: key, value: undefined, type: "text", options: {}, callback() {} }));
                this.widgets.push({ name: "button", type: "button", serialize: false, value: null });
            }
            // Same order as ComfyUI: widgets first, then onConfigure.
            configure(info) {
                let index = 0;
                for (const widget of this.widgets) {
                    if (widget.serialize === false) continue;
                    if (index >= info.widgets_values.length) break;
                    widget.value = info.widgets_values[index++];
                }
                this.onConfigure?.(info);
            }
        }
        const data = {
            name, python_module: "custom_nodes.ComfyUI_Seedance",
            input: { required: { seed: ["INT", { control_after_generate: true }], version: [["8.2", "unset"], {}] } },
        };
        for (const file of order) await extensions[file].beforeRegisterNodeDef(Node, data);
        for (const [label, values, control] of LAYOUTS) {
            const node = new Node();
            node.onNodeCreated();
            node.configure({ widgets_values: [...values] });
            const restored = Object.fromEntries(node.widgets.map((widget) => [widget.name, widget.value]));
            NAMES.forEach((key, index) => {
                const wanted = key === "control_after_generate" ? control : current[index];
                const actual = key === "operation" ? restored[key].split("｜")[0] : restored[key];
                assert.equal(actual, wanted, `${name} / ${label} / ${key}`);
            });
        }
    }
}
console.log("Midjourney legacy workflows: every saved widget layout restores to the right fields.");
