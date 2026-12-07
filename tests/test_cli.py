"""Verify publishing check scheduling through the executable zipapp."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipapp

ROOT = Path(__file__).resolve().parents[1]


class PackageTest(unittest.TestCase):
    """Check execution and graph rejection through the command line."""

    def check_package(self, package):
        """Install the CLI and check a package from an unrelated directory."""
        with tempfile.TemporaryDirectory() as directory:
            app = Path(directory) / "check"
            zipapp.create_archive(ROOT / "src", app, interpreter=sys.executable)
            input_path = Path(directory) / "package.json"
            input_path.write_text(json.dumps(package), encoding="utf-8")
            return subprocess.run([app, "check", input_path], cwd=directory, text=True,
                                  capture_output=True, timeout=5)

    def test_ready_and_failed_packages(self):
        """Keep the independent cover check visible after conversion fails."""
        package = json.loads((ROOT / "examples/package.json").read_text())
        passed = self.check_package(package)
        self.assertEqual(passed.returncode, 0, passed.stderr)
        self.assertEqual([entry["status"] for entry in json.loads(passed.stdout).values()],
                         ["passed", "passed", "passed"])
        package["artifacts"]["layout"] = []
        failed = self.check_package(package)
        self.assertEqual(failed.returncode, 1)
        self.assertEqual(json.loads(failed.stdout)["page quality"]["status"], "blocked")
        self.assertEqual(json.loads(failed.stdout)["cover license"]["status"], "passed")

    def test_cycle_and_missing_input(self):
        """Reject an invalid graph before any check outcome is emitted."""
        package = json.loads((ROOT / "examples/package.json").read_text())
        package["checks"][1]["inputs"] = ["converted"]
        cycle = self.check_package(package)
        self.assertEqual((cycle.returncode, cycle.stdout), (2, ""))
        self.assertIn("cycle", cycle.stderr)
        package["checks"][1]["inputs"] = ["missing"]
        missing = self.check_package(package)
        self.assertEqual((missing.returncode, missing.stdout), (2, ""))
        self.assertIn("no producer", missing.stderr)
