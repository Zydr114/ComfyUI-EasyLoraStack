# Example graph layouts

## Basic

```text
Load Checkpoint.MODEL ───────────────┐
Load Checkpoint.CLIP ────────────────┼─> Easy LoRA Apply ─> downstream nodes
Easy LoRA Stack.LoRA stack ─────────┘
```

## Dynamic stack

```text
LoRA Library ──send──> Easy LoRA Stack (Dynamic) ──> Easy LoRA Apply
```

## Combine named presets

```text
Preset Reference A ─┐
Preset Reference B ─┼─> Merge Stacks ─> Easy LoRA Apply
Dynamic Stack ──────┘
```

Use the LoRA Library for preset creation, rename and deletion. Preset Reference is intended only
for linked graph composition.
