# KYURAG

**[건양대 공지 검색 열기](https://apdlvmfqjqtk.github.io/KYURAG/)** · [서버 상태](https://kyurag.onrender.com/health) · [서버 검색 평가](docs/render-retrieval.md) · [브라우저 검색 평가](docs/pages-accuracy.md) · [성능 측정](docs/performance.md)

건양대학교 비공식 공지 검색 서비스입니다. 공지 1,694건과 학교 안내 274건, 월별 학사일정 36건을 담았습니다. 가장 최근 게시일은 2026년 12월 24일입니다. 실제 신청 전에 답변 아래의 학교 원문을 확인하세요.

| 버전 | 검색과 답변 |
| --- | --- |
| 공개 웹사이트 · 서버 검색 켜기 | Render 서버가 키워드와 E5로 관련 문단을 찾습니다. 키가 설정되면 Groq가 답변과 인용문을 생성하고 서버에서 원문과 날짜·숫자를 대조합니다. 연결이 안 되거나 검증에 실패하면 원문 검색 결과와 이유를 표시합니다. |
| 공개 웹사이트 · 서버 검색 끄기 | 브라우저 안에서 본문과 첨부파일을 검색하고 근거를 발췌합니다. 관련 자료는 미리 계산한 E5 문서 유사도로 정렬합니다. 질문을 서버에 보내지 않습니다. |
| Python 서버 | BM25와 E5로 질문을 검색하고 선택한 생성 모델에 근거를 전달합니다. Gemini, Groq, Claude를 지원합니다. 키가 없으면 원문을 발췌합니다. |

원본 [건양대 공지봇](https://github.com/2junmo1001/konyang-notice-chatbot)처럼 Groq의 GPT-OSS 120B를 사용하도록 구성했습니다. 스위치가 켜져 있으면 질문이 서버로 전송됩니다. ‘E5 검색’은 원문을 발췌하며 ‘Groq AI’는 질문과 검색한 구간을 Groq로 보내 답변을 생성합니다. 개인정보는 입력하지 마세요. 실제 응답 방식은 각 답변 상단에서 확인할 수 있습니다.

2026년 12월 27일에 공개 웹 입력창으로 60개 질문을 보냈습니다. **서버 검색**은 근거가 있는 52문항에서 지정한 출처와 필수 표현이 일치했고 나머지 8문항은 답변을 보류했습니다. Groq 키가 설정되지 않아 생성 답변 점수는 미측정입니다. 이 조건에서만 `node tests/render-eval.cjs`, `python -m tests.grade_browser --render --report docs/render-retrieval.md` 순서로 재현할 수 있습니다.

### 공개 서버 운영과 실응답 평가

[Render 무료 웹 서비스](https://render.com/docs/free)에 `Dockerfile.groq`를 배포합니다. `GROQ_API_KEY`는 Render 환경변수로만 입력합니다. 모델은 `openai/gpt-oss-120b`, 검색 방식은 `cloud`입니다. 서버가 절전 상태이면 첫 질문에 시간이 걸릴 수 있습니다. 같은 날 같은 질문과 근거에 대한 검증된 답을 메모리에서 재사용하며 AI 호출 시도는 서버 프로세스 기준 분당 8회, 24시간당 90회로 제한합니다. 서버 재시작 시 초기화되며 [Groq 계정 한도](https://console.groq.com/docs/rate-limits)도 별도로 적용됩니다.

서버 상태에서 `llm_mode`가 `groq`인지 확인한 뒤 저장소 관리자는 [Groq 실응답 평가](https://github.com/apdlvmfqjqtk/KYURAG/actions/workflows/groq.yml)에서 **Run workflow**를 눌러 60문항을 채점할 수 있습니다. 완료되면 Summary에 점수가 표시되고 Artifacts의 `groq-evaluation`에서 문항별 답변을 확인할 수 있습니다. GitHub에 키를 입력할 필요가 없습니다. 이 검사는 무료 API 호출량을 사용하므로 자동 배포와 별도로 실행합니다.

로컬에서도 아래 명령으로 같은 공개 서버를 검사할 수 있습니다. 중단 시 첫 명령에 `--resume`을 추가합니다. 결과는 `cache/live-groq.json`과 `cache/live-groq.md`에 기록됩니다. 사용자가 보는 사이트의 응답과 인용문은 두 번째 명령으로 검사합니다.

```powershell
python -m kyurag.groq_eval
node tests/groq-ui.cjs
```

이 평가는 근거가 있는 52문항과 자료가 없는 8문항을 구분합니다. 근거가 있어도 원문 발췌로 전환되면 생성 실패로 집계합니다. 재사용한 답변은 새로 생성한 답변의 점수에서 제외합니다. 짧은 수치·날짜 검증으로 문장 전체의 사실성을 보장할 수 없습니다.

## 로컬 서버

건양대학교 공지와 학사일정, 이미지와 첨부파일을 한 번에 검색합니다. 질문에 맞는 근거를 찾아 Gemini에 전달하고, 답변에서 인용한 문장을 그 근거와 다시 대조합니다. 출처에서 학교 원문, PDF 쪽, 한글 문서 구역과 이미지 인식 결과를 확인할 수 있습니다.

[파일별 수집 현황](docs/coverage.md) · [답변 평가](docs/accuracy.md) · [처음 본 추가 질문의 결과](docs/initial-validation.md)

![KYURAG 첫 화면](docs/home.png)

## 실행하기

Windows에서는 **[start.bat](start.bat)** 을 더블클릭합니다. Python 3.11 이상이 필요합니다. 처음 실행할 때 가상 환경을 만들고 필요한 패키지를 설치합니다. 준비가 끝나면 [127.0.0.1:8765](http://127.0.0.1:8765)가 열립니다. 콘솔에서 실행한 서버는 Ctrl+C로 종료합니다.

| 하고 싶은 일 | 실행할 파일 |
| --- | --- |
| 새 PC에서 E5 벡터 검색 준비 | [setup_vectors.bat](setup_vectors.bat)을 한 번 실행하고 서버를 시작합니다. |
| Gemini 연결 | [setup_gemini.bat](setup_gemini.bat)에서 키를 입력합니다. 키 저장 후 공개 학사일정 한 건을 질의합니다. |
| 직접 받은 첨부파일 추가 | [index_files.bat](index_files.bat)을 실행합니다. 원본 위치는 아래에 설명합니다. |
| 공개 원문과 파일 목록 수집 | [setup_files.bat](setup_files.bat)을 실행합니다. 완료한 글은 재사용하며 첫 수집에는 시간이 걸립니다. |
| 전체 60문항으로 Gemini 평가 | [evaluate_gemini.bat](evaluate_gemini.bat)을 실행합니다. API를 여러 번 호출하므로 요금과 사용 한도를 확인하세요. |

저장소에는 공개용으로 필터링한 압축 자료가 들어 있습니다. API 키, 첨부 원본, 사용자 자료, 임베딩 모델과 캐시는 제외했습니다. 새 PC에서는 벡터를 준비하기 전까지 키워드 검색을 사용합니다. 실행 중인 앱의 상단 자료 수를 누르면 현재 설정과 검색 범위가 표시됩니다.

직접 실행하려면 아래와 같이 입력합니다.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

macOS와 Linux에서는 위 경로의 `.venv\Scripts\python.exe`를 `.venv/bin/python`으로 바꿉니다. `python run.py --check`로 문서 수와 검색 방식을 확인하고, 다른 포트를 쓰려면 `python run.py --port 9000`으로 실행합니다.

## 이렇게 물어볼 수 있습니다

- “2026년 2학기 기말고사 언제야?”
- “다가오는 수강신청 일정 알려줘”
- “통학버스 시간표 알려줘”
- “학교 와이파이 비밀번호가 뭐야?”
- “기숙사 선발 기준이 뭐야?”
- “2027년 1학기 국장 가구원 동의 기한은?”
- “2024년 동계방학 토익팍팍 PDF에서 운영장소와 교육시간 알려줘”

질문마다 독립적으로 검색합니다. 학기와 연도를 지정하면 반복되는 일정을 구분하기 쉽습니다. 입력창에서 전체 자료, 공지사항, 학교 안내, 학사일정, 이미지·첨부 중 하나를 선택합니다. Enter로 전송하고 Shift+Enter로 줄을 바꿉니다. 새 대화는 Ctrl+K로 시작합니다.

[통학버스 답변 예시](docs/chat.png) · [API 문서](http://127.0.0.1:8765/docs) · [위젯 예시](http://127.0.0.1:8765/static/demo.html)

## 검색 방식

1. 학교 게시판과 안내 페이지에서 제목, 본문, 등록일, 원문 주소를 수집합니다.
2. 학사일정은 월별 표를 시작일과 종료일로 변환합니다. 3월에 새 학년도가 시작하므로 2026학년도 1월 행사는 2027년 1월로 표시합니다.
3. 일반 질문은 두 글자 단위로 색인하고 BM25 기반 점수에 제목 일치도와 게시 시점을 반영합니다. 벡터 검색을 켜면 E5 유사도를 더해 후보 순위를 조정합니다.
4. 검색 상위 6개까지, 각 근거의 문맥을 최대 1,500자씩 모델에 전달합니다. 달력은 계산한 날짜와 일정명을 전달합니다. Gemini가 반환한 자료 번호, 본문 인용, 숫자와 월·일 조합을 검사합니다. 호출이나 검증에 실패하면 실패 사유와 원문 발췌를 보여 줍니다. 인용 검사로 문장 전체가 사실인지 판단할 수는 없습니다.

### 벡터 검색

`setup_vectors.bat`을 실행하거나 아래 명령을 사용합니다. 최초 색인 때 Hugging Face에서 `intfloat/multilingual-e5-small`의 ONNX 모델과 토크나이저를 받습니다. 모델 실행과 임베딩 계산은 로컬에서 처리합니다.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-vector.txt
.\.venv\Scripts\python.exe -m kyurag.vectors
```

문서는 480자씩 나누고 이웃한 구간을 80자씩 겹칩니다. 모델 버전과 내용이 같은 구간은 `cache/e5.sqlite`에서 재사용합니다. `SEARCH=auto`는 캐시가 있으면 벡터 검색을 함께 사용합니다. `keyword`는 키워드만, `hybrid`는 두 방식을 모두 사용합니다. 설치 후 서버를 다시 시작합니다.

### 생성 모델 연결

기본 공급자는 Gemini입니다. [모델 목록](https://ai.google.dev/gemini-api/docs/models)에서 확인한 `gemini-3.5-flash-lite`를 사용합니다. `setup_gemini.bat`으로 연결하거나 `.env.example`을 `.env`로 복사한 뒤 `GEMINI_API_KEY`에 키를 입력합니다. 키 변경은 다음 질문부터 적용되며 시스템 환경변수가 우선합니다. `MODEL`은 다른 모델을 지정할 때만 입력합니다. 키가 비어 있거나 `PROVIDER=local`이면 로컬에서 원문을 발췌합니다.

설정 확인은 `/health`의 `llm_mode`와 `model`, 실제 생성 여부는 `/chat` 응답의 `mode`와 `sources[].quote`를 확인합니다. 자료 없음, 인사, 최신 공지 목록 등은 앱이 직접 처리합니다. 임베딩 색인은 새 자료를 검색하기 위한 과정이며 모델 가중치는 바뀌지 않습니다.

| PROVIDER | 키를 넣을 변수 |
| --- | --- |
| gemini | GEMINI_API_KEY |
| groq | GROQ_API_KEY |
| claude | ANTHROPIC_API_KEY |

외부 모델 사용 시 질문과 검색한 근거 일부가 해당 서비스로 전송됩니다. 직접 추가한 파일 내용도 포함될 수 있습니다. 개인정보나 비공개 자료는 넣지 마세요. 키는 서버에만 두고 저장소에 올리지 않습니다. 최근 대화 30개와 저장한 자료는 브라우저의 로컬 저장소에 남습니다. 공용 컴퓨터에서는 사용 후 기록을 지워 주세요.

### 이미지와 첨부파일

[학교 수집 규칙](https://www.konyang.ac.kr/robots.txt)을 확인하고 허용된 본문 이미지와 파일만 받습니다. 파일 다운로드가 제한되거나 다운로드 함수로만 연결된 첨부는 이름을 기록하고 ‘원본 필요’로 표시합니다. 원문이 없는 파일은 답변 근거에 넣지 않습니다.

1. `python -m kyurag.audit`으로 `cache/files.csv`를 만듭니다. 공지번호, 학교 원문, 첨부 이름, 검색 가능 여부와 저장할 폴더가 나옵니다.
2. 학교에서 직접 받은 파일을 `attachments/공지번호/파일명`에 넣습니다. 예를 들어 공지번호가 123인 경우 `attachments/123/신청서.hwp`입니다. 첨부 이름이 전체 목록에서 유일하면 `attachments`에 그대로 넣어도 됩니다.
3. `index_files.bat`을 실행하고 서버를 재시작합니다. 같은 공지에서 동일한 파일명은 로컬 파일이 우선합니다. 로컬 파일을 제거한 후 재실행하면 기존 공개 자료가 복원됩니다. 개인 파일은 `cache/local-materials.json`에 따로 색인합니다.

| 형식 | 추출 방법 |
| --- | --- |
| JPG, PNG, WebP, GIF, TIFF, BMP | 한국어 PP-OCRv5로 글자를 읽습니다. 세로 포스터는 구간을 나누고 애니메이션의 동일 프레임은 건너뜁니다. |
| PDF | 본문 텍스트를 쪽별로 읽습니다. 텍스트가 없거나 큰 그림이 있는 쪽은 렌더링 후 OCR을 적용합니다. |
| HWP 5 | OLE 문단 레코드에서 본문과 표의 셀을 순서대로 추출하고 내장 이미지를 읽습니다. |
| HWPX | 구역 XML의 본문, 표의 문구와 내장 이미지를 읽습니다. |
| ZIP | 지원하는 파일을 풀어 내부 파일명과 쪽을 남깁니다. 중첩 압축은 건너뜁니다. |

글자가 없는 작은 이미지에서는 QR 코드도 확인합니다. 쿼리 문자열이나 로그인 정보가 없는 HTTPS 주소만 기록하고 해당 주소를 방문하지 않습니다. QR 코드 주소는 질문에 ‘QR’을 넣었을 때만 표시합니다.

파일당 32 MiB, PDF 300쪽, 압축 해제 128 MiB 등의 상한이 있습니다. 암호화·배포용 한글 문서는 처리하지 않습니다. OCR은 숫자나 여러 열의 순서를 틀릴 수 있습니다. 표 구조, 체크박스 및 도식 자체를 복원하지 않습니다. 결과와 실패 사유는 `cache/files.csv`에서 확인하세요.

## 수집 범위와 갱신

| 자료 | 포함된 내용 |
| --- | --- |
| 공지 1,694건 | 일반, 학사, 장학, 기숙사 등 14개 게시판 |
| 안내 274건 | 학교 홈페이지 271건, 통학버스 3건 |
| 학사일정 36건 | 2024~2026학년도 월별 자료, 일정 152개 |

기존 건양대 공지봇의 2026년 7월 자료에 2026년 12월 25일 각 게시판 첫 페이지에서 확인한 새 글 113건을 더했습니다. 가장 최근 게시일은 12월 24일입니다. 그 사이의 글은 일부 빠질 수 있습니다. 공지는 저장된 시점의 내용이며 같은 번호의 글이 수정되어도 자동으로 덮어쓰지 않습니다.

- **최근 공지**는 `run_update.bat`으로 갱신합니다. `run_update.bat --pages 5`는 게시판마다 다섯 페이지를 확인합니다.
- **학사일정**은 `run_update.bat --pages 0 --year 2026`처럼 학년도를 지정합니다.
- **기존 안내 페이지**는 `run_update.bat --pages 0 --guides`로 본문을 다시 수집합니다.

학교 사이트에 한 번에 한 요청만 보내고 요청 시작 간격을 최소 1초로 둡니다. 새 항목을 게시판별로 저장합니다. 기존 벡터 캐시가 있으면 배치 파일이 추가 색인도 실행합니다. 서버를 재시작하면 변경 사항이 적용됩니다. 정기 갱신이 필요하면 Windows 작업 스케줄러에 `run_update.bat`을 등록할 수 있습니다.

수집 캐시가 있으면 `run_update.bat`에서 새 글의 파일도 처리합니다. 기존 글의 첨부를 다시 확인하려면 `setup_files.bat --refresh`를 사용합니다. 신청 일정과 자격 요건은 [건양대학교 홈페이지](https://www.konyang.ac.kr/kor.do)의 원문에서 최종 확인하세요.

## 답변 검증

고정 문항으로 첫 번째 출처와 핵심 정보가 모두 맞는지 확인합니다. 답이 없는 질문은 출처 없이 자료 부족을 안내해야 합니다. Gemini 모드에서 근거가 필요한 질문에 로컬 발췌를 반환하면 실패로 집계합니다. 인증, 호출 한도, 네트워크 오류가 발생하면 점수를 내지 않고 중단합니다. 상세 결과는 `cache/evaluation-*.json`과 같은 이름의 Markdown 파일에 저장합니다.

기본 질문 32개와 추가 질문 16개는 개발 중 반복해서 사용했습니다. 추가 질문의 첫 시도는 9개가 통과했습니다. 이 중 2개는 내용이 같은 이미지가 검색됐지만 PDF 파일을 첫 출처로 요구해서 실패했습니다. 마지막 검증 질문 12개는 [첫 시도에서 10개](docs/first-run.md)가 통과했습니다. 이 두 오류를 수정한 후 전체 60개를 다시 확인했습니다. 전체 점수는 회귀 테스트 용도이며 실제 사용자의 질문에서 같은 성능을 보장하지 않습니다.

```powershell
.\.venv\Scripts\python.exe -m kyurag.evaluate --all
.\.venv\Scripts\python.exe -m kyurag.evaluate --all --without-files
.\.venv\Scripts\python.exe -m kyurag.evaluate --all --provider gemini
```

## 웹사이트 배포

`main`에 푸시하면 [GitHub Actions](.github/workflows/pages.yml)가 공개 자료를 검사하고 브라우저 원문 검색 60문항을 다시 채점합니다. 필수 사실이 빠지거나 지정 출처 등 전체 기준에서 두 건 이상 실패하면 배포를 중단합니다. [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages)에는 `_site`만 올라갑니다. 학교 게시판을 실시간으로 조회하지 않으며, 자료를 갱신한 후 다시 배포해야 합니다.

자료 갱신 시 아래 공개용 벡터 생성 후 `python -m kyurag.cloud export`로 서버용 `data/passages.e5`도 갱신합니다. 공개본으로 만든 벡터만 포함하며 변경된 문단의 색인이 누락되면 빌드가 실패합니다. Render 서버는 별도 수동 배포로 운영합니다. 무료 서버 전용 이미지에서는 SentencePiece로 질문을 토큰화하고 ONNX로 임베딩을 계산합니다. 공개 문단 벡터는 16비트 부동소수점으로 저장합니다.

```powershell
python -m kyurag.pages
python -m http.server 8789 --bind 127.0.0.1 --directory _site
```

자료 관리자는 로컬 원본 3개를 갱신한 후 `python -m kyurag.publish`로 공개용 압축 파일을 만들고 `python -m kyurag.browser_vectors`로 관련 자료 벡터를 만듭니다. 휴대전화, 개인 메일과 일부 식별번호를 정규식으로 가리므로 배포 전에 직접 검토하세요. `attachments/`, `.env`, `cache/`, 원본 JSON 파일은 저장소에 추가하지 않습니다. 원본이 없는 새 복제본에서도 기존 공개용 압축 파일로 실행할 수 있습니다.

### 선택 사항 · Gemini 서버

[Render에서 별도 서버 만들기](https://render.com/deploy?repo=https://github.com/apdlvmfqjqtk/KYURAG) · [배포 설정](render.yaml) · [무료 인스턴스 제한](https://render.com/docs/free)

공개 사이트와 별개로 Gemini에 질문할 수 있는 개인용 FastAPI 서버 설정입니다. Render 무료 인스턴스의 메모리 한도에 맞춰 키워드 검색을 사용합니다. 유휴 시간이 길면 다음 접속 때 서버가 다시 시작됩니다. Gemini 사용량과 요금은 호스팅과 별개입니다.

1. Render에 로그인하고 위 링크에서 요금제가 Free인지 확인합니다. 비밀 환경변수 `GEMINI_API_KEY`에 키를 입력합니다. 소스나 프런트엔드에 키를 넣지 마세요.
2. 배포 후 Render의 Environment에서 자동 생성한 `KYURAG_PASSWORD`를 확인합니다. 서버의 HTTPS 주소를 열고 사용자 이름 `kyurag`와 이 비밀번호로 로그인합니다. 다른 사람이 키를 사용하지 못하도록 Render 설정에서는 로그인이 필요합니다.
3. 상단 자료 수를 눌러 답변 설정을 확인합니다. 질문과 검색된 자료가 Gemini에 전달될 수 있습니다. 인용 검증에 실패하면 원문 발췌로 전환됩니다.

## 개발

| 위치 | 역할 |
| --- | --- |
| `app.py`, `run.py` | FastAPI 서버와 로컬 실행 |
| `kyurag/catalog.py`, `kyurag/update.py` | 파일 읽기, 게시판 및 안내 자료 갱신 |
| `kyurag/search.py`, `kyurag/vectors.py` | 검색, 발췌, 임베딩 캐시 |
| `kyurag/calendar.py`, `kyurag/generation.py` | 학사일정 계산, 선택형 생성 API |
| `static/` | 채팅, 게시판, 월별 일정, 저장함, 외부 사이트용 위젯 |
| `kyurag/media.py`, `kyurag/extractors.py`, `kyurag/ingest.py` | 파일 수집, 문서별 텍스트 추출과 색인 |
| `kyurag/audit.py`, `kyurag/evaluate.py` | 원본 대조 및 문항 채점 |
| `examples/gemini_demo.py` | 프로젝트 루트에서 `python -m examples.gemini_demo "질문"`으로 실응답과 근거 확인 |

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m unittest
# 벡터 색인 후 실제 E5 모델도 검사
$env:TEST_VECTOR = "1"
$env:TEST_OCR = "1"
$env:TEST_SEARCH = "hybrid"
.\.venv\Scripts\python.exe -m unittest
```

OCR 통합 검사는 기본으로 Windows 맑은 고딕을 사용합니다. 다른 환경에서는 `KOREAN_FONT`로 글꼴 경로를 지정합니다. 바이너리 HWP 검사는 [pyhwp 예제](https://github.com/mete0r/pyhwp/tree/master/tests/hwp5_tests/fixtures)의 `sample-5017.hwp` 경로를 `HWP_SAMPLE`로 설정합니다. 예제 파일은 배포하지 않습니다.

화면 테스트는 로컬 모드로 실행 중인 서버와 Node.js, Playwright가 필요합니다. `npm install --no-save playwright`와 `npx playwright install chromium`을 실행한 뒤 `node tests/ui.cjs`로 검사합니다. 브라우저 경로는 `CHROME_PATH`로 지정할 수 있습니다.

Docker 이미지는 기본 키워드 검색으로 시작합니다. `docker build -t kyurag .` 다음 `docker run --rm -p 127.0.0.1:8765:8765 kyurag`로 실행합니다. 별도 웹사이트에는 서버 주소에 맞게 아래 스크립트를 넣습니다.

```html
<script defer src="http://127.0.0.1:8765/static/widget.js"></script>
```

이 프로젝트는 건양대학교의 공식 서비스가 아닙니다. [기존 건양대 공지봇](https://github.com/2junmo1001/konyang-notice-chatbot)의 수집 자료와 텍스트 정규화 코드를 바탕으로 재구성했습니다. 명곡정보관 그림은 캠퍼스맵의 건물 사진을 참고했습니다. [Pretendard](static/vendor/pretendard-license.txt)에서 웹용 문자를 추린 글꼴은 KYU UI로 이름을 바꿨습니다. 아이콘은 [Lucide](static/vendor/lucide-license.txt)를 사용했습니다.
