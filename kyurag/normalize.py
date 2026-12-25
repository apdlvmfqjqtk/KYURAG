"""건양대 공지봇에서 가져온 공지 제목과 본문 정리 함수."""

import re
import unicodedata

# 제거할 보이지 않는 문자들: 제로폭 공백/조인너(U+200B~200D), 워드조이너(U+2060), BOM(U+FEFF)
_INVISIBLE = re.compile("[\u200b‌‍⁠﻿]")

# 한글 문서에서 글머리표가 깨져 들어오는 사설영역(Private Use Area) 문자
_PRIVATE_USE = re.compile("[-]")


def normalize_text(text: str) -> str:
    """공백·유령문자·중복 줄바꿈을 정리해 임베딩/검색에 적합한 텍스트로 만든다."""
    if not text:
        return ""

    # 유니코드 정규화 (조합형 → 완성형 등 표현 통일)
    text = unicodedata.normalize("NFC", text)

    # 보이지 않는 문자 제거, 깨진 글머리표는 '-'로 대체
    text = _INVISIBLE.sub("", text)
    text = _PRIVATE_USE.sub("-", text)

    # 줄바꿈 통일 및 공백 정리
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\xa0", " ").replace("\t", " ")
    text = re.sub(r" {2,}", " ", text)  # 연속 공백 → 1개
    text = "\n".join(
        line.strip() for line in text.split("\n")
    )  # 줄 단위 앞뒤 공백 제거
    text = re.sub(r"\n\s*\n", "\n", text)  # 빈 줄 압축

    return text.strip()


def normalize_notice(notice: dict) -> dict:
    """공지 레코드 하나의 제목/본문을 정규화한다. (원본 dict를 수정해 반환)"""
    notice["title"] = normalize_text(notice.get("title", "")).replace("\n", " ")

    content = notice.get("content", "")
    if content and content != "본문 없음":
        content = normalize_text(content)

        # 본문이 제목 반복으로 시작하면 제거 (인덱싱 때 제목을 다시 붙이므로 중복 방지)
        # 공백 차이가 있어도 잡히도록 공백을 무시하고 비교한다
        title = notice["title"]
        if title:
            title_key = re.sub(r"\s+", "", title)
            first_line, _sep, rest = content.partition("\n")
            if title_key and re.sub(r"\s+", "", first_line) == title_key:
                content = rest.lstrip(" \n·-–—:")
            elif content.startswith(title):
                content = content[len(title) :].lstrip(" \n·-–—:")

        notice["content"] = content

    return notice
