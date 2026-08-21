"""Named, versioned LoRA stack presets."""

from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..models import PRESET_SCHEMA_VERSION, normalize_stack
from .storage import atomic_write_json, get_data_dir, read_json


NO_PRESETS = "<no presets>"


def _validate_name(name: str) -> str:
    cleaned = name.strip()
    if not cleaned:
        raise ValueError("Preset name cannot be empty")
    if len(cleaned) > 120:
        raise ValueError("Preset name cannot exceed 120 characters")
    if any(ord(char) < 32 for char in cleaned):
        raise ValueError("Preset name contains control characters")
    return cleaned


def _file_name(name: str) -> str:
    readable = re.sub(r"[^\w.-]+", "-", name, flags=re.UNICODE).strip("-._")[:50] or "preset"
    digest = hashlib.sha1(name.encode("utf-8"), usedforsecurity=False).hexdigest()[:10]
    return f"{readable}-{digest}.json"


class PresetStore:
    def __init__(self, directory: Path | None = None):
        self.directory = directory or (get_data_dir() / "presets")

    def list_names(self) -> list[str]:
        if not self.directory.is_dir():
            return []
        names: list[str] = []
        for path in self.directory.glob("*.json"):
            data = read_json(path)
            if isinstance(data, dict) and isinstance(data.get("name"), str):
                names.append(data["name"])
        return sorted(set(names), key=str.casefold)

    def path_for(self, name: str) -> Path:
        return self.directory / _file_name(_validate_name(name))

    def save(self, name: str, stack: dict[str, Any], overwrite: bool = False) -> Path:
        normalized_name = _validate_name(name)
        path = self.path_for(normalized_name)
        if path.exists() and not overwrite:
            raise FileExistsError(
                f"Preset '{normalized_name}' already exists; enable overwrite to replace it"
            )
        payload = {
            "schema_version": PRESET_SCHEMA_VERSION,
            "name": normalized_name,
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "stack": normalize_stack(stack),
        }
        atomic_write_json(path, payload)
        return path

    def load(self, name: str) -> dict[str, Any]:
        path = self.path_for(name)
        data = read_json(path)
        if not isinstance(data, dict):
            raise FileNotFoundError(f"Preset not found: {name}")
        version = data.get("schema_version", PRESET_SCHEMA_VERSION)
        if version != PRESET_SCHEMA_VERSION:
            raise ValueError(f"Unsupported preset schema version: {version}")
        return normalize_stack(data.get("stack"))

    def delete(self, name: str) -> bool:
        path = self.path_for(name)
        if not path.exists():
            return False
        path.unlink()
        return True

    def fingerprint(self, name: str) -> tuple[str, int, int]:
        path = self.path_for(name)
        if not path.is_file():
            return name, 0, 0
        stat = path.stat()
        return name, stat.st_size, stat.st_mtime_ns

