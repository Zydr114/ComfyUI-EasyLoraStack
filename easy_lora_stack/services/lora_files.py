"""Discover and safely resolve LoRA files registered with ComfyUI."""

from __future__ import annotations

import hashlib
from pathlib import Path


PREVIEW_SUFFIXES = (".preview.jpeg", ".preview.jpg", ".preview.png", ".preview.webp")


def list_loras() -> list[str]:
    try:
        import folder_paths  # type: ignore

        values = list(folder_paths.get_filename_list("loras"))
    except (ImportError, KeyError, TypeError):
        values = []
    return ["None", *sorted({str(value) for value in values}, key=str.casefold)]


def resolve_lora_path(file_name: str) -> Path:
    if not file_name or file_name == "None":
        raise ValueError("No LoRA file selected")
    try:
        import folder_paths  # type: ignore

        resolved = folder_paths.get_full_path("loras", file_name)
        if resolved is None:
            raise FileNotFoundError(f"LoRA is not registered with ComfyUI: {file_name}")
        path = Path(resolved).resolve()
        roots = [Path(root).resolve() for root in folder_paths.get_folder_paths("loras")]
        if roots and not any(path == root or root in path.parents for root in roots):
            raise ValueError(f"Resolved LoRA path escaped registered roots: {file_name}")
    except ImportError as exc:
        raise RuntimeError("ComfyUI folder_paths is unavailable") from exc
    if not path.is_file():
        raise FileNotFoundError(f"LoRA file does not exist: {file_name}")
    return path


def stability_matrix_sidecar(lora_path: Path) -> Path:
    return lora_path.with_suffix(".cm-info.json")


def rgthree_sidecar(lora_path: Path) -> Path:
    return Path(f"{lora_path}.rgthree-info.json")


def find_preview(lora_path: Path) -> Path | None:
    stem = lora_path.with_suffix("")
    for suffix in PREVIEW_SUFFIXES:
        candidate = Path(f"{stem}{suffix}")
        if candidate.is_file():
            return candidate
    return None


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest().upper()


def file_fingerprint(file_name: str) -> tuple[str, int, int]:
    path = resolve_lora_path(file_name)
    stat = path.stat()
    return file_name, stat.st_size, stat.st_mtime_ns

