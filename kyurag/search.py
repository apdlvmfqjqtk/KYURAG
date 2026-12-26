"""한국어 문자 단위 BM25와 E5 순위를 결합하고, 답변에 쓸 본문 구간을 고른다."""

import math
import re
import sqlite3
import unicodedata
from array import array
from collections import Counter, defaultdict
from datetime import date

from .calendar import describe, events_from, select_events
from .catalog import VECTOR_DB, documents, search_units, summary


def compact(text):
    return re.sub(r"[^a-z0-9가-힣]", "", unicodedata.normalize("NFKC", text).lower())


def terms(question):
    text = question.lower()
    for pattern, value in (
        (r"와이\s*파이|wi[- ]?fi|무선\s*인터넷", "wifi"),
        (r"수강\s*신청", "수강신청"),
        (r"국장|국가\s*장학금?", "국가장학금"),
        (r"긱사|인성관", "기숙사"),
        (r"셔틀(?:버스)?|통학\s*버스|스쿨버스", "통학버스"),
        (r"비번", "비밀번호"),
        (r"큐알\s*(?:코드)?|qr\s*코드", "qr"),
        (r"졸업\s*요건", "졸업기준요건"),
        (r"장학금", "장학"),
    ):
        text = re.sub(pattern, value, text)
    text = re.sub(r"20\d\d(?:학년도|년도|년)?|[1-2]학기|건양대(?:학교)?", " ", text)
    result = []
    for word in re.findall(r"[가-힣a-z0-9]+", text):
        word = re.sub(
            r"(알려줘|알려주세요|인가요|하려면|하는법|하는지|하나요|하죠|인거야|이에요|예요|일까|이야|해줘|(?<=..)(?:이랑|은|는|을|를|좀|가|이|도|야|에|의|요|랑|로|와|할))$",
            "",
            word,
        )
        if len(word) < 2 or re.fullmatch(
            r"언제.*|어디.*|어떻.*|어떡.*|어떤|뭐.*|알려.*|찾아.*|궁금.*|관련|대해|있는.*|있어.*|있나.*|이번|오늘|올해|학교|나요|줘요|좀요|(?:회|번|명|점)?까지|부터|몇일|어케|가능(?:해)?|해줘|추천|공지사항|공지|해주세요|최신|최근",
            word,
        ):
            continue
        result.append(word)
    return list(dict.fromkeys(result))


def grams(text):
    return [text[i : i + 2] for i in range(len(text) - 1)]


class Search:
    def __init__(self, mode="auto", include_files=True):
        self.docs = {
            d["id"]: d
            for d in documents(include_files=include_files, published=mode == "cloud")
        }
        self.units = {d["id"]: d for d in search_units(self.docs.values())}
        self.notices = sorted(
            (d for d in self.docs.values() if d["kind"] == "notice"),
            key=lambda d: (d["date"], int(d["id"])),
            reverse=True,
        )
        self.events = []
        self.text = {}
        self.unit_keys = list(self.units)
        self.postings = defaultdict(lambda: (array("I"), array("d")))
        self.years = {}
        for row, (key, doc) in enumerate(self.units.items()):
            if doc["kind"] == "schedule":
                self.events.extend(events_from(doc))
                continue
            title = compact(doc["title"])
            if "evidence" in doc:
                title += compact(doc["evidence"]["name"])
            body = compact(doc["content"])
            self.text[key] = (title, body)
            self.years[key] = re.findall(r"20\d\d", title) or [doc["date"][:4]]
            weights = Counter(grams(title) * 5 + grams(body))
            length = 0.35 + 0.65 * min((len(title) + len(body)) / 420, 3)
            for token, count in weights.items():
                ids, weights_for_token = self.postings[token]
                ids.append(row)
                weights_for_token.append(count * 2.2 / (count + 1.2 * length))
        self.events.sort(key=lambda item: item["start"])
        self.latest = self.notices[0]["date"] if self.notices else None
        self.vectors = None
        if mode == "cloud":
            from .cloud import CloudVectors

            self.vectors = CloudVectors(self.docs.values())
        if mode == "hybrid" or (mode == "auto" and VECTOR_DB.exists()):
            try:
                from .vectors import Vectors

                self.vectors = Vectors(self.docs.values())
            except (
                ImportError,
                OSError,
                RuntimeError,
                ValueError,
                sqlite3.Error,
            ) as exc:
                if mode == "hybrid":
                    raise
                print(
                    f"E5 사용 불가, 키워드 검색으로 실행합니다. ({type(exc).__name__})"
                )

    def retrieve(self, question, scope):
        words = terms(question)
        requested_types = {
            w for w in words if w in {"pdf", "hwp", "hwpx", "jpg", "png"}
        }
        words = [w for w in words if w not in requested_types]
        if "통학버스" in words and re.search("요금|운임|얼마|비용", question):
            words = ["통학버스", "무료"]
        tokens = set(grams("".join(words)))
        scores = [0.0] * len(self.unit_keys)
        matched = []
        for token in tokens:
            if token not in self.postings:
                continue
            ids, weights = self.postings[token]
            idf = math.log((len(self.units) + 1) / (len(ids) + 1))
            for row, tf in zip(ids, weights):
                if not scores[row]:
                    matched.append(row)
                scores[row] += idf * tf
        year = re.search(r"20\d\d", question)
        term = re.search(r"[12]학기", compact(question))
        focus = [
            w
            for w in words
            if w
            not in {
                "기간",
                "방법",
                "신청",
                "신청일",
                "마감",
                "마감일",
                "첨부파일",
                "첨부",
                "이용",
                "안내",
                "확인",
                "일정",
                "기준",
                "대상",
                "연결",
                "조건",
                "절차",
                "시간",
                "얼마",
                "뽑아",
            }
        ]
        if not focus:
            return []
        ranks = {}
        departments = [w for w in focus if w.endswith("학과") and len(w) > 2]
        for row in matched:
            key = self.unit_keys[row]
            bm25 = scores[row]
            doc = self.units[key]
            if (
                requested_types
                and doc.get("evidence", {}).get("name", "").lower().split(".")[-1]
                not in requested_types
            ):
                continue
            if scope == "files":
                if "evidence" not in doc:
                    continue
            elif scope not in ("all", doc["kind"]):
                continue
            title, body = self.text[key]
            if (
                year
                and year[0] not in self.years[key]
                and not (
                    scope == "files"
                    and year[0] in body
                    and not re.search(r"20\d\d\s*(?:년|학년도|학기|-)", question)
                )
            ):
                continue
            if term and "학기" in title and term[0] not in title:
                continue
            together = title + body
            if departments and any(w not in together for w in departments):
                continue
            found = [w for w in focus if w in together]
            if not found and not any(
                len(w) >= 4 and (w[:3] in title or w[-3:] in title) for w in focus
            ):
                continue
            if len(focus) > 1 and len(found) * 2 < len(focus):
                continue
            if len(found) * 2 == len(focus) and not any(
                len(w) >= 3 and w in title for w in found
            ):
                continue
            if (
                len(found) * 2 == len(focus)
                and len(focus[0]) >= 4
                and focus[0] not in found
            ):
                continue
            title_hits = sum(w in title for w in words)
            exact = any(w == title for w in words)
            bonus = 8 * title_hits + 5 * len(found) + 12 * exact
            link_only = (
                len(body) < 90
                and re.search("바로가기|하러가기|링크클릭|신청링크", body)
                and not re.search(r"\d{1,2}[./월]\s*\d{1,2}|[0-9]+시", doc["content"])
            )
            if (not body or link_only) and any(
                f["status"] == "indexed"
                and any(p["method"] != "qr" for p in f.get("parts", []))
                for f in doc.get("files", [])
            ):
                continue
            if "evidence" in doc:
                if doc["evidence"]["method"] == "qr" and "qr" not in words:
                    continue
                bonus += 8 if "첨부" in question or "이미지" in question else -1
                if (
                    "신청" in question
                    and re.search("기간|언제|마감|기한", question)
                    and "신청기간" in body
                ):
                    bonus += 5
                # 같은 내용이 포스터와 문서에 있으면 쪽·구역을 확인할 수 있는 출처를 우선한다.
                if doc["evidence"]["location"].endswith(("쪽", "구역")):
                    bonus += 3
                if doc["evidence"].get("confidence", 1) < 0.80:
                    bonus -= 8
            if doc["kind"] == "guide":
                bonus += 8 if title_hits or len(found) == len(focus) else 1
                if (
                    not year
                    and not term
                    and len(found) == len(focus)
                    and re.search("어디서|어떻게|방법|절차", question)
                ):
                    bonus += 10
                if any(w in question for w in ("공지", "모집", "최신")):
                    bonus -= 13
            else:
                age = (
                    date.fromisoformat(self.latest) - date.fromisoformat(doc["date"])
                ).days
                bonus -= min(15, age / 36)
                if term and term[0] in title:
                    bonus += 5
            ranks[key] = bm25 / max(1, len(tokens)) + bonus
        similarities = {}
        if self.vectors and ranks:
            similarities = self.vectors.rank(question, ranks)
            for key in ranks:
                ranks[key] += 75 * (similarities.get(key, (0.8, ""))[0] - 0.8)
        order = sorted(
            ranks, key=lambda k: (ranks[k], self.units[k]["date"]), reverse=True
        )
        return [
            {**self.units[k], "passage": similarities.get(k, (0, ""))[1]}
            for k in order[:6]
            if ranks[k] >= ranks[order[0]] - 14
        ]

    def answer(self, question, scope, today, generate=None):
        if scope in ("all", "notice") and re.search("최근|최신", question):
            subject = re.sub(
                "최근|최신|공지사항|공지|알려줘|보여줘|건양대", "", compact(question)
            )
            board = next(
                (
                    d["board"]
                    for d in self.notices
                    if subject and compact(d["board"]).startswith(subject)
                ),
                None,
            )
            if board or not subject:
                latest = [d for d in self.notices if not board or d["board"] == board][
                    :5
                ]
                return response(
                    "\n".join(f"{d['date']}  {d['title']}" for d in latest), latest
                )
        if re.fullmatch(
            r"안녕(?:하세요|하십니까)?|반가워|하이|hello|hi", compact(question)
        ):
            return response("안녕하세요! 건양대 공지나 학사일정에 대해 물어보세요.")
        if re.search("학식|오늘의메뉴|오늘식단", compact(question)):
            return response(
                "일별 식단은 수집한 자료에 없어요. 교내 식당의 식단표를 확인해 주세요."
            )
        if scope in ("all", "schedule"):
            matches = select_events(self.events, question, today, scope == "schedule")
            if matches is not None:
                if not matches:
                    return response(
                        "해당 기간의 학사일정을 찾지 못했어요. 학사일정에서 연도와 월을 확인해 주세요."
                    )
                ids = dict.fromkeys(m["id"] for m in matches)
                lines = [describe(m) for m in matches]
                sources = [self.docs[key] for key in ids]
                # 학사 달력에는 전 학년 통합 기간만 있고 학년별 지정일은 별도 안내에 있다.
                if (
                    scope == "all"
                    and len(matches) == 1
                    and matches[0]["title"].endswith("수강신청")
                ):
                    guide = next(
                        (d for d in self.docs.values() if d["title"] == "수강신청"),
                        None,
                    )
                    if (
                        guide
                        and matches[0]["start"][:4] in guide["content"][:30]
                        and matches[0]["title"] in guide["content"][:30]
                    ):
                        lines += [
                            line
                            for line in guide["content"].splitlines()
                            if line.startswith("수강신청 기간")
                        ]
                        sources.append(guide)
                local = response("\n".join(lines), sources)
                if generate:
                    dated = []
                    for doc in sources:
                        evidence = [
                            describe(m) for m in matches if m["id"] == doc["id"]
                        ]
                        dated.append(
                            {
                                **doc,
                                "grounding": "\n".join(
                                    evidence or lines[len(matches) :]
                                ),
                            }
                        )
                    return generated_or_local(generate, question, dated, today, local)
                return local
        hits = self.retrieve(question, scope)
        if not hits:
            return response(
                "관련 자료를 찾지 못했어요. 공지 제목이나 학기, 학과명을 넣어 다시 질문해 주세요."
            )
        best = hits[0]
        excerpt = extract(best, question)
        if not excerpt:
            excerpt = f"「{best['title']}」 공지가 있어요. 수집한 본문에 세부 내용이 없어 원문과 첨부파일을 확인해 주세요."
        if best.get("evidence", {}).get("method") == "ocr":
            excerpt += (
                "\n\n이미지에서 읽은 내용이라 날짜와 숫자는 원문에서 확인해 주세요."
            )
        local = response(excerpt, [best], related=hits[1:3])
        if best.get("evidence", {}).get("method") == "qr":
            return local
        # 상세 내용이 없는 최신 공지를 묻는 경우 과거 공지로 답하지 않는다.
        if generate and len(best["content"].strip()) >= (
            6 if "evidence" in best else 15
        ):
            return generated_or_local(generate, question, hits, today, local)
        return local


def generated_or_local(generate, question, hits, today, local):
    result = generate(question, hits, today)
    if result and "answer" in result:
        return result
    return {
        **local,
        "fallback": (result or {}).get("fallback", "api_error"),
        **(
            {"retry_after": result["retry_after"]}
            if result and result.get("retry_after")
            else {}
        ),
    }


def response(answer, docs=(), related=(), mode="local"):
    return {
        "answer": answer,
        "sources": [summary(d) for d in docs],
        "related": [summary(d) for d in related],
        "mode": mode,
    }


def grounding_excerpt(doc, question, limit=1500):
    """모델에 보낼 때는 원문을 그대로 두고 검색된 구간의 앞뒤 문맥을 붙인다."""
    text = doc["content"]
    if len(text) <= limit:
        return text
    passage = doc.get("passage")
    if passage and passage in text:
        center = text.index(passage) + len(passage) // 2
    else:
        words = terms(question)

        def relevance(pos):
            section = compact(text[pos : pos + 400])
            return sum(len(w) for w in words if w in section)

        center = max(range(0, len(text), 300), key=relevance) + 200
    start = max(0, min(len(text) - limit, center - limit // 2))
    return text[start : start + limit]


def file_excerpt(text, question):
    """여러 일정이 나란히 적힌 포스터에서 질문에 가까운 일정을 한 번만 인용한다."""
    rows = text.splitlines()
    for topic, value in [
        ("이메일|메일주소", r"[\w.+-]+@[\w.-]+\.\w+"),
        ("무단|벌점", r"벌점\s*\d+\s*점"),
        ("최대", r"최대\s*\d+\s*(?:학점|명|점|회)"),
        ("필수서류", r"필수\s*서류.{4,}[(]"),
    ]:
        if re.search(topic, compact(question)):
            matches = [i for i, line in enumerate(rows) if re.search(value, line)]
            values = {compact(re.search(value, rows[m])[0]) for m in matches}
            if len(values) == 1 and len(rows[matches[0]]) < 220:
                n = matches[0]
                if (
                    len(rows[n]) > 34
                    and n + 1 < len(rows)
                    and re.search("[가-힣]$", rows[n])
                ):
                    return "\n".join(rows[n : n + 2])
                return (
                    "\n".join(rows[max(0, n - 1) : n + 1])
                    if len(rows[n]) < 24
                    else rows[n]
                )
    if not re.search(
        r"기간|마감|기한|언제|몇시|일정|발표일|접수일|신청일|일이랑|오전|오후",
        compact(question),
    ):
        return ""
    if re.search(r"신청|등록|접수|마감|기한", question):
        deadlines = [
            i
            for i, line in enumerate(rows)
            if re.search(r"\b(?:deadline|closing date|apply by)\b", line, re.IGNORECASE)
        ]
        if len(deadlines) == 1:
            i = deadlines[0]
            candidate = "\n".join(rows[i : i + 2])
            if re.search(r"\d", candidate) and len(candidate) <= 270:
                return candidate
    date_token = re.compile(
        r"(?<!\d)(?:1[0-2]|0?[1-9])\s*[월./]\s*(?:[12]\d|3[01]|0?[1-9])(?!\d)"
    )
    terms_used = terms(question)
    choices = []
    previous = -1
    for i, row in enumerate(rows):
        if not date_token.search(row):
            continue
        # 기간이 두 줄로 갈라지면 종료일까지 한 구간으로 묶는다.
        if (
            i + 1 < len(rows)
            and date_token.search(rows[i + 1])
            and (
                re.match(r"^(?:\d+시)?\s*[~∼～]", rows[i + 1])
                or row.endswith(("~", "∼", "～"))
            )
        ):
            continue
        start = max(previous + 1, i - 4)
        previous = i

        def match(j):
            phrase = compact(rows[j])
            if rows[j].startswith("※") or len(phrase) > 28:
                return 0
            return sum(min(6, len(w)) for w in terms_used if w in phrase)

        anchor = max(range(start, i + 1), key=lambda j: (match(j), j))
        points = match(anchor)
        if not points:
            continue
        chunk = "\n".join(rows[anchor : i + 1])
        if i + 1 < len(rows) and re.match(
            r"^[\s\]\[)]*(?:[01]?\d|2[0-3])\s*(?:[:시])\s*[0-5]\d", rows[i + 1]
        ):
            chunk += "\n" + rows[i + 1]
            points += 2
        if (
            chunk.count("(") > chunk.count(")")
            and i + 1 < len(rows)
            and ")" in rows[i + 1]
            and not date_token.search(rows[i + 1])
        ):
            chunk += "\n" + rows[i + 1]
        if "~" in chunk or "∼" in chunk:
            points += 1
        if len(chunk) <= 270:
            choices.append((points, chunk))
    return max(choices, key=lambda pair: pair[0])[1] if choices else ""


def extract(doc, question, limit=360):
    """원문의 관련 줄 주변을 발췌한다. 숫자나 날짜를 새로 생성하지 않는다."""
    text = doc["content"].strip()
    if not text or (len(text) < 15 and "evidence" not in doc):
        return ""
    if "evidence" in doc:
        focused = file_excerpt(text, question)
        if focused:
            return focused
    if len(text) <= limit:
        return text
    words = terms(question)
    rows = text.splitlines()
    if doc["title"] == "교내장학금" and "평점" in question and "신입생" not in question:
        section = re.search(
            r"성적우수 장학금\(재학생\) 선발기준\n(.*?)\n하단", text, re.DOTALL
        )
        if section:
            return "성적우수 장학금(재학생) · 건양 최우수 인재\n" + "\n".join(
                line
                for line in section[1].splitlines()
                if re.search("학년별|요건|취득|학점|과목|봉사|평점", line)
            )
    if doc["title"] == "통학버스시간표" and "시간표" in question and limit <= 500:
        stops = re.findall(r"((?:논산|대전)캠퍼스 승강장)\n((?:\d\d:\d\d\n){5,})", text)
        if stops and not re.search("방학|주말|서울|호차", question):
            lines = [rows[0] + " · 캠퍼스 간 순환버스"]
            for stop, times in stops[:2]:
                lines.append(stop + " 출발\n" + " · ".join(times.split()))
            return (
                "\n\n".join(lines)
                + "\n\n다른 노선과 방학 운행 시간은 원문에서 확인해 주세요."
            )

    how = re.search("방법|절차|어떻게|어디서", question)
    normalized = [compact(row) for row in rows]
    normalized_title = compact(doc["title"])

    def score(i):
        row = normalized[i]
        if (
            how
            and re.match(r"^(신청방법|증명발급이용방법|수강신청방법)", row)
            and ("신청" in question or "발급" in question or "절차" in question)
        ):
            return 25
        return (
            sum(1 + min(len(w), 6) for w in words if w in row)
            + (
                0.5
                if len(row) > 6
                and rows[i] in doc.get("passage", "")
                and not any(w in row for w in words)
                else 0
            )
            + min(1, len(row) / 28)
            - (2 if len(row) < 5 else 0)
        )

    # 표의 짧은 머리글과 셀에는 검색어가 여러 줄에 걸쳐 나타난다.
    local_scores = [score(i) for i in range(len(rows))]

    def proximity(i):
        row = normalized[i]
        heading = (
            14
            if len(row) < 15
            and any(
                len(w) >= 4 and w not in normalized_title and row.startswith(w)
                for w in words
            )
            else 0
        )
        window = "".join(normalized[max(0, i - 2) : i + 3])
        return heading + sum(min(5, len(w)) for w in words if w in window)

    center = max(range(len(rows)), key=lambda i: local_scores[i] + proximity(i))
    start = center
    while (
        start > 0
        and local_scores[center] < 25
        and len("\n".join(rows[start - 1 : center + 1])) < limit * 0.52
    ):
        start -= 1
    chunk = "\n".join(rows[start:])
    if len(rows[center]) > limit:
        pos = min((chunk.find(w) for w in words if w in chunk), default=0)
        chunk = chunk[max(0, pos - 65) :]
    if len(chunk) > limit:
        end = max(chunk.rfind("\n", 0, limit), chunk.rfind(". ", 0, limit) + 1)
        chunk = chunk[:end] if end > limit * 0.62 else chunk[:limit].rstrip() + "…"
    return re.sub(r"(?<=\S)\n(?=[^\n]{1,12}(?:\n|$))", " ", chunk).strip()
