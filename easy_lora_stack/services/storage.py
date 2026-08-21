"""Safe JSON persistence in the ComfyUI user directory."""

from __future__ import annotations

import json
import os
import tempfile
import threading
from pathlib import Path
from typing import Any


_WRITE_LOCK = threading.RLock()


def get_data_dir() -> Path:
    """Resolve the per-user data directory, with an override for tests."""

    override = os.environ.get("EASY_LORA_STACK_DATA_DIR")
    if override:
        root = Path(override).expanduser().resolve()
    else:
        try:
            import folder_paths  # type: ignore

            get_user_directory = getattr(folder_paths, "get_user_directory", None)
            if callable(get_user_directory):
                root = Path(get_user_directory()).resolve() / "easy_lora_stack"
            else:
                root = Path(folder_paths.__file__).resolve().parent / "user" / "easy_lora_stack"
        except (ImportError, AttributeError, TypeError):
            root = Path(__file__).resolve().parents[2] / "easy_lora_stack_data"
    root.mkdir(parents=True, exist_ok=True)
    return root


def read_json(path: Path, default: Any = None) -> Any:
    if not path.is_file():
        return default
    try:
        with path.open("r", encoding="utf-8-sig") as handle:
            return json.load(handle)
    except (OSError, UnicodeError, json.JSONDecodeError):
        return default


def atomic_write_json(path: Path, value: Any) -> None:
    """Write UTF-8 JSON atomically in the destination directory."""

    path.parent.mkdir(parents=True, exist_ok=True)
    with _WRITE_LOCK:
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent)
        )
        temporary_path = Path(temporary_name)
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
                json.dump(value, handle, ensure_ascii=False, indent=2, sort_keys=True)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary_path, path)
        finally:
            if temporary_path.exists():
                temporary_path.unlink(missing_ok=True)

