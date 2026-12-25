import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from kyurag import update


class RefreshTests(TestCase):
    def test_list_rejects_cross_board_and_foreign_links(self):
        page = """
        <a href="/cop/bbs/BBSMSTR_000000000583/selectBoardArticle.do?nttId=5">배너</a>
        <a href="https://invalid.org/cop/bbs/BBSMSTR_000000000584/selectBoardArticle.do?nttId=6">외부</a>
        <a href="/cop/bbs/BBSMSTR_000000000584/selectBoardArticle.do?nttId=7&amp;pageIndex=1">학사</a>
        <a href="/cop/bbs/BBSMSTR_000000000584/selectBoardArticle.do?nttId=7">중복</a>
        """
        self.assertEqual(list(update.article_links(page, 584)), ["7"])

    def test_only_title_body_and_date(self):
        page = """
        <table><tr><th>제목</th><td>수강신청 안내</td></tr>
        <tr><th>등록일</th><td>2026-12-01</td></tr></table>
        <div class="bbs-view-content"><p>수강신청 안내</p><p>신청\u200b 기간</p></div>
        <a href="javascript:fn_egov_downFile('foo')">안내문</a>
        """
        item = update.detail(page)
        self.assertEqual(item["date"], "2026-12-01")
        self.assertEqual(item["content"], "신청 기간")
        self.assertTrue(item["has_attachment"])
        self.assertIsNone(update.detail("<p>페이지 오류</p>"))

    def test_merge_retains_unrelated_records(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "data.json"
            path.write_text('[{"ntt_id":"a"},{"ntt_id":"b"}]', encoding="utf-8")
            update.merge(path, [{"ntt_id": "a", "date": "2026-03-01"}])
            update.merge(path, [{"ntt_id": "a", "date": "2026-03-01"}])
            self.assertEqual(
                json.loads(path.read_text(encoding="utf-8")),
                [{"ntt_id": "a", "date": "2026-03-01"}, {"ntt_id": "b"}],
            )

    def test_schedule_keeps_month_across_rows(self):
        html = """<div class="schedule_table_web"><table>
        <tr><td>3월</td><td>02</td><td>개강</td></tr>
        <tr><td>03 ~ 09</td><td>정정기간</td></tr></table></div>"""
        (row,) = update.schedule(html, 2026)
        self.assertEqual(row["ntt_id"], "haksa_2026_3")
        self.assertIn("03 ~ 09: 정정기간", row["content"])
