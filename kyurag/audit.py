"""파일 이름과 원문 주소, 검색 가능 여부를 로컬에서 대조한다."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from .catalog import ROOT, documents, load_data, search_units

LABELS = {
    "manual": "원본 필요",
    "restricted": "자동 수집 제한",
    "error": "처리 실패",
    "missing": "파일 없음",
    "unsupported": "미지원",
    "empty": "인식된 문자 없음",
    "indexed": "검색 가능",
}
COLUMNS = [
    "공지번호",
    "자료명",
    "파일명",
    "상태",
    "구간 수",
    "사유",
    "학교 원문",
    "직접 추가할 폴더",
]


def safe(value):
    text = str(value)
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text


def inventory(docs):
    rows = []
    stats = Counter()
    digests = set()
    for doc in docs:
        for f in doc["files"]:
            ok = f["status"] == "indexed"
            if ok:
                digests.add(f["digest"])
            stats["indexed" if ok else "unavailable"] += 1
            rows.append(
                [
                    doc["id"],
                    doc["title"],
                    f["name"],
                    LABELS.get(f["status"], "기타"),
                    len(f.get("parts", [])),
                    f.get("reason", ""),
                    doc["url"],
                    "" if ok else "attachments/" + doc["id"] + "/",
                ]
            )
    stats["unique"] = len(digests)
    return rows, stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--public",
        action="store_true",
        help="직접 추가한 자료를 제외한 배포용 현황 작성",
    )
    args = parser.parse_args()
    docs = [d for d in documents() if d["kind"] != "schedule"]
    if args.public:
        public = load_data(ROOT / "data/materials.json")
        for d in docs:
            d["files"] = public.get(d["id"], [])
    seen = Counter()
    for d in docs:
        path = ROOT / "cache/media/posts" / (d["id"] + ".json")
        if path.is_file():
            seen[json.loads(path.read_text(encoding="utf-8"))["status"]] += 1
    rows, stats = inventory(docs)
    files = defaultdict(Counter)
    for d in docs:
        for f in d["files"]:
            ext = Path(f["name"]).suffix.lower()
            kind = {".hwp": "HWP", ".hwpx": "HWPX", ".pdf": "PDF", ".zip": "ZIP"}.get(
                ext
            )
            if not kind:
                kind = (
                    "이미지"
                    if ext
                    in {
                        ".jpg",
                        ".jpeg",
                        ".png",
                        ".gif",
                        ".bmp",
                        ".webp",
                        ".tiff",
                        ".tif",
                    }
                    else "기타"
                )
            files[kind][f["status"]] += 1
    report = [
        "# 첨부파일 처리 현황",
        "",
        f"공지와 안내 {len(docs):,}건 중 원문 조회 성공 {seen['ok']:,}건 · 실패 {seen['error']:,}건 · 미확인 {len(docs) - seen.total():,}건",
        "",
        f"파일 참조 {len(rows):,}개 중 검색 가능 {stats['indexed']:,}개 · 미포함 {stats['unavailable']:,}개",
        f"같은 내용의 파일을 한 번만 세면 검색 가능한 원본은 {stats['unique']:,}개다.",
        f"파일의 쪽과 구역, 이미지에서 얻은 검색 단위는 {sum('evidence' in d for d in search_units(docs)):,}개다.",
        "",
        "| 종류 | 발견 | 검색 가능 | 원본 필요 | 텍스트 없음 | 오류·기타 |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for kind in ("이미지", "PDF", "HWP", "HWPX", "ZIP", "기타"):
        c = files[kind]
        manual = c["manual"] + c["restricted"]
        other = c.total() - c["indexed"] - manual - c["empty"]
        report.append(
            f"| {kind} | {c.total()} | {c['indexed']} | {manual} | {c['empty']} | {other} |"
        )
    report += [
        "",
        "학교 원문의 본문 이미지와 첨부 목록을 기준으로 집계했다. 같은 원본이 여러 위치에서 쓰이면 각각 집계된다. 파일명이나 링크만 확인한 경우에는 내용을 검색할 수 없다.",
        "‘검색 가능’은 한 구간 이상 읽었다는 뜻이다. 표의 읽기 순서나 문자 인식 정확도는 보장하지 않는다.",
        "제한된 첨부는 학교에서 직접 받은 뒤 공지별 폴더에 넣고 index_files.bat을 실행한다. 상태와 원문 주소는 cache/files.csv에서 확인할 수 있다.",
    ]
    folder = ROOT / ("docs" if args.public else "cache")
    folder.mkdir(exist_ok=True)
    (folder / "coverage.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    if not args.public:
        with (folder / "files.csv").open("w", encoding="utf-8-sig", newline="") as fp:
            writer = csv.writer(fp)
            writer.writerow(COLUMNS)
            writer.writerows([safe(x) for x in row] for row in rows)
    print("\n".join(report[2:7]))


if __name__ == "__main__":
    main()
