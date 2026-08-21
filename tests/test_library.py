from __future__ import annotations

import unittest

from easy_lora_stack.services.library import LibraryIndex


class LibraryQueryTests(unittest.TestCase):
    def setUp(self):
        self.index = LibraryIndex()
        self.items = [
            {
                "file": "people/alice.safetensors",
                "display_name": "Alice",
                "alias": "Hero",
                "folder": "people",
                "category": "Character",
                "base_model": "SDXL",
                "author": "artist",
                "tags": ["woman"],
                "user_tags": ["favorite cast"],
                "trained_words": ["alice_token"],
                "favorite": True,
                "has_local_metadata": True,
                "modified_ns": 10,
                "last_used_at": "2026-08-20",
            },
            {
                "file": "styles/ink.safetensors",
                "display_name": "Ink",
                "folder": "styles",
                "category": "Style",
                "base_model": "SD1.5",
                "tags": [],
                "user_tags": [],
                "trained_words": ["ink"],
                "favorite": False,
                "has_local_metadata": False,
                "modified_ns": 20,
                "last_used_at": "",
            },
        ]
        self.index.scan = lambda force=False: {  # type: ignore[method-assign]
            "items": [dict(item) for item in self.items],
            "total": 2,
            "facets": self.index._facets(self.items),
            "errors": [],
        }

    def test_searches_alias_and_trigger_words(self):
        self.assertEqual(self.index.query(search="hero")["total"], 1)
        self.assertEqual(self.index.query(search="alice_token")["items"][0]["file"], self.items[0]["file"])

    def test_filters_favorites_missing_metadata_and_folder(self):
        self.assertEqual(self.index.query(favorite=True)["total"], 1)
        self.assertEqual(self.index.query(missing_metadata=True)["items"][0]["file"], self.items[1]["file"])
        self.assertEqual(self.index.query(folder="styles")["total"], 1)


if __name__ == "__main__":
    unittest.main()
