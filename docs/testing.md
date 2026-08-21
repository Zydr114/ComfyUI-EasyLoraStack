# Manual test checklist

1. Place or link this folder under `ComfyUI/custom_nodes/` and restart ComfyUI.
2. Add **Easy LoRA Stack**, choose multiple LoRAs, and set different strengths.
3. Connect its stack output to **Easy LoRA Apply**, together with MODEL and CLIP.
4. Queue a normal generation and verify each LoRA affects the result.
5. Chain a second stack node to confirm more than six LoRAs are supported.
6. Save a named preset, refresh the load node, and load it into Easy LoRA Apply.
7. Use **Easy LoRA Alias & Type**, then open **Easy LoRA Info** to verify the override.
8. Verify Stability Matrix metadata and `.preview.jpeg` appear without network access.
9. Select **Fetch from Civitai** to verify hash lookup and caching.
10. Save/reopen the workflow and verify every native widget value is retained.

