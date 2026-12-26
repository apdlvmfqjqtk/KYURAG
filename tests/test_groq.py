import json
import os
from datetime import date
from unittest import TestCase, skipUnless

import httpx

from kyurag.generation import Generator


class Groq(TestCase):
    def test_live_grade_excludes_fallback_or_absent_citations(self):
        from kyurag.groq_eval import grade

        case = ["공지", "신청 마감", "23", ["12월10일"]]
        answer = {
            "answer": "12월 10일",
            "mode": "groq",
            "sources": [{"id": "23", "quote": "신청은 12월 10일 마감"}],
        }
        self.assertTrue(grade(case, answer)["pass"])
        self.assertFalse(grade(case, {**answer, "mode": "local"})["pass"])
        self.assertFalse(grade(case, {**answer, "sources": [{"id": "23"}]})["pass"])

    def test_strict_quotes_math_and_mode(self):
        source = "신청 기간은 2026년 12월 10일까지입니다."
        doc = {
            "id": "abcd",
            "content": source,
            "title": "신청안내",
            "kind": "notice",
            "date": "2026-10-01",
            "board": "장학",
            "url": "https://www.konyang.ac.kr/",
            "has_attachment": False,
        }
        for quote, answer, valid in [
            (source, "12월 10일까지입니다.", True),
            (source, "12월 11일까지입니다.", False),
            ("원문에 없는 말입니다.", "해당됩니다.", False),
        ]:

            def reply(request, answer=answer, quote=quote):
                data = json.loads(request.content)
                self.assertTrue(data["response_format"]["json_schema"]["strict"])
                self.assertFalse(data["include_reasoning"])
                self.assertIn(source, data["messages"][1]["content"])
                output = json.dumps(
                    {"answer": answer, "citations": [{"id": 1, "quote": quote}]}
                )
                return httpx.Response(
                    200, json={"choices": [{"message": {"content": output}}]}
                )

            with httpx.Client(transport=httpx.MockTransport(reply)) as client:
                generator = Generator("groq", "fixture", "openai/gpt-oss-120b", client)
                result = generator("언제?", [doc], date(2026, 12, 1))
                if valid:
                    self.assertEqual(result["mode"], "groq")
                    self.assertEqual(result["sources"][0]["quote"], source)
                else:
                    self.assertEqual(result["fallback"], "invalid_citation")

    def test_public_budget_and_repeated_questions(self):
        from kyurag.public import PublicGenerator

        calls = []

        def real(question, hits, day):
            calls.append(question)
            return {"mode": "groq", "answer": "답변", "sources": [{"quote": "근거"}]}

        public = PublicGenerator(max_minute=1)
        ask = public.bind(real)
        today = date(2026, 12, 1)
        hits = [{"id": "abc"}]
        self.assertFalse(ask("신청 기간", hits, today).get("cached"))
        self.assertTrue(ask("신청 기간", hits, today)["cached"])
        self.assertEqual(ask("신청 기간", [{"id": "xyz"}], today)["fallback"], "quota")
        self.assertEqual(len(calls), 1)

    @skipUnless(os.getenv("TEST_CLOUD") == "1", "배포 모델이 필요한 검사")
    def test_serving_vectors(self):
        from pathlib import Path

        from kyurag.search import Search
        from kyurag.vectors import encoder

        engine = Search("cloud")
        self.assertEqual(len(engine.vectors.ids), 6312)
        tokenizer, _ = encoder(True)
        for name in ("benchmark", "validation", "holdout"):
            for _, q, *_ in json.loads(
                Path("tests", name + ".json").read_text(encoding="utf8")
            ):
                self.assertEqual(
                    tokenizer.encode("query: " + q).ids, engine.vectors.token_ids(q)
                )
        result = engine.answer("기숙사 재학생 선발 기준", "all", date(2026, 12, 25))
        self.assertIn("재학생", result["answer"])
