from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class LaunchWrapperTests(unittest.TestCase):
    def read(self, relative_path: str) -> str:
        return (PROJECT_ROOT / relative_path).read_text(encoding="utf-8")

    def test_clean_test_interpreter_runs_numpy_without_activation(self) -> None:
        result = subprocess.run(
            [sys.executable, "-c", "import numpy; print(numpy.__version__)"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.strip())

    def test_public_entry_points_resolve_project_root_from_source_location(self) -> None:
        for relative_path in (
            "scripts/generate.py",
            "scripts/app.py",
            "scripts/make_session_singlepass.py",
            "scripts/render_full.py",
            "scripts/watch_inputs.py",
        ):
            source = self.read(relative_path)
            self.assertIn("Path(__file__).resolve()", source)
            self.assertIn("PROJECT_ROOT", source)
            if relative_path != "scripts/watch_inputs.py":
                self.assertIn('PROJECT_ROOT / "src"', source)

    def test_file_watcher_uses_the_launching_interpreter(self) -> None:
        source = self.read("scripts/watch_inputs.py")
        self.assertIn("PYTHON_EXECUTABLE = Path(sys.executable)", source)
        self.assertNotIn("engines/XTTSv2/.venv", source)
        self.assertIn("watchdog", self.read("requirements-xtts.txt"))

    def test_local_experiments_are_not_release_entry_points(self) -> None:
        ignore = self.read(".gitignore")
        for relative_path in (
            "/scripts/make_session_xtts.py",
            "/scripts/make_session_xtts_pure.py",
            "/scripts/make_session_xtts_pure2.py",
            "/scripts/test_refs_xtts.py",
            "/engines/",
        ):
            self.assertIn(relative_path, ignore)


if __name__ == "__main__":
    unittest.main()
