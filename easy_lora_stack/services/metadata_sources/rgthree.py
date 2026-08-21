"""Best-effort reader for rgthree local info files already present beside LoRAs."""

from __future__ import annotations

from pathlib import Path

from ...models import LoraMetadata
from ..lora_files import find_preview, rgthree_sidecar
from ..storage import read_json


class RgthreeSource:
    name = "rgthree"

    def read(self, file_name: str, lora_path: Path) -> LoraMetadata | None:
        raw = read_json(rgthree_sidecar(lora_path))
        if not isinstance(raw, dict):
            return None
        links = raw.get("links") if isinstance(raw.get("links"), list) else []
        source_url = next((str(link) for link in links if str(link).startswith("http")), "")
        trained = raw.get("trainedWords") if isinstance(raw.get("trainedWords"), list) else []
        words: list[str] = []
        for item in trained:
            if isinstance(item, dict) and item.get("word"):
                words.append(str(item["word"]))
            elif isinstance(item, str):
                words.append(item)
        preview = find_preview(lora_path)
        return LoraMetadata(
            file=file_name,
            path=str(lora_path),
            display_name=str(raw.get("displayName") or raw.get("name") or lora_path.stem),
            model_name=str(raw.get("name") or ""),
            model_type=str(raw.get("type") or ""),
            base_model=str(raw.get("baseModel") or ""),
            trained_words=words,
            sha256=str(raw.get("sha256") or "").upper(),
            preview_path=str(preview) if preview else "",
            source_url=source_url,
            source_names=[self.name],
            raw=raw,
        )

