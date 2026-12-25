from unittest import TestCase


class TestAudit(TestCase):
    def test_unknown_and_unavailable_not_counted_as_indexed(self):
        from kyurag.audit import inventory, safe

        files = [
            {"name": "신청서.hwp", "status": "manual"},
            {
                "name": "이미지.jpg",
                "status": "indexed",
                "digest": "abc",
                "parts": [{"method": "ocr"}],
            },
            {
                "name": "이미지2.jpg",
                "status": "indexed",
                "digest": "abc",
                "parts": [{"method": "ocr"}],
            },
            {"name": "등록안내.pdf", "status": "error", "reason": "size_limit"},
        ]
        rows, stats = inventory(
            [
                {
                    "id": "1",
                    "title": "정보",
                    "url": "https://www.konyang.ac.kr/",
                    "files": files,
                }
            ]
        )
        self.assertEqual(len(rows), 4)
        self.assertEqual(stats["unique"], 1)
        self.assertEqual(stats["indexed"], 2)
        self.assertEqual(stats["unavailable"], 2)
        self.assertTrue(safe("=10+10").startswith("'"))
