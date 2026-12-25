"""건양대 게시판과 학사일정을 수집해 로컬 스냅샷에 병합한다."""

import argparse
import json
import re
import time
from collections import defaultdict
from urllib.parse import parse_qs, urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import httpx
from bs4 import BeautifulSoup

from .catalog import NOTICES, PAGES, load_data
from .normalize import normalize_notice, normalize_text

BASE = "https://www.konyang.ac.kr"
SCHEDULE = BASE + "/prog/schedule/kor/sub06_01_01_01/3/haksa.do"
BOARDS = {
    583: "일반공지",
    584: "학사공지",
    585: "장학·학자금",
    587: "비교과",
    588: "교내채용",
    589: "교외소식",
    842: "행사",
    843: "특강",
    883: "학생소식",
    1123: "정보통신원(IT·WiFi)",
    1153: "기숙사",
    1381: "취업소식",
    1711: "공고",
    579: "서식자료",
}


def board_path(number):
    return f"/cop/bbs/BBSMSTR_{number:012d}/"


def article_links(html, number):
    links = {}
    for a in BeautifulSoup(html, "html.parser").select(
        'a[href*="selectBoardArticle.do"]'
    ):
        url = urljoin(BASE, a["href"])
        parts = urlsplit(url)
        if parts.scheme != "https" or parts.netloc != urlsplit(BASE).netloc:
            continue
        if parts.path != board_path(number) + "selectBoardArticle.do":
            continue
        key = parse_qs(parts.query).get("nttId", [""])[0]
        if key.isdigit():
            links.setdefault(key, url)
    return links


def detail(html):
    soup = BeautifulSoup(html, "html.parser")
    fields = {
        th.get_text(strip=True): td.get_text(" ", strip=True)
        for th in soup.select("th")
        if (td := th.find_next_sibling("td"))
    }
    date = re.search(r"\d{4}-\d\d-\d\d", fields.get("등록일", ""))
    if not (fields.get("제목") and date):
        return None
    body = soup.select_one(".bbs-view-content")
    return normalize_notice(
        {
            "title": fields["제목"],
            "date": date[0],
            "content": body.get_text("\n", strip=True) if body else "",
            "has_attachment": bool(
                soup.select_one('a[href*="fn_egov_downFile"], a[href*="FileDown.do"]')
            ),
        }
    )


def schedule(html, year):
    months = defaultdict(list)
    month = None
    for row in BeautifulSoup(html, "html.parser").select(".schedule_table_web tr"):
        cells = [
            normalize_text(c.get_text(" ", strip=True)) for c in row.select("td, th")
        ]
        if len(cells) == 3 and (m := re.fullmatch(r"(\d{1,2})\s*월?", cells[0])):
            month = int(m[1])
        if month and len(cells) in (2, 3) and re.match(r"\d", cells[-2]):
            months[month].append(f"{cells[-2]}: {cells[-1]}")
    for number, rows in months.items():
        title = f"{year}학년도 {number}월 학사일정"
        yield {
            "ntt_id": f"haksa_{year}_{number}",
            "title": title,
            "date": str(year),
            "board": "학사일정",
            "url": SCHEDULE,
            "has_attachment": False,
            "content": "\n".join([title, *rows]),
        }


def merge(path, updates):
    if not updates:
        return
    records = {row["ntt_id"]: row for row in load_data(path)}
    records.update({row["ntt_id"]: row for row in updates})
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(
        json.dumps(list(records.values()), ensure_ascii=False, indent=4),
        encoding="utf-8",
    )
    tmp.replace(path)


class School:
    """학교 내부의 목록·본문·안내 페이지만 요청하고 리다이렉트를 따라가지 않는다."""

    def __init__(self, client):
        self.client = client
        self.rules = RobotFileParser()
        robots = client.get(BASE + "/robots.txt").raise_for_status()
        self.rules.parse(robots.text.splitlines())
        self.delay = max(1, self.rules.crawl_delay("KYURAG") or 1)
        self.last = time.monotonic()
        self.errors = 0

    def fetch(self, url, data=None):
        if not url.startswith(BASE + "/") or not self.rules.can_fetch("KYURAG", url):
            return None
        time.sleep(max(0, self.delay - (time.monotonic() - self.last)))
        self.last = time.monotonic()
        try:
            resp = self.client.post(url, data=data) if data else self.client.get(url)
            resp.raise_for_status()
            return resp.content
        except httpx.HTTPError as exc:
            self.errors += 1
            print(f"요청 실패 {type(exc).__name__} {url}", flush=True)
            return None

    def notices(self, pages):
        known = {d["ntt_id"] for d in load_data(NOTICES)}
        for number, board in BOARDS.items():
            new = []
            for i in range(1, pages + 1):
                url = BASE + board_path(number) + f"selectBoardList.do?pageIndex={i}"
                if not (html := self.fetch(url)):
                    break
                links = article_links(html, number)
                if not links:
                    print(f"{board} 목록을 확인할 수 없습니다.")
                    self.errors += 1
                    break
                for key, link in links.items():
                    if key in known:
                        continue
                    if not (body := self.fetch(link)):
                        continue
                    if item := detail(body):
                        new.append(dict(item, ntt_id=key, url=link, board=board))
                        known.add(key)
                    else:
                        self.errors += 1
                        print(f"상세 형식 확인 필요 {key}", flush=True)
            merge(NOTICES, new)
            print(f"{board} +{len(new)}건", flush=True)

    def guides(self):
        updates = []
        for row in load_data(PAGES):
            if not re.fullmatch(
                re.escape(BASE) + r"/(?:kor|bus)/[\w/-]+\.do", row["url"]
            ):
                continue
            if not (html := self.fetch(row["url"])):
                continue
            soup = BeautifulSoup(html, "html.parser")
            body = soup.select_one("#contents") or soup.select_one(".content")
            if not body:
                continue
            for tag in body.select("script, style, .board_butt, ul.basic_tab"):
                tag.decompose()
            text = normalize_text(body.get_text("\n", strip=True))
            if len(text) >= 150:
                updates.append(dict(row, content=text))
        merge(PAGES, updates)
        print(f"학교 안내 {len(updates)}건 확인")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pages", type=int, default=1, help="게시판별 조회 페이지 수. 0은 건너뛰기"
    )
    parser.add_argument("--year", type=int, help="갱신할 학년도")
    parser.add_argument(
        "--guides", action="store_true", help="기존 학교 안내 본문도 갱신"
    )
    args = parser.parse_args()
    with httpx.Client(headers={"User-Agent": "KYURAG/1.0"}, timeout=12) as client:
        site = School(client)
        if args.pages > 0:
            site.notices(args.pages)
        if args.year:
            html = site.fetch(
                SCHEDULE,
                {
                    "schedule_seq": "3",
                    "rdate": f"{args.year}-03-01",
                    "submitTy": "검색",
                },
            )
            rows = list(schedule(html, args.year)) if html else []
            if len(rows) == 12:
                merge(PAGES, rows)
                print(f"{args.year}학년도 갱신 완료")
            else:
                site.errors += 1
                print("학사일정 12개월을 확인할 수 없어 기존 자료를 유지합니다.")
        if args.guides:
            site.guides()
        if site.errors:
            raise SystemExit(
                f"실패 {site.errors}건. 수집에 성공한 자료만 반영했습니다."
            )


if __name__ == "__main__":
    main()
