"""Preset references and graph-level stack composition."""

from __future__ import annotations

from comfy_api.latest import io

from ..models import stack_summary
from ..services.composition import DUPLICATE_POLICIES, merge_stacks
from ..services.presets import NO_PRESETS, PresetStore
from .types import EasyLoraStackType


class EasyLoraPresetReference(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        options = PresetStore().list_names() or [NO_PRESETS]
        return io.Schema(
            node_id="EasyLoraStack_PresetReference",
            display_name="Easy LoRA Preset Reference",
            category="EasyLoraStack/Composition",
            description="Reference the latest saved version of a LoRA preset.",
            inputs=[
                io.Combo.Input(
                    "preset_name",
                    options=options,
                    default=options[0],
                    remote=io.RemoteOptions(
                        route="/easy_lora_stack/presets",
                        refresh_button=True,
                        control_after_refresh="first",
                        timeout=5000,
                        max_retries=2,
                    ),
                )
            ],
            outputs=[
                EasyLoraStackType.Output("stack", display_name="LoRA stack"),
                io.String.Output("summary", display_name="Summary"),
            ],
        )

    @classmethod
    def fingerprint_inputs(cls, preset_name):
        return PresetStore().fingerprint(preset_name)

    @classmethod
    def execute(cls, preset_name):
        if preset_name == NO_PRESETS:
            raise FileNotFoundError("No EasyLoraStack presets have been saved yet")
        stack = PresetStore().load(preset_name)
        return io.NodeOutput(stack, stack_summary(stack))


class EasyLoraMergeStacks(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="EasyLoraStack_MergeStacks",
            display_name="Easy LoRA Merge Stacks",
            category="EasyLoraStack/Composition",
            description="Merge any number of LoRA stacks or preset references.",
            inputs=[
                io.Autogrow.Input(
                    "stacks",
                    template=io.Autogrow.TemplatePrefix(
                        input=EasyLoraStackType.Input("stack"),
                        prefix="stack_",
                        min=2,
                        max=100,
                    ),
                ),
                io.Combo.Input(
                    "duplicate_policy",
                    options=DUPLICATE_POLICIES,
                    default="Keep last",
                ),
            ],
            outputs=[
                EasyLoraStackType.Output("stack", display_name="LoRA stack"),
                io.String.Output("summary", display_name="Summary"),
            ],
        )

    @classmethod
    def execute(cls, stacks: io.Autogrow.Type, duplicate_policy):
        result = merge_stacks(stacks, duplicate_policy)
        return io.NodeOutput(result, stack_summary(result))
