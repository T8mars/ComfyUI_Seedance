// Optional real-canvas acceptance: requires a running isolated ComfyUI and Playwright.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require(path.join(process.env.SEEDANCE_BROWSER_MODULE_DIR, "playwright"));

(async () => {
    const browser = await chromium.launch({ headless: true, executablePath: process.env.SEEDANCE_BROWSER_EXECUTABLE });
    try {
        const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
        const errors = [];
        page.on("pageerror", (error) => errors.push(error.message));
        await page.route("**/*", (route) => route.request().method() === "POST"
            && /\/prompt(?:\?|$)|\/v1\/|\/upload\//.test(route.request().url()) ? route.abort() : route.continue());
        await page.goto(process.env.SEEDANCE_MOSS_UI_URL ?? "http://127.0.0.1:5198", { waitUntil: "networkidle", timeout: 90000 });
        await page.evaluate(async () => { window.__mossApp = (await import("/scripts/app.js")).app; });
        await page.waitForFunction(() => window.__mossApp?.graph);
        await page.keyboard.press("Escape");
        for (const mode of ["文生图", "图像编辑"]) {
            const workflow = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "examples", `moss-image${mode}.json`), "utf8"));
            const report = await page.evaluate(async (workflow) => {
                const app = window.__mossApp;
                await app.loadGraphData(workflow);
                await new Promise((resolve) => setTimeout(resolve, 250));
                let node = app.graph._nodes.find((item) => item.comfyClass === "Moss_Image");
                for (const ratio of node.widgets.find((item) => item.name === "ratio").options.values) {
                    const widget = node.widgets.find((item) => item.name === "ratio");
                    widget.value = ratio;
                    widget.callback?.(ratio);
                    node.setSize([720, node.size[1]]);
                    node.setSize([480, node.size[1]]);
                }
                node.widgets.find((item) => item.name === "ratio").value = "9:16";
                const saved = app.graph.serialize();
                await app.loadGraphData(saved);
                await new Promise((resolve) => setTimeout(resolve, 250));
                node = app.graph._nodes.find((item) => item.comfyClass === "Moss_Image");
                const prompt = await app.graphToPrompt();
                const inputs = prompt.output[String(node.id)].inputs;
                app.canvas.ds.scale = .85;
                app.canvas.ds.offset = [10, 60];
                app.canvas.setDirty(true, true);
                const model = node.widgets.find((item) => item.name === "model");
                const link = node.inputs.find((item) => item.name === "image1").link;
                const originalResolutionHidden = String(node.widgets.find((item) => item.name === "resolution").type).includes("seedance-hidden");
                const choose = async (value) => {
                    model.value = value;
                    model.callback?.(value);
                    await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
                };
                await choose("moss-image-jc");
                const image = node.inputs.find((item) => item.name === "image1");
                const linkedReferencePreserved = image.link === link && Boolean(image.hidden) === (link == null);
                await choose("moss-image");
                const restoredReference = !image.hidden && image.link === link;
                return { ratio: inputs.ratio, seed: inputs.seed, hasReference: Array.isArray(inputs.image1),
                    model: inputs.model, originalResolutionHidden, linkedReferencePreserved, restoredReference,
                    sockets: node.inputs.filter((item) => ["image1", "api_config"].includes(item.name)).map((item) => item.name),
                    control: node.widgets.find((item) => item.name === "control_after_generate")?.value,
                    forbidden: node.widgets.filter((item) => ["n", "width", "height", "output_format"].includes(item.name)).map((item) => item.name) };
            }, workflow);
            assert.equal(report.ratio, "9:16");
            assert.equal(report.seed, 0);
            assert.equal(report.control, "fixed");
            assert.equal(report.hasReference, mode === "图像编辑");
            assert.equal(report.model, "moss-image");
            assert.equal(report.originalResolutionHidden, true);
            assert.equal(report.linkedReferencePreserved, true);
            assert.equal(report.restoredReference, true);
            assert.deepEqual(report.sockets, ["image1", "api_config"]);
            assert.deepEqual(report.forbidden, []);
            await page.keyboard.press("Escape");
            await page.waitForTimeout(250);
            if (process.env.SEEDANCE_UI_SCREENSHOT_DIR) {
                await page.screenshot({ path: path.join(process.env.SEEDANCE_UI_SCREENSHOT_DIR, mode === "文生图" ? "moss-text.png" : "moss-edit.png") });
            }
            console.log(`CANVAS PASS Moss ${mode}: preserved defaults and seed, resize/reload, switch models without breaking reference links`);
        }
        const jc = await page.evaluate(async (workflow) => {
            const app = window.__mossApp;
            const settle = () => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
            const model = () => app.graph._nodes.find((item) => item.comfyClass === "Moss_Image");
            await app.loadGraphData(workflow);
            await settle();
            const widget = (name) => model().widgets.find((item) => item.name === name);
            const shown = !String(widget("resolution").type).includes("seedance-hidden");
            const values = [...widget("resolution").options.values];
            const fromExample = widget("resolution").value;
            const hidden = model().inputs.find((item) => item.name === "image1").hidden;
            widget("resolution").value = "4k";
            widget("resolution").callback?.("4k");
            model().setSize([680, model().size[1]]);
            await settle();
            await app.loadGraphData(app.graph.serialize());
            await settle();
            const prompt = (await app.graphToPrompt()).output;
            const config = Object.values(prompt).find((n) => n.class_type === "Seedance_Config");
            const save = Object.values(prompt).find((n) => n.class_type === "SaveImage");
            return { shown, hidden, values, fromExample, configKey: config.inputs.api_key, saved: save.inputs.images,
                inputs: prompt[model().id].inputs };
        }, JSON.parse(fs.readFileSync(path.join(__dirname, "..", "examples", "moss-image-jc.json"), "utf8")));
        assert.equal(jc.shown, true);
        assert.equal(jc.hidden, true);
        assert.equal(jc.fromExample, "1k");
        assert.deepEqual(jc.values, ["1k", "2k", "4k"]);
        assert.equal(jc.inputs.model, "moss-image-jc");
        assert.equal(jc.inputs.resolution, "4k");
        assert.equal(jc.inputs.ratio, "3:4");
        assert.equal(jc.inputs.seed, 0);
        assert.ok(!("image1" in jc.inputs));
        assert.deepEqual(jc.saved, ["2", 0]);
        assert.equal(jc.configKey, "");
        console.log("CANVAS PASS Moss Image JC: import, three resolutions, unconnected reference hidden, 4k save/reload, blanks and SaveImage link preserved. No paid request.");
        const concurrent = await page.evaluate(async () => {
            const app = window.__mossApp;
            const node = window.LiteGraph.createNode("SeedanceConcurrent_Moss_Image_Submit");
            app.graph.clear();
            app.graph.add(node);
            node.pos = [200, 150];
            await new Promise((resolve) => setTimeout(resolve, 250));
            const widget = node.widgets.find((item) => item.name === "ratio");
            const ratios = [...widget.options.values];
            widget.value = "16:9";
            widget.callback?.("16:9");
            const model = node.widgets.find((item) => item.name === "model");
            model.value = "moss-image-jc";
            model.callback?.("moss-image-jc");
            node.widgets.find((item) => item.name === "control_after_generate").value = "fixed";
            node.setSize([800, node.size[1]]);
            node.setSize([440, node.size[1]]);
            await app.loadGraphData(app.graph.serialize());
            await new Promise((resolve) => setTimeout(resolve, 250));
            const restored = app.graph._nodes.find((item) => item.comfyClass === "SeedanceConcurrent_Moss_Image_Submit");
            return { ratios, ratio: restored.widgets.find((item) => item.name === "ratio").value,
                output: restored.outputs[0].type, control: restored.widgets.find((item) => item.name === "control_after_generate").value,
                model: restored.widgets.find((item) => item.name === "model").value,
                resolution: restored.widgets.find((item) => item.name === "resolution").value,
                hidden: restored.inputs.find((item) => item.name === "image1").hidden };
        });
        assert.equal(concurrent.ratios.length, 8);
        assert.equal(concurrent.ratio, "16:9");
        assert.equal(concurrent.output, "SEEDANCE_IMAGE_FUTURE");
        assert.equal(concurrent.control, "fixed");
        assert.equal(concurrent.model, "moss-image-jc");
        assert.equal(concurrent.resolution, "1k");
        assert.equal(concurrent.hidden, true);
        assert.deepEqual(errors, []);
        console.log("CANVAS PASS Moss concurrent submit: stable Future output and controls; zero page errors.");
    } finally { await browser.close(); }
})().catch((error) => { console.error(error); process.exitCode = 1; });
