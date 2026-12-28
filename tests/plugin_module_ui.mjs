import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";

const source = new URL("../web/js/plugin_module.js", import.meta.url);
const root = fs.mkdtempSync(path.join(os.tmpdir(), "seedance-module-"));
try {
    for (const folder of ["ComfyUI_Seedance", "seedance", "seedance@0.28.36", "我的 节点"]) {
        // ComfyUI serves web/ at /extensions/<pack folder>/
        const target = path.join(root, "extensions", folder, "js", "plugin_module.mjs");
        fs.mkdirSync(path.dirname(target), { recursive: true });
        fs.copyFileSync(source, target);
        const { belongsToSeedancePlugin } = await import(pathToFileURL(target).href);
        assert.equal(belongsToSeedancePlugin({ python_module: `custom_nodes.${folder}` }), true, folder);
        assert.equal(belongsToSeedancePlugin({ python_module: `custom_nodes.${folder}.nodes` }), true, folder);
        assert.equal(belongsToSeedancePlugin({ python_module: `custom_nodes.${folder}_other` }), false, folder);
        assert.equal(belongsToSeedancePlugin({ python_module: "nodes" }), false, folder);
        assert.equal(belongsToSeedancePlugin({}), false, folder);
    }
} finally {
    fs.rmSync(root, { recursive: true, force: true });
}
console.log("Plugin module check: works for git clones, registry installs and renamed folders.");
