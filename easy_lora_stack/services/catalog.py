"""User-owned aliases, categories, and notes for LoRA files."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import threading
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

_CATALOG_LOCK = threading.RLock()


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

    def list_entries(self) -> list[dict[str, Any]]:
        return [
            dict(entry)
            for entry in self._load()["entries"].values()
            if isinstance(entry, dict)
        ]

    def find(self, file_name: str, sha256: str = "") -> dict[str, Any]:
        data = self._load()["entries"]
        normalized_hash = sha256.upper()
        if normalized_hash:
            for entry in data.values():
                if isinstance(entry, dict) and str(entry.get("sha256", "")).upper() == normalized_hash:
                    return dict(entry)
        for entry in data.values():
            if not isinstance(entry, dict):
                continue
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
        *,
        tags: list[str] | None = None,
        favorite: bool | None = None,
        default_strength_model: float | None = None,
        default_strength_clip: float | None = None,
        last_used_at: str | None = None,
    ) -> dict[str, Any]:
        with _CATALOG_LOCK:
            data = self._load()
            key = f"sha256:{sha256.upper()}" if sha256 else f"path:{_path_key(file_name)}"
            existing = self.find(file_name, sha256)
            entry = {
                **existing,
                "file": file_name,
                "sha256": sha256.upper(),
                "alias": alias.strip(),
                "category": category.strip(),
                "notes": notes.strip(),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
            if tags is not None:
                entry["tags"] = sorted(
                    {str(tag).strip() for tag in tags if str(tag).strip()}, key=str.casefold
                )
            if favorite is not None:
                entry["favorite"] = bool(favorite)
            if default_strength_model is not None:
                entry["default_strength_model"] = float(default_strength_model)
            if default_strength_clip is not None:
                entry["default_strength_clip"] = float(default_strength_clip)
            if last_used_at is not None:
                entry["last_used_at"] = str(last_used_at)
            duplicate_keys = [
                current_key
                for current_key, current in data["entries"].items()
                if current_key != key
                and isinstance(current, dict)
                and (
                    _path_key(str(current.get("file", ""))) == _path_key(file_name)
                    or (
                        sha256
                        and str(current.get("sha256", "")).upper() == sha256.upper()
                    )
                )
            ]
            for duplicate_key in duplicate_keys:
                data["entries"].pop(duplicate_key, None)
            data["entries"][key] = entry
            atomic_write_json(self.path, data)
            return entry

    def touch_recent(self, file_name: str, sha256: str = "") -> dict[str, Any]:
        existing = self.find(file_name, sha256)
        now = datetime.now(timezone.utc).isoformat()
        return self.save(
            file_name,
            str(existing.get("alias") or ""),
            str(existing.get("category") or ""),
            str(existing.get("notes") or ""),
            sha256 or str(existing.get("sha256") or ""),
            tags=list(existing.get("tags") or []),
            favorite=bool(existing.get("favorite", False)),
            default_strength_model=float(existing.get("default_strength_model", 1.0)),
            default_strength_clip=float(existing.get("default_strength_clip", 1.0)),
            last_used_at=now,
        )

    def clear(self, file_name: str, sha256: str = "") -> bool:
        with _CATALOG_LOCK:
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
