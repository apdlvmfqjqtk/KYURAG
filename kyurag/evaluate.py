"""고정 질문으로 검색 출처, 필수 사실과 생성 경로를 함께 점검한다."""

import argparse
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path

from .catalog import ROOT
from .search import Search

TODAY = date(2026, 12, 25)


def evaluate_case(case, result, provider):
    kind, question, expected, patterns, *extra = case
    first = next(iter(result["sources"]), {})
    answer = re.sub(r"\s+", "", result["answer"]).lower()
    source = first.get("id") == expected
    if kind == "이미지":
        source &= first.get("evidence", {}).get("method") == "ocr"
    if kind == "PDF":
        source &= first.get("evidence", {}).get("name", "").lower().endswith(".pdf")
    facts = all(re.search(pat, answer) is not None for pat in patterns)
    if extra and any(re.search(pat, answer) for pat in extra[0]):
        facts = False
    if expected is None:
        facts = "찾지못했" in answer or "자료에없" in answer
    delivered = expected is None or result["mode"] == provider
    return {
        "kind": kind,
        "question": question,
        "expected": expected,
        "required": patterns,
        "source": source,
        "facts": facts,
        "pass": source and facts and delivered,
        "actual": first.get("id"),
        "file": first.get("evidence", {}).get("name"),
        **result,
    }


def tally(results):
    hits = sum(r["pass"] for r in results)
    return (
        f"{hits}/{len(results)} ({hits / len(results):.1%})" if results else "해당 없음"
    )


def write_report(results, search, provider, model, path, *, today=TODAY, note=None):
    positive = [r for r in results if r["expected"]]
    lines = [
        "# KYURAG 답변 점검",
        "",
        f"기준일 {today} · 검색 {search} · 응답 {model or '로컬 원문 발췌'}",
        "",
        f"**전체 {tally(results)}** · 답이 있는 질문 {tally(positive)} · 첫 출처 일치 {sum(r['source'] for r in positive)}/{len(positive)}",
        "",
        "각 질문에서 첫 출처와 미리 정한 필수 표현이 모두 맞아야 통과한다. 이미지 문항은 OCR 근거까지 확인한다. 자료가 없는 질문은 출처 없이 안내해야 한다.",
        "고정된 질문과 정규식으로 핵심 정보의 포함 여부를 검사한다. 일부 질문은 혼동하기 쉬운 다른 마감일이 함께 나오면 실패로 처리한다. 다른 문장의 오류나 전체 문장의 의미까지 판정하지 못한다.",
        "",
    ]
    if provider == "gemini":
        delivered = [r for r in positive if r["mode"] == "gemini"]
        lines.extend(
            [
                f"Gemini 인용 검증 통과 {len(delivered)}/{len(positive)} · 해당 응답 중 정답 {tally(delivered)}",
                "로컬 대체 응답은 답이 있는 문항에서 실패로 센다. 자료 없음 응답은 모델 호출 전 앱이 처리한다.",
                "",
            ]
        )
    else:
        lines.extend([note or "Gemini 실측은 이 결과에 포함되지 않는다.", ""])
    for label in dict.fromkeys(r["set"] for r in results):
        lines.append(f"- {label} {tally([r for r in results if r['set'] == label])}")
    lines.extend(["", "### 자료별 결과", ""])
    for kind in dict.fromkeys(r["kind"] for r in results):
        lines.append(f"- {kind} {tally([r for r in results if r['kind'] == kind])}")
    lines += [
        "",
        "| 질문 | 기대 출처 | 첫 출처 | 필수 사실 | 결과 |",
        "|---|---|---|---|---|",
    ]
    for r in results:
        link = f"[{r['actual']}]({r['sources'][0]['url']})" if r["actual"] else "없음"
        error = r.get("fallback") or (
            "출처" if not r["source"] else "내용" if not r["facts"] else "응답 방식"
        )
        lines.append(
            f"| {r['question']} | {r['expected'] or '없음'} | {link} | {'일치' if r['facts'] else '누락'} | {'통과' if r['pass'] else '실패 · ' + error} |"
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    from dotenv import load_dotenv

    from .generation import configured

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=("local", "gemini"), default="local")
    parser.add_argument("--search", choices=("keyword", "hybrid"), default="hybrid")
    parser.add_argument("--without-files", action="store_true")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--validation", action="store_true", help="추가 질문만 채점")
    group.add_argument("--holdout", action="store_true", help="마지막 검증 질문만 채점")
    group.add_argument(
        "--all", action="store_true", help="기본 및 추가 질문을 함께 채점"
    )
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    load_dotenv(ROOT / ".env", encoding="utf-8-sig")
    generator = configured(args.provider)
    if args.provider == "gemini" and not generator:
        raise SystemExit("GEMINI_API_KEY가 없어 Gemini 평가는 실행하지 않았습니다.")
    engine = Search(args.search, include_files=not args.without_files)
    cases = []
    groups = {
        "benchmark": "기본 질문",
        "validation": "추가 질문",
        "holdout": "마지막 검증 질문",
    }
    group_name = (
        "validation" if args.validation else "holdout" if args.holdout else "benchmark"
    )
    for dataset, label in groups.items():
        if args.all or group_name == dataset:
            raw = json.loads(
                (ROOT / "tests" / (dataset + ".json")).read_text(encoding="utf-8")
            )
            cases.extend((label, case) for case in raw)
    results = []
    for label, case in cases:
        result = engine.answer(case[1], "all", TODAY, generator)
        row = evaluate_case(case, result, args.provider)
        row["set"] = label
        results.append(row)
        if not row["pass"]:
            print(
                "실패",
                row["question"],
                "→",
                row["actual"],
                row["file"] or "",
                row.get("fallback", ""),
                flush=True,
            )
        if row.get("fallback") in {
            "credentials",
            "model",
            "quota",
            "api_request",
            "network",
        }:
            raise SystemExit(
                "API 오류로 평가 중단 · "
                + row["fallback"]
                + " · 점수를 기록하지 않았습니다."
            )
    print(tally(results), dict(Counter(r["mode"] for r in results)))
    name = args.provider + "-" + args.search + ("-text" if args.without_files else "")
    name += "-all" if args.all else "-" + group_name
    raw = ROOT / "cache" / ("evaluation-" + name + ".json")
    raw.parent.mkdir(exist_ok=True)
    raw.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    report = args.report or raw.with_suffix(".md")
    write_report(
        results, args.search, args.provider, getattr(generator, "model", None), report
    )
    print(report)


if __name__ == "__main__":
    main()
