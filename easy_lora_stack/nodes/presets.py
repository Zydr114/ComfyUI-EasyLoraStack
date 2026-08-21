"""ComfyUI nodes for named stack preset persistence."""

from __future__ import annotations

import time

from comfy_api.latest import io, ui

from ..services.presets import NO_PRESETS, PresetStore
from .types import EasyLoraStackType


class EasyLoraPresetSave(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="EasyLoraStack_PresetSave",
            display_name="Easy LoRA Preset Save",
            category="EasyLoraStack/Legacy",
            description="Save a named LoRA stack in the ComfyUI user directory.",
            is_output_node=True,
            is_deprecated=True,
            inputs=[
                EasyLoraStackType.Input("stack", display_name="LoRA stack"),
                io.String.Input("preset_name", default="", placeholder="My LoRA combination"),
                io.Boolean.Input(
                    "overwrite",
                    default=False,
                    label_on="Overwrite",
                    label_off="Protect existing",
                ),
            ],
            outputs=[io.String.Output("status", display_name="Status")],
        )

    @classmethod
    def fingerprint_inputs(cls, stack, preset_name, overwrite):
        return time.time_ns()

    @classmethod
    def execute(cls, stack, preset_name, overwrite):
        path = PresetStore().save(preset_name, stack, overwrite=bool(overwrite))
        message = f"Saved preset '{preset_name.strip()}'\n{path}"
        return io.NodeOutput(message, ui=ui.PreviewText(message))


class EasyLoraPresetLoad(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        store = PresetStore()
        options = store.list_names() or [NO_PRESETS]
        return io.Schema(
            node_id="EasyLoraStack_PresetLoad",
            display_name="Easy LoRA Preset Load",
            category="EasyLoraStack/Legacy",
            description="Load a named stack preset. Use refresh after saving a new preset.",
            is_deprecated=True,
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
            outputs=[EasyLoraStackType.Output("stack", display_name="LoRA stack")],
        )

    @classmethod
    def fingerprint_inputs(cls, preset_name):
        return PresetStore().fingerprint(preset_name)

    @classmethod
    def execute(cls, preset_name):
        if preset_name == NO_PRESETS:
            raise FileNotFoundError("No EasyLoraStack presets have been saved yet")
        return io.NodeOutput(PresetStore().load(preset_name))


class EasyLoraPresetDelete(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        store = PresetStore()
        options = store.list_names() or [NO_PRESETS]
        return io.Schema(
            node_id="EasyLoraStack_PresetDelete",
            display_name="Easy LoRA Preset Delete",
            category="EasyLoraStack/Legacy",
            description="Delete a named preset. This cannot be undone.",
            is_output_node=True,
            is_deprecated=True,
            inputs=[
                io.Combo.Input(
                    "preset_name",
                    options=options,
                    default=options[0],
                    remote=io.RemoteOptions(
                        route="/easy_lora_stack/presets",
                        refresh_button=True,
                        control_after_refresh="first",
                    ),
                ),
                io.Boolean.Input(
                    "confirm",
                    default=False,
                    label_on="Confirmed",
                    label_off="Do not delete",
                ),
            ],
            outputs=[io.String.Output("status", display_name="Status")],
        )

    @classmethod
    def fingerprint_inputs(cls, preset_name, confirm):
        return time.time_ns()

    @classmethod
    def execute(cls, preset_name, confirm):
        if not confirm:
            message = "Deletion skipped: enable Confirmed first"
        elif preset_name == NO_PRESETS:
            message = "No preset selected"
        elif PresetStore().delete(preset_name):
            message = f"Deleted preset '{preset_name}'"
        else:
            message = f"Preset not found: {preset_name}"
        return io.NodeOutput(message, ui=ui.PreviewText(message))
