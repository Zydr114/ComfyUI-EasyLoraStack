import { normalizeStack, stackJson } from "./stack_data.js";

export const DYNAMIC_NODE_TYPES = new Set([
    "EasyLoraStack_DynamicStack",
    "EasyLoraStack_DynamicLoader",
]);

let openLibrary = () => {};

export function setLibraryOpener(callback) {
    openLibrary = callback;
}

function hideNativeWidget(widget) {
    widget.type = "els-hidden";
    widget.computeSize = () => [0, -4];
}

function rowTemplate(item, index, total) {
    const name = item.alias || item.file.split(/[\\/]/).pop();
    return `
        <div class="els-node-row" data-index="${index}" draggable="true" title="${escapeAttr(item.file)}">
            <span class="els-node-grip">⋮⋮</span>
            <input data-field="enabled" type="checkbox" ${item.enabled ? "checked" : ""} title="Enable LoRA">
            <span class="els-node-name">${escapeHtml(name)}</span>
            <label>M <input data-field="strength_model" type="number" min="-20" max="20" step="0.05" value="${item.strength_model}"></label>
            <label>C <input data-field="strength_clip" type="number" min="-20" max="20" step="0.05" value="${item.strength_clip}"></label>
            <button data-action="up" ${index === 0 ? "disabled" : ""} title="Move up">↑</button>
            <button data-action="down" ${index === total - 1 ? "disabled" : ""} title="Move down">↓</button>
            <button data-action="remove" title="Remove">×</button>
        </div>`;
}

function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, (char) => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    })[char]);
}

function escapeAttr(value) {
    return escapeHtml(value);
}

function installInstance(node) {
    const source = node.widgets?.find((widget) => widget.name === "stack_json");
    if (!source || node.__elsDynamicInstalled) return;
    node.__elsDynamicInstalled = true;
    hideNativeWidget(source);

    const container = document.createElement("div");
    container.className = "els-node-stack";
    let state = normalizeStack(source.value);
    let dragIndex = -1;

    const commit = () => {
        source.value = stackJson(state);
        node.graph?.change?.();
        node.setDirtyCanvas?.(true, true);
        node.graph?.setDirtyCanvas?.(true, true);
    };
    const render = () => {
        state = normalizeStack(source.value || state);
        container.innerHTML = `
            <div class="els-node-toolbar">
                <button data-action="library">＋ LoRA Library</button>
                <span>${state.items.length} LoRA${state.items.length === 1 ? "" : "s"}</span>
                <button data-action="clear" ${state.items.length ? "" : "disabled"}>Clear</button>
            </div>
            <div class="els-node-rows">
                ${state.items.length
                    ? state.items.map((item, index) => rowTemplate(item, index, state.items.length)).join("")
                    : '<div class="els-node-empty">Open LoRA Library to add models</div>'}
            </div>`;
        requestAnimationFrame(() => {
            const size = node.computeSize?.() || node.size;
            const baseHeight = node.comfyClass === "EasyLoraStack_DynamicLoader" ? 132 : 102;
            const desiredHeight = baseHeight + Math.max(1, state.items.length) * 31;
            node.setSize?.([Math.max(430, size?.[0] || 430), Math.max(desiredHeight, size?.[1] || 0)]);
            node.graph?.setDirtyCanvas?.(true, true);
        });
    };

    container.addEventListener("click", (event) => {
        const button = event.target.closest("button[data-action]");
        if (!button) return;
        const action = button.dataset.action;
        const row = button.closest(".els-node-row");
        const index = Number(row?.dataset.index);
        if (action === "library") return openLibrary(node);
        if (action === "clear") state.items = [];
        if (action === "remove") state.items.splice(index, 1);
        if (action === "up" && index > 0) {
            [state.items[index - 1], state.items[index]] = [state.items[index], state.items[index - 1]];
        }
        if (action === "down" && index < state.items.length - 1) {
            [state.items[index + 1], state.items[index]] = [state.items[index], state.items[index + 1]];
        }
        commit();
        render();
    });
    container.addEventListener("change", (event) => {
        const input = event.target.closest("input[data-field]");
        const row = input?.closest(".els-node-row");
        if (!input || !row) return;
        const item = state.items[Number(row.dataset.index)];
        if (!item) return;
        item[input.dataset.field] = input.type === "checkbox" ? input.checked : Number(input.value);
        commit();
    });
    container.addEventListener("dragstart", (event) => {
        dragIndex = Number(event.target.closest(".els-node-row")?.dataset.index ?? -1);
    });
    container.addEventListener("dragover", (event) => event.preventDefault());
    container.addEventListener("drop", (event) => {
        event.preventDefault();
        const target = Number(event.target.closest(".els-node-row")?.dataset.index ?? -1);
        if (dragIndex < 0 || target < 0 || dragIndex === target) return;
        const [item] = state.items.splice(dragIndex, 1);
        state.items.splice(target, 0, item);
        commit();
        render();
    });

    node.addDOMWidget("els_stack_rows", "els_stack_rows", container, {
        serialize: false,
        hideOnZoom: false,
        getMinHeight: () => 50 + Math.max(1, state.items.length) * 31,
        getMaxHeight: () => 50 + Math.max(1, state.items.length) * 31,
    });
    node.__elsGetStack = () => normalizeStack(source.value);
    node.__elsSetStack = (stack) => {
        source.value = stackJson(stack);
        state = normalizeStack(stack);
        commit();
        render();
    };
    node.__elsRefresh = render;
    render();
}

export function installDynamicNode(nodeType, nodeData) {
    if (!DYNAMIC_NODE_TYPES.has(nodeData.name)) return;
    const original = nodeType.prototype.onNodeCreated;
    nodeType.prototype.onNodeCreated = function () {
        original?.apply(this, arguments);
        installInstance(this);
    };
}

export function refreshDynamicNode(node) {
    if (DYNAMIC_NODE_TYPES.has(node?.comfyClass)) {
        installInstance(node);
        node.__elsRefresh?.();
    }
}
