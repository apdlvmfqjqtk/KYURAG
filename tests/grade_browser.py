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
    parser.add_argument("--input", type=Path, default=Path(".local/pages-answers.json"))
    parser.add_argument("--report", type=Path, default=Path(".local/pages.md"))
    args = parser.parse_args()
    labels = {
        "benchmark": "기본 질문",
        "validation": "추가 질문",
        "holdout": "마지막 검증 질문",
    }
    answers = json.loads(args.input.read_text(encoding="utf-8"))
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
    write_report(rows, "GitHub Pages", "local", None, args.report)
    if args.check and not meets_baseline(rows):
        raise SystemExit("필수 내용 또는 첫 출처가 기존 평가 기준에 미달합니다.")


if __name__ == "__main__":
    main()
