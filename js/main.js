import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";
import {
    DYNAMIC_NODE_TYPES,
    createStackWidget,
    refreshDynamicNode,
    setLibraryOpener,
} from "./dynamic_widget.js";
import { libraryManager } from "./library_manager.js";

function loadStyles() {
    if (document.querySelector("link[data-easy-lora-stack]")) return;
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.dataset.easyLoraStack = "true";
    link.href = new URL("./easy_lora_stack.css", import.meta.url).href;
    document.head.append(link);
}

setLibraryOpener((node) => libraryManager.open(node));

function installFloatingLauncher() {
    if (document.querySelector("[data-easy-lora-launcher]")) return;
    const button = document.createElement("button");
    button.type = "button";
    button.className = "els-floating-launcher";
    button.dataset.easyLoraLauncher = "true";
    button.title = "打开 LoRA Library";
    button.setAttribute("aria-label", "打开 LoRA Library");
    button.setAttribute("aria-pressed", "false");
    button.innerHTML = '<span class="els-floating-mark">EL</span><span class="els-floating-label">LoRA</span>';
    button.addEventListener("click", () => libraryManager.toggle());
    libraryManager.addEventListener("visibility-changed", ({ detail }) => {
        button.classList.toggle("active", detail.open);
        button.setAttribute("aria-pressed", String(detail.open));
        button.title = detail.open ? "关闭 LoRA Library" : "打开 LoRA Library";
    });
    document.body.append(button);
}

app.registerExtension({
    name: "EasyLoraStack.Library",
    async init() {
        loadStyles();
    },

    getCustomWidgets() {
        return { EASY_LORA_STACK_WIDGET: createStackWidget };
    },

    loadedGraphNode(node) {
        refreshDynamicNode(node);
    },

    async setup() {
        installFloatingLauncher();
        api.addEventListener("easy_lora_stack.library_changed", () => {
            void libraryManager.reloadLibrary();
        });
        api.addEventListener("easy_lora_stack.presets_changed", () => {
            void libraryManager.reloadPresets();
        });
    },

    getNodeMenuItems(node) {
        const supported = DYNAMIC_NODE_TYPES.has(node?.comfyClass)
            || node?.comfyClass === "EasyLoraStack_Stack";
        if (!supported) return [];
        return [{
            content: "EasyLoraStack: Open LoRA Library",
            callback: () => libraryManager.open(DYNAMIC_NODE_TYPES.has(node.comfyClass) ? node : null),
        }];
    },
});
