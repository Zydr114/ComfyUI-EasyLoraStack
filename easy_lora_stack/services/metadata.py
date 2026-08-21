"""Metadata aggregation and human-readable presentation."""

from __future__ import annotations

import html
import re
from pathlib import Path

from ..models import LoraMetadata
from .catalog import CatalogStore
from .lora_files import find_preview, resolve_lora_path, sha256_file
from .metadata_sources import CivitaiSource, RgthreeSource, StabilityMatrixSource


MODE_LOCAL = "Local only"
MODE_AUTO = "Auto (local + cache)"
MODE_CIVITAI = "Fetch from Civitai"
METADATA_MODES = [MODE_LOCAL, MODE_AUTO, MODE_CIVITAI]


class MetadataService:
    def __init__(
        self,
        catalog: CatalogStore | None = None,
        civitai: CivitaiSource | None = None,
    ):
        self.catalog = catalog or CatalogStore()
        self.civitai = civitai or CivitaiSource()
        self.local_sources = (StabilityMatrixSource(), RgthreeSource())

    def get(self, file_name: str, mode: str = MODE_AUTO, refresh: bool = False) -> LoraMetadata:
        path = resolve_lora_path(file_name)
        metadata = LoraMetadata(
            file=file_name,
            path=str(path),
            display_name=path.stem,
            preview_path=str(find_preview(path) or ""),
        )
        for source in self.local_sources:
            local = source.read(file_name, path)
            if local is not None:
                if not metadata.source_names:
                    metadata = local
                else:
                    metadata.merge_missing(local)

        should_fetch = mode == MODE_CIVITAI
        should_read_cache = mode in {MODE_AUTO, MODE_CIVITAI}
        if should_read_cache:
            if not metadata.sha256 and should_fetch:
                metadata.sha256 = sha256_file(path)
            if metadata.sha256:
                remote = self.civitai.get(
                    file_name,
                    metadata.sha256,
                    fetch=should_fetch,
                    refresh=refresh and should_fetch,
                )
                if remote is not None:
                    metadata.merge_missing(remote)

        override = self.catalog.find(file_name, metadata.sha256)
        if override:
            metadata.alias = str(override.get("alias") or "")
            metadata.category = str(override.get("category") or "")
            metadata.notes = str(override.get("notes") or "")
            metadata.user_tags = [str(tag) for tag in override.get("tags", [])]
            metadata.favorite = bool(override.get("favorite", False))
            metadata.default_strength_model = float(
                override.get("default_strength_model", 1.0)
            )
            metadata.default_strength_clip = float(override.get("default_strength_clip", 1.0))
            metadata.last_used_at = str(override.get("last_used_at") or "")
            if metadata.alias:
                metadata.display_name = metadata.alias
            if "user-catalog" not in metadata.source_names:
                metadata.source_names.insert(0, "user-catalog")
        return metadata


def _plain_text(value: str) -> str:
    value = re.sub(r"<br\s*/?>", "\n", value, flags=re.IGNORECASE)
    value = re.sub(r"<[^>]+>", "", value)
    return html.unescape(value).strip()


def format_metadata(metadata: LoraMetadata) -> str:
    """Render normalized metadata as compact Markdown/plain text."""

    title = metadata.display_name or metadata.model_name or Path(metadata.file).stem
    lines = [f"# {title}", "", f"- File: `{metadata.file}`"]
    fields = [
        ("Alias", metadata.alias),
        ("Type", metadata.category or metadata.model_type),
        ("Base model", metadata.base_model),
        ("Version", metadata.version_name),
        ("Author", metadata.author),
        ("SHA256", metadata.sha256),
        ("Sources", ", ".join(metadata.source_names)),
        ("Link", metadata.source_url),
    ]
    for label, value in fields:
        if value:
            lines.append(f"- {label}: {value}")
    if metadata.trained_words:
        lines.extend(["", "## Trigger words", "", ", ".join(metadata.trained_words)])
    if metadata.tags:
        lines.extend(["", "## Tags", "", ", ".join(metadata.tags)])
    if metadata.notes:
        lines.extend(["", "## Notes", "", metadata.notes])
    descriptions = []
    for value in (metadata.version_description, metadata.description):
        cleaned = _plain_text(value)
        if cleaned and cleaned not in descriptions:
            descriptions.append(cleaned)
    if descriptions:
        lines.extend(["", "## Description", "", "\n\n".join(descriptions)])
    return "\n".join(lines)
