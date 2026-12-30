import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import { originalSeedanceNodeName } from "../web/js/concurrent_node_ui.js";
import { setSeedanceInputVisible, setSeedanceWidgetVisible } from "../web/js/dynamic_widget_ui.js";

let extension;
const context = vm.createContext({
    app: { registerExtension(ext) { extension = ext; } },
    originalSeedanceNodeName, setInputVisible: setSeedanceInputVisible,
    setWidgetVisible: setSeedanceWidgetVisible, resizeSeedanceNode() {},
});
vm.runInContext(fs.readFileSync(new URL("../web/js/midjourney_action_ui.js", import.meta.url), "utf8")
    .replace(/^import[\s\S]*?;\r?\n/gm, ""), context);
const choices = ["8.2", "9", "8.1", "7", "niji 8", "niji 7", "niji 6", "unset"];
const input = {required:{ version:[choices,{default:"8.2"}] }};

for (const name of ["Midjourney_Multi_Action", "SeedanceConcurrent_Midjourney_Image_Submit", "SeedanceConcurrent_Midjourney_Video_Submit"]) {
    class Node {
        constructor() {
            this.inputs = [{name:"api_config",link:4}];
            this.widgets = Object.entries({operation:"midjourney-imagine",version:"8.2",niji:false,quality:"1",
                speed:"relax",draft:false,thinking:false,hd:false,cref:"",cw:-1,dref:"",dw:-1,stop:0,personalize:"",
                prompt:"paper boat",extra:"",size:"1:1",custom_size:"",image_url1:"",task_id:"",video_type:"vid_1.1_i2v_480"})
                .map(([name,value]) => ({name,value,type:"combo",options:{},callback(){}}));
        }
        onConfigure(config) {
            this.one("version").value = config.fixtureVersion;
            this.one("version").callback(config.fixtureVersion);
            // Models with serialized callbacks can set Niji before the version callback as well.
        }
        one(key) { return this.widgets.find(w => w.name === key); }
        choose(key,val) { this.one(key).value = val; this.one(key).callback?.(val); }
        shown(key) { return !String(this.one(key).type).includes("seedance-hidden"); }
    }
    await extension.beforeRegisterNodeDef(Node,{ name,input });
    const node = new Node(); node.onNodeCreated();
    assert.deepEqual(Array.from(node.one("version").options.values),choices);
    assert.equal(node.one("version").name,"version");
    assert.match(node.one("version").label,/Model version/);
    if (name.includes("_Video_")) {
        assert.equal(node.shown("version"),false);
        assert.equal(node.shown("video_type"),true);
        continue;
    }
    node.choose("version","9");
    assert.deepEqual(Array.from(node.one("speed").options.values),["fast"]);
    assert.equal(node.one("speed").value,"fast");
    for (const key of ["hd","thinking","personalize"]) assert.ok(node.shown(key));
    for (const key of ["niji","quality","cref","dref","draft","cw","dw","stop"]) assert.ok(!node.shown(key));
    node.choose("version","7");
    assert.equal(node.one("speed").value,"relax");
    assert.ok(!node.shown("thinking") && node.shown("draft"));
    node.choose("draft",true);
    node.choose("version","9");
    assert.ok(node.shown("draft"),"the user must be able to clear an incompatible saved setting");
    node.choose("draft",false);
    assert.ok(!node.shown("draft"));
    node.choose("operation","midjourney-edits");
    assert.equal(node.one("version").value,"8.2");
    assert.ok(!node.one("version").options.values.includes("9"));
    assert.ok(!node.shown("thinking"));
    node.choose("operation","midjourney-imagine");
    node.choose("version","unset");
    node.choose("prompt","paper boat --v 9");
    assert.ok(node.shown("thinking") && !node.shown("quality"));
    node.choose("prompt","paper boat");
    assert.equal(node.one("speed").value,"relax");
    node.inputs.push({name:"speed",link:52});
    node.choose("version","9");
    assert.equal(node.one("speed").value,"relax");
    assert.equal(node.inputs.pop().link,52);
    node.choose("version","8.2");
    for (const action of ["midjourney-imagine","midjourney-edits"]) {
        node.choose("operation",action);
        assert.equal(node.shown("version"),true);
        node.one("niji").value = true;
        node.onConfigure({fixtureVersion:"7"});
        assert.equal(node.one("niji").value,true,"legacy workflow callback cannot reset its toggle");
        node.choose("version","niji 7");
        assert.equal(node.shown("niji"),false);
        assert.equal(node.shown("quality"),true);
        node.choose("version","niji 8");
        assert.equal(node.shown("quality"),false);
        node.one("niji").value=true;
        node.choose("version","8.2");
        assert.equal(node.one("niji").value,false);
        assert.ok(node.shown("niji") && node.shown("quality"));
        node.choose("version","7");
        node.choose("niji",true);
        node.inputs.push({name:"niji",link:8});
        node.choose("version","8.2");
        assert.equal(node.inputs.at(-1).link,8);
        assert.equal(node.one("niji").value,true);
        node.inputs.pop();
    }
    for (const action of ["midjourney-blend","midjourney-upscale",...(name.startsWith("Midjourney")?["midjourney-describe","midjourney-video"]:[])]) {
        node.choose("operation",action);
        assert.equal(node.shown("version"),false);
        assert.equal(node.shown("niji"),false);
    }
    assert.equal(node.inputs[0].link,4);
}
console.log("Midjourney model selector: shared choices, explicit switching, Niji legacy reload, connected inputs, operation scoping.");
