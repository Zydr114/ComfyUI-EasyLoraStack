"""HTTP API for the EasyLoraStack WebUI library and native remote combos."""

from __future__ import annotations

import asyncio
from typing import Any

from aiohttp import web

from .services.catalog import CatalogStore
from .services.library import LIBRARY
from .services.lora_files import find_preview, resolve_lora_path
from .services.metadata import (
    MODE_AUTO,
    MODE_CIVITAI,
    MODE_LOCAL,
    MetadataService,
    format_metadata,
)
from .services.presets import NO_PRESETS, PresetStore


_REGISTERED = False


def _boolean(value: Any) -> bool:
    return str(value).casefold() in {"1", "true", "yes", "on"}


async def _json_body(request) -> dict[str, Any]:
    try:
        payload = await request.json()
    except Exception as exc:
        raise web.HTTPBadRequest(text="Request body must be valid JSON") from exc
    if not isinstance(payload, dict):
        raise web.HTTPBadRequest(text="Request body must be a JSON object")
    return payload


def register_routes() -> None:
    global _REGISTERED
    if _REGISTERED:
        return
    from server import PromptServer  # type: ignore

    prompt_server = PromptServer.instance
    routes = prompt_server.routes

    def notify(event: str, payload: dict[str, Any]) -> None:
        prompt_server.send_sync(event, payload)

    @routes.get("/easy_lora_stack/presets")
    async def preset_names(_request):
        """Compatibility endpoint used by V3 RemoteOptions."""

        return web.json_response(PresetStore().list_names() or [NO_PRESETS])

    @routes.get("/easy_lora_stack/preset_records")
    async def preset_records(_request):
        return web.json_response({"items": PresetStore().list_records()})

    @routes.get("/easy_lora_stack/preset")
    async def preset_get(request):
        try:
            return web.json_response(PresetStore().get_record(request.query.get("name", "")))
        except (ValueError, FileNotFoundError) as exc:
            return web.json_response({"error": str(exc)}, status=404)

    @routes.post("/easy_lora_stack/preset/save")
    async def preset_save(request):
        payload = await _json_body(request)
        try:
            path = await asyncio.to_thread(
                PresetStore().save,
                str(payload.get("name") or ""),
                payload.get("stack"),
                bool(payload.get("overwrite", False)),
                str(payload.get("description") or ""),
                list(payload.get("tags") or []),
            )
            record = PresetStore().get_record(str(payload.get("name") or ""))
            notify("easy_lora_stack.presets_changed", {"action": "save", "record": record})
            return web.json_response({"ok": True, "path": str(path), "record": record})
        except (TypeError, ValueError, FileExistsError) as exc:
            return web.json_response({"error": str(exc)}, status=409)

    @routes.post("/easy_lora_stack/preset/rename")
    async def preset_rename(request):
        payload = await _json_body(request)
        try:
            path = await asyncio.to_thread(
                PresetStore().rename,
                str(payload.get("old_name") or ""),
                str(payload.get("new_name") or ""),
                bool(payload.get("overwrite", False)),
            )
            notify(
                "easy_lora_stack.presets_changed",
                {
                    "action": "rename",
                    "old_name": str(payload.get("old_name") or ""),
                    "new_name": str(payload.get("new_name") or ""),
                },
            )
            return web.json_response({"ok": True, "path": str(path)})
        except FileNotFoundError as exc:
            return web.json_response({"error": str(exc)}, status=404)
        except (ValueError, FileExistsError) as exc:
            return web.json_response({"error": str(exc)}, status=409)

    @routes.post("/easy_lora_stack/preset/delete")
    async def preset_delete(request):
        payload = await _json_body(request)
        name = str(payload.get("name") or "")
        try:
            deleted = await asyncio.to_thread(PresetStore().delete, name)
        except ValueError as exc:
            return web.json_response({"error": str(exc)}, status=400)
        if not deleted:
            return web.json_response({"error": f"Preset not found: {name}"}, status=404)
        notify("easy_lora_stack.presets_changed", {"action": "delete", "name": name})
        return web.json_response({"ok": True})

    @routes.get("/easy_lora_stack/library")
    async def library(request):
        try:
            payload = await asyncio.to_thread(
                LIBRARY.query,
                search=request.query.get("search", ""),
                folder=request.query.get("folder", ""),
                category=request.query.get("category", ""),
                base_model=request.query.get("base_model", ""),
                tag=request.query.get("tag", ""),
                favorite=_boolean(request.query.get("favorite", "0")),
                missing_metadata=_boolean(request.query.get("missing_metadata", "0")),
                sort=request.query.get("sort", "name"),
                offset=int(request.query.get("offset", "0")),
                limit=int(request.query.get("limit", "500")),
            )
            return web.json_response(payload)
        except (TypeError, ValueError) as exc:
            return web.json_response({"error": str(exc)}, status=400)

    @routes.post("/easy_lora_stack/library/rescan")
    async def library_rescan(_request):
        payload = await asyncio.to_thread(LIBRARY.scan, True)
        notify("easy_lora_stack.library_changed", {"action": "rescan", "total": payload["total"]})
        return web.json_response(payload)

    @routes.get("/easy_lora_stack/library/item")
    async def library_item(request):
        file_name = request.query.get("file", "")
        try:
            item = await asyncio.to_thread(LIBRARY.get, file_name)
            return web.json_response(item)
        except (ValueError, FileNotFoundError) as exc:
            return web.json_response({"error": str(exc)}, status=404)

    @routes.patch("/easy_lora_stack/library/item")
    async def library_item_update(request):
        payload = await _json_body(request)
        file_name = str(payload.get("file") or "")
        try:
            current = await asyncio.to_thread(LIBRARY.get, file_name)
            entry = await asyncio.to_thread(
                CatalogStore().save,
                file_name,
                str(payload.get("alias", current.get("alias") or "")),
                str(payload.get("category", current.get("category") or "")),
                str(payload.get("notes", current.get("notes") or "")),
                str(current.get("sha256") or ""),
                tags=list(payload.get("user_tags", current.get("user_tags") or [])),
                favorite=bool(payload.get("favorite", current.get("favorite", False))),
                default_strength_model=float(
                    payload.get(
                        "default_strength_model", current.get("default_strength_model", 1.0)
                    )
                ),
                default_strength_clip=float(
                    payload.get(
                        "default_strength_clip", current.get("default_strength_clip", 1.0)
                    )
                ),
            )
            LIBRARY.invalidate()
            item = await asyncio.to_thread(LIBRARY.get, file_name)
            notify("easy_lora_stack.library_changed", {"action": "update", "file": file_name})
            return web.json_response({"ok": True, "entry": entry, "item": item})
        except (TypeError, ValueError, FileNotFoundError) as exc:
            return web.json_response({"error": str(exc)}, status=400)

    @routes.post("/easy_lora_stack/library/used")
    async def library_used(request):
        payload = await _json_body(request)
        files = payload.get("files") or []
        if not isinstance(files, list):
            return web.json_response({"error": "files must be a list"}, status=400)
        for file_name in files[:500]:
            try:
                current = LIBRARY.get(str(file_name))
                CatalogStore().touch_recent(str(file_name), str(current.get("sha256") or ""))
            except (ValueError, FileNotFoundError):
                continue
        LIBRARY.invalidate()
        return web.json_response({"ok": True})

    @routes.post("/easy_lora_stack/library/civitai")
    async def library_civitai(request):
        payload = await _json_body(request)
        file_name = str(payload.get("file") or "")
        refresh = bool(payload.get("refresh", False))
        try:
            info = await asyncio.to_thread(
                MetadataService().get, file_name, MODE_CIVITAI, refresh
            )
            LIBRARY.invalidate()
            notify("easy_lora_stack.library_changed", {"action": "metadata", "file": file_name})
            return web.json_response(info.to_dict())
        except (ValueError, FileNotFoundError) as exc:
            return web.json_response({"error": str(exc)}, status=400)
        except Exception as exc:
            return web.json_response({"error": str(exc)}, status=502)

    @routes.get("/easy_lora_stack/metadata")
    async def metadata(request):
        file_name = request.query.get("file", "")
        mode_value = request.query.get("mode", "auto").casefold()
        mode = {"local": MODE_LOCAL, "civitai": MODE_CIVITAI}.get(mode_value, MODE_AUTO)
        refresh = _boolean(request.query.get("refresh", "0"))
        try:
            info = await asyncio.to_thread(MetadataService().get, file_name, mode, refresh)
            payload = info.to_dict()
            payload["formatted"] = format_metadata(info)
            payload["has_local_preview"] = bool(info.preview_path)
            return web.json_response(payload)
        except (ValueError, FileNotFoundError) as exc:
            return web.json_response({"error": str(exc)}, status=400)
        except Exception as exc:
            return web.json_response({"error": str(exc)}, status=502)

    @routes.get("/easy_lora_stack/preview")
    async def preview(request):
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
