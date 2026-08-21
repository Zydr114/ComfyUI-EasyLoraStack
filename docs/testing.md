# v0.2.0 manual test checklist

## Startup and library

1. Place or link the repository under `ComfyUI/custom_nodes/ComfyUI-EasyLoraStack`.
2. Restart ComfyUI and force-refresh the browser.
3. Confirm **LoRA Library** appears in the Sidebar and the top action bar.
4. Open the Sidebar and full manager; verify the reported LoRA count and lazy previews.
5. Search by filename, alias, author and trigger word.
6. Test folder, type, Base Model, tag, favorite and missing-metadata filters.
7. Press rescan and confirm the interface remains responsive and the count is stable.

## Metadata and catalog

1. Select a Stability Matrix LoRA and verify preview, Base Model, author, version, trigger words,
   tags, description and source link.
2. Save an alias, type, user tags, notes and distinct default MODEL/CLIP weights.
3. Reload ComfyUI and confirm the values persist and can be searched/filtered.
4. Toggle favorite and verify the favorite filter.
5. Explicitly fetch Civitai metadata for one public LoRA; verify success and readable offline error
   handling when the network is unavailable.

## Composition and presets

1. Add several LoRAs to the composition and verify saved default weights are used.
2. Toggle rows, enter distinct MODEL/CLIP weights, drag rows and remove one row.
3. Save a Unicode-named preset.
4. Click the preset name to replace the composition and `+` to append it.
5. Rename the preset, reload it, then delete it and confirm the warning dialog.
6. Restart ComfyUI and verify existing v0.1.0 presets are listed.

## Dynamic nodes

1. Create **Easy LoRA Stack (Dynamic)** and click its Library button.
2. Add more than six LoRAs, sync them to the node and verify every row is present on one compact line.
3. Edit enable/model/clip values inside the node, reorder and delete rows.
4. Save and reload the workflow; verify exact rows, order, weights and enabled states.
5. Send a manager composition with no selected node and verify a new Dynamic Stack is created.
6. Repeat with **Easy LoRA Loader (Dynamic)** connected to MODEL and CLIP, then queue a generation.

## Graph composition and compatibility

1. Connect two **Preset Reference** nodes to **Merge Stacks**.
2. Verify Keep all, Keep first, Keep last and Sum weights duplicate policies.
3. Apply the merged stack and queue a generation.
4. Load an existing v0.1.0 workflow and confirm fixed Stack, Apply and legacy preset nodes execute.
5. Confirm legacy nodes are shown under `EasyLoraStack/Legacy` and existing node IDs are unchanged.

## Automated checks

```powershell
python -m unittest discover -s tests -v
python -m compileall -q .
Get-ChildItem js -Filter *.js | ForEach-Object { node --check $_.FullName }
git diff --check
```
