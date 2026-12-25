"""공개 게시글의 본문 이미지와 첨부 목록을 수집한다. 중단 후 재실행 가능."""

import argparse
import hashlib
import json
import re
import tempfile
import time
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

import httpx
from bs4 import BeautifulSoup
from protego import Protego

from .catalog import ROOT, documents
from .update import BASE

STORE = ROOT / "cache/media"
AGENT = "KYURAG"
EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".gif",
    ".bmp",
    ".webp",
    ".tif",
    ".tiff",
    ".pdf",
    ".hwp",
    ".hwpx",
}
TYPES = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/gif": ".gif",
    "image/bmp": ".bmp",
    "image/webp": ".webp",
    "image/tiff": ".tif",
    "application/pdf": ".pdf",
    "application/x-hwp": ".hwp",
    "application/hwp+zip": ".hwpx",
}
MAX_BYTES = 32 * 1024 * 1024
EXTENSIONS.add(".zip")


def suffix_for(data, mime, name):
    suffix = Path(name).suffix.lower()
    if data.startswith(b"PK\x03\x04"):
        return ".hwpx" if suffix == ".hwpx" or mime == "application/hwp+zip" else ".zip"
    for magic, ext in [
        (b"\x89PNG\r\n\x1a\n", ".png"),
        (b"\xff\xd8\xff", ".jpg"),
        (b"GIF8", ".gif"),
        (b"%PDF-", ".pdf"),
        (b"\xd0\xcf\x11\xe0", ".hwp"),
    ]:
        if data.startswith(magic):
            return ext
    return TYPES.get(mime.strip(), suffix)


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        dir=path.parent, delete=False, suffix=".tmp", mode="w", encoding="utf8"
    ) as stream:
        tmp = Path(stream.name)
        stream.write(json.dumps(data, ensure_ascii=False, indent=2))
    try:
        for attempt in range(9):
            try:
                tmp.replace(path)
                break
            except PermissionError:
                if attempt == 8:
                    raise
                # Windows에서 기존 파일을 읽는 중일 때 잠깐 기다린다.
                time.sleep(min(0.05 * 2**attempt, 1))
    finally:
        tmp.unlink(missing_ok=True)


class Site:
    def __init__(self, client):
        self.client = client
        robot = client.get(BASE + "/robots.txt").raise_for_status()
        self.rules = Protego.parse(robot.text.replace("\r", "\n"))
        self.gap = max(1, self.rules.crawl_delay(AGENT) or 1)
        self.last = time.monotonic()

    def allowed(self, url):
        p = urlsplit(url)
        path = unquote(p.path)
        return (
            p.scheme == "https"
            and p.netloc == "www.konyang.ac.kr"
            and self.rules.can_fetch(url, AGENT)
            and self.rules.can_fetch(BASE + path, AGENT)
            and not re.search(r"/(?:filedown|filedownload)\.do$", path, re.IGNORECASE)
        )

    def get(self, url):
        if not self.allowed(url):
            raise ValueError("restricted")
        time.sleep(max(0, self.gap - (time.monotonic() - self.last)))
        self.last = time.monotonic()
        with self.client.stream("GET", url, follow_redirects=False) as response:
            if response.status_code in (429, 503):
                raise SystemExit("학교 서버가 혼잡합니다. 잠시 후 다시 실행하세요.")
            response.raise_for_status()
            body = bytearray()
            for chunk in response.iter_bytes(65536):
                if len(body) + len(chunk) > MAX_BYTES:
                    raise ValueError("size_limit")
                body.extend(chunk)
            return bytes(body), response.headers.get("Content-Type", "").partition(";")[
                0
            ].lower()


def links(html, doc):
    soup = BeautifulSoup(html, "html.parser", from_encoding="utf-8")
    body = soup.select_one(
        ".bbs-view-content" if doc["kind"] == "notice" else "#contents"
    )
    if body is None:
        raise ValueError("missing_body")
    seen = set()
    for tag in body.select("img[src],a[href]"):
        image = tag.name == "img"
        href = tag.get("src" if image else "href", "").strip()
        if not href or href.lower().startswith(("data:", "javascript:")):
            continue
        url = urljoin(doc["url"], href).split("#")[0]
        parts = urlsplit(url)
        path = Path(unquote(parts.path))
        if not image and path.suffix.lower() not in EXTENSIONS:
            continue
        if not url.startswith(BASE + "/") or url in seen:
            continue
        seen.add(url)
        name = (
            path.name
            if path.suffix.lower() in EXTENSIONS
            else f"본문 이미지 {len(seen)}"
        )
        yield {"url": url, "name": name, "image": image}
    for tag in soup.select(
        'a[href*="fn_egov_downFile"],a[onclick*="fn_egov_downFile"],a[href*="FileDown.do"]'
    ):
        filename = tag.get_text(" ", strip=True)
        if filename and filename not in seen:
            seen.add(filename)
            yield {"name": filename, "status": "manual"}


def collect(site, doc, store=STORE, refresh=False):
    path = store / "posts" / (doc["id"] + ".json")
    if path.exists() and not refresh:
        record = json.loads(path.read_text(encoding="utf-8"))
        if record.get("status") == "ok" and all(
            f["status"] not in ("error", "unsupported")
            and ("file" not in f or (store / f["file"]).exists())
            for f in record["files"]
        ):
            return record
    record = {"id": doc["id"], "files": [], "status": "ok"}
    try:
        html, _ = site.get(doc["url"])
        for item in links(html, doc):
            record["files"].append(item)
            if "status" in item:
                continue
            url = item["url"]
            if not site.allowed(url):
                item["status"] = "restricted"
                continue
            try:
                data, mime = site.get(url)
                suffix = suffix_for(data, mime, item["name"])
                if suffix not in EXTENSIONS or mime.startswith("text/") or not data:
                    item["status"] = "unsupported"
                    continue
                digest = hashlib.sha256(data).hexdigest()
                target = store / "objects" / (digest + suffix)
                target.parent.mkdir(exist_ok=True, parents=True)
                if not target.exists():
                    target.write_bytes(data)
                if not Path(item["name"]).suffix:
                    item["name"] += suffix
                item.update(
                    file=target.relative_to(store).as_posix(), status="downloaded"
                )
            except (httpx.HTTPError, ValueError) as error:
                item.update(status="error", reason=type(error).__name__)
    except (httpx.HTTPError, ValueError) as error:
        record.update(status="error", reason=str(error)[:160])
    save_json(path, record)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--guides", action="store_true")
    args = parser.parse_args()
    docs = [
        d
        for d in documents(include_files=False)
        if d["kind"] == "notice" or (args.guides and d["kind"] == "guide")
    ]
    docs.sort(key=lambda d: (not d["content"], d["date"], d["id"]), reverse=True)
    counts = Counter()
    with httpx.Client(headers={"User-Agent": AGENT + "/1.0"}, timeout=20) as client:
        site = Site(client)
        for i, doc in enumerate(docs[: args.limit], 1):
            record = collect(site, doc, refresh=args.refresh)
            counts[record["status"]] += 1
            counts.update(f["status"] for f in record["files"])
            if i % 20 == 0 or i == 1 or i == len(docs):
                print(i, len(docs), dict(counts), flush=True)
    print("완료", dict(counts))


if __name__ == "__main__":
    main()
