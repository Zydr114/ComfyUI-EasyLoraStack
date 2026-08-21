from __future__ import annotations

import unittest

from easy_lora_stack.models import empty_stack, normalize_stack, stack_from_json, stack_summary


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

    def test_json_and_summary_support_separate_weights(self):
        stack = stack_from_json(
            '{"schema_version":1,"items":[{"file":"a.safetensors",'
            '"strength_model":0.7,"strength_clip":0.4}]}'
        )
        self.assertEqual(stack["items"][0]["strength_clip"], 0.4)
        self.assertIn("M 0.7 / C 0.4", stack_summary(stack))


if __name__ == "__main__":
    unittest.main()
