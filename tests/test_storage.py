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

    def test_extended_library_fields_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            store = CatalogStore(Path(directory) / "catalog.json")
            store.save(
                "style.safetensors",
                "Soft Light",
                "Style",
                "favorite style",
                tags=["portrait", "lighting"],
                favorite=True,
                default_strength_model=0.8,
                default_strength_clip=0.65,
            )
            entry = store.find("style.safetensors")
            self.assertEqual(entry["tags"], ["lighting", "portrait"])
            self.assertTrue(entry["favorite"])
            self.assertEqual(entry["default_strength_clip"], 0.65)

    def test_path_entry_is_promoted_to_hash_without_duplicate(self):
        with tempfile.TemporaryDirectory() as directory:
            store = CatalogStore(Path(directory) / "catalog.json")
            store.save("style.safetensors", "First", "Style")
            store.save("style.safetensors", "Hashed", "Style", sha256="A" * 64)
            self.assertEqual(store.find("renamed.safetensors", "A" * 64)["alias"], "Hashed")
            self.assertEqual(len(store.list_entries()), 1)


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

    def test_v1_preset_is_read_and_new_records_include_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            store = PresetStore(Path(directory))
            store.directory.mkdir(parents=True, exist_ok=True)
            path = store.path_for("旧预设")
            path.write_text(
                '{"schema_version":1,"name":"旧预设","stack":{"schema_version":1,"items":[]}}',
                encoding="utf-8",
            )
            self.assertEqual(store.load("旧预设")["items"], [])
            store.save(
                "新预设",
                {"schema_version": 1, "items": []},
                description="portrait set",
                tags=["people"],
            )
            record = store.get_record("新预设")
            self.assertEqual(record["schema_version"], 2)
            self.assertEqual(record["description"], "portrait set")
            self.assertEqual(record["tags"], ["people"])
            store.rename("新预设", "重命名")
            self.assertEqual(store.list_names(), ["旧预设", "重命名"])


if __name__ == "__main__":
    unittest.main()
