from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from easy_lora_stack.services.catalog import CatalogStore
from easy_lora_stack.services.presets import PresetStore


class CatalogStoreTests(unittest.TestCase):
    def test_alias_can_be_found_by_hash_after_path_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            store = CatalogStore(Path(directory) / "catalog.json")
            digest = "B" * 64
            store.save("old/name.safetensors", "Portrait", "Style", "note", digest)
            entry = store.find("new/name.safetensors", digest)
            self.assertEqual(entry["alias"], "Portrait")
            self.assertEqual(entry["category"], "Style")
            self.assertTrue(store.clear("new/name.safetensors", digest))
            self.assertEqual(store.find("old/name.safetensors", digest), {})


class PresetStoreTests(unittest.TestCase):
    def test_unicode_name_round_trip_and_overwrite_protection(self):
        with tempfile.TemporaryDirectory() as directory:
            store = PresetStore(Path(directory))
            stack = {
                "schema_version": 1,
                "items": [{"file": "角色/示例.safetensors", "strength": 0.8}],
            }
            store.save("人物组合 一", stack)
            self.assertEqual(store.list_names(), ["人物组合 一"])
            loaded = store.load("人物组合 一")
            self.assertEqual(loaded["items"][0]["strength_model"], 0.8)
            with self.assertRaises(FileExistsError):
                store.save("人物组合 一", stack)
            store.save("人物组合 一", stack, overwrite=True)
            self.assertTrue(store.delete("人物组合 一"))
            self.assertFalse(store.delete("人物组合 一"))


if __name__ == "__main__":
    unittest.main()

