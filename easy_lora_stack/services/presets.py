"""Named, versioned LoRA stack presets."""

from __future__ import annotations

import hashlib
import re
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..models import PRESET_SCHEMA_VERSION, normalize_stack
from .storage import atomic_write_json, get_data_dir, read_json


NO_PRESETS = "<no presets>"
_PRESET_LOCK = threading.RLock()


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

    def list_records(self) -> list[dict[str, Any]]:
        records = []
        for name in self.list_names():
            try:
                records.append(self.get_record(name))
            except (FileNotFoundError, ValueError):
                continue
        return records

    def path_for(self, name: str) -> Path:
        return self.directory / _file_name(_validate_name(name))

    def save(
        self,
        name: str,
        stack: dict[str, Any],
        overwrite: bool = False,
        description: str = "",
        tags: list[str] | None = None,
    ) -> Path:
        normalized_name = _validate_name(name)
        path = self.path_for(normalized_name)
        with _PRESET_LOCK:
            previous = read_json(path, {}) if path.exists() else {}
            if path.exists() and not overwrite:
                raise FileExistsError(
                    f"Preset '{normalized_name}' already exists; enable overwrite to replace it"
                )
            now = datetime.now(timezone.utc).isoformat()
            payload = {
                "schema_version": PRESET_SCHEMA_VERSION,
                "name": normalized_name,
                "description": description.strip(),
                "tags": sorted(
                    {str(tag).strip() for tag in (tags or []) if str(tag).strip()},
                    key=str.casefold,
                ),
                "created_at": previous.get("created_at") or previous.get("updated_at") or now,
                "updated_at": now,
                "stack": normalize_stack(stack),
            }
            atomic_write_json(path, payload)
        return path

    def get_record(self, name: str) -> dict[str, Any]:
        path = self.path_for(name)
        data = read_json(path)
        if not isinstance(data, dict):
            raise FileNotFoundError(f"Preset not found: {name}")
        version = int(data.get("schema_version", 1))
        if version not in {1, PRESET_SCHEMA_VERSION}:
            raise ValueError(f"Unsupported preset schema version: {version}")
        return {
            "schema_version": PRESET_SCHEMA_VERSION,
            "name": str(data.get("name") or name),
            "description": str(data.get("description") or ""),
            "tags": [str(tag) for tag in data.get("tags", []) if str(tag).strip()],
            "created_at": str(data.get("created_at") or data.get("updated_at") or ""),
            "updated_at": str(data.get("updated_at") or ""),
            "stack": normalize_stack(data.get("stack")),
        }

    def load(self, name: str) -> dict[str, Any]:
        return self.get_record(name)["stack"]

    def rename(self, old_name: str, new_name: str, overwrite: bool = False) -> Path:
        record = self.get_record(old_name)
        old_path = self.path_for(old_name)
        new_path = self.path_for(new_name)
        if new_path != old_path and new_path.exists() and not overwrite:
            raise FileExistsError(f"Preset '{new_name.strip()}' already exists")
        with _PRESET_LOCK:
            self.save(
                new_name,
                record["stack"],
                overwrite=overwrite or new_path == old_path,
                description=record["description"],
                tags=record["tags"],
            )
            if old_path != new_path:
                old_path.unlink(missing_ok=True)
        return new_path

    def delete(self, name: str) -> bool:
        path = self.path_for(name)
        with _PRESET_LOCK:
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
