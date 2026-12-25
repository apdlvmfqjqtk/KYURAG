import gzip
import json
import tempfile
from pathlib import Path
from unittest import TestCase


class Pages(TestCase):
    def test_official_snapshot_only_and_project_paths(self):
        from kyurag.pages import build

        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            build(site)
            html = (site / "index.html").read_text(encoding="utf-8")
            self.assertNotIn('"/static/', html)
            self.assertIn("data-pages", html)
            self.assertTrue((site / "static/worker.js").exists())
            files = [str(f.relative_to(site)) for f in site.rglob("*")]
            self.assertFalse(
                any(
                    any(
                        forbidden in f
                        for forbidden in (".env", "local-materials", "e5.sqlite")
                    )
                    for f in files
                )
            )
            raw = json.loads(gzip.decompress((site / "records.bin").read_bytes()))
            self.assertGreaterEqual(len(raw["docs"]), 2004)
            for doc in raw["docs"]:
                self.assertTrue(doc["url"].startswith("https://www.konyang.ac.kr/"))
                self.assertFalse(any(f.get("local") for f in doc["files"]))
            self.assertEqual(
                len(raw["units"]) * 64, (site / "similarity.bin").stat().st_size
            )
            meta = json.loads((site / "start.json").read_text(encoding="utf8"))
            self.assertEqual(len(meta["latest"]), 5)
            self.assertNotIn("content", meta["latest"][0])
