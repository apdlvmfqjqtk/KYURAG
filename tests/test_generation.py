import json
from datetime import date
from unittest import TestCase

import httpx

from kyurag.generation import Generator
from kyurag.search import Search


class Generation(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = Search("keyword")

    def answer(self, provider, payload, status=200):
        transport = httpx.MockTransport(
            lambda request: httpx.Response(status, json=payload)
        )
        with httpx.Client(transport=transport) as client:
            generator = Generator(provider, "test", "test", client)
            return self.engine.answer(
                "기숙사 선발 기준", "guide", date(2026, 7, 10), generator
            )

    def test_providers_only_use_cited_documents(self):
        text = "재학생은 합산점수 순으로 선발합니다.\n[출처: 1, 1]"
        for provider, data in (
            ("groq", {"choices": [{"message": {"content": text}}]}),
            ("claude", {"content": [{"type": "text", "text": text}]}),
        ):
            with self.subTest(provider=provider):
                answer = self.answer(provider, data)
                self.assertEqual(answer["mode"], provider)
                self.assertEqual(
                    answer["answer"], "재학생은 합산점수 순으로 선발합니다."
                )
                self.assertEqual([s["title"] for s in answer["sources"]], ["기숙사"])

    def test_gemini_uses_retrieved_quotes(self):
        source = "재학생 : 거리, 성적, 생활지표 합산점수 순으로 선발"
        text = json.dumps(
            {
                "answer": "재학생은 거리, 성적, 생활지표 합산점수로 선발해요.",
                "citations": [{"id": 1, "quote": source}],
            }
        )
        result = self.answer(
            "gemini", {"candidates": [{"content": {"parts": [{"text": text}]}}]}
        )
        self.assertEqual(result["mode"], "gemini")
        self.assertEqual(result["sources"][0]["quote"], source)
        self.assertEqual(result["sources"][0]["title"], "기숙사")

    def test_gemini_false_quotes_and_unsupported_numbers_do_not_pass(self):
        for answer, quote in [
            (
                "재학생은 511명입니다.",
                "재학생 : 거리, 성적, 생활지표 합산점수 순으로 선발",
            ),
            ("신입생을 우선 선발해요.", "없는 근거를 지어냄"),
        ]:
            text = json.dumps(
                {"answer": answer, "citations": [{"id": 1, "quote": quote}]}
            )
            result = self.answer(
                "gemini", {"candidates": [{"content": {"parts": [{"text": text}]}}]}
            )
            self.assertEqual(result["mode"], "local")
            self.assertEqual(result.get("fallback"), "invalid_citation")

    def test_gemini_rate_limit_is_not_counted_as_an_answer(self):
        result = self.answer("gemini", {}, 429)
        self.assertEqual(result["mode"], "local")
        self.assertEqual(result.get("fallback"), "quota")

    def test_unverified_date_pairs_are_not_accepted(self):
        from kyurag.generation import checked_answer

        quote = "신청은 1월 7일, 결과는 2월 14일에 공지됩니다."
        text = json.dumps(
            {
                "answer": "신청은 1월 14일입니다.",
                "citations": [{"id": 1, "quote": quote}],
            }
        )
        with self.assertRaises(ValueError):
            checked_answer(
                text, [{"제목": "안내", "본문": quote}], [self.engine.notices[0]]
            )

    def test_gemini_calendar_receives_dated_evidence(self):
        def reply(req):
            payload = json.loads(req.content)
            self.assertEqual(
                payload["generationConfig"]["responseMimeType"], "application/json"
            )
            query = json.loads(payload["contents"][0]["parts"][0]["text"])
            self.assertIn("2026년 12월 7일", query["자료"][0]["본문"])
            text = json.dumps(
                {
                    "answer": "12월 7일부터 11일까지예요.",
                    "citations": [{"id": 1, "quote": "2026년 12월 7일 ~ 11일"}],
                }
            )
            return httpx.Response(
                200, json={"candidates": [{"content": {"parts": [{"text": text}]}}]}
            )

        with httpx.Client(transport=httpx.MockTransport(reply)) as client:
            generator = Generator("gemini", "test", "test", client)
            result = self.engine.answer(
                "이번 학기 기말고사", "all", date(2026, 12, 25), generator
            )
            self.assertEqual(result["mode"], "gemini")
            self.assertEqual(result["sources"][0]["id"], "haksa_2026_12")

    def test_bad_citation_and_failure_revert_to_local(self):
        for status, message in (
            (429, "too many requests"),
            (200, "모르는 내용"),
            (200, "근거 없음 [출처: 100]"),
            (200, "틀린 번호 [출처: 0]"),
        ):
            with self.subTest(message=message):
                answer = self.answer(
                    "groq", {"choices": [{"message": {"content": message}}]}, status
                )
                self.assertEqual(answer["mode"], "local")
                self.assertIn("재학생", answer["answer"])
                self.assertEqual(len(answer["sources"]), 1)
