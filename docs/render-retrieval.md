# KYURAG 답변 점검

기준일 2026-12-27 · 검색 Render · BM25 + E5 · 응답 서버 원문 발췌

**전체 60/60 (100.0%)** · 답이 있는 질문 52/52 (100.0%) · 첫 출처 일치 52/52

각 질문에서 첫 출처와 미리 정한 필수 표현이 모두 맞아야 통과한다. 이미지 문항은 OCR 근거까지 확인한다. 자료가 없는 질문은 출처 없이 안내해야 한다.
고정된 질문과 정규식으로 핵심 정보의 포함 여부를 검사한다. 일부 질문은 혼동하기 쉬운 다른 마감일이 함께 나오면 실패로 처리한다. 다른 문장의 오류나 전체 문장의 의미까지 판정하지 못한다.

[공개 사이트](https://apdlvmfqjqtk.github.io/KYURAG/)에서 질문을 직접 전송해 [서버](https://kyurag.onrender.com/health) 응답과 화면의 답변 및 첫 출처를 대조했다. E5 문단 6,312개를 사용했다. Groq API 키가 설정되지 않아 실제 생성 답변은 측정하지 않았다.

- 기본 질문 32/32 (100.0%)
- 추가 질문 16/16 (100.0%)
- 마지막 검증 질문 12/12 (100.0%)

### 자료별 결과

- 이미지 17/17 (100.0%)
- 학사일정 10/10 (100.0%)
- 안내 14/14 (100.0%)
- 공지 8/8 (100.0%)
- 자료 없음 8/8 (100.0%)
- PDF 3/3 (100.0%)

| 질문 | 기대 출처 | 첫 출처 | 필수 사실 | 결과 |
|---|---|---|---|---|
| 2027년 1학기 국가장학금 1차 신청 마감은 몇 시야? | 296483 | [296483](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000585/selectBoardArticle.do?nttId=296483&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 2027년 1학기 국장 가구원 동의 기한은? | 296483 | [296483](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000585/selectBoardArticle.do?nttId=296483&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 2026-2학기 기숙사 입사 필수 서류 뭐야? | 290778 | [290778](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000001153/selectBoardArticle.do?nttId=290778&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 2026-2학기 기숙사 무단 입사 벌점은 몇 점이야? | 290778 | [290778](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000001153/selectBoardArticle.do?nttId=290778&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 2027학년도 1학기 수강신청학점 이월 신청 기간 언제야? | 297695 | [297695](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000584/selectBoardArticle.do?nttId=297695&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 2027년 1학기 수강신청 학점 이월 최대 몇 학점? | 297695 | [297695](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000584/selectBoardArticle.do?nttId=297695&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 2027년 창업대체학점 신청 이메일 알려줘 | 297528 | [297528](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000584/selectBoardArticle.do?nttId=297528&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 2027 우양재단 마루 나래 다솜 합격자 발표일 | 297814 | [297814](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000585/selectBoardArticle.do?nttId=297814&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 2027년 협성장학생 모집기간은? | 297417 | [297417](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000585/selectBoardArticle.do?nttId=297417&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 부정행위 예방 공지에서 시험 중 스마트워치 사용 가능해? | 296378 | [296378](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000584/selectBoardArticle.do?nttId=296378&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 헌혈 예약하고 못 가면 어떻게 취소해? | 296043 | [296043](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000583/selectBoardArticle.do?nttId=296043&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 2027학년도 중부권 DSC공유대학 접수 기간 | 297802 | [297802](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000883/selectBoardArticle.do?nttId=297802&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 이번 학기 기말고사 언제야? | haksa_2026_12 | [haksa_2026_12](https://www.konyang.ac.kr/prog/schedule/kor/sub06_01_01_01/3/haksa.do) | 일치 | 통과 |
| 2026년 2학기 등록금 납부 기간은? | haksa_2026_8 | [haksa_2026_8](https://www.konyang.ac.kr/prog/schedule/kor/sub06_01_01_01/3/haksa.do) | 일치 | 통과 |
| 다음 학기 수강신청 언제야? | haksa_2026_1 | [haksa_2026_1](https://www.konyang.ac.kr/prog/schedule/kor/sub06_01_01_01/3/haksa.do) | 일치 | 통과 |
| 2026년 2학기 수강신청 포기기간 알려줘 | haksa_2026_8 | [haksa_2026_8](https://www.konyang.ac.kr/prog/schedule/kor/sub06_01_01_01/3/haksa.do) | 일치 | 통과 |
| 이번 학기 성적 발표 언제야? | haksa_2026_12 | [haksa_2026_12](https://www.konyang.ac.kr/prog/schedule/kor/sub06_01_01_01/3/haksa.do) | 일치 | 통과 |
| 학교 와이파이 아이디랑 비밀번호는? | page_kor_sub06_08_02_do | [page_kor_sub06_08_02_do](https://www.konyang.ac.kr/kor/sub06_08_02.do) | 일치 | 통과 |
| 기숙사 재학생 선발 기준 | page_kor_sub06_06_06_do | [page_kor_sub06_06_06_do](https://www.konyang.ac.kr/kor/sub06_06_06.do) | 일치 | 통과 |
| 통학버스 요금이 얼마야? | page_bus_sub01_00_do | [page_bus_sub01_00_do](https://www.konyang.ac.kr/bus/sub01_00.do) | 일치 | 통과 |
| 통학버스 실시간 위치 확인 앱 이름 | page_bus_sub05_00_do | [page_bus_sub05_00_do](https://www.konyang.ac.kr/bus/sub05_00.do) | 일치 | 통과 |
| 등록금 고지서 어디서 뽑아? | page_kor_sub06_01_03_do | [page_kor_sub06_01_03_do](https://www.konyang.ac.kr/kor/sub06_01_03.do) | 일치 | 통과 |
| 휴학 신청 방법 알려줘 | page_kor_sub06_01_07_01_do | [page_kor_sub06_01_07_01_do](https://www.konyang.ac.kr/kor/sub06_01_07_01.do) | 일치 | 통과 |
| 복학 절차 | page_kor_sub06_01_07_02_do | [page_kor_sub06_01_07_02_do](https://www.konyang.ac.kr/kor/sub06_01_07_02.do) | 일치 | 통과 |
| 무인발급기 증명서 발급 수수료는? | page_kor_sub06_05_01_01_do | [page_kor_sub06_05_01_01_do](https://www.konyang.ac.kr/kor/sub06_05_01_01.do) | 일치 | 통과 |
| 제31회 부산진구장학회 대학생 선발 인원은? | 297654 | [297654](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000585/selectBoardArticle.do?nttId=297654&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 자연과환경 신입사원 채용 근무지 알려줘 | 297768 | [297768](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000001381/selectBoardArticle.do?nttId=297768&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| ATsens 분석팀 모집 자격요건이 뭐야? | 297766 | [297766](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000001381/selectBoardArticle.do?nttId=297766&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 화성 이주 우주선 가격 알려줘 | 없음 | 없음 | 일치 | 통과 |
| 2035년 2학기 개강일 언제야? | 없음 | 없음 | 일치 | 통과 |
| 오늘 학식 뭐야? | 없음 | 없음 | 일치 | 통과 |
| 없는공학과 학과 사무실 전화번호 | 없음 | 없음 | 일치 | 통과 |
| 2025년 글로컬RISE사업 Lab-corps Advanced Plus 팀당 지원내용은? | 278224 | [278224](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000583/selectBoardArticle.do?nttId=278224&kind=&mno=sitemap_02&pageIndex=6&searchCnd=&searchWrd=) | 일치 | 통과 |
| 2024학년도 동계방학 토익팍팍 신청기간이랑 모집 인원은? | 267060 | [267060](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000587/selectBoardArticle.do?nttId=267060&kind=&mno=sitemap_02&pageIndex=11&searchCnd=&searchWrd=) | 일치 | 통과 |
| 2024년 동계방학 토익팍팍 운영장소와 교육시간 알려줘 | 267060 | [267060](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000587/selectBoardArticle.do?nttId=267060&kind=&mno=sitemap_02&pageIndex=11&searchCnd=&searchWrd=) | 일치 | 통과 |
| 2026년 2학기 기숙사 정기 입사일이랑 오전 시간 알려줘 | 290778 | [290778](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000001153/selectBoardArticle.do?nttId=290778&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 2027학년도 창업대체학점 신청은 언제까지야? | 297528 | [297528](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000584/selectBoardArticle.do?nttId=297528&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 2027년 우양재단 신규 장학생 접수 마감일 | 297814 | [297814](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000585/selectBoardArticle.do?nttId=297814&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 기숙사 논산이랑 대전에 각각 몇 개 동 있어? | page_kor_sub06_06_06_do | [page_kor_sub06_06_06_do](https://www.konyang.ac.kr/kor/sub06_06_06.do) | 일치 | 통과 |
| 제대복학 구비서류가 뭐야? | page_kor_sub06_01_07_02_do | [page_kor_sub06_01_07_02_do](https://www.konyang.ac.kr/kor/sub06_01_07_02.do) | 일치 | 통과 |
| 자퇴할 때 제출서류는? | page_kor_sub06_01_06_01_do | [page_kor_sub06_01_06_01_do](https://www.konyang.ac.kr/kor/sub06_01_06_01.do) | 일치 | 통과 |
| 재입학은 몇 회까지 가능해? | page_kor_sub06_01_06_04_do | [page_kor_sub06_01_06_04_do](https://www.konyang.ac.kr/kor/sub06_01_06_04.do) | 일치 | 통과 |
| 2026년 개교기념일 며칠이야? | haksa_2026_5 | [haksa_2026_5](https://www.konyang.ac.kr/prog/schedule/kor/sub06_01_01_01/3/haksa.do) | 일치 | 통과 |
| 2026학년도 1학기 중간시험 날짜 | haksa_2026_4 | [haksa_2026_4](https://www.konyang.ac.kr/prog/schedule/kor/sub06_01_01_01/3/haksa.do) | 일치 | 통과 |
| 2026년 3TERM 중간고사 일정 | haksa_2026_9 | [haksa_2026_9](https://www.konyang.ac.kr/prog/schedule/kor/sub06_01_01_01/3/haksa.do) | 일치 | 통과 |
| 제31회 부산진구장학회 접수장소 몇 층이야? | 297654 | [297654](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000585/selectBoardArticle.do?nttId=297654&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 2034학년도 간호학과 입학 등록금은 얼마야? | 없음 | 없음 | 일치 | 통과 |
| 올해 노벨문학상 수상자를 알려줘 | 없음 | 없음 | 일치 | 통과 |
| 2026학년도 동계방학 직원 단축근무는 몇 시까지 해? | 297375 | [297375](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000001153/selectBoardArticle.do?nttId=297375&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 2027년 공주문화관광재단 일반직 채용 접수 마감일과 시간 | 297819 | [297819](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000001381/selectBoardArticle.do?nttId=297819&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 명곡도서관 독서감상문 공모전에서 우수작 몇 편 선정했어? | 297453 | [297453](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000842/selectBoardArticle.do?nttId=297453&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| DYD 과정관리 시스템에서 학생이 확인할 수 있는 내용 알려줘 | 297832 | [297832](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000001123/selectBoardArticle.do?nttId=297832&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 2027년 브루나이 정부초청 장학생 접수 마감 언제야? | 297443 | [297443](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000000587/selectBoardArticle.do?nttId=297443&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 2027학년도 1학기 인성관 신입생 수시 합격자 발표일과 시간은? | 297276 | [297276](https://www.konyang.ac.kr/cop/bbs/BBSMSTR_000000001153/selectBoardArticle.do?nttId=297276&kind=&mno=sitemap_02&pageIndex=1&searchCnd=&searchWrd=) | 일치 | 통과 |
| 국제학생증 발급대상에 휴학생도 들어가? | page_kor_sub06_05_01_03_do | [page_kor_sub06_05_01_03_do](https://www.konyang.ac.kr/kor/sub06_05_01_03.do) | 일치 | 통과 |
| 다기능 학생증카드 협약 은행은 어디야? | page_kor_sub06_05_01_02_do | [page_kor_sub06_05_01_02_do](https://www.konyang.ac.kr/kor/sub06_05_01_02.do) | 일치 | 통과 |
| 2025년 1학기 수강신청 포기 기간 언제였어? | haksa_2025_3 | [haksa_2025_3](https://www.konyang.ac.kr/prog/schedule/kor/sub06_01_01_01/3/haksa.do) | 일치 | 통과 |
| 2026학년도 1학기 성적공람 및 이의신청 기간 | haksa_2026_6 | [haksa_2026_6](https://www.konyang.ac.kr/prog/schedule/kor/sub06_01_01_01/3/haksa.do) | 일치 | 통과 |
| 2031년 1학기 국가장학금 1차 신청 마감일 | 없음 | 없음 | 일치 | 통과 |
| 어제 미국 프로야구 경기 결과 알려줘 | 없음 | 없음 | 일치 | 통과 |
