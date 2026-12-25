# 추가 질문 16개를 처음 실행한 결과

수집 진행 중의 중간 색인에서 실행했다. 이후 검색어 분석, 표의 구간 선택과 날짜 발췌를 수정했다. 전체 색인을 사용한 [최종 평가 기록](accuracy.md)과 구분한다.

기준일 2026-12-25 · 검색 hybrid · 응답 로컬 원문 발췌

**전체 9/16 (56.2%)** · 답이 있는 질문 8/14 (57.1%) · 첫 출처 일치 10/14

각 질문에서 첫 출처와 미리 정한 필수 표현이 모두 맞아야 통과한다. 이미지 문항은 OCR 근거까지 확인한다. 자료가 없는 질문은 출처 없이 안내해야 한다.
고정된 질문과 정규식으로 핵심 정보의 포함 여부를 검사한다. 일부 질문은 혼동하기 쉬운 다른 마감일이 함께 나오면 실패로 처리한다. 다른 문장의 오류나 전체 문장의 의미까지 판정하지 못한다.

Gemini 실측은 이 결과에 포함되지 않는다.

- PDF 1/3 (33.3%)
- 이미지 2/3 (66.7%)
- 안내 1/4 (25.0%)
- 학사일정 3/3 (100.0%)
- 공지 1/1 (100.0%)
- 자료 없음 1/2 (50.0%)

| 질문 | 기대 출처 | 첫 출처 | 필수 사실 | 결과 |
|---|---|---|---|---|
| 2025년 글로컬RISE사업 Lab-corps Advanced Plus 팀당 지원내용은? | 278224 | [278224](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000583/selectBoardArticle.do?nttId=278224&kind=&mno=sitemap_02&pageIndex=6&searchCnd=&searchWrd=) | 일치 | 통과 |
| 2024학년도 동계방학 토익팍팍 신청기간이랑 모집 인원은? | 267060 | [267060](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000587/selectBoardArticle.do?nttId=267060&kind=&mno=sitemap_02&pageIndex=11&searchCnd=&searchWrd=) | 일치 | 실패 · 출처 |
| 2024년 동계방학 토익팍팍 운영장소와 교육시간 알려줘 | 267060 | [267060](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000587/selectBoardArticle.do?nttId=267060&kind=&mno=sitemap_02&pageIndex=11&searchCnd=&searchWrd=) | 일치 | 실패 · 출처 |
| 2026년 2학기 기숙사 정기 입사일이랑 오전 시간 알려줘 | 290778 | [290778](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000001153/selectBoardArticle.do?nttId=290778&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 누락 | 실패 · 내용 |
| 2027학년도 창업대체학점 신청은 언제까지야? | 297528 | [297528](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000584/selectBoardArticle.do?nttId=297528&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 2027년 우양재단 신규 장학생 접수 마감일 | 297814 | [297814](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000585/selectBoardArticle.do?nttId=297814&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 기숙사 논산이랑 대전에 각각 몇 개 동 있어? | page_kor_sub06_06_06_do | [page_kor_sub06_06_06_do](https://www.konyang.ac.kr/kor/sub06_06_06.do) | 일치 | 통과 |
| 제대복학 구비서류가 뭐야? | page_kor_sub06_01_07_02_do | [page_kor_sub06_01_07_02_do](https://www.konyang.ac.kr/kor/sub06_01_07_02.do) | 누락 | 실패 · 내용 |
| 자퇴할 때 제출서류는? | page_kor_sub06_01_06_01_do | [278190](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000585/selectBoardArticle.do?nttId=278190&kind=&mno=sitemap_02&pageIndex=12&searchCnd=&searchWrd=) | 누락 | 실패 · 출처 |
| 재입학은 몇 회까지 가능해? | page_kor_sub06_01_06_04_do | 없음 | 누락 | 실패 · 출처 |
| 2026년 개교기념일 며칠이야? | haksa_2026_5 | [haksa_2026_5](https://www.konyang.ac.kr/prog/schedule/kor/sub06_01_01_01/3/haksa.do) | 일치 | 통과 |
| 2026학년도 1학기 중간시험 날짜 | haksa_2026_4 | [haksa_2026_4](https://www.konyang.ac.kr/prog/schedule/kor/sub06_01_01_01/3/haksa.do) | 일치 | 통과 |
| 2026년 3TERM 중간고사 일정 | haksa_2026_9 | [haksa_2026_9](https://www.konyang.ac.kr/prog/schedule/kor/sub06_01_01_01/3/haksa.do) | 일치 | 통과 |
| 제31회 부산진구장학회 접수장소 몇 층이야? | 297654 | [297654](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000585/selectBoardArticle.do?nttId=297654&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 2034학년도 간호학과 입학 등록금은 얼마야? | 없음 | 없음 | 일치 | 통과 |
| 올해 노벨문학상 수상자를 알려줘 | 없음 | [282446](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000842/selectBoardArticle.do?nttId=282446&pageIndex=7&searchCnd=&searchWrd=) | 누락 | 실패 · 출처 |
