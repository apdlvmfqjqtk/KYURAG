"""현재 PC의 원본과 캐시를 건드리지 않고 공개용 스냅샷을 만든다."""

import gzip
import json
import re
from urllib.parse import urlsplit

from .catalog import MATERIALS, NOTICES, PAGES

# 검색 자료에는 개인 연락처, 장문 식별번호, 본문 링크의 쿼리 문자열을 싣지 않는다.
HIDDEN = "[원문 확인]"
PATTERNS = [
    re.compile(
        r"(?<!\d)(?:\+82[-. ]?1|01)[016789][\s.()−–-]*\d{3,4}[\s.()−–-]*\d{4}(?!\d)"
    ),
    re.compile(r"(?<!\d)\d{6}\s*[-−–]\s*[1-8]\d{6}(?!\d)"),
    re.compile(r"(?<!\d)\d{9,}(?!\d)"),
    re.compile(r"(?<!\d)\d{2,6}[- ]\d{2,6}[- ]\d{5,8}(?:[- ]\d+)?(?!\d)"),
    re.compile(
        r"(?:인증코드|비밀번호|비번|password|passcode|접속코드|인증번호)[ \t]*[:：=_][ \t]*[a-z\d!@#$%^._*-]{4,}",
        re.IGNORECASE,
    ),
    re.compile(r"(?i)https?://[^\s<>]+[?#][^\s<>]*"),
    re.compile(
        r"(?i)https?://(?:forms\.gle|docs\.google\.com|open\.kakao\.com|meet\.google\.com|[\w.]*zoom\.us)/[^\s<>]*"
    ),
    re.compile(r"(?i)(?:학번|계좌번호)\s*[:：]?\s*\d{6,}"),
]
EMAIL = re.compile(r"[a-zA-Z\d._%+-]+@[a-zA-Z\d.-]+\.[a-zA-Z]{2,}")
# 공개된 교내 부서의 공용 접수 주소
OFFICES = {"kystartup@konyang.ac.kr"}


def redact(value):
    value = EMAIL.sub(lambda m: m[0] if m[0].lower() in OFFICES else HIDDEN, value)
    for p in PATTERNS:
        value = p.sub(HIDDEN, value)
    return value


def sanitize(name, records):
    if name == "materials.json":
        public = {}
        for key, files in records.items():
            selected = []
            for item in files:
                if item.get("local"):
                    continue
                record = {k: item[k] for k in ("status", "digest") if k in item}
                record["name"] = redact(item["name"])
                if "parts" in item:
                    record["parts"] = [
                        {
                            **{k: p[k] for k in ("method", "confidence") if k in p},
                            "location": redact(p.get("location", "")),
                            "text": redact(p["text"]),
                        }
                        for p in item["parts"]
                    ]
                selected.append(record)
            if selected:
                public[key] = selected
        return public
    public = []
    for row in records:
        url = urlsplit(row["url"])
        if url.scheme != "https" or url.netloc != "www.konyang.ac.kr":
            raise ValueError("학교 원문 주소 확인 필요")
        item = {k: row[k] for k in ("ntt_id", "date", "url", "board", "has_attachment")}
        item.update(title=redact(row["title"]), content=redact(row["content"]))
        public.append(item)
    return public


def main():
    for path in (NOTICES, PAGES, MATERIALS):
        if not path.is_file():
            raise SystemExit(f"로컬 원본 없음 · {path.name}")
        result = sanitize(path.name, json.loads(path.read_text(encoding="utf-8")))
        data = json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode()
        path.with_suffix(".json.gz").write_bytes(
            gzip.compress(data, compresslevel=9, mtime=0)
        )
        print(path.name, len(result))


if __name__ == "__main__":
    main()
