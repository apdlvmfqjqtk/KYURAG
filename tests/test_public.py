import gzip
import json
import tempfile
from pathlib import Path
from unittest import TestCase


class PublicData(TestCase):
    def test_remove_contacts_secrets_but_keep_dates_and_school_links(self):
        from kyurag.publish import redact

        text = "수시 모집 2027. 2. 3일 010-1234-5678 010 1111 2222 900120-1234567 name@sample.net"
        clean = redact(text)
        for word in ("1234", "1111", "900120", "sample.net"):
            self.assertNotIn(word, clean)
        self.assertIn("2027. 2. 3일", clean)
        self.assertNotIn("testing", redact("인증코드_testing"))
        self.assertNotIn(
            "secret", redact("신청 https://example.org/register?token=secret")
        )
        self.assertEqual(redact("대표번호 041-730-1234"), "대표번호 041-730-1234")

    def test_archive_used_only_when_raw_missing(self):
        from kyurag.catalog import load_data

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "data.json"
            path.with_suffix(".json.gz").write_bytes(gzip.compress(b'["clean"]'))
            self.assertEqual(load_data(path), ["clean"])
            path.write_text(json.dumps(["raw"]))
            self.assertEqual(load_data(path), ["raw"])

    def test_excludes_private_files(self):
        from kyurag.publish import sanitize

        rec = {
            "12": [
                {
                    "name": "office.hwpx",
                    "local": True,
                    "status": "indexed",
                    "parts": [{"text": "private"}],
                },
                {
                    "name": "poster.pdf",
                    "status": "indexed",
                    "parts": [{"text": "원문"}],
                },
            ]
        }
        data = sanitize("materials.json", rec)
        self.assertEqual([r["name"] for r in data["12"]], ["poster.pdf"])
        self.assertEqual(len(rec["12"]), 2)
