from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from voice_app.paths import (
    INPUTS_DIR,
    PROJECT_ROOT,
    ensure_output_dir,
    require_file,
    resolve_path,
    unique_output_path,
)


class PathAndValidationTests(unittest.TestCase):
    def test_project_root_is_derived_from_source_location(self) -> None:
        self.assertEqual(PROJECT_ROOT, Path(__file__).resolve().parents[1])
        self.assertEqual(resolve_path("inputs/demo_hi.txt"), INPUTS_DIR / "demo_hi.txt")

    def test_absolute_paths_are_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "sample.txt"
            path.write_text("sample", encoding="utf-8")
            self.assertEqual(resolve_path(path), path.resolve())

    def test_require_file_accepts_existing_supported_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "script.txt"
            path.write_text("sample", encoding="utf-8")
            resolved = require_file(path, label="script", suffixes={".txt"})
            self.assertEqual(resolved, path.resolve())

    def test_require_file_rejects_missing_file(self) -> None:
        with self.assertRaises(FileNotFoundError):
            require_file("inputs/does-not-exist.txt", label="script", suffixes={".txt"})

    def test_require_file_rejects_unexpected_suffix(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "sample.wav"
            path.write_bytes(b"not audio")
            with self.assertRaises(ValueError):
                require_file(path, label="script", suffixes={".txt"})

    def test_output_directory_is_project_relative(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = ensure_output_dir(Path(temp_dir) / "outputs")
            self.assertTrue(output_dir.is_dir())

    def test_output_paths_are_unique_and_sanitized(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            first = unique_output_path(output_dir, "session/one", ".wav")
            second = unique_output_path(output_dir, "session/one", ".wav")
            self.assertNotEqual(first, second)
            self.assertEqual(first.parent, output_dir)
            self.assertNotIn("/", first.stem)


if __name__ == "__main__":
    unittest.main()
