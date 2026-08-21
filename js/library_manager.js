import { app } from "../../scripts/app.js";
import { elsApi } from "./api_client.js";
import { DYNAMIC_NODE_TYPES, nodeRegistry } from "./node_registry.js";
import { itemFromLibrary, normalizeStack, stackJson } from "./stack_data.js";

const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
})[char]);

function safeUrl(value) {
    return /^https:\/\//i.test(String(value || "")) ? String(value) : "";
}

function toast(severity, summary, detail) {
    app.extensionManager?.toast?.add?.({ severity, summary, detail, life: 4500 });
}

function facetOptions(items, selected, emptyLabel = "全部") {
    return [`<option value="">${emptyLabel}</option>`, ...(items || []).map(({ value, count }) => (
        `<option value="${escapeHtml(value)}" ${value === selected ? "selected" : ""}>${escapeHtml(value)} (${count})</option>`
    ))].join("");
}

class LoraLibraryManager extends EventTarget {
    constructor() {
        super();
        this.items = [];
        this.facets = {};
        this.presets = [];
        this.total = 0;
        this.views = new Set();
        this.filters = {
            search: "", folder: "", category: "", base_model: "", tag: "",
            favorite: false, missing_metadata: false, sort: "name", limit: 1000,
        };
        this.targetNodeId = "";
        this.composition = normalizeStack(null);
        this.activePreset = "";
        this.presetModified = false;
        this.syncStatus = "请选择要编辑的节点";
        this.initialized = false;
        this.loading = false;
        this.rescanning = false;
        this.searchTimer = 0;
        this.requestSequence = 0;
        this.searchController = null;
        this.dialog = null;
        this.overlay = null;
        nodeRegistry.addEventListener("nodes-changed", (event) => this.onNodesChanged(event.detail));
        nodeRegistry.addEventListener("stack-changed", (event) => this.onNodeStackChanged(event.detail));
    }

    async initialize() {
        if (this.initialized) return;
        this.initialized = true;
        await Promise.all([this.reloadLibrary(), this.reloadPresets()]);
    }

    shell() {
        return `<section class="els-shell">
            <header class="els-header">
                <div class="els-brand"><span class="els-logo">EL</span><div><strong>LoRA Library</strong><small data-role="library-count">0 个模型</small></div></div>
                <div class="els-header-actions">
                    <button data-action="rescan" title="重新扫描">↻</button>
                    <button data-action="close-full">关闭</button>
                </div>
            </header>
            <div class="els-node-session">
                <label>编辑节点 <select data-role="target-node"></select></label>
                <button data-action="create-stack">＋ Stack</button>
                <button data-action="create-loader">＋ Loader</button>
                <span data-role="sync-status"></span>
            </div>
            <div class="els-toolbar">
                <input data-role="search" type="search" placeholder="搜索名称、别名、标签、触发词…" autocomplete="off">
                <select data-filter="sort">
                    <option value="name">按名称</option><option value="file">按文件</option>
                    <option value="modified">最近更新</option><option value="recent">最近使用</option>
                </select>
            </div>
            <div class="els-workspace">
                <nav class="els-navigation">
                    <details class="els-nav-section" open>
                        <summary><span>素材筛选</span><small>FILTER</small></summary>
                        <div class="els-nav-section-body">
                            <label>文件夹<select data-filter="folder"></select></label>
                            <label>类型<select data-filter="category"></select></label>
                            <label>基础模型<select data-filter="base_model"></select></label>
                            <label>用户标签<select data-filter="tag"></select></label>
                            <label class="els-check"><input data-filter="favorite" type="checkbox"> 仅收藏</label>
                            <label class="els-check"><input data-filter="missing_metadata" type="checkbox"> 缺少本地元数据</label>
                        </div>
                    </details>
                    <details class="els-nav-section els-presets" open>
                        <summary><span>预设管理</span><small>PRESET</small></summary>
                        <div class="els-nav-section-body">
                            <button class="els-save-preset" data-action="save-preset" title="保存当前节点组合">＋ 保存当前组合</button>
                            <div data-role="preset-list"></div>
                        </div>
                    </details>
                </nav>
                <main class="els-library-pane">
                    <div class="els-quick-filters">
                        <button data-action="toggle-favorite">★ 收藏</button>
                        <button data-action="toggle-missing">无元数据</button>
                        <button data-action="clear-filters">清除筛选</button>
                    </div>
                    <div class="els-result-line" data-role="result-status"></div>
                    <div class="els-card-grid" data-role="card-grid"></div>
                </main>
                <aside class="els-inspector"><div data-role="stack-panel"></div></aside>
            </div>
        </section>`;
    }

    mount(container, mode = "full") {
        const view = { container, mode, listeners: [] };
        container.classList.add("els-root", `els-${mode}`);
        container.innerHTML = this.shell();
        for (const [name, handler] of [
            ["click", (event) => this.onClick(view, event)],
            ["change", (event) => this.onChange(view, event)],
            ["input", (event) => this.onInput(view, event)],
            ["dragstart", (event) => this.onDragStart(event)],
            ["dragover", (event) => event.preventDefault()],
            ["drop", (event) => this.onDrop(event)],
        ]) {
            container.addEventListener(name, handler);
            view.listeners.push([name, handler]);
        }
        this.views.add(view);
        this.renderView(view);
        void this.initialize();
        return () => {
            for (const [name, handler] of view.listeners) container.removeEventListener(name, handler);
            this.views.delete(view);
            container.replaceChildren();
        };
    }

    open(node = null) {
        if (node && DYNAMIC_NODE_TYPES.has(node.comfyClass)) this.bindNode(node.id);
        if (!this.dialog) {
            this.dialog = document.createElement("dialog");
            this.dialog.className = "els-manager-dialog";
            const host = document.createElement("div");
            this.dialog.append(host);
            this.mount(host, "full");
            this.dialog.addEventListener("click", (event) => {
                if (event.target === this.dialog) this.dialog.close();
            });
            this.dialog.addEventListener("close", () => {
                this.dispatchEvent(new CustomEvent("visibility-changed", { detail: { open: false } }));
            });
            document.body.append(this.dialog);
        }
        this.renderAll();
        if (!this.dialog.open) {
            this.dialog.showModal();
            this.dispatchEvent(new CustomEvent("visibility-changed", { detail: { open: true } }));
        }
    }

    toggle() {
        if (this.dialog?.open) this.dialog.close();
        else this.open();
    }

    renderAll() {
        for (const view of this.views) this.renderView(view);
        this.refreshDetailSelection();
    }

    renderView(view) {
        this.renderTargets(view);
        this.renderFilters(view);
        this.renderPresets(view);
        this.renderCards(view, true);
        this.renderStack(view);
        this.renderStatus(view);
    }

    renderTargets(view) {
        const select = view.container.querySelector('[data-role="target-node"]');
        if (!select) return;
        const options = nodeRegistry.list().map((entry) => (
            `<option value="${entry.id}" ${entry.id === this.targetNodeId ? "selected" : ""}>${escapeHtml(entry.title)} · #${entry.id}</option>`
        ));
        select.innerHTML = `<option value="">选择 Dynamic Stack / Loader…</option>${options.join("")}`;
    }

    renderFilters(view) {
        const mapping = {
            folder: this.facets.folders,
            category: this.facets.categories,
            base_model: this.facets.base_models,
            tag: this.facets.tags,
        };
        for (const [name, items] of Object.entries(mapping)) {
            const select = view.container.querySelector(`[data-filter="${name}"]`);
            if (select) select.innerHTML = facetOptions(items, this.filters[name]);
        }
        for (const name of ["favorite", "missing_metadata"]) {
            const input = view.container.querySelector(`[data-filter="${name}"]`);
            if (input) input.checked = Boolean(this.filters[name]);
        }
        const sort = view.container.querySelector('[data-filter="sort"]');
        if (sort) sort.value = this.filters.sort;
        const search = view.container.querySelector('[data-role="search"]');
        if (search && document.activeElement !== search) search.value = this.filters.search;
        view.container.querySelector('[data-action="toggle-favorite"]')?.classList.toggle("active", this.filters.favorite);
        view.container.querySelector('[data-action="toggle-missing"]')?.classList.toggle("active", this.filters.missing_metadata);
    }

    renderPresets(view) {
        const host = view.container.querySelector('[data-role="preset-list"]');
        if (!host) return;
        host.innerHTML = this.presets.map((preset) => `<div class="els-preset" data-preset="${escapeHtml(preset.name)}">
            <div class="els-preset-head"><strong title="${escapeHtml(preset.description || preset.name)}">${escapeHtml(preset.name)}</strong><span>${preset.stack?.items?.length || 0} LoRA</span></div>
            <div class="els-preset-buttons">
                <button data-action="preset-view">查看</button>
                <button data-action="preset-replace" title="用此预设替换当前节点">替换</button>
                <button data-action="preset-append" title="将此预设追加到当前节点">追加</button>
                <button data-action="preset-rename">重命名</button>
                <button data-action="preset-delete">删除</button>
            </div>
        </div>`).join("") || '<small class="els-muted">尚未保存预设</small>';
    }

    cardHtml(item) {
        const inStack = this.composition.items.some((row) => row.file === item.file);
        const source = item.has_local_preview ? elsApi.previewUrl(item.file) : safeUrl(item.preview_url);
        return `<article class="els-card ${inStack ? "active" : ""}" data-file="${escapeHtml(item.file)}">
            <button class="els-card-select" data-action="show-detail" title="查看元数据">
                <div class="els-preview">${source ? `<img loading="lazy" src="${escapeHtml(source)}" alt="">` : ""}<span>LoRA</span></div>
                <div class="els-card-body"><strong title="${escapeHtml(item.file)}">${escapeHtml(item.alias || item.display_name || item.name)}</strong>
                    <small>${escapeHtml(item.base_model || "未知模型")}</small>
                    <div class="els-chips">${item.category ? `<span>${escapeHtml(item.category)}</span>` : ""}${item.favorite ? "<span>★</span>" : ""}</div>
                </div>
            </button>
            <button class="els-add ${inStack ? "added" : ""}" data-action="toggle-item" aria-pressed="${inStack}" title="${inStack ? "从当前节点移除" : "加入当前节点"}">${inStack ? "−" : "+"}</button>
        </article>`;
    }

    renderCards(view, preserveScroll = false) {
        const grid = view.container.querySelector('[data-role="card-grid"]');
        if (!grid) return;
        const pane = grid.closest(".els-library-pane");
        const scrollTop = preserveScroll ? pane?.scrollTop || 0 : 0;
        grid.innerHTML = this.items.map((item) => this.cardHtml(item)).join("")
            || '<div class="els-empty">没有符合条件的 LoRA</div>';
        if (pane) pane.scrollTop = scrollTop;
        for (const image of grid.querySelectorAll("img")) {
            image.addEventListener("error", () => image.closest(".els-preview")?.classList.add("els-image-error"), { once: true });
        }
    }

    renderStack(view) {
        const host = view.container.querySelector('[data-role="stack-panel"]');
        if (!host) return;
        const target = nodeRegistry.list().find((entry) => entry.id === this.targetNodeId);
        const presetLabel = this.activePreset
            ? `${escapeHtml(this.activePreset)}${this.presetModified ? " · 已修改" : ""}`
            : "未关联预设";
        host.innerHTML = `<section class="els-composition">
            <div class="els-section-title"><div><h2>当前节点 Stack</h2><small>${target ? `${escapeHtml(target.title)} · #${target.id}` : "请选择节点"}</small></div><span>${this.composition.items.length}</span></div>
            <div class="els-active-preset"><span>当前预设</span><strong>${presetLabel}</strong></div>
            <div class="els-composition-list">${this.composition.items.map((item, index) => `
                <div class="els-composition-row" data-index="${index}" draggable="true">
                    <span class="els-grip">⋮⋮</span><input data-stack-field="enabled" type="checkbox" ${item.enabled ? "checked" : ""}>
                    <strong title="${escapeHtml(item.file)}">${escapeHtml(item.alias || item.file.split(/[\\/]/).pop())}</strong>
                    <label>M<input data-stack-field="strength_model" type="number" min="-20" max="20" step="0.05" value="${item.strength_model}"></label>
                    <label>C<input data-stack-field="strength_clip" type="number" min="-20" max="20" step="0.05" value="${item.strength_clip}"></label>
                    <button data-action="stack-remove">×</button>
                </div>`).join("") || '<div class="els-empty">选择节点后，从中间浏览区添加 LoRA</div>'}</div>
            <div class="els-composition-actions">
                <button data-action="pull-node" ${target ? "" : "disabled"}>从节点重载</button>
                <button data-action="save-preset" ${target && this.composition.items.length ? "" : "disabled"}>另存预设</button>
                <button data-action="update-preset" ${this.activePreset ? "" : "disabled"}>更新预设</button>
                <button data-action="clear-stack" ${target && this.composition.items.length ? "" : "disabled"}>清空</button>
            </div>
        </section>`;
    }

    renderStatus(view) {
        const count = view.container.querySelector('[data-role="library-count"]');
        if (count) count.textContent = `${this.total} 个模型`;
        const status = view.container.querySelector('[data-role="sync-status"]');
        if (status) status.textContent = this.syncStatus;
        const result = view.container.querySelector('[data-role="result-status"]');
        if (result) result.textContent = this.loading ? "正在搜索…" : `${this.total} 个结果`;
    }

    async reloadLibrary(force = false) {
        if (!force && this.rescanning) return;
        const sequence = ++this.requestSequence;
        this.searchController?.abort();
        this.searchController = new AbortController();
        this.loading = true;
        if (force) this.rescanning = true;
        for (const view of this.views) this.renderStatus(view);
        try {
            const payload = force
                ? await elsApi.rescan()
                : await elsApi.library(this.filters, { signal: this.searchController.signal });
            if (sequence !== this.requestSequence) return;
            this.items = payload.items || [];
            this.facets = payload.facets || {};
            this.total = Number(payload.total || 0);
            for (const view of this.views) {
                this.renderFilters(view);
                this.renderCards(view, false);
            }
        } catch (error) {
            if (error.name !== "AbortError") toast("error", "LoRA 搜索失败", error.message);
        } finally {
            if (sequence === this.requestSequence) {
                this.loading = false;
                if (force) this.rescanning = false;
                for (const view of this.views) this.renderStatus(view);
            }
        }
    }

    async reloadPresets() {
        try {
            this.presets = (await elsApi.presets()).items || [];
            for (const view of this.views) this.renderPresets(view);
        } catch (error) {
            toast("error", "无法读取预设", error.message);
        }
    }

    bindNode(nodeId) {
        const stack = nodeRegistry.read(nodeId);
        if (!stack) {
            this.targetNodeId = "";
            this.composition = normalizeStack(null);
            this.syncStatus = "目标节点不可用";
        } else {
            this.targetNodeId = String(nodeId);
            this.composition = stack;
            this.activePreset = "";
            this.presetModified = false;
            this.syncStatus = `已同步到节点 #${nodeId}`;
        }
        this.renderAll();
    }

    syncComposition(markModified = true) {
        if (!this.targetNodeId) {
            toast("warn", "请选择节点", "LoRA Library 必须绑定 Dynamic Stack 或 Loader");
            return false;
        }
        this.syncStatus = "正在同步…";
        for (const view of this.views) this.renderStatus(view);
        try {
            this.composition = nodeRegistry.write(this.targetNodeId, this.composition, "manager");
            if (markModified && this.activePreset) this.presetModified = true;
            this.syncStatus = `已同步到节点 #${this.targetNodeId}`;
            for (const view of this.views) {
                this.renderStack(view);
                this.renderCards(view, true);
                this.renderStatus(view);
            }
            this.refreshDetailSelection();
            return true;
        } catch (error) {
            this.syncStatus = "同步失败";
            this.composition = nodeRegistry.read(this.targetNodeId) || normalizeStack(null);
            toast("error", "节点同步失败", error.message);
            this.renderAll();
            return false;
        }
    }

    onNodesChanged({ action, nodeId }) {
        if (action === "remove" && String(nodeId) === this.targetNodeId) {
            this.targetNodeId = "";
            this.composition = normalizeStack(null);
            this.activePreset = "";
            this.presetModified = false;
            this.syncStatus = "目标节点已删除，请重新选择";
        }
        for (const view of this.views) {
            this.renderTargets(view);
            this.renderStack(view);
            this.renderStatus(view);
        }
    }

    onNodeStackChanged({ nodeId, stack, source }) {
        if (String(nodeId) !== this.targetNodeId) return;
        this.composition = normalizeStack(stack);
        if (source === "node" && this.activePreset) this.presetModified = true;
        this.syncStatus = `已同步到节点 #${nodeId}`;
        for (const view of this.views) {
            this.renderStack(view);
            this.renderCards(view, true);
            this.renderStatus(view);
        }
        this.refreshDetailSelection();
    }

    onInput(_view, event) {
        if (event.target.dataset.role !== "search") return;
        this.filters.search = event.target.value;
        clearTimeout(this.searchTimer);
        this.searchTimer = setTimeout(() => void this.reloadLibrary(), 400);
    }

    onChange(_view, event) {
        if (event.target.dataset.role === "target-node") return this.bindNode(event.target.value);
        const filter = event.target.dataset.filter;
        if (filter) {
            this.filters[filter] = event.target.type === "checkbox" ? event.target.checked : event.target.value;
            void this.reloadLibrary();
            return;
        }
        const field = event.target.dataset.stackField;
        if (field) {
            const item = this.composition.items[Number(event.target.closest("[data-index]")?.dataset.index)];
            if (!item) return;
            item[field] = event.target.type === "checkbox" ? event.target.checked : Number(event.target.value);
            this.syncComposition(true);
        }
    }

    async onClick(_view, event) {
        const target = event.target.closest("[data-action]");
        if (!target) return;
        const action = target.dataset.action;
        const file = target.closest("[data-file]")?.dataset.file;
        const presetName = target.closest("[data-preset]")?.dataset.preset;
        if (action === "close-full") return this.dialog?.close();
        if (action === "rescan") return void this.reloadLibrary(true);
        if (action === "toggle-favorite") this.filters.favorite = !this.filters.favorite;
        else if (action === "toggle-missing") this.filters.missing_metadata = !this.filters.missing_metadata;
        else if (action === "clear-filters") Object.assign(this.filters, { search: "", folder: "", category: "", base_model: "", tag: "", favorite: false, missing_metadata: false });
        else if (action === "show-detail") return this.openDetail(file);
        else if (action === "toggle-item") return this.toggleItem(file);
        else if (action === "stack-remove") {
            this.composition.items.splice(Number(target.closest("[data-index]")?.dataset.index), 1);
            return this.syncComposition(true);
        } else if (action === "clear-stack") {
            this.composition = normalizeStack(null);
            return this.syncComposition(true);
        } else if (action === "pull-node") return this.bindNode(this.targetNodeId);
        else if (action === "save-preset") return this.openPresetForm("save");
        else if (action === "update-preset") return this.openPresetForm("update", this.activePreset);
        else if (action === "preset-view") return this.openPresetView(presetName);
        else if (action === "preset-replace") return this.usePreset(presetName, false);
        else if (action === "preset-append") return this.usePreset(presetName, true);
        else if (action === "preset-rename") return this.openRenamePreset(presetName);
        else if (action === "preset-delete") return this.openDeletePreset(presetName);
        else if (action === "create-stack") return this.createNode("EasyLoraStack_DynamicStack");
        else if (action === "create-loader") return this.createNode("EasyLoraStack_DynamicLoader");
        else return;
        this.renderAll();
        void this.reloadLibrary();
    }

    toggleItem(file) {
        if (!this.targetNodeId) {
            toast("warn", "请选择节点", "先在顶部选择或创建要编辑的节点");
            return null;
        }
        const item = this.items.find((entry) => entry.file === file);
        if (!item) return null;
        const index = this.composition.items.findIndex((row) => row.file === file);
        if (index >= 0) this.composition.items = this.composition.items.filter((row) => row.file !== file);
        else this.composition.items.push(itemFromLibrary(item));
        return this.syncComposition(true) ? index < 0 : null;
    }

    refreshDetailSelection() {
        const host = this.overlay?.querySelector(".els-detail-overlay[data-file]");
        const button = host?.querySelector('[data-detail-action="toggle"]');
        if (!host || !button) return;
        const selected = this.composition.items.some((item) => item.file === host.dataset.file);
        button.classList.toggle("active", selected);
        button.textContent = selected ? "从当前节点移除" : "加入当前节点";
    }

    usePreset(name, append) {
        if (!this.targetNodeId) {
            toast("warn", "请选择节点", "应用预设前必须选择目标节点");
            return;
        }
        const preset = this.presets.find((entry) => entry.name === name);
        if (!preset) return;
        const incoming = normalizeStack(preset.stack);
        this.composition = append
            ? normalizeStack({ items: [...this.composition.items, ...incoming.items] })
            : incoming;
        this.activePreset = append ? "" : name;
        this.presetModified = false;
        this.syncComposition(false);
    }

    createNode(type) {
        const factory = globalThis.LiteGraph?.createNode;
        if (!factory || !app.graph) {
            toast("error", "无法创建节点", "当前 ComfyUI 前端未提供节点工厂");
            return;
        }
        const node = factory(type);
        if (!node) return;
        app.graph.add(node);
        const mouse = app.canvas?.graph_mouse || [100, 100];
        node.pos = [mouse[0], mouse[1]];
        app.canvas?.selectNode?.(node);
        this.bindNode(node.id);
    }

    onDragStart(event) {
        const row = event.target.closest(".els-composition-row");
        if (row) event.dataTransfer.setData("text/easy-lora-stack-index", row.dataset.index);
    }

    onDrop(event) {
        const row = event.target.closest(".els-composition-row");
        const from = Number(event.dataTransfer.getData("text/easy-lora-stack-index"));
        const to = Number(row?.dataset.index ?? -1);
        if (!Number.isInteger(from) || to < 0 || from === to) return;
        const [item] = this.composition.items.splice(from, 1);
        if (!item) return;
        this.composition.items.splice(to, 0, item);
        this.syncComposition(true);
    }

    createOverlay(title, body) {
        this.overlay?.remove();
        const dialog = document.createElement("dialog");
        dialog.className = "els-overlay";
        dialog.innerHTML = `<header><h2>${escapeHtml(title)}</h2><button type="button" data-close>×</button></header><div class="els-overlay-body">${body}</div>`;
        dialog.querySelector("[data-close]").addEventListener("click", () => dialog.close());
        dialog.addEventListener("close", () => { dialog.remove(); if (this.overlay === dialog) this.overlay = null; }, { once: true });
        document.body.append(dialog);
        this.overlay = dialog;
        dialog.showModal();
        return dialog;
    }

    async openDetail(file) {
        let item = this.items.find((entry) => entry.file === file);
        if (!item) return;
        const selected = this.composition.items.some((entry) => entry.file === file);
        const image = item.has_local_preview ? elsApi.previewUrl(file) : safeUrl(item.preview_url);
        const dialog = this.createOverlay(item.alias || item.display_name || item.name, `
            <div class="els-detail-overlay" data-file="${escapeHtml(file)}">
                ${image ? `<div class="els-detail-preview els-preview"><img src="${escapeHtml(image)}" alt=""><span>LoRA</span></div>` : ""}
                <div class="els-meta-grid"><span>基础模型<strong>${escapeHtml(item.base_model || "—")}</strong></span><span>作者<strong>${escapeHtml(item.author || "—")}</strong></span><span>版本<strong>${escapeHtml(item.version_name || "—")}</strong></span><span>来源<strong>${escapeHtml((item.source_names || []).join(", ") || "—")}</strong></span></div>
                ${(item.trained_words || []).length ? `<div class="els-trigger"><b>触发词</b><code>${escapeHtml(item.trained_words.join(", "))}</code></div>` : ""}
                <form class="els-detail-form"><label>别名<input name="alias" value="${escapeHtml(item.alias || "")}"></label><label>类型<input name="category" value="${escapeHtml(item.category || "")}"></label><label>用户标签<input name="user_tags" value="${escapeHtml((item.user_tags || []).join(", "))}"></label><div class="els-weight-pair"><label>MODEL 默认权重<input name="default_strength_model" type="number" step="0.05" value="${item.default_strength_model ?? 1}"></label><label>CLIP 默认权重<input name="default_strength_clip" type="number" step="0.05" value="${item.default_strength_clip ?? 1}"></label></div><label>备注<textarea name="notes" rows="3">${escapeHtml(item.notes || "")}</textarea></label></form>
                ${(item.version_description || item.description) ? `<details><summary>模型说明</summary><div class="els-description">${escapeHtml(item.version_description || item.description)}</div></details>` : ""}
                <div class="els-civitai-status" data-role="civitai-status">${item.source_names?.includes("civitai") ? "已包含 Civitai 元数据" : "当前使用本地元数据"}</div>
                <div class="els-detail-actions"><button data-detail-action="save">保存资料</button><button data-detail-action="civitai">获取 Civitai 元数据</button><button class="els-detail-toggle ${selected ? "active" : ""}" data-detail-action="toggle">${selected ? "从当前节点移除" : "加入当前节点"}</button>${safeUrl(item.source_url) ? `<a href="${escapeHtml(item.source_url)}" target="_blank" rel="noopener">打开来源</a>` : ""}</div>
            </div>`);
        dialog.addEventListener("click", async (event) => {
            const button = event.target.closest("[data-detail-action]");
            if (!button) return;
            const action = button.dataset.detailAction;
            const status = dialog.querySelector('[data-role="civitai-status"]');
            if (action === "toggle") {
                const nowSelected = this.toggleItem(file);
                if (nowSelected === null) return;
                button.classList.toggle("active", nowSelected);
                button.textContent = nowSelected ? "从当前节点移除" : "加入当前节点";
                return;
            }
            if (action === "save") {
                const data = new FormData(dialog.querySelector("form"));
                button.disabled = true;
                try {
                    const payload = await elsApi.updateItem({ file, alias: data.get("alias"), category: data.get("category"), user_tags: String(data.get("user_tags") || "").split(/[,，]/).map((tag) => tag.trim()).filter(Boolean), notes: data.get("notes"), default_strength_model: Number(data.get("default_strength_model")), default_strength_clip: Number(data.get("default_strength_clip")), favorite: item.favorite || false });
                    this.replaceItem(payload.item);
                    status.textContent = "资料已保存";
                } catch (error) { status.textContent = `保存失败：${error.message}`; }
                finally { button.disabled = false; }
            }
            if (action === "civitai") {
                button.disabled = true;
                status.textContent = "正在计算 SHA256 并查询 Civitai…";
                try {
                    await elsApi.fetchCivitai(file, true);
                    item = await elsApi.item(file);
                    this.replaceItem(item);
                    status.textContent = "Civitai 元数据已更新；关闭后重新打开可查看全部字段。";
                } catch (error) { status.textContent = `Civitai 获取失败：${error.message}。本地元数据仍可使用。`; }
                finally { button.disabled = false; }
            }
        });
    }

    replaceItem(item) {
        const index = this.items.findIndex((entry) => entry.file === item.file);
        if (index >= 0) this.items[index] = item;
        for (const view of this.views) this.renderCards(view, true);
    }

    openPresetView(name) {
        const preset = this.presets.find((entry) => entry.name === name);
        if (!preset) return;
        this.createOverlay(name, `<p>${escapeHtml(preset.description || "无说明")}</p><div class="els-preset-preview">${normalizeStack(preset.stack).items.map((item) => `<span>${escapeHtml(item.alias || item.file)} · M ${item.strength_model} / C ${item.strength_clip}</span>`).join("") || "空预设"}</div>`);
    }

    openPresetForm(mode, name = "") {
        if (!this.targetNodeId || !this.composition.items.length) {
            toast("warn", "无法保存预设", "请先选择节点并添加 LoRA");
            return;
        }
        const existing = this.presets.find((entry) => entry.name === name);
        const dialog = this.createOverlay(mode === "update" ? `更新预设：${name}` : "另存为预设", `
            <form class="els-preset-form"><label>名称<input name="name" value="${escapeHtml(name)}" ${mode === "update" ? "readonly" : ""} required></label><label>说明<textarea name="description" rows="3">${escapeHtml(existing?.description || "")}</textarea></label><label>标签<input name="tags" value="${escapeHtml((existing?.tags || []).join(", "))}"></label><div data-role="form-status"></div><button type="submit">${mode === "update" ? "更新预设" : "保存预设"}</button></form>`);
        dialog.querySelector("form").addEventListener("submit", async (event) => {
            event.preventDefault();
            const form = event.currentTarget;
            const data = new FormData(form);
            const presetName = String(data.get("name") || "").trim();
            const status = form.querySelector('[data-role="form-status"]');
            const submit = form.querySelector('button[type="submit"]');
            submit.disabled = true;
            status.textContent = "正在保存…";
            try {
                const exists = this.presets.some((entry) => entry.name === presetName);
                if (mode !== "update" && exists) {
                    status.textContent = "已存在同名预设，请更换名称；更新当前预设请使用“更新预设”。";
                    submit.disabled = false;
                    return;
                }
                await elsApi.savePreset({ name: presetName, stack: this.composition, overwrite: mode === "update", description: data.get("description"), tags: String(data.get("tags") || "").split(/[,，]/).map((tag) => tag.trim()).filter(Boolean) });
                this.activePreset = presetName;
                this.presetModified = false;
                await this.reloadPresets();
                dialog.close();
                this.renderAll();
            } catch (error) { status.textContent = `保存失败：${error.message}`; submit.disabled = false; }
        });
    }

    openRenamePreset(name) {
        const dialog = this.createOverlay(`重命名预设：${name}`, `<form class="els-preset-form"><label>新名称<input name="name" value="${escapeHtml(name)}" required></label><div data-role="form-status"></div><button type="submit">重命名</button></form>`);
        dialog.querySelector("form").addEventListener("submit", async (event) => {
            event.preventDefault();
            const form = event.currentTarget;
            const newName = String(new FormData(form).get("name") || "").trim();
            const status = form.querySelector('[data-role="form-status"]');
            try {
                await elsApi.renamePreset(name, newName);
                if (this.activePreset === name) this.activePreset = newName;
                await this.reloadPresets();
                dialog.close();
                this.renderAll();
            } catch (error) { status.textContent = `重命名失败：${error.message}`; }
        });
    }

    openDeletePreset(name) {
        const dialog = this.createOverlay("删除预设", `<p>确定删除“${escapeHtml(name)}”？此操作不可撤销。</p><div data-role="form-status"></div><div class="els-dialog-actions"><button data-confirm-delete>删除</button><button data-cancel-delete>取消</button></div>`);
        dialog.querySelector("[data-cancel-delete]").addEventListener("click", () => dialog.close());
        dialog.querySelector("[data-confirm-delete]").addEventListener("click", async (event) => {
            const status = dialog.querySelector('[data-role="form-status"]');
            event.currentTarget.disabled = true;
            status.textContent = "正在删除…";
            try {
                await elsApi.deletePreset(name);
                if (this.activePreset === name) { this.activePreset = ""; this.presetModified = false; }
                await this.reloadPresets();
                dialog.close();
                this.renderAll();
            } catch (error) { status.textContent = `删除失败：${error.message}`; event.currentTarget.disabled = false; }
        });
    }
}

export const libraryManager = new LoraLibraryManager();
