import { DYNAMIC_NODE_TYPES, nodeRegistry } from "./node_registry.js";
import { normalizeStack, stackJson } from "./stack_data.js";

export { DYNAMIC_NODE_TYPES } from "./node_registry.js";

let openLibrary = () => {};

export function setLibraryOpener(callback) {
    openLibrary = callback;
}

function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, (char) => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    })[char]);
}

function rowTemplate(item, index, total) {
    const name = item.alias || item.file.split(/[\\/]/).pop();
    return `
        <div class="els-node-row" data-index="${index}" draggable="true" title="${escapeHtml(item.file)}">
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

function inputDefault(inputData) {
    if (Array.isArray(inputData)) return inputData[1]?.default;
    return inputData?.options?.default ?? inputData?.default;
}

export function createStackWidget(node, inputName, inputData) {
    const container = document.createElement("div");
    container.className = "els-node-stack";
    let state = normalizeStack(inputDefault(inputData));
    let dragIndex = -1;
    let widget = null;

    const resize = () => requestAnimationFrame(() => {
        const computed = node.computeSize?.() || node.size || [480, 140];
        node.setSize?.([Math.max(480, computed[0] || 480), computed[1]]);
        node.setDirtyCanvas?.(true, true);
        widget?.triggerDraw?.();
    });

    const render = () => {
        container.innerHTML = `
            <div class="els-node-toolbar">
                <button data-action="library">＋ LoRA Library</button>
                <span>${state.items.length} LoRA${state.items.length === 1 ? "" : "s"}</span>
                <button data-action="clear" ${state.items.length ? "" : "disabled"}>Clear</button>
            </div>
            <div class="els-node-rows">
                ${state.items.length
                    ? state.items.map((item, index) => rowTemplate(item, index, state.items.length)).join("")
                    : '<div class="els-node-empty">Open LoRA Library to edit this node</div>'}
            </div>`;
        resize();
    };

    const store = (source = "node", notify = true) => {
        const value = stackJson(state);
        if (source !== "workflow") node.graph?.change?.();
        node.setDirtyCanvas?.(true, true);
        if (notify) nodeRegistry.notifyStack(node, state, source);
        return value;
    };

    const setState = (value, source = "external", notify = true) => {
        state = normalizeStack(value);
        store(source, notify);
        render();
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
        store("node");
        render();
    });

    container.addEventListener("change", (event) => {
        const input = event.target.closest("input[data-field]");
        const row = input?.closest(".els-node-row");
        if (!input || !row) return;
        const item = state.items[Number(row.dataset.index)];
        if (!item) return;
        item[input.dataset.field] = input.type === "checkbox" ? input.checked : Number(input.value);
        store("node");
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
        store("node");
        render();
    });

    widget = node.addDOMWidget(inputName, "EASY_LORA_STACK_WIDGET", container, {
        serialize: true,
        hideOnZoom: false,
        getValue: () => stackJson(state),
        setValue: (value) => setState(value, "workflow", false),
        getMinHeight: () => 48 + Math.max(1, state.items.length) * 31,
        getMaxHeight: () => 48 + Math.max(1, state.items.length) * 31,
    });
    widget.serializeValue = () => stackJson(state);

    const adapter = {
        getStack: () => normalizeStack(state),
        setStack: (stack, source = "external") => setState(stack, source, true),
    };
    node.__elsGetStack = adapter.getStack;
    node.__elsSetStack = adapter.setStack;
    node.__elsRefresh = render;
    nodeRegistry.register(node, adapter);
    render();
    return { widget };
}

export function refreshDynamicNode(node) {
    if (DYNAMIC_NODE_TYPES.has(node?.comfyClass)) node.__elsRefresh?.();
}
