# EasyLoraStack architecture

EasyLoraStack keeps workflow-critical behavior in Python and uses JavaScript only for an
optional metadata dialog. The stack itself is a versioned dictionary transported through
the custom `EASY_LORA_STACK` connection type.

## Metadata priority

1. User alias/type/notes from the ComfyUI user directory.
2. Stability Matrix `<name>.cm-info.json`.
3. Existing rgthree `<name>.safetensors.rgthree-info.json` as a local fallback.
4. Hash-keyed Civitai cache or an explicit online fetch.

Local values are preserved and Civitai fills missing fields. Online access never occurs at
startup and never occurs in `Local only` or `Auto (local + cache)` mode.

## User data

Presets, the catalog, and Civitai cache are stored below
`ComfyUI/user/easy_lora_stack/` (or the current ComfyUI user directory). Set the
`EASY_LORA_STACK_DATA_DIR` environment variable to override this location.

