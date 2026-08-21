import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";
import {
    DYNAMIC_NODE_TYPES,
    installDynamicNode,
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

let destroySidebar = null;

app.registerExtension({
    name: "EasyLoraStack.Library",
    actionBarButtons: [
        {
            icon: "pi pi-box",
            label: "LoRA Library",
            tooltip: "打开 EasyLoraStack LoRA 管理器",
            onClick: () => libraryManager.open(),
        },
    ],

    async init() {
        loadStyles();
    },

    async beforeRegisterNodeDef(nodeType, nodeData) {
        installDynamicNode(nodeType, nodeData);
    },

    loadedGraphNode(node) {
        refreshDynamicNode(node);
    },

    async setup() {
        app.extensionManager.registerSidebarTab({
            id: "easy-lora-stack-library",
            title: "LoRA Library",
            icon: "pi pi-box",
            type: "custom",
            render: (container) => {
                destroySidebar?.();
                destroySidebar = libraryManager.mount(container, "sidebar");
            },
            destroy: () => {
                destroySidebar?.();
                destroySidebar = null;
            },
        });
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
