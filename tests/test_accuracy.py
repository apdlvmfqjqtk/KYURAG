from unittest import TestCase

from kyurag.evaluate import evaluate_case


class Accuracy(TestCase):
    def test_must_match_facts_source_and_engine(self):
        case = ["이미지", "기숙사 벌점", "290778", ["벌점12점"]]
        result = {
            "mode": "local",
            "sources": [{"id": "290778", "evidence": {"method": "ocr"}}],
            "answer": "벌점 12점",
        }
        self.assertTrue(evaluate_case(case, result, "local")["pass"])
        self.assertFalse(evaluate_case(case, result, "gemini")["pass"])
        self.assertFalse(
            evaluate_case(case, {**result, "answer": "벌점 10점"}, "local")["pass"]
        )
        self.assertFalse(
            evaluate_case(case, {**result, "sources": [{"id": "290778"}]}, "local")[
                "pass"
            ]
        )
        self.assertFalse(
            evaluate_case(case, {**result, "sources": [{"id": "other"}]}, "local")[
                "pass"
            ]
        )
        strict = ["이미지", "기숙사 벌점", "290778", ["벌점12점"], ["벌점10점"]]
        self.assertFalse(
            evaluate_case(
                strict, {**result, "answer": "벌점 12점 또는 벌점 10점"}, "local"
            )["pass"]
        )

    def test_unanswerable_requires_actual_abstention(self):
        case = ["자료 없음", "국제우주정거장 식단", None, []]
        self.assertFalse(
            evaluate_case(
                case, {"mode": "local", "sources": [], "answer": "기내식"}, "local"
            )["pass"]
        )
        self.assertTrue(
            evaluate_case(
                case,
                {
                    "mode": "local",
                    "sources": [],
                    "answer": "관련 자료를 찾지 못했어요.",
                },
                "gemini",
            )["pass"]
        )
