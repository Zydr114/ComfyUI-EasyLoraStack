"""Apply an Easy LoRA stack to a MODEL and CLIP."""

from __future__ import annotations

from comfy_api.latest import io

from ..models import normalize_stack
from ..services.lora_files import file_fingerprint, resolve_lora_path
from .types import EasyLoraStackType


class EasyLoraApply(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="EasyLoraStack_Apply",
            display_name="Easy LoRA Apply",
            category="EasyLoraStack",
            description="Apply every enabled LoRA in a stack, in order, to MODEL and CLIP.",
            inputs=[
                io.Model.Input("model"),
                io.Clip.Input("clip"),
                EasyLoraStackType.Input("stack", display_name="LoRA stack"),
            ],
            outputs=[
                io.Model.Output("model", display_name="MODEL"),
                io.Clip.Output("clip", display_name="CLIP"),
            ],
        )

    @classmethod
    def fingerprint_inputs(cls, model, clip, stack):
        normalized = normalize_stack(stack)
        fingerprints = []
        for item in normalized["items"]:
            if item["enabled"] and (item["strength_model"] != 0 or item["strength_clip"] != 0):
                fingerprints.append(
                    (
                        file_fingerprint(item["file"]),
                        item["strength_model"],
                        item["strength_clip"],
                    )
                )
        return fingerprints

    @classmethod
    def execute(cls, model, clip, stack):
        current_model, current_clip = apply_stack(model, clip, stack)
        return io.NodeOutput(current_model, current_clip)


def apply_stack(model, clip, stack):
    """Shared runtime implementation for Apply and Dynamic Loader."""

    import comfy.sd
    import comfy.utils

    normalized = normalize_stack(stack)
    current_model, current_clip = model, clip
    for item in normalized["items"]:
        if not item["enabled"]:
            continue
        strength_model = float(item["strength_model"])
        strength_clip = float(item["strength_clip"])
        if strength_model == 0.0 and strength_clip == 0.0:
            continue
        path = resolve_lora_path(item["file"])
        lora = comfy.utils.load_torch_file(str(path), safe_load=True)
        current_model, current_clip = comfy.sd.load_lora_for_models(
            current_model,
            current_clip,
            lora,
            strength_model,
            strength_clip,
        )
    return current_model, current_clip
