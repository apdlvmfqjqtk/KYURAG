import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx

from kyurag import media

ARTICLE = "https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000583/selectBoardArticle.do?nttId=1"
HTML = """<img src="/outside.gif"><div class="bbs-view-content">
 <img src="/utl/web/imageSrc.do?path=ab&amp;physical=cd">
 <img src="https://other.invalid/file"><img src="/poster.jpg">
 <img src="/utl/web/imageSrc.do?path=ab&amp;physical=cd">
 <a href="/guide.pdf">설명서</a></div>
 <a href="javascript:fn_egov_downFile('FILE_001','0')">지원서.hwp</a>"""


class MediaTests(unittest.TestCase):
    def test_snapshot_retries_transient_windows_lock(self):
        from json import loads
        from unittest.mock import patch

        real = Path.replace
        retries = []

        def write(source, destination):
            retries.append(source)
            if len(retries) < 3:
                raise PermissionError("locked")
            return real(source, destination)

        with TemporaryDirectory() as tmp, patch.object(Path, "replace", write):
            target = Path(tmp) / "index.json"
            media.save_json(target, {"한국어": "원문"})
            self.assertEqual(
                loads(target.read_text(encoding="utf8")), {"한국어": "원문"}
            )
            self.assertEqual(len(retries), 3)

    def test_archive_and_wrong_mime_identification(self):
        self.assertEqual(
            media.suffix_for(b"PK\x03\x04", "application/x-zip-compressed", "포스터"),
            ".zip",
        )
        self.assertEqual(
            media.suffix_for(b"PK\x03\x04", "application/octet-stream", "안내.hwpx"),
            ".hwpx",
        )
        self.assertEqual(
            media.suffix_for(
                b"\x89PNG\r\n\x1a\n", "application/octet-stream", "본문 이미지"
            ),
            ".png",
        )

    def test_web_assets_stay_in_policy_and_cache(self):
        def serve(req):
            if req.url.path == "/robots.txt":
                return httpx.Response(
                    200,
                    text="User-agent: *\r\r\nDisallow: /*.pdf$\r\r\nDisallow: /*.jpg$\r\r\n",
                )
            if str(req.url) == ARTICLE:
                return httpx.Response(200, content=HTML.encode())
            if req.url.path == "/utl/web/imageSrc.do":
                return httpx.Response(
                    200,
                    content=b"\x89PNG\r\n\x1a\n1",
                    headers={"Content-Type": "image/png"},
                )
            self.fail(str(req.url))

        with (
            TemporaryDirectory() as tmp,
            httpx.Client(transport=httpx.MockTransport(serve)) as client,
        ):
            store = Path(tmp)
            site = media.Site(client)
            doc = {"id": "1", "url": ARTICLE, "kind": "notice"}
            first = media.collect(site, doc, store)
            self.assertEqual(
                [f["status"] for f in first["files"]].count("downloaded"), 1
            )
            self.assertEqual(len(first["files"]), 4)
            self.assertEqual(
                [f["name"] for f in first["files"] if f["status"] == "manual"],
                ["지원서.hwp"],
            )
            self.assertEqual(
                sum(f["status"] == "restricted" for f in first["files"]), 2
            )
            self.assertTrue((store / first["files"][0]["file"]).is_file())
            self.assertEqual(media.collect(None, doc, store), first)
