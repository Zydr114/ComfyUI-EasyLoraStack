"""On-demand Civitai lookup with a durable hash-keyed cache."""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from ...models import LoraMetadata
from ..storage import atomic_write_json, get_data_dir, read_json


class CivitaiError(RuntimeError):
    pass


class CivitaiSource:
    name = "civitai"
    api_base = "https://civitai.com/api/v1/model-versions/by-hash/"

    def __init__(self, cache_dir: Path | None = None, timeout: float = 10.0):
        self.cache_dir = cache_dir or (get_data_dir() / "civitai_cache")
        self.timeout = timeout

    def cache_path(self, sha256: str) -> Path:
        safe_hash = "".join(char for char in sha256.upper() if char in "0123456789ABCDEF")
        if len(safe_hash) != 64:
            raise ValueError("A full SHA256 hash is required for Civitai lookup")
        return self.cache_dir / f"{safe_hash}.json"

    def get(self, file_name: str, sha256: str, fetch: bool = False, refresh: bool = False) -> LoraMetadata | None:
        cache_path = self.cache_path(sha256)
        raw = None if refresh else read_json(cache_path)
        if not isinstance(raw, dict) and fetch:
            raw = self._fetch(sha256)
            atomic_write_json(cache_path, raw)
        if not isinstance(raw, dict):
            return None
        return self._normalize(file_name, sha256, raw)

    def _fetch(self, sha256: str) -> dict[str, Any]:
        url = self.api_base + urllib.parse.quote(sha256.upper(), safe="")
        request = urllib.request.Request(
            url,
            headers={"Accept": "application/json", "User-Agent": "ComfyUI-EasyLoraStack/0.1"},
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                raise CivitaiError("Civitai has no model version for this LoRA hash") from exc
            raise CivitaiError(f"Civitai returned HTTP {exc.code}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise CivitaiError(f"Unable to reach Civitai: {exc}") from exc
        try:
            data = json.loads(payload)
        except json.JSONDecodeError as exc:
            raise CivitaiError("Civitai returned invalid JSON") from exc
        if not isinstance(data, dict):
            raise CivitaiError("Civitai returned an unexpected response")
        return data

    def _normalize(self, file_name: str, sha256: str, raw: dict[str, Any]) -> LoraMetadata:
        model = raw.get("model") if isinstance(raw.get("model"), dict) else {}
        images = raw.get("images") if isinstance(raw.get("images"), list) else []
        preview_url = ""
        for image in images:
            if isinstance(image, dict) and image.get("url"):
                preview_url = str(image["url"])
                break
        model_id = raw.get("modelId") or model.get("id")
        version_id = raw.get("id")
        source_url = ""
        if model_id:
            source_url = f"https://civitai.com/models/{model_id}"
            if version_id:
                source_url += f"?modelVersionId={version_id}"
        trained = raw.get("trainedWords") if isinstance(raw.get("trainedWords"), list) else []
        tags = model.get("tags") if isinstance(model.get("tags"), list) else []
        return LoraMetadata(
            file=file_name,
            display_name=str(model.get("name") or raw.get("name") or Path(file_name).stem),
            model_name=str(model.get("name") or ""),
            model_id=int(model_id) if isinstance(model_id, (int, float)) else None,
            version_name=str(raw.get("name") or ""),
            version_id=int(version_id) if isinstance(version_id, (int, float)) else None,
            model_type=str(model.get("type") or "LORA"),
            base_model=str(raw.get("baseModel") or ""),
            description=str(model.get("description") or ""),
            version_description=str(raw.get("description") or ""),
            tags=[str(item) for item in tags if str(item).strip()],
            trained_words=[str(item) for item in trained if str(item).strip()],
            sha256=sha256.upper(),
            preview_url=preview_url,
            source_url=source_url,
            source_names=[self.name],
            stats=raw.get("stats") if isinstance(raw.get("stats"), dict) else {},
            raw=raw,
        )

