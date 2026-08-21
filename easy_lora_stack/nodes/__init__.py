"""Node exports for the V3 ComfyUI extension."""

from .apply import EasyLoraApply
from .metadata import EasyLoraCatalogEdit, EasyLoraInfo
from .presets import EasyLoraPresetDelete, EasyLoraPresetLoad, EasyLoraPresetSave
from .stack import EasyLoraStack


NODE_CLASSES = [
    EasyLoraStack,
    EasyLoraApply,
    EasyLoraPresetSave,
    EasyLoraPresetLoad,
    EasyLoraPresetDelete,
    EasyLoraInfo,
    EasyLoraCatalogEdit,
]

__all__ = ["NODE_CLASSES"]

