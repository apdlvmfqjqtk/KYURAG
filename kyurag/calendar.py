"""3월에 시작하는 학년도와 실제 달력의 날짜를 구분한다."""

import re
from datetime import date


def events_from(doc):
    _, year, month = doc["id"].split("_")
    month = int(month)
    year = int(year) + (month < 3)
    for line in doc["content"].splitlines():
        parts = re.fullmatch(r"(\d+)(?:\s*~\s*(?:(\d+)\.)?(\d+))?:\s*(.+)", line)
        if not parts:
            continue
        day, until_month, until_day, title = parts.groups()
        last = int(until_month or month)
        start = date(year, month, int(day))
        end = date(year + (last < month), last, int(until_day or day))
        yield {
            "start": start.isoformat(),
            "end": end.isoformat(),
            "title": title,
            "id": doc["id"],
        }


def describe(event):
    start, end = (date.fromisoformat(event[key]) for key in ("start", "end"))
    result = f"{start.year}년 {start.month}월 {start.day}일"
    if start != end:
        result += " ~ "
        if end.year != start.year:
            result += f"{end.year}년 "
        if end.month != start.month:
            result += f"{end.month}월 "
        result += f"{end.day}일"
    return result + "  " + event["title"]


def semester(today):
    return today.year - (today.month < 3), 1 if 3 <= today.month <= 7 else 2


def select_events(events, question, today, forced=False):
    """일정 질문이 아니면 None, 해당 일정이 없으면 빈 목록을 반환한다."""
    q = re.sub(r"\s+", "", question)
    q = q.replace("겨울계절학기", "동계계절학기").replace(
        "여름계절학기", "하계계절학기"
    )
    q = re.sub(r"(20\d{2})-([12])(?!\d|학기|월)", r"\1년\2학기", q)
    q = q.replace("기말시험", "기말고사").replace("중간시험", "중간고사")
    q = (
        q.replace("개강일", "개강")
        .replace("종강일", "종강")
        .replace("졸업식", "학위수여")
    )
    q = q.replace("성적조회", "성적발표").replace("등록금납부", "등록기간")
    if re.search("성적(은|이)?(언제|나오는|발표)", q):
        q = "성적발표" + q
    topic = next(
        (
            word
            for word in (
                "수강신청",
                "중간고사",
                "기말고사",
                "종강",
                "개강",
                "성적발표",
                "성적공람",
                "이의신청",
                "계절학기",
                "등록기간",
                "학위수여",
                "휴업일",
                "학적변동",
                "개교기념일",
            )
            if word in q
        ),
        None,
    )
    month_match = re.search(r"(?<!\d)(1[0-2]|0?[1-9])월", q)
    month = int(month_match[1]) if month_match else None
    if "이번달" in q:
        month = today.month
    if not forced and not topic and "학사일정" not in q and not (month and "일정" in q):
        return None
    if (
        not forced
        and topic
        and re.search(
            "방법|어디|사이트|학점|메뉴|매뉴얼|로그인|서류|대상|문의|링크|특강|비용|신청서",
            q,
        )
    ):
        return None
    if forced and not topic and not month and "학사일정" not in q:
        return []
    year_match = re.search(r"(20\d{2})", q)
    academic, current = semester(today)
    year = int(year_match[1]) if year_match else (today.year if month else academic)
    if "내년" in q:
        year = today.year + 1
    elif "작년" in q:
        year = today.year - 1
    term = re.search(r"([12])학기", q)
    block = re.search(r"[1-4]TERM", q.upper())
    number = int(term[1]) if term else None
    if "다음학기" in q:
        number, year = 3 - current, academic + (current == 2)
    elif "이번학기" in q:
        number = current
    if (
        not number
        and not month
        and not year_match
        and not block
        and topic in ("개강", "종강", "중간고사", "기말고사", "성적발표")
    ):
        number = current
    upcoming = (
        topic == "수강신청"
        and not number
        and not month
        and not year_match
        and not re.search("작년|내년|올해|정정|포기", q)
    )
    matches = []
    for event in events:
        start = date.fromisoformat(event["start"])
        title = event["title"].replace(" ", "")
        if upcoming:
            if event["end"] < today.isoformat():
                continue
        elif month:
            calendar_year = year + (month < 3 and "학년도" in q)
            if (start.year, start.month) != (calendar_year, month):
                continue
        elif topic and (event_year := re.search(r"(20\d{2})학년도", title)):
            if int(event_year[1]) != year:
                continue
        elif not event["id"].startswith(f"haksa_{year}_"):
            continue
        if block and (block[0] + (topic or "")) not in title:
            continue
        if number and f"{number}학기" not in title:
            continue
        if topic:
            season = re.search("동계|하계", q)
            if season and season[0] not in title:
                continue
            if "계절학기" in q and "계절학기" not in title:
                continue
            if topic == "계절학기" and "성적" in title and "성적" not in q:
                continue
            if topic not in title:
                continue
            if (
                not block
                and topic in ("기말고사", "중간고사")
                and "학기" + topic not in title
            ):
                continue
            if topic == "수강신청":
                change = "포기" if "포기" in q else "정정" if "정정" in q else ""
                if change and change not in title:
                    continue
                if not change and re.search("정정|포기", title):
                    continue
            if not month and "TERM" not in q.upper() and re.match(r"\dTERM", title):
                continue
        elif not month and not number and not year_match and start.month != today.month:
            continue
        matches.append(event)
    return matches[:1] if upcoming else matches
