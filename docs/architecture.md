# EasyLoraStack architecture

## Boundaries

EasyLoraStack v0.2.0 has three layers:

1. Python services own file discovery, metadata normalization, catalog and preset persistence.
2. HTTP routes expose a validated API below `/easy_lora_stack/`.
3. Modular frontend code renders the floating launcher/full manager and the dynamic node rows.

Workflow data remains a versioned dictionary transported through `EASY_LORA_STACK`. Dynamic node
rows serialize that dictionary into the native `stack_json` string input, so the prompt sent to the
backend has no frontend-only state.

## Frontend modules

- `js/main.js`: extension registration, floating Library launcher and lifecycle hooks.
- `js/library_manager.js`: library, details, composition tray, presets and node synchronization.
- `js/dynamic_widget.js`: compact unlimited rows on Dynamic Stack/Loader nodes.
- `js/node_registry.js`: live Dynamic node registry, explicit target lookup and verified two-way writes.
- `js/api_client.js`: all API requests.
- `js/stack_data.js`: defensive frontend stack normalization.
- `js/easy_lora_stack.css`: theme-aware manager and node styles.

Only ComfyUI's public `scripts/app.js` and `scripts/api.js` modules are imported. The UI uses plain
DOM/CSS and has no build step or framework dependency.

The backend marks `stack_json` with `widgetType: EASY_LORA_STACK_WIDGET`. ComfyUI therefore creates
one real custom widget for that input instead of rendering a native JSON field and overlaying a second
DOM widget. The registry tracks node instances rather than guessed canvas selection, and every manager
write is read back and compared before reporting synchronization success.

The manager shell is mounted once per view. Search only updates filters, result cards and status, so
the focused input is not replaced. Library detail and destructive preset actions use native `dialog`
overlays; the right column is reserved for the bound node Stack and its active preset state.

## Library index

`LibraryIndex` creates an in-memory normalized index. Its cache token includes each LoRA, supported
sidecars, previews and the user catalog. A changed file or explicit rescan rebuilds the index; normal
searches reuse it. Search and filter results are capped by the route limit to avoid unbounded payloads.

Filesystem resolution always goes through `folder_paths` and verifies that resolved files remain
inside registered LoRA roots. The preview route never accepts arbitrary absolute paths.

## Metadata priority

1. Stability Matrix `<name>.cm-info.json`.
2. Existing rgthree `<name>.safetensors.rgthree-info.json` local fallback.
3. Hash-keyed Civitai cache, or an explicit online fetch.
4. User catalog fields override display fields such as alias, category and notes.

Local metadata is preserved and remote data fills missing fields. Online access never occurs during
startup, library scanning or `Auto (local + cache)` mode.

## Presets and compatibility

Preset schema v2 adds description, tags and timestamps. Schema v1 files are read without migration
writes. Catalog schema v2 adds user tags, favorite, default strengths and recent-use timestamps while
retaining v1 fields.

Legacy node IDs remain registered and deprecated. The dynamic node IDs are new, avoiding positional
widget migration risks in existing v0.1.0 workflows.

## Snapshot and linked modes

Loading a preset into the manager copies its rows into the composition and then into a dynamic node;
this is a reproducible workflow snapshot. `EasyLoraStack_PresetReference` resolves the latest preset
at execution time and is therefore an explicitly linked mode.
