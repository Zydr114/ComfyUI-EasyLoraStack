"""Reader for Stability Matrix ``.cm-info.json`` sidecars."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ...models import LoraMetadata
from ..lora_files import find_preview, stability_matrix_sidecar
from ..storage import read_json


def _string_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item).strip() for item in value if str(item).strip()]


class StabilityMatrixSource:
    name = "stability-matrix"

    def read(self, file_name: str, lora_path: Path) -> LoraMetadata | None:
        sidecar = stability_matrix_sidecar(lora_path)
        raw = read_json(sidecar)
        if not isinstance(raw, dict):
            return None

        hashes = raw.get("Hashes") if isinstance(raw.get("Hashes"), dict) else {}
        preview = find_preview(lora_path)
        source_url = str(raw.get("SourceUrl") or "")
        model_id = raw.get("ModelId")
        version_id = raw.get("VersionId")
        if not source_url and model_id:
            source_url = f"https://civitai.com/models/{model_id}"
            if version_id:
                source_url += f"?modelVersionId={version_id}"

        return LoraMetadata(
            file=file_name,
            path=str(lora_path),
            display_name=str(raw.get("UserTitle") or raw.get("ModelName") or lora_path.stem),
            model_name=str(raw.get("ModelName") or ""),
            model_id=int(model_id) if isinstance(model_id, (int, float)) else None,
            version_name=str(raw.get("VersionName") or ""),
            version_id=int(version_id) if isinstance(version_id, (int, float)) else None,
            model_type=str(raw.get("ModelType") or ""),
            base_model=str(raw.get("BaseModel") or ""),
            author=str(raw.get("AuthorUsername") or ""),
            description=str(raw.get("ModelDescription") or ""),
            version_description=str(raw.get("VersionDescription") or ""),
            tags=_string_list(raw.get("Tags")),
            trained_words=_string_list(raw.get("TrainedWords")),
            sha256=str(hashes.get("SHA256") or "").upper(),
            preview_path=str(preview) if preview else "",
            preview_url=str(raw.get("ThumbnailImageUrl") or ""),
            source_url=source_url,
            source_names=[self.name],
            stats=raw.get("Stats") if isinstance(raw.get("Stats"), dict) else {},
            raw=raw,
        )

