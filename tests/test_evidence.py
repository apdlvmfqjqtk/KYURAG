import json
import tempfile
from pathlib import Path
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

import httpx

from app import create_app


class Evidence(IsolatedAsyncioTestCase):
    def test_repeated_pdf_on_same_page_has_one_set_of_search_units(self):
        from kyurag.catalog import search_units

        item = {
            "name": "1.pdf",
            "digest": "a" * 64,
            "status": "indexed",
            "parts": [
                {"location": "1쪽", "method": "pdf", "text": "첫 번째 내용입니다."}
            ],
        }
        units = list(
            search_units([{"id": "3", "files": [item, {**item, "name": "2.pdf"}]}])
        )
        self.assertEqual(len(units), 2)

    def test_nearby_ocr_deadlines_do_not_get_mixed(self):
        from kyurag.search import extract

        doc = {
            "title": "해외연수 신청",
            "evidence": {"method": "ocr"},
            "content": "신청기간\n2027. 1. 12.(화) ~ 1. 25.(월) 18시\n서류제출 및 보호자 동의\n신청방법\n2027. 1. 12.(화)\n09시~ 2. 1.(월) 18시",
        }
        answer = extract(doc, "해외연수 보호자 동의 기한은?")
        self.assertIn("2. 1.", answer)
        self.assertNotIn("1. 25.", answer)
        self.assertIn("보호자 동의", answer)
        answer = extract(doc, "해외연수 신청 마감 언제?")
        self.assertIn("1. 25.", answer)
        self.assertNotIn("2. 1.", answer)

    def test_keep_short_but_meaningful_file_evidence(self):
        from kyurag.search import extract

        self.assertIn(
            "809호",
            extract(
                {
                    "title": "학생회",
                    "content": "학생회 위치 809호",
                    "evidence": {"method": "pdf"},
                },
                "학생회 위치",
            ),
        )

    async def test_gemini_setting_reload_and_no_key_leak(self):
        import os

        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            app = create_app(provider="gemini", search="keyword")
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://test"
            ) as api:
                data = (await api.get("/health")).json()
                self.assertEqual(data["requested_provider"], "gemini")
                self.assertEqual(data["llm_mode"], "local")
                os.environ["GEMINI_API_KEY"] = "test-only-value"
                data = (await api.get("/health")).json()
                self.assertEqual(data["llm_mode"], "gemini")
                self.assertNotIn("test-only-value", str(data))

    async def test_previews_require_a_real_public_image(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            digest = "1" * 64
            (root / (digest + ".png")).write_bytes(b"image data")
            public = root / "public.json"
            public.write_text(
                json.dumps(
                    {
                        "290738": [
                            {"name": "a.png", "digest": digest, "status": "empty"},
                            {
                                "name": "b.png",
                                "digest": digest,
                                "status": "empty",
                                "local": True,
                            },
                            {"name": "c.png", "digest": "../other", "status": "empty"},
                        ]
                    }
                )
            )
            with (
                patch("kyurag.catalog.MATERIALS", public),
                patch("app.OBJECTS", root, create=True),
            ):
                app = create_app(provider="local", search="keyword")
                async with httpx.AsyncClient(
                    transport=httpx.ASGITransport(app=app), base_url="http://test"
                ) as api:
                    files = (await api.get("/api/documents/290738")).json()["files"]
                    self.assertEqual(
                        (await api.get(files[0]["preview"])).content, b"image data"
                    )
                    for index in (1, 2, -1, 8):
                        self.assertEqual(
                            (
                                await api.get(
                                    "/api/documents/290738/preview/" + str(index)
                                )
                            ).status_code,
                            404,
                        )

    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        public = Path(tmp.name) / "materials.json"
        public.write_text(
            json.dumps(
                {
                    "290738": [
                        {
                            "name": "안내.pdf",
                            "status": "indexed",
                            "parts": [
                                {
                                    "location": "1쪽",
                                    "text": "처음 방문하신 분은 공지사항을 확인하세요.",
                                    "method": "pdf",
                                },
                                {
                                    "location": "2쪽",
                                    "text": "은하수장학 신청은 3월 11일입니다. 지정 제출처는 명곡정보관 508호입니다.",
                                    "method": "ocr",
                                    "confidence": 0.93,
                                },
                            ],
                        },
                        {"name": "미수집.hwp", "status": "manual"},
                    ]
                }
            ),
            encoding="utf-8",
        )
        with patch("kyurag.catalog.MATERIALS", public, create=True):
            cls.transport = httpx.ASGITransport(
                app=create_app(provider="local", search="keyword")
            )

    async def test_page_and_file_are_traceable(self):
        async with httpx.AsyncClient(
            transport=self.transport, base_url="http://test"
        ) as api:
            r = await api.post(
                "/chat", json={"question": "은하수장학 신청 제출처", "scope": "files"}
            )
            self.assertEqual(r.status_code, 200)
            self.assertIn("508호", r.json()["answer"])
            source = r.json()["sources"][0]
            self.assertEqual(source["id"], "290738")
            self.assertEqual(source["evidence"]["name"], "안내.pdf")
            self.assertEqual(source["evidence"]["location"], "2쪽")
            files = (await api.get("/api/documents/290738")).json()["files"]
            self.assertEqual(
                files[0]["parts"][1]["text"],
                "은하수장학 신청은 3월 11일입니다. 지정 제출처는 명곡정보관 508호입니다.",
            )
            self.assertEqual(files[1]["status"], "manual")

    async def test_files_do_not_duplicate_the_notice_or_count_as_new_notices(self):
        async with httpx.AsyncClient(
            transport=self.transport, base_url="http://test"
        ) as api:
            result = (
                await api.post("/chat", json={"question": "은하수장학 신청일"})
            ).json()
            self.assertIn("3월 11일", result["answer"])
            data = (await api.get("/health")).json()
            self.assertEqual(data.get("materials", {}).get("indexed"), 1)
            self.assertEqual(
                data["counts"]["notice"],
                (await api.get("/api/notices")).json()["total"],
            )
