"""브라우저의 실제 응답을 서버와 같은 기준으로 평가한다."""

import argparse
import json
from pathlib import Path

from kyurag.catalog import ROOT
from kyurag.evaluate import evaluate_case, tally, write_report


def meets_baseline(rows):
    return (
        len(rows) >= 60
        and all(row["facts"] for row in rows)
        and sum(not row["pass"] for row in rows) <= 1
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="배포 직전 회귀 검사")
    parser.add_argument("--input", type=Path)
    parser.add_argument(
        "--render", action="store_true", help="배포된 E5 서버의 원문 검색 검사"
    )
    parser.add_argument("--report", type=Path, default=Path(".local/pages.md"))
    args = parser.parse_args()
    labels = {
        "benchmark": "기본 질문",
        "validation": "추가 질문",
        "holdout": "마지막 검증 질문",
    }
    name = "render" if args.render else "pages"
    path = args.input or Path(f".local/{name}-answers.json")
    raw = json.loads(path.read_text(encoding="utf-8"))
    if args.render:
        health, answers = raw["health"], raw["answers"]
        if (
            health["llm_mode"] != "local"
            or health["search"] != "hybrid"
            or any(
                a.get("mode") != "local"
                or a.get("fallback") not in (None, "not_configured")
                for a in answers
            )
        ):
            raise ValueError("서버 검색 방식이 다릅니다.")
    else:
        answers = raw
    rows = []
    for group, label in labels.items():
        for case in json.loads(
            (ROOT / "tests" / (group + ".json")).read_text(encoding="utf-8")
        ):
            row = evaluate_case(case, answers[len(rows)], "local")
            row["set"] = label
            rows.append(row)
            if not row["pass"]:
                print(
                    row["question"],
                    row["expected"],
                    row["actual"],
                    "facts",
                    row["facts"],
                )
    if len(answers) != len(rows):
        raise ValueError("문항 수 확인 필요")
    print(tally(rows))
    if args.render:
        write_report(
            rows,
            "Render · BM25 + E5",
            "local",
            "서버 원문 발췌",
            args.report,
            today=health["today"],
            note=f"[공개 사이트](https://apdlvmfqjqtk.github.io/KYURAG/)에서 질문을 직접 전송해 [서버](https://kyurag.onrender.com/health) 응답과 화면의 답변 및 첫 출처를 대조했다. E5 문단 {health['vector_chunks']:,}개를 사용했다. Groq API 키가 설정되지 않아 실제 생성 답변은 측정하지 않았다.",
        )
    else:
        write_report(rows, "GitHub Pages", "local", None, args.report)
    if args.check and not meets_baseline(rows):
        raise SystemExit("필수 내용 또는 첫 출처가 기존 평가 기준에 미달합니다.")


if __name__ == "__main__":
    main()
