from __future__ import annotations

import unittest

from easy_lora_stack.services.composition import compose_stack, merge_stacks


class CompositionTests(unittest.TestCase):
    def setUp(self):
        self.first = {
            "schema_version": 1,
            "items": [
                {"file": "a.safetensors", "strength_model": 0.5, "strength_clip": 0.4}
            ],
        }
        self.second = {
            "schema_version": 1,
            "items": [
                {"file": "a.safetensors", "strength_model": 0.2, "strength_clip": 0.1},
                {"file": "b.safetensors", "strength_model": 1.0, "strength_clip": 1.0},
            ],
        }

    def test_dynamic_stack_appends_previous_stack(self):
        result = compose_stack(self.first, self.second)
        self.assertEqual([item["file"] for item in result["items"]], ["a.safetensors", "a.safetensors", "b.safetensors"])

    def test_merge_duplicate_policies(self):
        stacks = {"stack_0": self.first, "stack_1": self.second}
        self.assertEqual(len(merge_stacks(stacks, "Keep all")["items"]), 3)
        self.assertEqual(len(merge_stacks(stacks, "Keep first")["items"]), 2)
        self.assertEqual(merge_stacks(stacks, "Keep last")["items"][0]["strength_model"], 0.2)
        summed = merge_stacks(stacks, "Sum weights")
        self.assertAlmostEqual(summed["items"][0]["strength_model"], 0.7)
        self.assertAlmostEqual(summed["items"][0]["strength_clip"], 0.5)


if __name__ == "__main__":
    unittest.main()
