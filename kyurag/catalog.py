"""서버와 인덱서가 같은 JSON 스냅샷을 읽는다."""

import gzip
import json
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
NOTICES = ROOT / "data/konyang_notices.json"
PAGES = ROOT / "data/konyang_pages.json"
VECTOR_DB = ROOT / "cache/e5.sqlite"
MATERIALS = ROOT / "data/materials.json"
LOCAL_MATERIALS = ROOT / "cache/local-materials.json"


def load_data(path, default=None):
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    archive = path.with_suffix(path.suffix + ".gz")
    if default is not None and not archive.is_file():
        return default
    return json.loads(gzip.decompress(archive.read_bytes()))


def linked_files(published=False):
    groups = {}
    for path in (MATERIALS,) if published else (MATERIALS, LOCAL_MATERIALS):
        data = (
            json.loads(gzip.decompress(path.with_suffix(".json.gz").read_bytes()))
            if published
            else load_data(path, {})
        )
        for key, items in data.items():
            group = groups.setdefault(key, {})
            for item in items:
                group[item["name"]] = item
    return {k: list(group.values()) for k, group in groups.items()}


def documents(include_files=True, *, published=False):
    materials = linked_files(published) if include_files else {}
    for path in (NOTICES, PAGES):
        rows = (
            json.loads(gzip.decompress(path.with_suffix(".json.gz").read_bytes()))
            if published
            else load_data(path)
        )
        for row in rows:
            url = urlsplit(row["url"])
            if url.scheme != "https" or url.netloc != "www.konyang.ac.kr":
                continue
            if path == NOTICES:
                kind = "notice"
            elif row["board"] == "학사일정":
                kind = "schedule"
                row["title"] = row["title"].split(" 주요일정")[0]
                month = int(row["ntt_id"].split("_")[-1])
                if month < 3:
                    row["title"] = (
                        f"{int(row['date']) + 1}년 {month}월 학사일정 ({row['date']}학년도)"
                    )
            else:
                kind = "guide"
            if row["content"] == "본문 없음":
                row["content"] = ""
            row["id"] = row.pop("ntt_id")
            files = materials.get(row["id"], [])
            yield {**row, "kind": kind, "files": files}


def search_units(docs):
    """같은 공지의 본문과 파일 각 쪽을 구분해 섞인 인용을 방지한다."""
    for doc in docs:
        yield doc
        seen = set()
        for i, file in enumerate(doc.get("files", [])):
            if file["status"] != "indexed":
                continue
            if digest := file.get("digest"):
                if digest in seen:
                    continue
                seen.add(digest)
            for j, part in enumerate(file["parts"]):
                if not part["text"].strip():
                    continue
                source = {
                    "name": file["name"],
                    "part": j,
                    "location": part["location"],
                    "method": part["method"],
                }
                if "confidence" in part:
                    source["confidence"] = part["confidence"]
                yield {
                    **doc,
                    "id": f"{doc['id']}:{i}:{j}",
                    "parent_id": doc["id"],
                    "content": part["text"],
                    "evidence": source,
                    "files": [],
                }


def summary(doc):
    out = {
        k: doc[k]
        for k in ("id", "title", "board", "url", "date", "kind", "has_attachment")
    }
    if "evidence" in doc:
        out.update(id=doc["parent_id"], evidence=doc["evidence"])
    return out
