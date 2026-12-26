"""배포 주소의 실제 응답을 저장하고 채점한다. 무료 한도 안에서 중단 후 재개할 수 있다."""

import argparse
import json
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx

from .catalog import ROOT
from .evaluate import evaluate_case, tally

API = "https://kyurag.onrender.com"
ORIGIN = "https://apdlvmfqjqtk.github.io"
KST = timezone(timedelta(hours=9))


def cases():
    for name in ("benchmark", "validation", "holdout"):
        yield from json.loads(
            (ROOT / "tests" / f"{name}.json").read_text(encoding="utf-8")
        )


def grade(case, answer):
    result = evaluate_case(case, answer, "groq")
    if case[2] is not None:
        result["pass"] = bool(
            result["pass"]
            and answer["sources"]
            and all(s.get("quote") for s in answer["sources"])
            and not answer.get("fallback")
        )
    elif answer["sources"]:
        result["pass"] = False
    return result


def report(rows, path, run):
    target = [r for r in rows if r["expected"]]
    absent = [r for r in rows if not r["expected"]]
    served = [r for r in target if r["mode"] == "groq"]
    generated = [r for r in served if not r.get("cached")]
    lines = [
        "# Groq 서버 답변 평가",
        "",
        f"검사 시각 {run['start']} KST · [서버]({run['api']}) · 모델 `{run['model']}` · {run['chunks']:,}개 E5 문단",
        "",
        f"- 출처와 필수 정보가 모두 맞은 질문 {tally(rows)}",
        f"- 근거가 있는 질문 {tally(target)}. 이 중 Groq로 표시된 응답 {len(served)}개, 원문 발췌 등 {len(target) - len(served)}개",
        f"- 이번에 새로 생성한 Groq 답변 중 통과 {tally(generated)}. 이전에 생성된 답변 재사용 {len(served) - len(generated)}개",
        f"- 근거가 없는 질문의 답변 보류 {tally(absent)}",
        "",
        "웹사이트에서 사용하는 /chat에 질문만 전송했다. 서버가 인용문을 검증한 Groq 답변에서 첫 출처와 미리 정한 핵심 표현을 확인한다. 근거가 있는 문제에서 대체 발췌는 실패로 센다. 답변 보류는 별도 집계하며 생성 답변에 포함하지 않는다. 한도 초과로 일시 중단된 요청은 대기 후 재시도한다. 채점 결과에 따라 답을 다시 뽑지 않는다.",
        "기존 개발용 고정 문항을 재사용했다. 정규식은 자연스러운 다른 표현을 놓칠 수 있고 모든 문장의 진위를 검증하지 못한다.",
        "",
        "| 유형 | 점수 |",
        "|---|---|",
    ]
    for k in dict.fromkeys(r["kind"] for r in rows):
        lines.append(f"| {k} | {tally([r for r in rows if r['kind'] == k])} |")
    lines += [
        "",
        "| 질문 | 실제 답변 | 첫 출처 | 응답 | 판정 |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        source = (
            f"[{r['actual']}]({r['sources'][0]['url']})" if r["sources"] else "없음"
        )
        mode = r.get("fallback") or r["mode"]
        if r.get("cached"):
            mode += " (재사용)"
        reason = (
            "통과"
            if r["pass"]
            else "실패 · "
            + (
                "생성 안 됨"
                if r["expected"] and r["mode"] != "groq"
                else "출처"
                if not r["source"]
                else "필수 표현"
            )
        )
        answer = r["answer"].replace("|", "\\|").replace("\n", " ").replace("<", "&lt;")
        lines.append(f"| {r['question']} | {answer} | {source} | {mode} | {reason} |")
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf8")
    print(
        "전체",
        tally(rows),
        "새 AI",
        tally(generated),
        dict(Counter(r["mode"] for r in rows)),
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "cache/live-groq.json")
    parser.add_argument("--report", type=Path, default=ROOT / "cache/live-groq.md")
    parser.add_argument("--limit", type=int, default=60)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    path = args.output
    if path.exists() and not args.resume:
        raise SystemExit(
            "기존 결과가 있습니다. --resume 또는 다른 --output 경로를 지정하세요."
        )
    path.parent.mkdir(exist_ok=True, parents=True)
    with httpx.Client(base_url=API, timeout=95, headers={"Origin": ORIGIN}) as client:
        probe = client.get("/health").raise_for_status()
        health = probe.json()
        if health.get("llm_mode") != "groq" or not health.get("vector_chunks"):
            raise SystemExit("Groq 키 또는 E5 설정 확인 필요")
        run = {
            "api": API,
            "start": datetime.now(KST).strftime("%Y-%m-%d %H:%M"),
            "model": health["model"],
            "chunks": health["vector_chunks"],
            "rows": [],
        }
        if path.exists():
            old = json.loads(path.read_text(encoding="utf8"))
            if any(run[k] != old[k] for k in ("api", "model", "chunks")):
                raise SystemExit("서버 구성이 변경되어 새 실행이 필요합니다.")
            run = old
        rows = run["rows"]
        for i, case in enumerate(list(cases())[: args.limit]):
            if i < len(rows):
                if rows[i]["question"] != case[1]:
                    raise SystemExit("문항 순서 변경")
                continue
            for attempt in range(4):
                response = client.post(
                    "/chat", json={"question": case[1], "scope": "all"}
                ).raise_for_status()
                if response.headers.get("access-control-allow-origin") != ORIGIN:
                    raise SystemExit("공개 웹사이트 접근 설정 확인 필요")
                answer = response.json()
                error = answer.get("fallback")
                if (
                    error == "quota"
                    and attempt < 3
                    and answer.get("retry_after", 60) <= 100
                ):
                    wait = max(5, answer.get("retry_after", 60) + 1)
                    print("호출 한도 대기", wait, flush=True)
                    time.sleep(wait)
                    continue
                if error in {
                    "api_request",
                    "credentials",
                    "model",
                    "quota",
                    "daily_quota",
                    "network",
                    "not_configured",
                    "api_error",
                }:
                    raise SystemExit(
                        f"서버 오류 {error}. 현재까지 완료한 응답만 저장했습니다."
                    )
                break
            row = grade(case, answer)
            rows.append(row)
            tmp = path.with_suffix(".tmp")
            tmp.write_text(
                json.dumps(run, ensure_ascii=False, indent=2), encoding="utf8"
            )
            tmp.replace(path)
            print(
                i + 1,
                row["kind"],
                row.get("fallback") or row["mode"],
                row["pass"],
                row.get("actual"),
                flush=True,
            )
            if case[2] and not row.get("cached") and i + 1 < args.limit:
                time.sleep(7.6)
    report(rows, args.report, run)


if __name__ == "__main__":
    main()
