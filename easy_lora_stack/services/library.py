"""Cached, searchable LoRA asset index for the WebUI library."""

from __future__ import annotations

import threading
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any

from .catalog import CatalogStore
from .lora_files import (
    find_preview,
    list_loras,
    resolve_lora_path,
    rgthree_sidecar,
    stability_matrix_sidecar,
)
from .metadata import MODE_AUTO, MetadataService


def _stat_token(path: Path | None) -> tuple[int, int]:
    if path is None or not path.is_file():
        return (0, 0)
    stat = path.stat()
    return (stat.st_size, stat.st_mtime_ns)


def _clean_folder(file_name: str) -> str:
    normalized = file_name.replace("\\", "/")
    parent = str(PurePosixPath(normalized).parent)
    return "" if parent == "." else parent


class LibraryIndex:
    """Build an in-memory index while keeping local sidecars as metadata sources."""

    def __init__(
        self,
        catalog: CatalogStore | None = None,
        metadata: MetadataService | None = None,
    ):
        self.catalog = catalog or CatalogStore()
        self.metadata = metadata or MetadataService(catalog=self.catalog)
        self._lock = threading.RLock()
        self._token: tuple[Any, ...] | None = None
        self._entries: list[dict[str, Any]] = []
        self._errors: list[dict[str, str]] = []

    def invalidate(self) -> None:
        with self._lock:
            self._token = None

    def _inventory(self) -> tuple[list[tuple[str, Path]], tuple[Any, ...]]:
        inventory: list[tuple[str, Path]] = []
        tokens: list[Any] = [_stat_token(self.catalog.path)]
        for file_name in list_loras():
            if not file_name or file_name == "None":
                continue
            try:
                path = resolve_lora_path(file_name)
            except (FileNotFoundError, ValueError):
                continue
            inventory.append((file_name, path))
            tokens.append(
                (
                    file_name,
                    _stat_token(path),
                    _stat_token(stability_matrix_sidecar(path)),
                    _stat_token(rgthree_sidecar(path)),
                    _stat_token(find_preview(path)),
                )
            )
        return inventory, tuple(tokens)

    def scan(self, force: bool = False) -> dict[str, Any]:
        inventory, token = self._inventory()
        with self._lock:
            if not force and token == self._token:
                return self.snapshot()

            entries: list[dict[str, Any]] = []
            errors: list[dict[str, str]] = []
            for file_name, path in inventory:
                try:
                    info = self.metadata.get(file_name, MODE_AUTO, False)
                    stat = path.stat()
                    item = info.to_dict()
                    item.pop("path", None)
                    item.update(
                        {
                            "name": path.stem,
                            "folder": _clean_folder(file_name),
                            "size": stat.st_size,
                            "modified_ns": stat.st_mtime_ns,
                            "has_local_metadata": any(
                                source in {"stability-matrix", "rgthree"}
                                for source in info.source_names
                            ),
                            "has_local_preview": bool(info.preview_path),
                        }
                    )
                    entries.append(item)
                except Exception as exc:  # One damaged sidecar must not hide the library.
                    errors.append({"file": file_name, "error": str(exc)})
                    entries.append(
                        {
                            "file": file_name,
                            "name": path.stem,
                            "display_name": path.stem,
                            "folder": _clean_folder(file_name),
                            "size": path.stat().st_size,
                            "modified_ns": path.stat().st_mtime_ns,
                            "source_names": [],
                            "tags": [],
                            "user_tags": [],
                            "trained_words": [],
                            "favorite": False,
                            "default_strength_model": 1.0,
                            "default_strength_clip": 1.0,
                            "has_local_metadata": False,
                            "has_local_preview": bool(find_preview(path)),
                            "index_error": str(exc),
                        }
                    )

            entries.sort(key=lambda entry: str(entry.get("display_name") or "").casefold())
            self._entries = entries
            self._errors = errors
            self._token = token
            return self.snapshot()

    def snapshot(self) -> dict[str, Any]:
        return {
            "items": [dict(item) for item in self._entries],
            "total": len(self._entries),
            "errors": [dict(error) for error in self._errors],
            "facets": self._facets(self._entries),
        }

    @staticmethod
    def _facets(entries: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
        def counts(field: str) -> list[dict[str, Any]]:
            counter = Counter(str(entry.get(field) or "") for entry in entries)
            return [
                {"value": value, "count": count}
                for value, count in sorted(counter.items(), key=lambda pair: pair[0].casefold())
                if value
            ]

        tag_counter: Counter[str] = Counter()
        for entry in entries:
            tag_counter.update(str(tag) for tag in entry.get("user_tags", []) if str(tag))
        return {
            "folders": counts("folder"),
            "categories": counts("category"),
            "base_models": counts("base_model"),
            "tags": [
                {"value": value, "count": count}
                for value, count in sorted(tag_counter.items(), key=lambda pair: pair[0].casefold())
            ],
        }

    def query(
        self,
        *,
        search: str = "",
        folder: str = "",
        category: str = "",
        base_model: str = "",
        tag: str = "",
        favorite: bool = False,
        missing_metadata: bool = False,
        sort: str = "name",
        offset: int = 0,
        limit: int = 500,
    ) -> dict[str, Any]:
        snapshot = self.scan()
        query = search.strip().casefold()
        filtered: list[dict[str, Any]] = []
        for entry in snapshot["items"]:
            searchable = "\n".join(
                [
                    str(entry.get("file") or ""),
                    str(entry.get("display_name") or ""),
                    str(entry.get("alias") or ""),
                    str(entry.get("category") or ""),
                    str(entry.get("base_model") or ""),
                    str(entry.get("author") or ""),
                    " ".join(entry.get("tags") or []),
                    " ".join(entry.get("user_tags") or []),
                    " ".join(entry.get("trained_words") or []),
                ]
            ).casefold()
            if query and query not in searchable:
                continue
            if folder and str(entry.get("folder") or "") != folder:
                continue
            if category and str(entry.get("category") or "") != category:
                continue
            if base_model and str(entry.get("base_model") or "") != base_model:
                continue
            if tag and tag not in entry.get("user_tags", []):
                continue
            if favorite and not entry.get("favorite"):
                continue
            if missing_metadata and entry.get("has_local_metadata"):
                continue
            filtered.append(entry)

        if sort == "modified":
            filtered.sort(key=lambda entry: int(entry.get("modified_ns") or 0), reverse=True)
        elif sort == "recent":
            filtered.sort(key=lambda entry: str(entry.get("last_used_at") or ""), reverse=True)
        elif sort == "file":
            filtered.sort(key=lambda entry: str(entry.get("file") or "").casefold())
        else:
            filtered.sort(
                key=lambda entry: str(
                    entry.get("alias") or entry.get("display_name") or entry.get("file") or ""
                ).casefold()
            )

        offset = max(0, int(offset))
        limit = max(1, min(2000, int(limit)))
        return {
            "items": filtered[offset : offset + limit],
            "total": len(filtered),
            "offset": offset,
            "limit": limit,
            "facets": snapshot["facets"],
            "errors": snapshot["errors"],
        }

    def get(self, file_name: str) -> dict[str, Any]:
        normalized = file_name.replace("\\", "/").casefold()
        for entry in self.scan()["items"]:
            if str(entry.get("file", "")).replace("\\", "/").casefold() == normalized:
                return entry
        raise FileNotFoundError(f"LoRA is not in the library: {file_name}")


LIBRARY = LibraryIndex()
