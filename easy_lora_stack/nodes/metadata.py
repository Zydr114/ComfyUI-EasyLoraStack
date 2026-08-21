"""Metadata viewer and user catalog editor nodes."""

from __future__ import annotations

import asyncio
import time

from comfy_api.latest import io, ui

from ..services.catalog import DEFAULT_CATEGORIES, CatalogStore
from ..services.lora_files import list_loras, resolve_lora_path, sha256_file
from ..services.metadata import METADATA_MODES, MODE_AUTO, MetadataService, format_metadata


class EasyLoraInfo(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="EasyLoraStack_Info",
            display_name="Easy LoRA Info",
            category="EasyLoraStack/Legacy",
            description="Display local Stability Matrix metadata or fetch Civitai by hash.",
            is_output_node=True,
            is_deprecated=True,
            inputs=[
                io.Combo.Input("lora", options=list_loras(), default="None"),
                io.Combo.Input("source_mode", options=METADATA_MODES, default=MODE_AUTO),
                io.Boolean.Input(
                    "refresh_civitai",
                    default=False,
                    label_on="Refresh online",
                    label_off="Use cache",
                    advanced=True,
                ),
            ],
            outputs=[
                io.String.Output("metadata", display_name="Metadata"),
                io.String.Output("metadata_json", display_name="Metadata JSON"),
            ],
        )

    @classmethod
    async def execute(cls, lora, source_mode, refresh_civitai):
        if not lora or lora == "None":
            raise ValueError("Select a LoRA before requesting metadata")
        service = MetadataService()
        metadata = await asyncio.to_thread(
            service.get, lora, source_mode, bool(refresh_civitai)
        )
        text = format_metadata(metadata)
        import json

        encoded = json.dumps(metadata.to_dict(), ensure_ascii=False, indent=2)
        return io.NodeOutput(text, encoded, ui=ui.PreviewText(text))


class EasyLoraCatalogEdit(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        categories = [*DEFAULT_CATEGORIES, "Custom"]
        return io.Schema(
            node_id="EasyLoraStack_CatalogEdit",
            display_name="Easy LoRA Alias & Type",
            category="EasyLoraStack/Legacy",
            description="Save or clear a user alias, type, and notes for a LoRA.",
            is_output_node=True,
            is_deprecated=True,
            inputs=[
                io.Combo.Input("lora", options=list_loras(), default="None"),
                io.String.Input("alias", default="", placeholder="Optional display alias"),
                io.Combo.Input("category", options=categories, default="Other"),
                io.String.Input(
                    "custom_category",
                    default="",
                    placeholder="Used when category is Custom",
                ),
                io.String.Input("notes", default="", multiline=True, placeholder="Optional notes"),
                io.Boolean.Input(
                    "clear_existing",
                    default=False,
                    label_on="Clear saved data",
                    label_off="Save data",
                ),
            ],
            outputs=[io.String.Output("status", display_name="Status")],
        )

    @classmethod
    def fingerprint_inputs(cls, lora, alias, category, custom_category, notes, clear_existing):
        return time.time_ns()

    @classmethod
    def execute(cls, lora, alias, category, custom_category, notes, clear_existing):
        if not lora or lora == "None":
            raise ValueError("Select a LoRA before editing its catalog entry")
        path = resolve_lora_path(lora)
        local = MetadataService().get(lora, MODE_AUTO, False)
        digest = local.sha256 or sha256_file(path)
        store = CatalogStore()
        if clear_existing:
            changed = store.clear(lora, digest)
            message = f"Cleared saved alias/type for {lora}" if changed else f"No saved data for {lora}"
        else:
            chosen_category = custom_category.strip() if category == "Custom" else category
            if category == "Custom" and not chosen_category:
                raise ValueError("Enter a custom type when Category is Custom")
            entry = store.save(lora, alias, chosen_category, notes, digest)
            message = (
                f"Saved catalog entry for {lora}\n"
                f"Alias: {entry['alias'] or '(none)'}\nType: {entry['category'] or '(none)'}"
            )
        return io.NodeOutput(message, ui=ui.PreviewText(message))
