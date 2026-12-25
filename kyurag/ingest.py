"""PC에서 파일을 읽고 페이지/구역별 텍스트만 별도 색인에 쓴다."""

import argparse
import hashlib
import json
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

from .catalog import ROOT, documents, load_data
from .extractors import MAX_FILE, extract_file
from .media import STORE, save_json

INPUT = ROOT / "attachments"
PUBLIC = ROOT / "data/materials.json"
PRIVATE = ROOT / "cache/local-materials.json"


def digest(path):
    if path.stat().st_size > MAX_FILE:
        return None
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def process(path):
    try:
        return {"parts": extract_file(path), "status": "indexed"}
    except Exception as exc:  # noqa: BLE001 - 각 문서 파서를 분리하는 작업 경계
        # 한 파일의 파싱 오류로 전체 작업이 중단되지 않게 한다.
        detail = str(exc) if isinstance(exc, ValueError) else type(exc).__name__
        return {
            "status": "empty" if detail == "no_text" else "error",
            "reason": detail[:100],
        }


def index(
    store, local, known, pool=None, retry=False, public=None, existing_only=False
):
    files = defaultdict(dict)
    names = defaultdict(set)
    if public:
        for post, group in load_data(public, {}).items():
            if post in known:
                files[post] = {item["name"]: item for item in group}
    for path in [] if existing_only else sorted((store / "posts").glob("*.json")):
        if path.stem not in known:
            continue
        record = json.loads(path.read_text(encoding="utf-8"))
        if record.get("status") == "error":
            continue
        files.pop(path.stem, None)
        for f in record["files"]:
            name = f["name"]
            item = {"name": name, "status": f["status"]}
            if f.get("file"):
                location = (store / f["file"]).resolve()
                if (
                    location.is_relative_to((store / "objects").resolve())
                    and location.is_file()
                ):
                    item["path"] = location
                else:
                    item["status"] = "missing"
            files[path.stem][name] = item
    for post, group in files.items():
        for name in group:
            names[name.casefold()].add(post)
    if local and local.is_dir():
        for path in local.rglob("*"):
            if (
                not path.is_file()
                or path.name.startswith(".")
                or not path.resolve().is_relative_to(local.resolve())
            ):
                continue
            post = path.parent.name
            if path.parent == local and len(names[path.name.casefold()]) == 1:
                post = next(iter(names[path.name.casefold()]))
            if post not in known:
                print("공지 번호 확인 필요", path.name)
                continue
            name = next(
                (k for k in files[post] if k.casefold() == path.name.casefold()),
                path.name,
            )
            files[post][name] = {"name": name, "path": path, "local": True}
    pending = {}
    for group in files.values():
        for item in group.values():
            path = item.pop("path", None)
            if not path:
                continue
            key = digest(path) if item.get("local") else path.stem
            if key is None:
                item.update(status="error", reason="file_size_limit")
                continue
            item["digest"] = key
            cached = store / "extracted" / (key + ".json")
            if cached.exists():
                output = json.loads(cached.read_text(encoding="utf-8"))
                if not retry or output["status"] == "indexed":
                    item.update(output)
                    continue
            if key not in pending:
                pending[key] = (
                    cached,
                    pool.submit(process, path) if pool else process(path),
                    [],
                )
            pending[key][2].append(item)
    for n, (cached, job, items) in enumerate(pending.values(), 1):
        result = job.result() if pool else job
        save_json(cached, result)
        for item in items:
            item.update(result)
        if n % 20 == 0:
            print(f"추출 {n} / {len(pending)}", flush=True)
    return {key: list(group.values()) for key, group in files.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", choices=[1, 2, 3], type=int, default=2)
    parser.add_argument(
        "--retry", action="store_true", help="빈 결과와 실패 파일 다시 처리"
    )
    parser.add_argument(
        "--local-only",
        action="store_true",
        help="공개 색인을 유지하고 개인 파일만 갱신",
    )
    parser.add_argument(
        "--watch",
        action="store_true",
        help="수집 중 새 자료를 감지하고 3분간 변화 없으면 종료",
    )
    args = parser.parse_args()
    ids = {d["id"] for d in documents(include_files=False) if d["kind"] != "schedule"}
    last = None
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        while True:
            current = sum(1 for _ in (STORE / "posts").glob("*.json"))
            if current != last:
                if not args.local_only:
                    # 배포된 공개 색인에는 사용자 원본이나 파일 경로를 저장하지 않는다.
                    save_json(
                        PUBLIC, index(STORE, None, ids, pool, args.retry, public=PUBLIC)
                    )
                data = index(
                    STORE,
                    INPUT,
                    ids,
                    pool,
                    args.retry,
                    public=PUBLIC,
                    existing_only=True,
                )
                items = {k: [f for f in v if f.get("local")] for k, v in data.items()}
                save_json(PRIVATE, {k: v for k, v in items.items() if v})
                stats = Counter(f["status"] for group in data.values() for f in group)
                print(current, dict(stats), flush=True)
                last = current
                idle = time.monotonic()
            if not args.watch or time.monotonic() - idle > 180 or current >= len(ids):
                break
            time.sleep(8)


if __name__ == "__main__":
    main()
