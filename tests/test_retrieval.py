from unittest import TestCase

from kyurag.search import Search, extract, terms


class Retrieval(TestCase):
    def test_english_deadline_in_poster_footer(self):
        poster = {
            "title": "해외 자매대학 교류학생 모집",
            "evidence": {"method": "ocr"},
            "content": ("University Exchange Program\n" * 30)
            + "Application deadline 30 November 2027\n1700 hrs (Local time)",
        }
        answer = extract(poster, "교류학생 신청 마감은 언제야?")
        self.assertIn("November", answer)
        self.assertIn("1700", answer)
        self.assertNotIn("University Exchange Program", answer)

    def test_time_directly_below_date_is_part_of_the_same_cell(self):
        doc = {
            "title": "신입생 모집",
            "evidence": {"method": "ocr"},
            "content": "신입생 모집\n수시\n2027.2.19.(금)\n18:30\n정시\n2027.2.22.(월)\n19:00",
        }
        excerpt = extract(doc, "수시 합격자 발표일")
        self.assertIn("18:30", excerpt)
        self.assertNotIn("19:00", excerpt)

    def test_only_link_in_short_body_does_not_beat_dates_in_attachment(self):
        engine = Search("keyword")
        if not engine.docs["297276"]["files"]:
            self.skipTest("이미지 데이터 필요")
        hits = engine.retrieve(
            "2027학년도 1학기 인성관 신입생 수시 합격자 발표일과 시간은?", "all"
        )
        self.assertIn("evidence", hits[0].keys())

    def test_particle_and_count_questions(self):
        self.assertEqual(
            terms("신청할 때 필요서류와 기간이랑 장소"),
            ["신청", "필요서류", "기간", "장소"],
        )
        self.assertEqual(terms("편입학은 몇 회까지 가능해?"), ["편입학"])

    def test_short_table_headings_outweigh_distant_match(self):
        text = (
            "공결 안내\n구비서류\n입원치료\n진단서와 입퇴원확인서\n"
            + ("기타 신청에 관한 안내입니다.\n" * 34)
            + "입원치료 관련 기타 문의는 전화로 확인하세요."
        )
        result = extract({"title": "공결", "content": text}, "입원치료 구비서류")
        self.assertIn("입퇴원확인서", result)

    def test_unrelated_subject_does_not_match_just_the_year(self):
        engine = Search("keyword")
        self.assertEqual(engine.retrieve("올해 은하문학대상 수상자", "all"), [])

    def test_files_support_an_explicit_format(self):
        engine = Search("keyword")
        if not any(
            item.get("name", "").endswith(".pdf") and item["status"] == "indexed"
            for item in engine.docs["267060"]["files"]
        ):
            self.skipTest("토익팍팍 PDF 스냅샷 없음")
        for hit in engine.retrieve("토익팍팍 PDF", "files"):
            self.assertTrue(hit["evidence"]["name"].lower().endswith(".pdf"))
        self.assertTrue(engine.retrieve("토익팍팍 PDF", "files"))
