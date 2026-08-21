"""User-owned aliases, categories, and notes for LoRA files."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..models import CATALOG_SCHEMA_VERSION
from .storage import atomic_write_json, get_data_dir, read_json


DEFAULT_CATEGORIES = [
    "Character",
    "Style",
    "Concept",
    "Clothing",
    "Pose",
    "Enhancement",
    "Slider",
    "Other",
]


def _path_key(file_name: str) -> str:
    return file_name.replace("\\", "/").strip().casefold()


class CatalogStore:
    def __init__(self, path: Path | None = None):
        self.path = path or (get_data_dir() / "catalog.json")

    def _load(self) -> dict[str, Any]:
        data = read_json(self.path, {})
        if not isinstance(data, dict):
            data = {}
        entries = data.get("entries")
        if not isinstance(entries, dict):
            entries = {}
        return {"schema_version": CATALOG_SCHEMA_VERSION, "entries": entries}

    def find(self, file_name: str, sha256: str = "") -> dict[str, Any]:
        data = self._load()["entries"]
        normalized_hash = sha256.upper()
        for entry in data.values():
            if not isinstance(entry, dict):
                continue
            if normalized_hash and str(entry.get("sha256", "")).upper() == normalized_hash:
                return dict(entry)
            if _path_key(str(entry.get("file", ""))) == _path_key(file_name):
                return dict(entry)
        return {}

    def save(
        self,
        file_name: str,
        alias: str = "",
        category: str = "",
        notes: str = "",
        sha256: str = "",
    ) -> dict[str, Any]:
        data = self._load()
        key = f"sha256:{sha256.upper()}" if sha256 else f"path:{_path_key(file_name)}"
        entry = {
            "file": file_name,
            "sha256": sha256.upper(),
            "alias": alias.strip(),
            "category": category.strip(),
            "notes": notes.strip(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        data["entries"][key] = entry
        atomic_write_json(self.path, data)
        return entry

    def clear(self, file_name: str, sha256: str = "") -> bool:
        data = self._load()
        keys_to_remove = []
        for key, entry in data["entries"].items():
            if not isinstance(entry, dict):
                continue
            if sha256 and str(entry.get("sha256", "")).upper() == sha256.upper():
                keys_to_remove.append(key)
            elif _path_key(str(entry.get("file", ""))) == _path_key(file_name):
                keys_to_remove.append(key)
        for key in keys_to_remove:
            data["entries"].pop(key, None)
        if keys_to_remove:
            atomic_write_json(self.path, data)
        return bool(keys_to_remove)

