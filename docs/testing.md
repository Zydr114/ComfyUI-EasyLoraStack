# v0.2.0 manual test checklist

## Startup and library

1. Place or link the repository under `ComfyUI/custom_nodes/ComfyUI-EasyLoraStack`.
2. Restart ComfyUI and force-refresh the browser.
3. Confirm the `EL LoRA` floating launcher appears near the lower-right corner and no duplicate
   Sidebar/top-action entry remains.
4. Open the full manager from the floating launcher; verify the reported LoRA count and lazy previews.
5. Search by filename, alias, author and trigger word.
   Type continuously and confirm the search field keeps focus while results update after about 400ms.
6. Test folder, type, Base Model, tag, favorite and missing-metadata filters.
7. Press rescan and confirm the interface remains responsive and the count is stable.
8. Collapse and reopen the Material Filters and Preset Management sections; confirm the LoRA grid
   retains most of the horizontal space and the compact Stack remains usable.

## Metadata and catalog

1. Click a Stability Matrix LoRA and verify its detail overlay contains preview, Base Model, author,
   version, trigger words, description and source link; closing it must preserve library scroll.
2. Save an alias, type, user tags, notes and distinct default MODEL/CLIP weights.
3. Reload ComfyUI and confirm the values persist and can be searched/filtered.
4. Toggle favorite and verify the favorite filter.
5. Explicitly fetch Civitai metadata for one public LoRA; verify the overlay shows a persistent
   progress message, success, and a readable offline error when the network is unavailable.

## Composition and presets

1. Select a target Dynamic node, add several LoRAs, and verify saved default weights are used.
   Click an active card's `−` button and confirm every occurrence is removed from that target node;
   click `+` to add it again.
2. Toggle rows, enter distinct MODEL/CLIP weights, drag rows and remove one row.
3. Save a Unicode-named preset.
4. Use the explicit View, Replace and Append buttons and verify each operation affects only the
   selected target node.
5. Rename the preset, reload it, then delete it and confirm the warning dialog.
6. Restart ComfyUI and verify existing v0.1.0 presets are listed.

## Dynamic nodes

1. Create **Easy LoRA Stack (Dynamic)** and click its Library button; verify the manager binds that
   exact node and identifies it by title and node ID.
2. Add more than six LoRAs and verify every row is present on one compact line without a raw JSON
   widget or overlap.
3. Edit enable/model/clip values inside the node, reorder and delete rows.
4. Save and reload the workflow; verify exact rows, order, weights and enabled states.
5. Add two Dynamic nodes, switch the manager target, and verify node-to-manager and manager-to-node
   changes stay synchronized without affecting the other node.
6. With no target selected, verify adding a LoRA asks for a target and does not create one silently;
   then use the explicit create buttons and verify the new node becomes the target.
7. Repeat with **Easy LoRA Loader (Dynamic)** connected to MODEL and CLIP, then queue a generation.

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
