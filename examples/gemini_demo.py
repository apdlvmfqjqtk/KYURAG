"""루트에서 python -m examples.gemini_demo "질문"으로 실제 검색과 인용을 검사한다."""

import sys
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv

from kyurag.catalog import ROOT
from kyurag.generation import configured
from kyurag.search import Search


def main():
    load_dotenv(ROOT / ".env", encoding="utf-8-sig")
    generate = configured("gemini")
    if not generate:
        raise SystemExit(
            "setup_gemini.bat을 실행하거나 .env에 GEMINI_API_KEY를 저장하세요."
        )
    question = (
        " ".join(sys.argv[1:]) or "2027년 1학기 국가장학금 1차 신청 마감은 몇 시야?"
    )
    today = datetime.now(timezone(timedelta(hours=9))).date()
    result = Search("auto").answer(question, "all", today, generate)
    if result["mode"] != "gemini":
        raise SystemExit("Gemini 답변 없음 · " + result.get("fallback", "no_evidence"))
    print(result["answer"])
    for src in result["sources"]:
        print(src["title"], src.get("evidence", {}).get("location", "본문"))
        print(src["quote"])
        print(src["url"])


if __name__ == "__main__":
    main()
