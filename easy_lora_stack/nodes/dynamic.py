"""Dynamic, frontend-managed LoRA stack and loader nodes."""

from __future__ import annotations

import json

from comfy_api.latest import io

from ..models import empty_stack, stack_from_json, stack_summary
from ..services.composition import compose_stack
from .apply import apply_stack
from .types import EasyLoraStackType


EMPTY_STACK_JSON = json.dumps(empty_stack(), separators=(",", ":"))


def _dynamic_inputs(include_models: bool = False):
    inputs = []
    if include_models:
        inputs.extend([io.Model.Input("model"), io.Clip.Input("clip")])
    inputs.extend(
        [
            EasyLoraStackType.Input(
                "stack",
                display_name="Previous stack",
                optional=True,
                tooltip="Optionally prepend another EasyLoraStack composition.",
            ),
            io.String.Input(
                "stack_json",
                default=EMPTY_STACK_JSON,
                socketless=True,
                extra_dict={"widgetType": "EASY_LORA_STACK_WIDGET"},
                display_name="LoRA rows",
                tooltip="Managed by the compact EasyLoraStack row editor.",
            ),
        ]
    )
    return inputs


class EasyLoraDynamicStack(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="EasyLoraStack_DynamicStack",
            display_name="Easy LoRA Stack (Dynamic)",
            category="EasyLoraStack",
            description="An unlimited compact LoRA stack synchronized with the LoRA Library.",
            search_aliases=["dynamic lora stack", "power lora", "lora library"],
            inputs=_dynamic_inputs(),
            outputs=[
                EasyLoraStackType.Output("stack", display_name="LoRA stack"),
                io.String.Output("summary", display_name="Summary"),
            ],
        )

    @classmethod
    def validate_inputs(cls, stack_json, stack=None):
        try:
            stack_from_json(stack_json)
        except (TypeError, ValueError) as exc:
            return str(exc)
        return True

    @classmethod
    def execute(cls, stack_json, stack=None):
        result = compose_stack(stack, stack_json)
        return io.NodeOutput(result, stack_summary(result))


class EasyLoraDynamicLoader(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="EasyLoraStack_DynamicLoader",
            display_name="Easy LoRA Loader (Dynamic)",
            category="EasyLoraStack",
            description="Edit and apply an unlimited LoRA stack in one compact node.",
            search_aliases=["power lora loader", "dynamic lora loader"],
            inputs=_dynamic_inputs(include_models=True),
            outputs=[
                io.Model.Output("model", display_name="MODEL"),
                io.Clip.Output("clip", display_name="CLIP"),
                EasyLoraStackType.Output("stack", display_name="LoRA stack"),
            ],
        )

    @classmethod
    def validate_inputs(cls, model, clip, stack_json, stack=None):
        try:
            stack_from_json(stack_json)
        except (TypeError, ValueError) as exc:
            return str(exc)
        return True

    @classmethod
    def fingerprint_inputs(cls, model, clip, stack_json, stack=None):
        from ..services.lora_files import file_fingerprint

        result = compose_stack(stack, stack_json)
        return [
            (file_fingerprint(item["file"]), item["strength_model"], item["strength_clip"])
            for item in result["items"]
            if item["enabled"] and (item["strength_model"] or item["strength_clip"])
        ]

    @classmethod
    def execute(cls, model, clip, stack_json, stack=None):
        result = compose_stack(stack, stack_json)
        current_model, current_clip = apply_stack(model, clip, result)
        return io.NodeOutput(current_model, current_clip, result)
