import { api } from "../../scripts/api.js";

async function request(path, options = {}) {
    const response = await api.fetchApi(path, {
        ...options,
        headers: options.body
            ? { "Content-Type": "application/json", ...(options.headers || {}) }
            : options.headers,
    });
    let payload = {};
    try {
        payload = await response.json();
    } catch {
        payload = {};
    }
    if (!response.ok) {
        throw new Error(payload.error || payload.message || `HTTP ${response.status}`);
    }
    return payload;
}

function json(method, body) {
    return { method, body: JSON.stringify(body) };
}

export const elsApi = {
    library(params = {}, options = {}) {
        const query = new URLSearchParams();
        for (const [key, value] of Object.entries(params)) {
            if (value !== "" && value !== false && value !== undefined && value !== null) {
                query.set(key, String(value));
            }
        }
        return request(`/easy_lora_stack/library?${query}`, options);
    },
    rescan() {
        return request("/easy_lora_stack/library/rescan", { method: "POST" });
    },
    item(file) {
        return request(`/easy_lora_stack/library/item?file=${encodeURIComponent(file)}`);
    },
    updateItem(payload) {
        return request("/easy_lora_stack/library/item", json("PATCH", payload));
    },
    fetchCivitai(file, refresh = false) {
        return request("/easy_lora_stack/library/civitai", json("POST", { file, refresh }));
    },
    markUsed(files) {
        return request("/easy_lora_stack/library/used", json("POST", { files }));
    },
    presets() {
        return request("/easy_lora_stack/preset_records");
    },
    savePreset(payload) {
        return request("/easy_lora_stack/preset/save", json("POST", payload));
    },
    renamePreset(oldName, newName, overwrite = false) {
        return request(
            "/easy_lora_stack/preset/rename",
            json("POST", { old_name: oldName, new_name: newName, overwrite }),
        );
    },
    deletePreset(name) {
        return request("/easy_lora_stack/preset/delete", json("POST", { name }));
    },
    previewUrl(file) {
        return api.apiURL(`/easy_lora_stack/preview?file=${encodeURIComponent(file)}`);
    },
};
