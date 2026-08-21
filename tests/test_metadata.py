from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from easy_lora_stack.services.metadata import format_metadata
from easy_lora_stack.services.metadata_sources.civitai import CivitaiSource
from easy_lora_stack.services.metadata_sources.stability_matrix import StabilityMatrixSource


FIXTURES = Path(__file__).parent / "fixtures"


class StabilityMatrixMetadataTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.lora = self.root / "sample.safetensors"
        self.lora.write_bytes(b"fake")
        shutil.copyfile(FIXTURES / "sample.cm-info.json", self.root / "sample.cm-info.json")
        (self.root / "sample.preview.jpeg").write_bytes(b"preview")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_reads_stability_matrix_pascal_case_fields(self):
        metadata = StabilityMatrixSource().read("sample.safetensors", self.lora)
        self.assertIsNotNone(metadata)
        assert metadata is not None
        self.assertEqual(metadata.display_name, "My Detail Alias")
        self.assertEqual(metadata.model_name, "Sample Detail LoRA")
        self.assertEqual(metadata.base_model, "Anima")
        self.assertEqual(metadata.trained_words, ["sample_detail"])
        self.assertEqual(metadata.sha256, "8510AB3B4B2651E66129129C95B1C4D985396CE8A95E82CCE58C17E81F18A9AF")
        self.assertTrue(metadata.preview_path.endswith("sample.preview.jpeg"))
        self.assertIn("modelVersionId=3128378", metadata.source_url)

    def test_formatter_strips_html(self):
        metadata = StabilityMatrixSource().read("sample.safetensors", self.lora)
        assert metadata is not None
        rendered = format_metadata(metadata)
        self.assertIn("fine details", rendered)
        self.assertNotIn("<b>", rendered)


class CivitaiCacheTests(unittest.TestCase):
    def test_normalizes_cached_response_without_network(self):
        with tempfile.TemporaryDirectory() as directory:
            source = CivitaiSource(Path(directory))
            sha256 = "A" * 64
            source.cache_dir.mkdir(parents=True, exist_ok=True)
            source.cache_path(sha256).write_text(
                json.dumps(
                    {
                        "id": 99,
                        "modelId": 42,
                        "name": "Version One",
                        "baseModel": "SDXL 1.0",
                        "trainedWords": ["trigger"],
                        "model": {"name": "Example", "type": "LORA"},
                        "images": [{"url": "https://example.invalid/image.jpeg"}],
                    }
                ),
                encoding="utf-8",
            )
            metadata = source.get("example.safetensors", sha256)
            self.assertIsNotNone(metadata)
            assert metadata is not None
            self.assertEqual(metadata.model_id, 42)
            self.assertEqual(metadata.version_id, 99)
            self.assertEqual(metadata.trained_words, ["trigger"])


if __name__ == "__main__":
    unittest.main()
