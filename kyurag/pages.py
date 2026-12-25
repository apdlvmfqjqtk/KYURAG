"""GitHub Pages 전용 산출물. 공개 스냅샷만 읽고 원본 파일과 서버 환경은 제외한다."""

import gzip
import hashlib
import json
import math
import shutil
from collections import Counter
from pathlib import Path

from .calendar import describe, events_from
from .catalog import ROOT, documents, search_units, summary
from .search import compact, grams

DIM = 64
DEST = ROOT / "data/pages.e5"


def fingerprint():
    return hashlib.sha256(
        b"".join(
            (ROOT / "data" / (name + ".json.gz")).read_bytes()
            for name in ("konyang_notices", "konyang_pages", "materials")
        )
    ).digest()


def pack(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()


def build(site):
    assets = site / "static"
    assets.mkdir(parents=True, exist_ok=True)
    (assets / "vendor").mkdir(exist_ok=True)
    for filename in [
        "app.js",
        "pages.js",
        "worker.js",
        "search.js",
        "schedule.js",
        "mark.svg",
        "campus.svg",
        "widget.js",
        "vendor/icons.svg",
        "vendor/lucide-license.txt",
        "vendor/pretendard-license.txt",
        "vendor/kyu-ui.woff2",
    ]:
        shutil.copyfile(ROOT / "static" / filename, assets / filename)
    for name in ("index.html", "style.css", "demo.html"):
        text = (ROOT / "static" / name).read_text(encoding="utf8")
        if name == "index.html":
            text = text.replace("AI 채팅", "질문하기")
            text = text.replace("<html ", "<html data-pages ").replace(
                '"/static/', '"static/'
            )
        if name == "demo.html":
            text = text.replace('"/static/', '"./')
        text = text.replace("vendor/font.woff2", "vendor/kyu-ui.woff2").replace(
            "Pretendard", "KyuUI"
        )
        (site / name if name == "index.html" else assets / name).write_text(
            text, encoding="utf8"
        )
    (site / ".nojekyll").touch()
    docs = list(documents(published=True))
    entries = []
    df = Counter()
    events = []
    for d in search_units(docs):
        if d["kind"] == "schedule":
            events.extend(
                {**event, "label": describe(event)} for event in events_from(d)
            )
            continue
        evidence = d.get("evidence")
        title = compact(d["title"]) + (compact(evidence["name"]) if evidence else "")
        df.update(set(grams(title)) | set(grams(compact(d["content"]))))
        entries.append([d.get("parent_id", d["id"]), evidence])
    raw = DEST.read_bytes()
    if raw[:32] != fingerprint() or len(raw) - 32 != len(entries) * DIM:
        raise ValueError(
            "공개 자료가 변경되어 python -m kyurag.browser_vectors 실행이 필요합니다."
        )
    (site / "similarity.bin").write_bytes(raw[32:])
    notices = sorted(
        [summary(d) for d in docs if d["kind"] == "notice"],
        key=lambda d: (d["date"], int(d["id"])),
        reverse=True,
    )
    meta = {
        "app": "KYURAG",
        "llm_mode": "local",
        "requested_provider": "local",
        "search": "browser",
        "latest": notices[0]["date"],
        "counts": Counter(d["kind"] for d in docs),
        "boards": list(dict.fromkeys(d["board"] for d in notices)),
        "vector_chunks": len(entries),
        "materials": Counter(f["status"] for d in docs for f in d["files"]),
    }
    (site / "start.json").write_bytes(pack({"health": meta, "latest": notices[:5]}))
    (site / "calendar.json").write_bytes(
        pack({"events": sorted(events, key=lambda e: e["start"])})
    )
    idf = {
        k: round(math.log((len(entries) + 1) / (n + 1)), 5)
        for k, n in sorted(df.items())
        if n > 1
    }
    payload = pack({"docs": docs, "units": entries, "idf": idf})
    (site / "records.bin").write_bytes(gzip.compress(payload, compresslevel=9, mtime=0))
    print(
        f"Pages · 자료 {len(docs)}건 · 구간 {len(entries)}개 · 색인 {(site / 'records.bin').stat().st_size:,} 바이트"
    )


if __name__ == "__main__":
    build(Path("_site"))
