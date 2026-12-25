import importlib.util
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from kyurag import ingest


@unittest.skipUnless(importlib.util.find_spec("defusedxml"), "한글 처리 패키지 필요")
class Ingest(unittest.TestCase):
    def test_shipped_public_data_survives_offline_indexing(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            public = root / "materials.json"
            original = {
                "290738": [
                    {"name": "원서.hwpx", "status": "manual"},
                    {
                        "name": "poster.png",
                        "status": "indexed",
                        "parts": [
                            {"text": "포스터", "location": "1쪽", "method": "ocr"}
                        ],
                    },
                ]
            }
            public.write_text(json.dumps(original))
            local = root / "input"
            local.mkdir()
            with ZipFile(local / "원서.hwpx", "w") as z:
                z.writestr(
                    "Contents/section0.xml", "<sec><p><t>로컬 데이터 포함</t></p></sec>"
                )
            data = ingest.index(root / "media", local, {"290738"}, public=public)
            self.assertEqual(data["290738"][0]["parts"][0]["text"], "로컬 데이터 포함")
            self.assertTrue(data["290738"][0]["local"])
            self.assertEqual(data["290738"][1]["name"], "poster.png")
            self.assertEqual(json.loads(public.read_text()), original)

    def test_ambiguous_flat_filename_not_guessed(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            public = root / "materials.json"
            public.write_text(
                json.dumps(
                    {
                        str(i): [{"name": "지원서.hwp", "status": "manual"}]
                        for i in (1, 2)
                    }
                )
            )
            local = root / "input"
            local.mkdir()
            (local / "지원서.hwp").write_bytes(b"invalid")
            data = ingest.index(root / "media", local, {"1", "2"}, public=public)
            self.assertTrue(
                all(item[0]["status"] == "manual" for item in data.values())
            )

    def test_local_hwpx_linked_to_notice_replaces_previous_copy(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "input/290738/안내.hwpx"
            path.parent.mkdir(parents=True)
            for word in ["수강정정", "수강변경"]:
                with ZipFile(path, "w") as z:
                    z.writestr(
                        "Contents/section0.xml", f"<sec><p><t>{word} 신청</t></p></sec>"
                    )
                result = ingest.index(root / "media", root / "input", {"290738"})
                self.assertIn("290738", result)
                (record,) = result["290738"]
                self.assertEqual(record["name"], "안내.hwpx")
                self.assertEqual(record["parts"][0]["text"], word + " 신청")
                self.assertNotIn(str(root), json.dumps(result, ensure_ascii=False))

    def test_bad_file_does_not_hide_missing_and_blocked(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "posts").mkdir()
            (root / "posts/123.json").write_text(
                json.dumps(
                    {
                        "id": "123",
                        "status": "ok",
                        "files": [
                            {"status": "manual", "name": "A.pdf"},
                            {"status": "restricted", "name": "B.hwp"},
                        ],
                    }
                )
            )
            (root / "input/123").mkdir(parents=True)
            (root / "input/123/A.pdf").write_bytes(b"not a pdf")
            result = ingest.index(root, root / "input", {"123"})
            self.assertIn("123", result)
            self.assertEqual(
                {f["name"]: f["status"] for f in result["123"]},
                {"A.pdf": "error", "B.hwp": "restricted"},
            )
