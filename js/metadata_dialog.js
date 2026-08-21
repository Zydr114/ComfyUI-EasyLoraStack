import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

const SUPPORTED_NODES = new Set(["EasyLoraStack_Stack", "EasyLoraStack_Info"]);

function toast(severity, summary, detail) {
    app.extensionManager?.toast?.add?.({ severity, summary, detail, life: 5000 });
}

function selectedLoras(node) {
    if (!node?.widgets) return [];
    return node.widgets
        .filter((widget) => widget.name === "lora" || /^lora_\d+$/.test(widget.name))
        .map((widget) => String(widget.value || ""))
        .filter((value) => value && value !== "None");
}

async function chooseLora(node) {
    const values = selectedLoras(node);
    if (!values.length) {
        toast("warn", "EasyLoraStack", "Select a LoRA first.");
        return null;
    }
    if (values.length === 1) return values[0];
    const message = `Selected LoRAs:\n${values.map((value, index) => `${index + 1}. ${value}`).join("\n")}\n\nEnter the file to inspect:`;
    return await app.extensionManager.dialog.prompt({
        title: "Choose LoRA",
        message,
        defaultValue: values[0],
    });
}

function addField(container, label, value) {
    if (value === undefined || value === null || value === "" || value.length === 0) return;
    const row = document.createElement("div");
    row.style.marginBottom = "6px";
    const strong = document.createElement("strong");
    strong.textContent = `${label}: `;
    row.append(strong, document.createTextNode(Array.isArray(value) ? value.join(", ") : String(value)));
    container.append(row);
}

function renderDialog(file, info) {
    const dialog = document.createElement("dialog");
    dialog.style.width = "min(780px, 90vw)";
    dialog.style.maxHeight = "85vh";
    dialog.style.overflow = "auto";
    dialog.style.padding = "20px";
    dialog.style.color = "var(--fg-color, #ddd)";
    dialog.style.background = "var(--comfy-menu-bg, #222)";
    dialog.style.border = "1px solid var(--border-color, #555)";
    dialog.style.borderRadius = "10px";

    const header = document.createElement("h2");
    header.textContent = info.display_name || info.model_name || file;
    header.style.marginTop = "0";
    dialog.append(header);

    if (info.has_local_preview || info.preview_url) {
        const image = document.createElement("img");
        image.alt = `Preview for ${file}`;
        image.loading = "lazy";
        image.src = info.has_local_preview
            ? api.apiURL(`/easy_lora_stack/preview?file=${encodeURIComponent(file)}`)
            : info.preview_url;
        image.style.display = "block";
        image.style.maxWidth = "100%";
        image.style.maxHeight = "360px";
        image.style.margin = "0 auto 16px";
        image.style.objectFit = "contain";
        dialog.append(image);
    }

    const details = document.createElement("section");
    addField(details, "File", info.file);
    addField(details, "Alias", info.alias);
    addField(details, "Type", info.category || info.model_type);
    addField(details, "Base model", info.base_model);
    addField(details, "Version", info.version_name);
    addField(details, "Author", info.author);
    addField(details, "Trigger words", info.trained_words);
    addField(details, "Tags", info.tags);
    addField(details, "Sources", info.source_names);
    dialog.append(details);

    if (info.description || info.version_description || info.notes) {
        const text = document.createElement("pre");
        text.textContent = [info.notes, info.version_description || info.description]
            .filter(Boolean)
            .join("\n\n");
        text.style.whiteSpace = "pre-wrap";
        text.style.fontFamily = "inherit";
        text.style.lineHeight = "1.45";
        text.style.padding = "12px";
        text.style.background = "rgba(0,0,0,.18)";
        text.style.borderRadius = "6px";
        dialog.append(text);
    }

    const footer = document.createElement("div");
    footer.style.display = "flex";
    footer.style.gap = "8px";
    footer.style.justifyContent = "flex-end";
    footer.style.marginTop = "16px";
    if (typeof info.source_url === "string" && /^https?:\/\//i.test(info.source_url)) {
        const link = document.createElement("a");
        link.href = info.source_url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.textContent = "Open source";
        link.style.alignSelf = "center";
        footer.append(link);
    }
    const close = document.createElement("button");
    close.type = "button";
    close.textContent = "Close";
    close.addEventListener("click", () => dialog.close());
    footer.append(close);
    dialog.append(footer);
    dialog.addEventListener("close", () => dialog.remove(), { once: true });
    document.body.append(dialog);
    dialog.showModal();
}

async function showMetadata(node) {
    const file = await chooseLora(node);
    if (!file) return;
    try {
        const response = await api.fetchApi(
            `/easy_lora_stack/metadata?mode=auto&file=${encodeURIComponent(file)}`,
        );
        const payload = await response.json();
        if (!response.ok) throw new Error(payload.error || `HTTP ${response.status}`);
        renderDialog(file, payload);
    } catch (error) {
        toast("error", "Unable to load LoRA metadata", String(error?.message || error));
    }
}

app.registerExtension({
    name: "EasyLoraStack.MetadataDialog",

    async beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData.name !== "EasyLoraStack_Info") return;
        const original = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function () {
            original?.apply(this, arguments);
            this.addWidget("button", "Open metadata dialog", null, () => showMetadata(this), {
                serialize: false,
            });
        };
    },

    getNodeMenuItems(node) {
        if (!SUPPORTED_NODES.has(node?.comfyClass)) return [];
        return [
            {
                content: "EasyLoraStack: View LoRA metadata",
                callback: () => showMetadata(node),
            },
        ];
    },
});

