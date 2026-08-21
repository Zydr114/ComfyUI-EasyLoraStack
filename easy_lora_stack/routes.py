"""Small HTTP surface used by native remote combos and the optional info dialog."""

from __future__ import annotations

import asyncio

from aiohttp import web

from .services.lora_files import resolve_lora_path
from .services.metadata import (
    MODE_AUTO,
    MODE_CIVITAI,
    MODE_LOCAL,
    MetadataService,
    format_metadata,
)
from .services.presets import NO_PRESETS, PresetStore


_REGISTERED = False


def register_routes() -> None:
    global _REGISTERED
    if _REGISTERED:
        return
    from server import PromptServer  # type: ignore

    routes = PromptServer.instance.routes

    @routes.get("/easy_lora_stack/presets")
    async def presets(_request):
        return web.json_response(PresetStore().list_names() or [NO_PRESETS])

    @routes.get("/easy_lora_stack/metadata")
    async def metadata(request):
        file_name = request.query.get("file", "")
        mode_value = request.query.get("mode", "auto").casefold()
        mode = {"local": MODE_LOCAL, "civitai": MODE_CIVITAI}.get(mode_value, MODE_AUTO)
        refresh = request.query.get("refresh", "0") in {"1", "true", "yes"}
        try:
            info = await asyncio.to_thread(MetadataService().get, file_name, mode, refresh)
            payload = info.to_dict()
            payload["formatted"] = format_metadata(info)
            payload["has_local_preview"] = bool(info.preview_path)
            return web.json_response(payload)
        except (ValueError, FileNotFoundError) as exc:
            return web.json_response({"error": str(exc)}, status=400)
        except Exception as exc:  # Civitai/network errors become a readable response.
            return web.json_response({"error": str(exc)}, status=502)

    @routes.get("/easy_lora_stack/preview")
    async def preview(request):
        from .services.lora_files import find_preview

        file_name = request.query.get("file", "")
        try:
            path = resolve_lora_path(file_name)
            image = find_preview(path)
            if image is None:
                raise FileNotFoundError("No local preview image is available")
            return web.FileResponse(image)
        except (ValueError, FileNotFoundError) as exc:
            return web.json_response({"error": str(exc)}, status=404)

    _REGISTERED = True

