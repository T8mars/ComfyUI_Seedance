// The pack folder is "ComfyUI_Seedance" after a git clone and "seedance" after a registry install,
// so the module name is read from the URL that ComfyUI serves this file from.
const PLUGIN_FOLDER = decodeURIComponent(
    new URL(import.meta.url).pathname.split("/extensions/").pop().split("/")[0],
);
const PLUGIN_MODULE = `custom_nodes.${PLUGIN_FOLDER}`;

export function belongsToSeedancePlugin(nodeData) {
    const pythonModule = String(nodeData.python_module ?? "");
    return pythonModule === PLUGIN_MODULE || pythonModule.startsWith(`${PLUGIN_MODULE}.`);
}
