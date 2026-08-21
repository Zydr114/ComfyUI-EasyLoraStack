export const EMPTY_STACK = Object.freeze({ schema_version: 1, items: [] });

export function normalizeStack(value) {
    let stack = value;
    if (typeof stack === "string") {
        try {
            stack = JSON.parse(stack);
        } catch {
            stack = EMPTY_STACK;
        }
    }
    const items = Array.isArray(stack?.items) ? stack.items : [];
    return {
        schema_version: 1,
        items: items
            .filter((item) => item && item.file && item.file !== "None")
            .map((item) => ({
                id: String(item.id || globalThis.crypto?.randomUUID?.() || `${Date.now()}-${Math.random()}`),
                file: String(item.file),
                enabled: item.enabled !== false,
                strength_model: finite(item.strength_model ?? item.strength, 1),
                strength_clip: finite(item.strength_clip ?? item.strength, 1),
                alias: String(item.alias || ""),
                category: String(item.category || ""),
                sha256: String(item.sha256 || ""),
            })),
    };
}

function finite(value, fallback) {
    const number = Number(value);
    return Number.isFinite(number) ? number : fallback;
}

export function itemFromLibrary(item) {
    return normalizeStack({
        items: [
            {
                file: item.file,
                alias: item.alias || item.display_name || "",
                category: item.category || "",
                sha256: item.sha256 || "",
                enabled: true,
                strength_model: item.default_strength_model ?? 1,
                strength_clip: item.default_strength_clip ?? 1,
            },
        ],
    }).items[0];
}

export function stackJson(stack) {
    return JSON.stringify(normalizeStack(stack));
}
