# Example graph layouts

## Basic

```text
Load Checkpoint.MODEL ───────────────┐
Load Checkpoint.CLIP ────────────────┼─> Easy LoRA Apply ─> downstream nodes
Easy LoRA Stack.LoRA stack ─────────┘
```

## More than six LoRAs

```text
Easy LoRA Stack A.LoRA stack
            │
            v
Easy LoRA Stack B.Previous stack
            │
            v
Easy LoRA Apply
```

## Named preset

Connect `Easy LoRA Stack.LoRA stack` to `Easy LoRA Preset Save`, queue once, then use
`Easy LoRA Preset Load.LoRA stack` in normal generation workflows.

