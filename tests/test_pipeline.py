"""읽기, 공지 매핑, 파일 검색, 인용 구간 반환까지 실제 파일로 검증한다."""

import json
import os
import shutil
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from kyurag import catalog, ingest
from kyurag.search import Search


@unittest.skipUnless(os.environ.get("TEST_OCR") == "1", "OCR 및 한글 패키지 설치 필요")
class FilePipeline(unittest.TestCase):
    def test_file_answers(self):
        from PIL import Image, ImageDraw, ImageFont
        from reportlab.pdfgen.canvas import Canvas

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            folder = base / "input/290738"
            folder.mkdir(parents=True)
            with ZipFile(folder / "입학안내.hwpx", "w") as z:
                z.writestr(
                    "Contents/section0.xml",
                    "<sec><p><t>은하수신입생 입학식 장소는 세미나실 954호입니다.</t></p></sec>",
                )
            font = os.environ.get("KOREAN_FONT", "C:/Windows/Fonts/malgun.ttf")
            img = Image.new("RGB", (1300, 250), "white")
            ImageDraw.Draw(img).text(
                (60, 65),
                "무지개과정 접수 마감 2027년 4월 25일",
                font=ImageFont.truetype(font, 58),
                fill="black",
            )
            img.save(base / "scan.png")
            c = Canvas(str(folder / "모집.pdf"), pagesize=(650, 125))
            c.drawString(30, 60, "Apply for the Redbird program at the Booth 300.")
            c.showPage()
            c.drawImage(str(base / "scan.png"), 0, 0, width=650, height=125)
            c.save()
            cases = [
                ("은하수신입생 장소", "954호", "hwpx", "1구역"),
                ("Redbird program", "300", "pdf", "1쪽"),
                ("무지개과정 접수", "25일", "ocr", "2쪽"),
            ]
            if path := os.getenv("HWP_SAMPLE"):
                shutil.copyfile(path, folder / "홍보.hwp")
                cases.append(("한글 2005 예제 파일", "본문 내용", "hwp", "1구역"))
            data = ingest.index(base / "store", base / "input", {"290738"})
            records = base / "materials.json"
            records.write_text(json.dumps(data))
            with (
                patch.object(catalog, "MATERIALS", records),
                patch.object(catalog, "LOCAL_MATERIALS", base / "empty"),
            ):
                engine = Search("keyword")
            for q, fact, method, where in cases:
                with self.subTest(q=q):
                    result = engine.answer(q, "files", date(2026, 12, 25))
                    self.assertIn(fact, result["answer"])
                    source = result["sources"][0]
                    self.assertEqual(source["id"], "290738")
                    self.assertEqual(source["evidence"]["method"], method)
                    self.assertEqual(source["evidence"]["location"], where)
