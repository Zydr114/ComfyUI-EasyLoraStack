"""ComfyUI entry point for EasyLoraStack."""

from typing_extensions import override

from comfy_api.latest import ComfyExtension, io

from .easy_lora_stack.nodes import NODE_CLASSES
from .easy_lora_stack.routes import register_routes


WEB_DIRECTORY = "./js"


class EasyLoraStackExtension(ComfyExtension):
    @override
    async def on_load(self):
        register_routes()

    @override
    async def get_node_list(self) -> list[type[io.ComfyNode]]:
        return NODE_CLASSES


async def comfy_entrypoint() -> EasyLoraStackExtension:
    return EasyLoraStackExtension()


__all__ = ["WEB_DIRECTORY", "comfy_entrypoint"]

