"""Node exports for the V3 ComfyUI extension."""

from .apply import EasyLoraApply
from .composition import EasyLoraMergeStacks, EasyLoraPresetReference
from .dynamic import EasyLoraDynamicLoader, EasyLoraDynamicStack
from .metadata import EasyLoraCatalogEdit, EasyLoraInfo
from .presets import EasyLoraPresetDelete, EasyLoraPresetLoad, EasyLoraPresetSave
from .stack import EasyLoraStack


NODE_CLASSES = [
    EasyLoraDynamicStack,
    EasyLoraDynamicLoader,
    EasyLoraStack,
    EasyLoraApply,
    EasyLoraPresetReference,
    EasyLoraMergeStacks,
    EasyLoraPresetSave,
    EasyLoraPresetLoad,
    EasyLoraPresetDelete,
    EasyLoraInfo,
    EasyLoraCatalogEdit,
]

__all__ = ["NODE_CLASSES"]
