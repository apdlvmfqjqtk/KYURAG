import os
from datetime import date
from unittest import IsolatedAsyncioTestCase

import httpx

from app import create_app


class CampusAPI(IsolatedAsyncioTestCase):
    async def test_winter_session_does_not_include_summer_or_grade_dates(self):
        data = await self.ask("2026학년도 동계 계절학기 기간 언제야?")
        self.assertIn("12월 14일", data["answer"])
        self.assertIn("2027년 1월 5일", data["answer"])
        self.assertNotIn("하계", data["answer"])
        self.assertNotIn("성적", data["answer"])

    async def test_session_credit_question_opens_guide(self):
        data = await self.ask("계절학기 학점 안내")
        self.assertEqual(data["sources"][0]["kind"], "guide")

    @classmethod
    def setUpClass(cls):
        app = create_app(
            provider="local",
            search=os.getenv("TEST_SEARCH", "keyword"),
            today=date(2026, 12, 25),
        )
        cls.transport = httpx.ASGITransport(app=app)

    async def asyncSetUp(self):
        self.api = httpx.AsyncClient(transport=self.transport, base_url="http://test")
        self.addAsyncCleanup(self.api.aclose)

    async def ask(self, question, **params):
        r = await self.api.post("/chat", json={"question": question, **params})
        self.assertEqual(r.status_code, 200)
        return r.json()

    async def test_input_limits(self):
        for q in ("  ", "가" * 501):
            self.assertEqual(
                (await self.api.post("/chat", json={"question": q})).status_code, 422
            )

    async def test_calendar_beats_news_about_an_exam(self):
        result = await self.ask("이번 학기 기말고사 언제야?")
        self.assertIn("12월 7일", result["answer"])
        self.assertIn("11일", result["answer"])
        self.assertEqual(result["sources"][0]["id"], "haksa_2026_12")

    async def test_calendar_understands_winter_year_boundary(self):
        result = await self.ask("2027년 1월 학사일정")
        self.assertIn("1월 25일", result["answer"])
        self.assertIn("2027학년도 1학기 수강신청", result["answer"])
        self.assertEqual(result["sources"][0]["id"], "haksa_2026_1")

    async def test_registration_preserves_grade_specific_dates(self):
        result = await self.ask("2026년 2학기 수강 신청 기간은?")
        self.assertIn("7.20", result["answer"])
        self.assertIn("7.23", result["answer"])
        self.assertIn("전학년", result["answer"])

    async def test_missing_year_does_not_fetch_another_year(self):
        result = await self.ask("2035년 2학기 개강일 언제야?")
        self.assertFalse(result["sources"])

    async def test_no_answer_for_unrelated_question(self):
        for question in (
            "화성 이주 우주선 가격 알려줘",
            "오늘 점심 메뉴 추천해줘",
            "오늘 날씨는 어때?",
            "오늘 학식 뭐야?",
            "안녕하세요",
            "없는공학과 학과 사무실 전화번호",
        ):
            self.assertEqual((await self.ask(question))["sources"], [])

    async def test_upcoming_registration_and_explicit_term(self):
        self.assertIn("2027년 1월 25일", (await self.ask("수강신청 언제야?"))["answer"])
        self.assertIn(
            "2026년 7월 20일", (await self.ask("이번 학기 수강신청 언제야?"))["answer"]
        )

    async def test_grades_announcement(self):
        self.assertIn(
            "12월 28일", (await self.ask("이번 학기 성적 언제 나와?"))["answer"]
        )

    async def test_compact_form_of_semester(self):
        result = await self.ask("2026-1 수강신청 일정")
        self.assertIn("2026년 1월", result["answer"])
        self.assertNotIn("2026년 7월", result["answer"])

    async def test_registration_is_not_course_enrollment(self):
        result = await self.ask("2026년 2학기 등록금 납부 기간은 언제야?")
        self.assertIn("8월 17일", result["answer"])

    async def test_letter_grade_question_not_treated_as_time(self):
        result = await self.ask("졸업에 필요한 성적 기준이 뭐야?")
        self.assertIn("졸업", result["answer"])

    async def test_recent_board_announcements(self):
        result = await self.ask("최근 장학 공지 보여줘")
        self.assertTrue(result["sources"])
        self.assertTrue(all(row["board"] == "장학·학자금" for row in result["sources"]))
        self.assertGreaterEqual(result["sources"][0]["date"], "2026-12-24")

    async def test_returning_student_grade(self):
        answer = (await self.ask("재학생 성적우수 장학금 평점 기준"))["answer"]
        self.assertIn("3.50", answer)
        self.assertIn("재학생", answer)

    async def test_newer_announcement_with_same_subject(self):
        result = await self.ask("국가장학금 1차 신청 공지 알려줘")
        self.assertIn("국가장학금", result["sources"][0]["title"])
        self.assertGreaterEqual(result["sources"][0]["date"], "2026-11-24")

    async def test_local_answer_uses_wifi_instructions(self):
        result = await self.ask("학교 와이파이 비밀번호 뭐야?")
        self.assertIn("스마트키", result["answer"])
        self.assertIn("KYU-WIFI", result["answer"])
        self.assertEqual(result["sources"][0]["title"], "인터넷 서비스(Wi-Fi)")

    async def test_guide_sources_are_traceable(self):
        for question, title in (
            ("통학버스 시간표", "통학버스시간표"),
            ("기숙사 선발 기준 알려줘", "기숙사"),
            ("등록금 고지서 어디서 뽑아?", "등록"),
            ("재학증명서 발급 방법", "증명서 발급"),
        ):
            with self.subTest(question=question):
                result = await self.ask(question, scope="guide")
                source = result["sources"][0]
                self.assertEqual(source["title"], title)
                doc = (await self.api.get("/api/documents/" + source["id"])).json()
                self.assertEqual(source["url"], doc["url"])
                self.assertTrue(doc["content"])

    async def test_useful_excerpts(self):
        for q, expected in (
            ("통학버스 시간표", "08:00"),
            ("통학버스 요금이 얼마야?", "무료"),
            ("휴학 신청 방법 알려줘", "지도교수 면담"),
            ("복학 절차", "스마트키"),
            ("재학증명서 발급 방법", "무인발급기"),
            ("졸업요건", "졸업논문"),
        ):
            with self.subTest(question=q):
                self.assertIn(expected, (await self.ask(q))["answer"])

    async def test_preserves_explicit_term(self):
        result = await self.ask("2026년 3TERM 기말고사는 언제야?")
        self.assertIn("10월 12일", result["answer"])
        self.assertNotIn("12월 7일", result["answer"])

    async def test_dorm_image_or_original_link(self):
        result = await self.ask("2026-2학기 기숙사 입사 안내", scope="notice")
        self.assertEqual(result["sources"][0]["id"], "290778")
        self.assertIn("원문", result["answer"])

    async def test_general_guide_section_not_special_case(self):
        result = await self.ask("등록금 고지서 어디서 뽑아?")
        self.assertEqual(result["sources"][0]["title"], "등록")
        self.assertIn("스마트키", result["answer"])
        self.assertIn("통합정보", result["answer"])

    async def test_filtered_paginated_notices(self):
        params = {"q": "수강 신청", "board": "학사공지", "limit": 2}
        first = (await self.api.get("/api/notices", params=params)).json()
        second = (
            await self.api.get("/api/notices", params={**params, "offset": 2})
        ).json()
        rows = first["items"] + second["items"]
        self.assertEqual(len({r["id"] for r in rows}), 4)
        self.assertTrue(all(r["board"] == "학사공지" for r in rows))
        self.assertEqual(
            [r["date"] for r in rows], sorted((r["date"] for r in rows), reverse=True)
        )
        self.assertGreaterEqual(first["total"], 4)
        self.assertEqual(
            (await self.api.get("/api/documents/nosuchdoc")).status_code, 404
        )

    async def test_calendar_presents_real_dates(self):
        events = (await self.api.get("/api/calendar")).json()["events"]
        self.assertTrue(
            any(
                e["start"] == "2026-12-14"
                and e["end"] == "2027-01-05"
                and "계절학기" in e["title"]
                for e in events
            )
        )

    async def test_health_exposes_data_coverage(self):
        data = (await self.api.get("/health")).json()
        self.assertGreaterEqual(data["counts"]["notice"], 1581)
        self.assertIn("장학·학자금", data["boards"])
        self.assertEqual(data["llm_mode"], "local")
