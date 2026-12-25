import subprocess
import sys
from pathlib import Path
from unittest import TestCase


class Launcher(TestCase):
    def test_batch_entrypoint_checks_the_local_dataset(self):
        root = Path(__file__).resolve().parents[1]
        result = subprocess.run(
            [sys.executable, "-X", "utf8", str(root / "run.py"), "--check"],
            check=False,
            cwd=root.parent,
            encoding="utf-8",
            capture_output=True,
            timeout=45,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("KYURAG", result.stdout)
        self.assertIn("2026", result.stdout)
