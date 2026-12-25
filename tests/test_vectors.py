import importlib.util
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless


@skipUnless(os.getenv("TEST_VECTOR") == "1", "로컬 E5 모델이 필요한 통합 테스트")
class EmbeddingTest(TestCase):
    def test_search_after_incremental_edit(self):
        self.assertIsNotNone(importlib.util.find_spec("kyurag.vectors"))
        from kyurag.vectors import Vectors, build

        docs = [
            {"id": "a", "title": "대학 생활", "content": "교내 무선 인터넷 사용법"},
            {"id": "b", "title": "안내", "content": "장학금 신청 기간"},
        ]
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "vectors.sqlite"
            self.assertEqual(build(docs, path), 2)
            self.assertEqual(build(docs, path), 0)
            vectors = Vectors(docs, path)
            scores = vectors.score("와이파이 어떻게 연결해?")
            limited = vectors.rank("와이파이 어떻게 연결해?", {"a", "unknown"})
            self.assertEqual(set(limited), {"a"})
            self.assertAlmostEqual(scores["a"], limited["a"][0], places=5)
            self.assertGreater(scores["a"], scores["b"])
            docs[0]["content"] = "대전캠퍼스에서 출발하는 통학버스"
            self.assertNotIn("a", Vectors(docs, path).score("와이파이"))
            self.assertEqual(build(docs, path), 1)

    def test_passage_contains_answer_beyond_first_chunk(self):
        from kyurag.search import grounding_excerpt
        from kyurag.vectors import Vectors, build

        docs = [
            {
                "id": "a",
                "title": "생활",
                "content": ("학생복지 안내\n" * 240)
                + "무선 인터넷 인증은 스마트키를 이용하세요.",
            }
        ]
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "vectors.sqlite"
            build(docs, path)
            question = "와이파이 어떻게 연결해?"
            _, passage = Vectors(docs, path).rank(question)["a"]
            self.assertIn("스마트키", passage)
            text = grounding_excerpt({**docs[0], "passage": passage}, question, 600)
            self.assertIn("스마트키", text)
            self.assertIn(text, docs[0]["content"])
