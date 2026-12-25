import importlib.util
import os
import struct
import tempfile
import unittest
import zipfile
from pathlib import Path

from kyurag import extractors


@unittest.skipUnless(importlib.util.find_spec("pypdfium2"), "첨부파일 패키지 필요")
class Documents(unittest.TestCase):
    def test_image_content_takes_precedence_over_extension(self):
        from unittest.mock import patch

        from PIL import Image

        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "wrong.png"
            Image.new("RGB", (410, 600), "white").save(p, format="JPEG")
            with patch.object(
                extractors, "recognize", side_effect=lambda im, label: iter([im.size])
            ):
                self.assertEqual(list(extractors.image_parts(p, "본문")), [(410, 600)])

    def test_qr_only_image_does_not_follow_links(self):
        from types import SimpleNamespace
        from unittest.mock import patch

        import cv2
        from PIL import Image

        url = "https://www.konyang.ac.kr/kor.do"
        raw = cv2.QRCodeEncoder_create().encode(url)
        im = Image.fromarray(raw).resize((400, 400), Image.Resampling.NEAREST)
        with patch.object(
            extractors,
            "recognizer",
            return_value=lambda *args, **kwargs: SimpleNamespace(txts=[]),
        ):
            (result,) = extractors.recognize(im, "원본")
        self.assertEqual(result["method"], "qr")
        self.assertIn(url, result["text"])

    def test_qr_rejects_private_or_active_data(self):
        for data in [
            "javascript:bad",
            "WIFI:S:test",
            "https://user:pass@example.com/x",
            "https://example.com/a?key=test",
        ]:
            self.assertFalse(extractors.public_qr(data))

    def test_large_webp_uses_resized_source(self):
        from unittest.mock import patch

        from PIL import Image

        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "web.webp"
            Image.new("RGB", (3000, 3000), "white").save(p)
            with (
                patch.object(extractors, "MAX_PIXELS", 8_000_000),
                patch.object(
                    extractors,
                    "recognize",
                    side_effect=lambda im, label: iter([im.size]),
                ),
            ):
                width, height = next(extractors.image_parts(p, "이미지"))
                self.assertLess(width * height, 8_000_000)

    def test_long_small_animation_reads_distinct_frames(self):
        from unittest.mock import patch

        from PIL import Image

        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "notice.gif"
            frames = [
                Image.new("RGB", (40, 40), color) for color in ("white", "black")
            ] * 40
            frames[0].save(p, save_all=True, append_images=frames[1:])
            with patch.object(
                extractors, "recognize", side_effect=lambda im, label: iter([label])
            ):
                self.assertEqual(len(list(extractors.image_parts(p, "움짤"))), 2)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_hwpx_section_order_table_and_unicode(self):
        p = self.root / "학사 공지.hwpx"
        with zipfile.ZipFile(p, "w") as archive:
            for i in (10, 2):
                content = f'<hp:sec xmlns:hp="urn:han"><hp:tbl><hp:tc><hp:p><hp:run><hp:t>이월 {i}학점</hp:t></hp:run></hp:p></hp:tc></hp:tbl></hp:sec>'
                archive.writestr(f"Contents/section{i}.xml", content.encode())
            archive.writestr("Preview/PrvText.txt", "폐기된 일정")
        parts = extractors.extract_file(p)
        self.assertEqual([s["text"] for s in parts], ["이월 2학점", "이월 10학점"])

    def test_hwp_text_records_extended_size_and_controls(self):
        raw = (
            "복학".encode("utf-16le")
            + b"\x09\x00"
            + b"\x00" * 14
            + "신청".encode("utf-16le")
        )
        section = (
            struct.pack("<I", 66 | (2 << 20))
            + b"xx"
            + struct.pack("<II", 67 | (4095 << 20), len(raw))
            + raw
        )
        self.assertEqual(extractors.hwp_text(section), "복학 신청")
        with self.assertRaises(ValueError):
            extractors.hwp_text(section[:-2])

    def test_no_content_is_not_success(self):
        p = self.root / "empty.hwpx"
        with zipfile.ZipFile(p, "w") as z:
            z.writestr("Preview/PrvText.txt", "가짜")
        with self.assertRaises(ValueError):
            extractors.extract_file(p)

    def test_zip_preserves_member_and_ignores_unrelated_files(self):
        import io

        member = io.BytesIO()
        with zipfile.ZipFile(member, "w") as z:
            z.writestr(
                "Contents/section0.xml",
                "<sec><p><t>신청 기간은 2월 3일입니다.</t></p></sec>",
            )
        p = self.root / "attachments.zip"
        with zipfile.ZipFile(p, "w") as z:
            z.writestr("자료/지원서.hwpx", member.getvalue())
            z.writestr("readme.md", "설명서")
        parts = extractors.extract_file(p)
        self.assertIn("지원서.hwpx", parts[0]["location"])
        self.assertIn("2월 3일", parts[0]["text"])

    def test_large_png_uses_bounded_thumbnail(self):
        from PIL import Image

        p = self.root / "poster.png"
        Image.new("RGB", (3000, 700), "white").save(p)
        small = extractors.large_png(p)
        self.assertLessEqual(small.width, 2600)
        self.assertGreater(small.width, 1000)

    def test_large_jpg_uses_decoder_draft(self):
        from unittest.mock import patch

        from PIL import Image

        p = self.root / "poster.jpg"
        Image.new("RGB", (7015, 9921), "white").save(p)
        with patch.object(
            extractors, "recognize", side_effect=lambda im, label: iter([im.size])
        ):
            (size,) = extractors.image_parts(p, "테스트")
        self.assertLess(size[0] * size[1], extractors.MAX_PIXELS)

    @unittest.skipUnless(os.getenv("TEST_OCR") == "1", "OCR 모델 설치 필요")
    def test_native_and_scanned_pdf_with_korean(self):
        from PIL import Image, ImageDraw, ImageFont
        from reportlab.pdfgen.canvas import Canvas

        p = self.root / "안내.pdf"
        font = os.getenv("KOREAN_FONT", "C:/Windows/Fonts/malgun.ttf")
        image = Image.new("RGB", (1400, 400), "white")
        ImageDraw.Draw(image).text(
            (80, 120),
            "장학금 신청 기간 2027년 3월 15일",
            font=ImageFont.truetype(font, 60),
            fill="black",
        )
        image.save(self.root / "test.png")
        canvas = Canvas(str(p), pagesize=(700, 200))
        canvas.drawString(
            40, 120, "Apply by January 23, 2027. Contact the student center."
        )
        canvas.showPage()
        canvas.drawImage(str(self.root / "test.png"), 0, 0, width=700, height=200)
        canvas.save()
        parts = extractors.extract_file(p)
        self.assertEqual([r["method"] for r in parts], ["pdf", "ocr"])
        self.assertIn("January 23", parts[0]["text"])
        self.assertEqual(parts[1]["location"], "2쪽")
        self.assertIn(
            "장학금신청기간2027년3월15일",
            parts[1]["text"].replace(" ", "").replace("\n", ""),
        )

    @unittest.skipUnless(
        os.getenv("HWP_SAMPLE"), "실제 한글 파일을 지정한 경우에만 실행"
    )
    def test_binary_hwp_file(self):
        parts = extractors.extract_file(Path(os.environ["HWP_SAMPLE"]))
        self.assertIn("한글 2005 예제 파일입니다.", parts[0]["text"])
        self.assertIn("본문 내용입니다.", parts[0]["text"])
