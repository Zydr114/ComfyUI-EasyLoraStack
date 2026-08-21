"""Serializable domain models shared by nodes and services."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
from typing import Any


STACK_SCHEMA_VERSION = 1
PRESET_SCHEMA_VERSION = 2
CATALOG_SCHEMA_VERSION = 2


@dataclass(slots=True)
class LoraMetadata:
    """Normalized metadata independent of its original source."""

    file: str
    path: str = ""
    display_name: str = ""
    alias: str = ""
    category: str = ""
    notes: str = ""
    user_tags: list[str] = field(default_factory=list)
    favorite: bool = False
    default_strength_model: float = 1.0
    default_strength_clip: float = 1.0
    last_used_at: str = ""
    model_name: str = ""
    model_id: int | None = None
    version_name: str = ""
    version_id: int | None = None
    model_type: str = ""
    base_model: str = ""
    author: str = ""
    description: str = ""
    version_description: str = ""
    tags: list[str] = field(default_factory=list)
    trained_words: list[str] = field(default_factory=list)
    sha256: str = ""
    preview_path: str = ""
    preview_url: str = ""
    source_url: str = ""
    source_names: list[str] = field(default_factory=list)
    stats: dict[str, Any] = field(default_factory=dict)
    raw: dict[str, Any] = field(default_factory=dict)

    def merge_missing(self, other: "LoraMetadata") -> "LoraMetadata":
        """Fill empty fields from *other* while preserving local/user values."""

        for field_name in self.__dataclass_fields__:
            if field_name in {"file", "path", "source_names", "raw"}:
                continue
            current = getattr(self, field_name)
            candidate = getattr(other, field_name)
            if (current in (None, "", [], {})) and candidate not in (None, "", [], {}):
                setattr(self, field_name, candidate)
        for source in other.source_names:
            if source not in self.source_names:
                self.source_names.append(source)
        if other.raw:
            self.raw.setdefault(other.source_names[0] if other.source_names else "unknown", other.raw)
        return self

    def to_dict(self, include_raw: bool = False) -> dict[str, Any]:
        data = asdict(self)
        if not include_raw:
            data.pop("raw", None)
        return data


def empty_stack() -> dict[str, Any]:
    return {"schema_version": STACK_SCHEMA_VERSION, "items": []}


def normalize_stack(stack: dict[str, Any] | None) -> dict[str, Any]:
    """Return a defensive, validated copy of a stack value."""

    if stack is None:
        return empty_stack()
    if not isinstance(stack, dict):
        raise TypeError("EASY_LORA_STACK must be a dictionary")
    version = stack.get("schema_version", STACK_SCHEMA_VERSION)
    if version != STACK_SCHEMA_VERSION:
        raise ValueError(f"Unsupported LoRA stack schema version: {version}")
    items = stack.get("items", [])
    if not isinstance(items, list):
        raise TypeError("EASY_LORA_STACK.items must be a list")

    normalized: list[dict[str, Any]] = []
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            raise TypeError(f"LoRA stack item {index} must be a dictionary")
        file_name = str(item.get("file", "")).strip()
        if not file_name or file_name == "None":
            continue
        normalized.append(
            {
                "file": file_name,
                "id": str(item.get("id", "")),
                "enabled": bool(item.get("enabled", True)),
                "strength_model": float(item.get("strength_model", item.get("strength", 1.0))),
                "strength_clip": float(item.get("strength_clip", item.get("strength", 1.0))),
                "alias": str(item.get("alias", "")),
                "category": str(item.get("category", "")),
                "sha256": str(item.get("sha256", "")),
            }
        )
    return {"schema_version": STACK_SCHEMA_VERSION, "items": normalized}


def stack_from_json(value: str | dict[str, Any] | None) -> dict[str, Any]:
    if value in (None, ""):
        return empty_stack()
    if isinstance(value, dict):
        return normalize_stack(value)
    if not isinstance(value, str):
        raise TypeError("LoRA stack JSON must be a string or dictionary")
    try:
        decoded = json.loads(value)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid LoRA stack JSON: {exc.msg}") from exc
    return normalize_stack(decoded)


def stack_summary(stack: dict[str, Any] | None) -> str:
    normalized = normalize_stack(stack)
    return "\n".join(
        f"{index}. {item.get('alias') or item['file']} "
        f"(M {item['strength_model']:.3g} / C {item['strength_clip']:.3g})"
        for index, item in enumerate(normalized["items"], 1)
        if item.get("enabled", True)
    ) or "No LoRAs selected"
