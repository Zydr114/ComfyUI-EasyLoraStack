"""Pure stack composition helpers shared by nodes and tests."""

from __future__ import annotations

from ..models import normalize_stack, stack_from_json


DUPLICATE_POLICIES = ["Keep all", "Keep first", "Keep last", "Sum weights"]


def compose_stack(previous, stack_json) -> dict:
    result = normalize_stack(previous)
    result["items"].extend(stack_from_json(stack_json)["items"])
    return result


def merge_stacks(stacks, policy: str) -> dict:
    items = []
    for stack in (stacks or {}).values():
        if stack is not None:
            items.extend(normalize_stack(stack)["items"])
    if policy == "Keep all":
        return {"schema_version": 1, "items": items}

    result = []
    positions: dict[str, int] = {}
    for item in items:
        key = str(item["file"]).replace("\\", "/").casefold()
        if key not in positions:
            positions[key] = len(result)
            result.append(dict(item))
            continue
        index = positions[key]
        if policy == "Keep last":
            result[index] = dict(item)
        elif policy == "Sum weights":
            result[index]["strength_model"] += item["strength_model"]
            result[index]["strength_clip"] += item["strength_clip"]
            result[index]["enabled"] = result[index]["enabled"] or item["enabled"]
    return {"schema_version": 1, "items": result}
