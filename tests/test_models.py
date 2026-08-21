from __future__ import annotations

import unittest

from easy_lora_stack.models import empty_stack, normalize_stack


class StackModelTests(unittest.TestCase):
    def test_empty_stack_is_versioned(self):
        self.assertEqual(empty_stack(), {"schema_version": 1, "items": []})

    def test_normalize_stack_supports_legacy_single_strength(self):
        stack = normalize_stack(
            {
                "schema_version": 1,
                "items": [
                    {"file": "styles/example.safetensors", "strength": 0.75},
                    {"file": "None", "strength": 1.0},
                ],
            }
        )
        self.assertEqual(len(stack["items"]), 1)
        self.assertEqual(stack["items"][0]["strength_model"], 0.75)
        self.assertEqual(stack["items"][0]["strength_clip"], 0.75)

    def test_invalid_items_are_rejected(self):
        with self.assertRaises(TypeError):
            normalize_stack({"schema_version": 1, "items": "not-a-list"})


if __name__ == "__main__":
    unittest.main()

