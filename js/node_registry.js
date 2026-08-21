import { app } from "../../scripts/app.js";
import { normalizeStack, stackJson } from "./stack_data.js";

export const DYNAMIC_NODE_TYPES = new Set([
    "EasyLoraStack_DynamicStack",
    "EasyLoraStack_DynamicLoader",
]);

class NodeRegistry extends EventTarget {
    constructor() {
        super();
        this.entries = new Set();
    }

    register(node, adapter) {
        const id = String(node.id);
        for (const entry of this.entries) {
            if (entry.node === node) this.entries.delete(entry);
        }
        this.entries.add({ node, adapter });
        if (!node.__elsRegistryAddedHook) {
            node.__elsRegistryAddedHook = true;
            const original = node.onAdded;
            node.onAdded = (...args) => {
                const result = original?.apply(node, args);
                this.emit("nodes-changed", { action: "add", nodeId: String(node.id) });
                return result;
            };
        }
        if (!node.__elsRegistryRemovalHook) {
            node.__elsRegistryRemovalHook = true;
            const original = node.onRemoved;
            node.onRemoved = (...args) => {
                this.unregister(node);
                return original?.apply(node, args);
            };
        }
        this.emit("nodes-changed", { action: "register", nodeId: id });
    }

    unregister(node) {
        const match = [...this.entries].find((entry) => entry.node === node);
        if (!match) return;
        const id = String(match.node.id);
        this.entries.delete(match);
        this.emit("nodes-changed", { action: "remove", nodeId: id });
    }

    list() {
        const graphNodes = new Set(app.graph?._nodes || []);
        return [...this.entries]
            .filter(({ node }) => graphNodes.has(node))
            .map(({ node }) => ({
                id: String(node.id),
                title: String(node.title || node.type || node.comfyClass || "Easy LoRA"),
                type: node.comfyClass,
                node,
            }))
            .sort((a, b) => Number(a.id) - Number(b.id));
    }

    get(nodeId) {
        const entry = [...this.entries].find(({ node }) => String(node.id) === String(nodeId));
        if (!entry) return null;
        if (!(app.graph?._nodes || []).includes(entry.node)) {
            this.entries.delete(entry);
            return null;
        }
        return entry;
    }

    read(nodeId) {
        const entry = this.get(nodeId);
        return entry ? normalizeStack(entry.adapter.getStack()) : null;
    }

    write(nodeId, stack, source = "manager") {
        const entry = this.get(nodeId);
        if (!entry) throw new Error(`LoRA node #${nodeId} is no longer available`);
        const expected = normalizeStack(stack);
        entry.adapter.setStack(expected, source);
        const actual = normalizeStack(entry.adapter.getStack());
        if (stackJson(actual) !== stackJson(expected)) {
            throw new Error(`LoRA node #${nodeId} did not accept the complete stack`);
        }
        return actual;
    }

    notifyStack(node, stack, source = "node") {
        this.emit("stack-changed", {
            nodeId: String(node.id),
            stack: normalizeStack(stack),
            source,
        });
    }

    emit(type, detail) {
        this.dispatchEvent(new CustomEvent(type, { detail }));
    }
}

export const nodeRegistry = new NodeRegistry();
