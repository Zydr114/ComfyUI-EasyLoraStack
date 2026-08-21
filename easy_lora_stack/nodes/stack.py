"""Native, chainable LoRA stack builder."""

from __future__ import annotations

from comfy_api.latest import io

from ..models import normalize_stack
from ..services.catalog import CatalogStore
from ..services.lora_files import list_loras
from .types import EasyLoraStackType


SLOT_COUNT = 6


class EasyLoraStack(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        options = list_loras()
        inputs = [
            EasyLoraStackType.Input(
                "stack",
                display_name="Previous stack",
                optional=True,
                tooltip="Chain another Easy LoRA Stack to add more than six LoRAs.",
            )
        ]
        for index in range(1, SLOT_COUNT + 1):
            inputs.extend(
                [
                    io.Combo.Input(
                        f"lora_{index}",
                        options=options,
                        default="None",
                        display_name=f"LoRA {index}",
                        tooltip="Select None to disable this row.",
                    ),
                    io.Float.Input(
                        f"strength_{index}",
                        default=1.0,
                        min=-20.0,
                        max=20.0,
                        step=0.05,
                        round=0.001,
                        display_name=f"Strength {index}",
                    ),
                ]
            )
        return io.Schema(
            node_id="EasyLoraStack_Stack",
            display_name="Easy LoRA Stack",
            category="EasyLoraStack/Legacy",
            description="Build a chainable LoRA stack with an independent strength per LoRA.",
            search_aliases=["lora stack", "easy lora", "power lora"],
            is_deprecated=True,
            inputs=inputs,
            outputs=[
                EasyLoraStackType.Output("stack", display_name="LoRA stack"),
                io.String.Output("summary", display_name="Summary"),
            ],
        )

    @classmethod
    def execute(
        cls,
        lora_1,
        strength_1,
        lora_2,
        strength_2,
        lora_3,
        strength_3,
        lora_4,
        strength_4,
        lora_5,
        strength_5,
        lora_6,
        strength_6,
        stack=None,
    ):
        result = normalize_stack(stack)
        catalog = CatalogStore()
        rows = [
            (lora_1, strength_1),
            (lora_2, strength_2),
            (lora_3, strength_3),
            (lora_4, strength_4),
            (lora_5, strength_5),
            (lora_6, strength_6),
        ]
        for file_name, strength in rows:
            if not file_name or file_name == "None":
                continue
            override = catalog.find(file_name)
            result["items"].append(
                {
                    "file": file_name,
                    "enabled": True,
                    "strength_model": float(strength),
                    "strength_clip": float(strength),
                    "alias": str(override.get("alias") or ""),
                    "category": str(override.get("category") or ""),
                    "sha256": str(override.get("sha256") or ""),
                }
            )
        summary = "\n".join(
            f"{index}. {item.get('alias') or item['file']} @ {item['strength_model']:.3g}"
            for index, item in enumerate(result["items"], 1)
            if item.get("enabled", True)
        ) or "No LoRAs selected"
        return io.NodeOutput(result, summary)
