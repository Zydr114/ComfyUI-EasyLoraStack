import { app } from "../../scripts/app.js";
import { elsApi } from "./api_client.js";
import { DYNAMIC_NODE_TYPES } from "./dynamic_widget.js";
import { itemFromLibrary, normalizeStack } from "./stack_data.js";

const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
})[char]);

function safeRemoteImage(value) {
    return /^https:\/\//i.test(String(value || "")) ? String(value) : "";
}

function optionList(items, selected, emptyLabel = "全部") {
    return [`<option value="">${emptyLabel}</option>`, ...(items || []).map(({ value, count }) => (
        `<option value="${escapeHtml(value)}" ${value === selected ? "selected" : ""}>${escapeHtml(value)} (${count})</option>`
    ))].join("");
}

function toast(severity, summary, detail) {
    app.extensionManager?.toast?.add?.({ severity, summary, detail, life: 4500 });
}

class LoraLibraryManager {
    constructor() {
        this.items = [];
        this.facets = {};
        this.presets = [];
        this.total = 0;
        this.selectedFile = "";
        this.composition = normalizeStack(null);
        this.boundNode = null;
        this.views = new Set();
        this.loading = false;
        this.filters = {
            search: "", folder: "", category: "", base_model: "", tag: "",
            favorite: false, missing_metadata: false, sort: "name", limit: 1000,
        };
        this.dialog = null;
        this.searchTimer = 0;
    }

    async initialize() {
        if (this.loading || this.items.length) return;
        await Promise.all([this.reloadLibrary(), this.reloadPresets()]);
    }

    mount(container, mode = "sidebar") {
        const view = { container, mode, listeners: [] };
        container.classList.add("els-root", `els-${mode}`);
        const click = (event) => this.onClick(view, event);
        const change = (event) => this.onChange(view, event);
        const input = (event) => this.onInput(view, event);
        const dragstart = (event) => this.onDragStart(event);
        const dragover = (event) => event.preventDefault();
        const drop = (event) => this.onDrop(event);
        for (const [name, handler] of Object.entries({ click, change, input, dragstart, dragover, drop })) {
            container.addEventListener(name, handler);
            view.listeners.push([name, handler]);
        }
        this.views.add(view);
        this.render(view);
        void this.initialize();
        return () => {
            for (const [name, handler] of view.listeners) container.removeEventListener(name, handler);
            this.views.delete(view);
            container.replaceChildren();
        };
    }

    open(node = null) {
        if (node && DYNAMIC_NODE_TYPES.has(node.comfyClass)) {
            this.boundNode = node;
            this.composition = normalizeStack(node.__elsGetStack?.());
        }
        if (!this.dialog) {
            this.dialog = document.createElement("dialog");
            this.dialog.className = "els-manager-dialog";
            const host = document.createElement("div");
            this.dialog.append(host);
            this.mount(host, "full");
            this.dialog.addEventListener("click", (event) => {
                if (event.target === this.dialog) this.dialog.close();
            });
            document.body.append(this.dialog);
        }
        this.renderAll();
        if (!this.dialog.open) this.dialog.showModal();
    }

    async reloadLibrary(force = false) {
        this.loading = true;
        this.renderAll();
        try {
            const payload = force ? await elsApi.rescan() : await elsApi.library(this.filters);
            this.items = payload.items || [];
            this.facets = payload.facets || {};
            this.total = Number(payload.total || 0);
            if (!this.selectedFile && this.items.length) this.selectedFile = this.items[0].file;
        } catch (error) {
            toast("error", "EasyLoraStack", error.message);
        } finally {
            this.loading = false;
            this.renderAll();
        }
    }

    async reloadPresets() {
        try {
            this.presets = (await elsApi.presets()).items || [];
            this.renderAll();
        } catch (error) {
            toast("error", "无法读取预设", error.message);
        }
    }

    selectedItem() {
        return this.items.find((item) => item.file === this.selectedFile) || null;
    }

    renderAll() {
        for (const view of this.views) this.render(view);
    }

    render(view) {
        const item = this.selectedItem();
        view.container.innerHTML = `
            <section class="els-shell">
                <header class="els-header">
                    <div class="els-brand"><span class="els-logo">EL</span><div><strong>LoRA Library</strong><small>${this.total} 个模型</small></div></div>
                    <div class="els-header-actions">
                        ${view.mode === "sidebar" ? '<button data-action="open-full" title="展开完整管理器">⛶</button>' : '<button data-action="close-full">关闭</button>'}
                        <button data-action="rescan" title="重新扫描">↻</button>
                    </div>
                </header>
                <div class="els-toolbar">
                    <input data-role="search" type="search" placeholder="搜索名称、别名、标签、触发词…" value="${escapeHtml(this.filters.search)}">
                    <select data-filter="sort">
                        <option value="name" ${this.filters.sort === "name" ? "selected" : ""}>按名称</option>
                        <option value="file" ${this.filters.sort === "file" ? "selected" : ""}>按文件</option>
                        <option value="modified" ${this.filters.sort === "modified" ? "selected" : ""}>最近更新</option>
                        <option value="recent" ${this.filters.sort === "recent" ? "selected" : ""}>最近使用</option>
                    </select>
                </div>
                <div class="els-workspace">
                    ${this.renderNavigation()}
                    <main class="els-library-pane">
                        ${this.renderQuickFilters()}
                        <div class="els-result-line"><span>${this.loading ? "正在读取…" : `${this.total} 个结果`}</span><button data-action="clear-filters">清除筛选</button></div>
                        <div class="els-card-grid">${this.items.map((entry) => this.renderCard(entry)).join("") || '<div class="els-empty">没有符合条件的 LoRA</div>'}</div>
                    </main>
                    <aside class="els-inspector">${this.renderInspector(item)}${this.renderComposition()}</aside>
                </div>
            </section>`;
        for (const image of view.container.querySelectorAll("img")) {
            image.addEventListener("error", () => image.closest(".els-preview")?.classList.add("els-image-error"), { once: true });
        }
    }

    renderNavigation() {
        return `<nav class="els-navigation">
            <h3>素材筛选</h3>
            <label>文件夹<select data-filter="folder">${optionList(this.facets.folders, this.filters.folder)}</select></label>
            <label>类型<select data-filter="category">${optionList(this.facets.categories, this.filters.category)}</select></label>
            <label>基础模型<select data-filter="base_model">${optionList(this.facets.base_models, this.filters.base_model)}</select></label>
            <label>用户标签<select data-filter="tag">${optionList(this.facets.tags, this.filters.tag)}</select></label>
            <label class="els-check"><input data-filter="favorite" type="checkbox" ${this.filters.favorite ? "checked" : ""}> 仅收藏</label>
            <label class="els-check"><input data-filter="missing_metadata" type="checkbox" ${this.filters.missing_metadata ? "checked" : ""}> 缺少本地元数据</label>
            <div class="els-presets">
                <div class="els-section-title"><h3>预设</h3><button data-action="save-preset" title="保存当前组合">＋</button></div>
                ${this.presets.map((preset) => `
                    <div class="els-preset" data-preset="${escapeHtml(preset.name)}">
                        <button class="els-preset-name" data-action="preset-replace" title="替换当前组合">${escapeHtml(preset.name)}</button>
                        <span>${preset.stack?.items?.length || 0}</span>
                        <button data-action="preset-append" title="追加到组合">＋</button>
                        <button data-action="preset-rename" title="重命名">✎</button>
                        <button data-action="preset-delete" title="删除">×</button>
                    </div>`).join("") || '<small class="els-muted">尚未保存预设</small>'}
            </div>
        </nav>`;
    }

    renderQuickFilters() {
        return `<div class="els-quick-filters">
            <button data-action="toggle-favorite" class="${this.filters.favorite ? "active" : ""}">★ 收藏</button>
            <button data-action="toggle-missing" class="${this.filters.missing_metadata ? "active" : ""}">无元数据</button>
            <button data-action="save-preset">保存组合</button>
        </div>`;
    }

    renderCard(item) {
        const active = item.file === this.selectedFile ? "active" : "";
        const inStack = this.composition.items.some((row) => row.file === item.file);
        const source = item.has_local_preview
            ? elsApi.previewUrl(item.file)
            : safeRemoteImage(item.preview_url);
        return `<article class="els-card ${active}" data-file="${escapeHtml(item.file)}">
            <button class="els-card-select" data-action="select-item">
                <div class="els-preview">${source ? `<img loading="lazy" src="${escapeHtml(source)}" alt="">` : ""}<span>LoRA</span></div>
                <div class="els-card-body">
                    <strong title="${escapeHtml(item.file)}">${escapeHtml(item.alias || item.display_name || item.name)}</strong>
                    <small>${escapeHtml(item.base_model || "未知模型")}</small>
                    <div class="els-chips">${item.category ? `<span>${escapeHtml(item.category)}</span>` : ""}${item.favorite ? "<span>★</span>" : ""}</div>
                </div>
            </button>
            <button class="els-add ${inStack ? "added" : ""}" data-action="add-item" title="加入当前组合">${inStack ? "✓" : "+"}</button>
        </article>`;
    }

    renderInspector(item) {
        if (!item) return '<section class="els-detail"><div class="els-empty">选择一个 LoRA 查看详情</div></section>';
        const localImage = item.has_local_preview ? elsApi.previewUrl(item.file) : "";
        const remoteImage = safeRemoteImage(item.preview_url);
        const image = localImage || remoteImage;
        const sourceLink = /^https:\/\//i.test(item.source_url || "") ? item.source_url : "";
        return `<section class="els-detail" data-file="${escapeHtml(item.file)}">
            <div class="els-detail-head">
                <div><h2>${escapeHtml(item.alias || item.display_name || item.name)}</h2><small title="${escapeHtml(item.file)}">${escapeHtml(item.file)}</small></div>
                <button data-action="favorite-item" class="${item.favorite ? "active" : ""}" title="收藏">★</button>
            </div>
            ${image ? `<div class="els-detail-preview els-preview"><img loading="lazy" src="${escapeHtml(image)}" alt=""><span>LoRA</span></div>` : ""}
            <div class="els-meta-grid">
                <span>基础模型<strong>${escapeHtml(item.base_model || "—")}</strong></span>
                <span>作者<strong>${escapeHtml(item.author || "—")}</strong></span>
                <span>版本<strong>${escapeHtml(item.version_name || "—")}</strong></span>
                <span>来源<strong>${escapeHtml((item.source_names || []).join(", ") || "—")}</strong></span>
            </div>
            ${(item.trained_words || []).length ? `<div class="els-trigger"><b>触发词</b><code>${escapeHtml(item.trained_words.join(", "))}</code><button data-action="copy-triggers">复制</button></div>` : ""}
            ${(item.tags || []).length ? `<div class="els-metadata-tags">${item.tags.slice(0, 20).map((tag) => `<span>${escapeHtml(tag)}</span>`).join("")}</div>` : ""}
            <details ${item.alias || item.category || item.notes ? "open" : ""}>
                <summary>我的分类与默认设置</summary>
                <form class="els-detail-form">
                    <label>别名<input name="alias" value="${escapeHtml(item.alias || "")}" placeholder="显示别名"></label>
                    <label>类型<input name="category" list="els-category-options" value="${escapeHtml(item.category || "")}" placeholder="Character / Style / …"><datalist id="els-category-options"><option>Character</option><option>Style</option><option>Concept</option><option>Clothing</option><option>Pose</option><option>Enhancement</option><option>Slider</option><option>Other</option></datalist></label>
                    <label>用户标签<input name="user_tags" value="${escapeHtml((item.user_tags || []).join(", "))}" placeholder="用逗号分隔"></label>
                    <div class="els-weight-pair"><label>MODEL 默认权重<input name="default_strength_model" type="number" min="-20" max="20" step="0.05" value="${Number(item.default_strength_model ?? 1)}"></label><label>CLIP 默认权重<input name="default_strength_clip" type="number" min="-20" max="20" step="0.05" value="${Number(item.default_strength_clip ?? 1)}"></label></div>
                    <label>备注<textarea name="notes" rows="3">${escapeHtml(item.notes || "")}</textarea></label>
                    <button type="button" data-action="save-item">保存资料</button>
                </form>
            </details>
            ${(item.description || item.version_description) ? `<details><summary>模型说明</summary><div class="els-description">${escapeHtml(item.version_description || item.description)}</div></details>` : ""}
            <div class="els-detail-actions">
                <button data-action="add-item">加入组合</button>
                <button data-action="fetch-civitai">获取 Civitai 元数据</button>
                ${sourceLink ? `<a href="${escapeHtml(sourceLink)}" target="_blank" rel="noopener noreferrer">打开来源</a>` : ""}
            </div>
        </section>`;
    }

    renderComposition() {
        const bound = this.boundNode && DYNAMIC_NODE_TYPES.has(this.boundNode.comfyClass)
            ? `节点 #${this.boundNode.id}` : "未绑定节点";
        return `<section class="els-composition">
            <div class="els-section-title"><div><h2>当前组合</h2><small>${bound}</small></div><span>${this.composition.items.length}</span></div>
            <div class="els-composition-list">
                ${this.composition.items.map((item, index) => `
                    <div class="els-composition-row" data-index="${index}" draggable="true">
                        <span class="els-grip">⋮⋮</span>
                        <input data-stack-field="enabled" type="checkbox" ${item.enabled ? "checked" : ""}>
                        <strong title="${escapeHtml(item.file)}">${escapeHtml(item.alias || item.file.split(/[\\/]/).pop())}</strong>
                        <label>M<input data-stack-field="strength_model" type="number" min="-20" max="20" step="0.05" value="${item.strength_model}"></label>
                        <label>C<input data-stack-field="strength_clip" type="number" min="-20" max="20" step="0.05" value="${item.strength_clip}"></label>
                        <button data-action="stack-remove">×</button>
                    </div>`).join("") || '<div class="els-empty">从左侧选择 LoRA 或加载预设</div>'}
            </div>
            <div class="els-composition-actions">
                <button data-action="send-node" class="primary">${this.boundNode ? "同步到节点" : "发送到节点"}</button>
                <button data-action="save-preset">保存预设</button>
                <button data-action="clear-stack" ${this.composition.items.length ? "" : "disabled"}>清空</button>
            </div>
        </section>`;
    }

    async onClick(view, event) {
        const target = event.target.closest("[data-action]");
        if (!target) return;
        const action = target.dataset.action;
        const card = target.closest("[data-file]");
        const file = card?.dataset.file || this.selectedFile;
        if (action === "open-full") return this.open();
        if (action === "close-full") return this.dialog?.close();
        if (action === "rescan") return void this.reloadLibrary(true);
        if (action === "clear-filters") {
            Object.assign(this.filters, { search: "", folder: "", category: "", base_model: "", tag: "", favorite: false, missing_metadata: false });
            return void this.reloadLibrary();
        }
        if (action === "toggle-favorite") {
            this.filters.favorite = !this.filters.favorite;
            return void this.reloadLibrary();
        }
        if (action === "toggle-missing") {
            this.filters.missing_metadata = !this.filters.missing_metadata;
            return void this.reloadLibrary();
        }
        if (action === "select-item") {
            this.selectedFile = file;
            return this.renderAll();
        }
        if (action === "add-item") return this.addItem(file);
        if (action === "stack-remove") {
            this.composition.items.splice(Number(target.closest("[data-index]")?.dataset.index), 1);
            return this.compositionChanged();
        }
        if (action === "clear-stack") {
            this.composition = normalizeStack(null);
            return this.compositionChanged();
        }
        if (action === "save-item") return void this.saveItem(view, file);
        if (action === "favorite-item") return void this.quickFavorite(file);
        if (action === "fetch-civitai") return void this.fetchCivitai(file);
        if (action === "copy-triggers") return void this.copyTriggers(file);
        if (action === "save-preset") return void this.savePreset();
        if (action === "preset-replace" || action === "preset-append") {
            const name = target.closest("[data-preset]")?.dataset.preset;
            return this.usePreset(name, action === "preset-append");
        }
        if (action === "preset-rename") {
            const name = target.closest("[data-preset]")?.dataset.preset;
            return void this.renamePreset(name);
        }
        if (action === "preset-delete") {
            const name = target.closest("[data-preset]")?.dataset.preset;
            return void this.deletePreset(name);
        }
        if (action === "send-node") return this.sendToNode();
    }

    onChange(_view, event) {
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
            this.compositionChanged(false);
        }
    }

    onInput(_view, event) {
        if (event.target.dataset.role !== "search") return;
        this.filters.search = event.target.value;
        clearTimeout(this.searchTimer);
        this.searchTimer = setTimeout(() => void this.reloadLibrary(), 220);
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
        this.compositionChanged();
    }

    addItem(file) {
        const item = this.items.find((entry) => entry.file === file);
        if (!item) return;
        if (this.composition.items.some((row) => row.file === file)) {
            toast("info", "已在组合中", item.alias || item.display_name || file);
            return;
        }
        this.composition.items.push(itemFromLibrary(item));
        this.compositionChanged();
    }

    compositionChanged(render = true) {
        this.composition = normalizeStack(this.composition);
        if (this.boundNode && DYNAMIC_NODE_TYPES.has(this.boundNode.comfyClass)) {
            this.boundNode.__elsSetStack?.(this.composition);
        }
        if (render) this.renderAll();
    }

    async saveItem(view, file) {
        const form = view.container.querySelector(`.els-detail[data-file="${CSS.escape(file)}"] .els-detail-form`);
        if (!form) return;
        const data = new FormData(form);
        try {
            const payload = await elsApi.updateItem({
                file,
                alias: data.get("alias"),
                category: data.get("category"),
                user_tags: String(data.get("user_tags") || "").split(/[,，]/).map((tag) => tag.trim()).filter(Boolean),
                notes: data.get("notes"),
                default_strength_model: Number(data.get("default_strength_model")),
                default_strength_clip: Number(data.get("default_strength_clip")),
                favorite: this.selectedItem()?.favorite || false,
            });
            this.replaceItem(payload.item);
            toast("success", "资料已保存", file);
        } catch (error) {
            toast("error", "保存失败", error.message);
        }
    }

    async quickFavorite(file) {
        const item = this.items.find((entry) => entry.file === file);
        if (!item) return;
        try {
            const payload = await elsApi.updateItem({ file, favorite: !item.favorite });
            this.replaceItem(payload.item);
        } catch (error) {
            toast("error", "收藏失败", error.message);
        }
    }

    replaceItem(item) {
        const index = this.items.findIndex((entry) => entry.file === item.file);
        if (index >= 0) this.items[index] = item;
        this.renderAll();
    }

    async fetchCivitai(file) {
        toast("info", "Civitai", "正在计算哈希并获取元数据…");
        try {
            await elsApi.fetchCivitai(file, true);
            await this.reloadLibrary();
            toast("success", "Civitai", "元数据已更新");
        } catch (error) {
            toast("error", "Civitai 获取失败", error.message);
        }
    }

    async copyTriggers(file) {
        const item = this.items.find((entry) => entry.file === file);
        await navigator.clipboard.writeText((item?.trained_words || []).join(", "));
        toast("success", "已复制触发词", item?.alias || item?.display_name || file);
    }

    async savePreset() {
        if (!this.composition.items.length) {
            toast("warn", "无法保存", "当前组合为空");
            return;
        }
        const name = await app.extensionManager.dialog.prompt({
            title: "保存 LoRA 预设", message: "输入预设名称", defaultValue: "",
        });
        if (!name) return;
        const exists = this.presets.some((preset) => preset.name === name.trim());
        let overwrite = false;
        if (exists) {
            overwrite = await app.extensionManager.dialog.confirm({
                title: "覆盖预设", message: `预设“${name.trim()}”已经存在，是否覆盖？`,
            });
            if (!overwrite) return;
        }
        try {
            await elsApi.savePreset({ name, stack: this.composition, overwrite });
            await this.reloadPresets();
            toast("success", "预设已保存", name.trim());
        } catch (error) {
            toast("error", "保存预设失败", error.message);
        }
    }

    usePreset(name, append) {
        const preset = this.presets.find((entry) => entry.name === name);
        if (!preset) return;
        const incoming = normalizeStack(preset.stack);
        this.composition = append
            ? normalizeStack({ items: [...this.composition.items, ...incoming.items] })
            : incoming;
        this.compositionChanged();
    }

    async renamePreset(name) {
        const choice = await app.extensionManager.dialog.prompt({
            title: `重命名预设：${name}`,
            message: "输入新的预设名称。",
            defaultValue: name,
        });
        if (!choice || choice === name) return;
        try {
            await elsApi.renamePreset(name, choice.trim());
            await this.reloadPresets();
        } catch (error) {
            toast("error", "重命名失败", error.message);
        }
    }

    async deletePreset(name) {
        const confirmed = await app.extensionManager.dialog.confirm({
            title: "删除预设", message: `确定删除“${name}”？此操作不可撤销。`,
        });
        if (!confirmed) return;
        try {
            await elsApi.deletePreset(name);
            await this.reloadPresets();
        } catch (error) {
            toast("error", "删除预设失败", error.message);
        }
    }

    findTargetNode() {
        if (this.boundNode && DYNAMIC_NODE_TYPES.has(this.boundNode.comfyClass)) return this.boundNode;
        const selected = Object.values(app.canvas?.selected_nodes || {});
        return selected.find((node) => DYNAMIC_NODE_TYPES.has(node.comfyClass)) || null;
    }

    createNode() {
        const factory = globalThis.LiteGraph?.createNode;
        if (!factory || !app.graph) return null;
        const node = factory("EasyLoraStack_DynamicStack");
        if (!node) return null;
        app.graph.add(node);
        const mouse = app.canvas?.graph_mouse || [100, 100];
        node.pos = [mouse[0], mouse[1]];
        return node;
    }

    sendToNode() {
        const node = this.findTargetNode() || this.createNode();
        if (!node?.__elsSetStack) {
            toast("error", "无法发送", "请先在画布中创建或选中 Easy LoRA Dynamic Stack 节点");
            return;
        }
        node.__elsSetStack(this.composition);
        this.boundNode = node;
        void elsApi.markUsed(this.composition.items.map((item) => item.file));
        app.canvas?.selectNode?.(node);
        app.graph?.setDirtyCanvas?.(true, true);
        this.renderAll();
        toast("success", "组合已发送", `Dynamic Stack #${node.id}`);
    }
}

export const libraryManager = new LoraLibraryManager();
