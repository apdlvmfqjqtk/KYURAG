"""Windows 터미널에서 키를 보이지 않게 입력하고 공개 학사일정 한 건으로 검사한다."""

import re
from datetime import date
from getpass import getpass
from tempfile import NamedTemporaryFile

from dotenv import dotenv_values, set_key

from .catalog import ROOT
from .generation import DEFAULTS, Generator
from .search import Search


def save_key(path, key):
    if not re.fullmatch(r"[-a-zA-Z0-9._]+", key):
        raise ValueError("키에는 공백이나 줄바꿈을 넣을 수 없습니다.")
    existing = dotenv_values(path, encoding="utf-8-sig")
    with NamedTemporaryFile(
        mode="w", dir=path.parent, encoding="utf-8", suffix=".tmp", delete=False
    ) as stream:
        if path.exists():
            stream.write(path.read_text(encoding="utf-8-sig"))
        else:
            stream.write((ROOT / ".env.example").read_text(encoding="utf-8"))
    temp = path.parent / stream.name
    try:
        if existing.get("PROVIDER") != "gemini":
            set_key(temp, "MODEL", "", quote_mode="never")
        set_key(temp, "PROVIDER", "gemini", quote_mode="never")
        set_key(temp, "GEMINI_API_KEY", key, quote_mode="never")
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def main():
    path = ROOT / ".env"
    print(
        "입력한 키를 이 PC의 .env에 저장하고 공개 학사일정 1건을 Gemini에 요청합니다."
    )
    key = getpass("Gemini API 키 (입력한 글자는 숨겨집니다) ").strip()
    if not key:
        raise SystemExit("입력을 취소했습니다.")
    try:
        save_key(path, key)
    except ValueError as error:
        raise SystemExit(str(error)) from None
    model = dotenv_values(path).get("MODEL") or DEFAULTS["gemini"][1]
    generator = Generator("gemini", key, model)
    result = Search("keyword").answer(
        "2026년 2학기 기말고사 기간은 언제야?",
        "schedule",
        date(2026, 12, 25),
        generator,
    )
    if result["mode"] != "gemini":
        raise SystemExit(
            "키 저장 완료 · 실응답 확인 실패 · " + result.get("fallback", "no_evidence")
        )
    print(model, "연결 확인 · 인용 검사 통과")
    print(result["answer"])


if __name__ == "__main__":
    main()
