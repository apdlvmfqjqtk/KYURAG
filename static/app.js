const $ = (s) => document.querySelector(s)
const $$ = (s) => [...document.querySelectorAll(s)]
const icon = (name) =>
  `<svg class="icon" aria-hidden="true"><use href="static/vendor/icons.svg#${name}"></use></svg>`
const esc = (s) =>
  String(s ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
const dateText = (date) => date?.replaceAll('-', '.') || ''
const count = (n) => n.toLocaleString('ko-KR')
const mobile = matchMedia('(max-width: 900px)')
const form = $('#composer'),
  input = $('textarea'),
  modal = $('#modal')
const scrollArea = $('#scroll')
const names = { chat: document.documentElement.hasAttribute('data-pages') ? '질문하기' : 'AI 채팅', saved: '저장한 자료', notices: '공지사항', calendar: '학사일정' }
const samples = [
  ['graduation-cap', '수강신청 일정', '다가오는 수강신청 기간이 언제야?'],
  ['circle-dollar-sign', '국가장학금', '국가장학금 1차 신청 공지 알려줘'],
  ['bus-front', '통학버스 시간표', '통학버스 시간표 알려줘'],
  ['house', '기숙사 선발 기준', '기숙사 선발 기준이 뭐야?'],
]
let meta, events, active, pending, timer, toastTimer, pageRequest
let view = 'chat',
  offset = 0,
  board = '',
  month = ''
const pageSize = 12
const storage = {
  read(key, fallback) {
    try {
      return JSON.parse(localStorage.getItem('kyu.' + key)) ?? fallback
    } catch {
      return fallback
    }
  },
  write(key, value) {
    try {
      localStorage.setItem('kyu.' + key, JSON.stringify(value))
    } catch {
      toast('브라우저 저장 공간을 사용할 수 없어요.')
    }
  },
}
let history = storage.read('history', [])
let saved = storage.read('saved', [])
const docs = new Map(saved.map((doc) => [doc.id, doc]))
const cloud = document.documentElement.hasAttribute('data-pages') &&
  location.origin === 'https://apdlvmfqjqtk.github.io' && location.pathname.startsWith('/KYURAG/')
let useServer = cloud && storage.read('groq', true) === true
let server
function updateServer(status) {
  server = status
  showMode()
}
function showMode() {
  $('#groq').hidden = !cloud
  $('#groq').setAttribute('aria-checked', String(useServer))
  const label = server?.llm_mode === 'groq' ? 'Groq AI' : server?.search === 'hybrid' ? 'E5 검색' : '서버 검색'
  $('#server-label').textContent = label
  $('#groq').setAttribute('aria-label', label + ' 사용')
  $('#privacy').hidden = !cloud
  $('#privacy').textContent = !useServer
    ? '이 브라우저에서만 검색해요. 질문을 서버에 보내지 않아요.'
    : server?.llm_mode === 'groq'
      ? '질문과 관련 원문을 Groq에 보내요. 개인정보는 입력하지 마세요.'
      : server?.llm_mode === 'local'
        ? '서버에서 관련 문단을 찾아 원문을 보여 드려요. 개인정보는 입력하지 마세요.'
        : '질문을 서버로 보내요. AI 연결 시 관련 원문도 Groq로 전송돼요.'
}
$('#groq').onclick = () => {
  useServer = !useServer
  storage.write('groq', useServer)
  showMode()
  if (useServer) api('/health').catch(() => {})
}
showMode()

function toast(text) {
  clearTimeout(toastTimer)
  $('#toast').textContent = text
  $('#toast').classList.add('shown')
  toastTimer = setTimeout(() => $('#toast').classList.remove('shown'), 2600)
}

async function api(path, options) {
  if (document.documentElement.hasAttribute('data-pages')) {
    const { request } = await import('./pages.js')
    return request(path, options, useServer, updateServer)
  }
  const response = await fetch(path, options)
  if (!response.ok) throw new Error('자료를 불러오지 못했어요. 잠시 후 다시 시도해 주세요.')
  return response.json()
}

function theme(dark) {
  document.documentElement.dataset.theme = dark ? 'dark' : 'light'
  $('#theme').innerHTML = icon(dark ? 'sun' : 'moon')
  $('#theme').ariaLabel = dark ? '밝은 테마로 전환' : '어두운 테마로 전환'
}

function sidebar(open) {
  document.body.classList.toggle('opened', open && mobile.matches)
  $('#menu').setAttribute(
    'aria-expanded',
    mobile.matches ? open : !document.body.classList.contains('collapsed'),
  )
  $('#sidebar').inert = $('#menu').getAttribute('aria-expanded') === 'false'
  $('main').inert = open && mobile.matches
  if (open && mobile.matches) $('#close-menu').focus()
}

function go(target) {
  view = target
  sidebar(false)
  $('#view-name').textContent = names[target]
  const chatting = view === 'chat' && !!active
  const section = view === 'chat' ? (chatting ? 'conversation' : 'home') : view
  $$('#workspace > section').forEach((el) => (el.hidden = el.id !== section))
  $$('nav button').forEach((btn) => btn.classList.toggle('selected', btn.dataset.view === view))
  $('#foot').hidden = chatting
  $('#dock').hidden = !chatting
  if (view === 'chat') {
    $(chatting ? '#dock' : '#home-input').append(form)
    if (chatting) renderMessages()
  }
  if (view === 'saved') showSaved()
  if (view === 'notices') browse()
  if (view === 'calendar') showCalendar().catch((error) => toast(error.message))
  scrollArea.scrollTop = chatting ? scrollArea.scrollHeight : 0
  showHistory()
}

function newChat() {
  active = null
  input.value = ''
  resize()
  $('#scope').value = 'all'
  $('#scope').onchange()
  go('chat')
  input.focus({ preventScroll: true })
}

function showHistory() {
  $('#clear').hidden = !history.length
  $('#history').innerHTML =
    history
      .map(
        (chat, i) =>
          `<div class="recent-item ${active === chat && view === 'chat' ? 'current' : ''}">
      <button class="recent" data-recent="${i}">${icon('message-circle')}<span>${esc(chat.turns[0].question)}</span></button>
      <button class="icon-btn remove" data-remove="${i}" aria-label="대화 삭제">${icon('x')}</button>
    </div>`,
      )
      .join('') || '<p>아직 대화 기록이 없어요.</p>'
}

function deleteChat(index) {
  if (index === undefined) history = []
  else history.splice(index, 1)
  storage.write('history', history)
  if (!history.includes(active)) {
    active = null
    if (view === 'chat') go('chat')
  }
  showHistory()
}

function badge(doc) {
  const color =
    {
      학사공지: 'blue',
      '장학·학자금': 'purple',
      기숙사: 'orange',
      일반공지: 'green',
      취업소식: 'pink',
      행사: 'purple',
      비교과: 'teal',
      학사일정: 'blue',
      '홈페이지 안내': 'green',
    }[doc.board] || 'gray'
  const label = { '정보통신원(IT·WiFi)': '정보통신원' }[doc.board] || doc.board
  return `<span class="tag ${color}">${esc(label)}</span>`
}

function bookmark(doc) {
  const on = saved.some((d) => d.id === doc.id)
  const label = on ? '저장 해제' : '자료 저장'
  return `<button class="icon-btn save" data-save="${esc(doc.id)}" aria-pressed="${on}" title="${label}" aria-label="${label}">${icon('bookmark')}</button>`
}

function remember(id) {
  if (saved.some((d) => d.id === id)) {
    saved = saved.filter((d) => d.id !== id)
    toast('저장한 자료에서 삭제했어요.')
  } else {
    saved.unshift(docs.get(id))
    toast('자료를 저장했어요.')
  }
  storage.write('saved', saved)
  $$('.save')
    .filter((el) => el.dataset.save === id)
    .forEach((el) => (el.outerHTML = bookmark(docs.get(id))))
  showSaved()
}

function list(items) {
  return items
    .map((doc) => {
      docs.set(doc.id, doc)
      return `<div class="notice">
      <button class="open" data-doc="${esc(doc.id)}">${badge(doc)}<span class="row-title">${esc(doc.title)}</span>
      <time>${dateText(doc.date)}</time></button>${bookmark(doc)}</div>`
    })
    .join('')
}

function showSaved() {
  $('#saved-count').textContent = saved.length || ''
  $('#saved-list').innerHTML =
    list(saved) ||
    `<div class="empty">${icon('bookmark')}<h3>아직 저장한 자료가 없어요</h3>
    <p>공지나 답변 출처의 책갈피를 눌러 보세요.</p><button class="primary" data-view="notices">공지사항 살펴보기</button></div>`
}

function dialog(title, content) {
  modal.innerHTML = `<div class="modal-head"><h2 id="modal-title">${esc(title)}</h2>
    <button class="icon-btn" aria-label="닫기" data-close>${icon('x')}</button></div>${content}`
  if (!modal.open) modal.showModal()
  modal.scrollTop = 0
}

function highlight(text, fragment) {
  if (!fragment) return esc(text)
  const target = fragment.replace(/\s/g, '').replace(/…$/, '')
  const start = text.replace(/\s/g, '').indexOf(target)
  if (start < 0 || target.length < 5) return esc(text)
  let first = -1,
    pos = 0
  for (let i = 0; i < text.length; i++) {
    if (/\s/.test(text[i])) continue
    if (pos === start) first = i
    if (++pos === start + target.length)
      return (
        esc(text.slice(0, first)) +
        '<mark>' +
        esc(text.slice(first, i + 1)) +
        '</mark>' +
        esc(text.slice(i + 1))
      )
  }
  return esc(text)
}

function materials(files, selected, part, fragment) {
  if (!files.length) return ''
  const state = {
    manual: '원본 필요',
    restricted: '원본 필요',
    missing: '원본 없음',
    unsupported: '미지원 형식',
    empty: '글자 없음',
    error: '추출 실패',
  }
  const rows = files.map((file) => {
    const chosen = file.name === selected
    const sections = file.parts || []
    const pdf = file.name.toLowerCase().endsWith('.pdf')
    const page = chosen && pdf && parseInt(sections[part]?.location, 10)
    const preview = file.preview
      ? `<a class="preview" href="${esc(file.preview)}${page ? '#page=' + page : ''}" target="_blank" rel="noopener noreferrer">${pdf ? '원본 PDF 보기' : '원본 이미지 보기'} ${icon('arrow-up-right')}</a>`
      : ''
    const label = `<span>${esc(file.name)}</span>`
    if (!sections.length) {
      return `<div class="unread">${label}<small>${state[file.status] || '확인 필요'}</small>${preview}</div>`
    }
    const parts = sections.map((s, i) => {
      const active = chosen && i === Number(part)
      const method = s.method === 'ocr' ? '문자 인식 · OCR' : s.method.toUpperCase()
      return `<section class="part ${active ? 'selected-part' : ''}"><h4>${esc(s.location)} · ${esc(method)}</h4>
        <div class="doc-text">${active ? highlight(s.text, fragment) : esc(s.text)}</div></section>`
    })
    if (chosen && parts[part]) parts.unshift(...parts.splice(Number(part), 1))
    return `<details class="material" ${chosen || (!selected && files.length === 1) ? 'open' : ''}>
      <summary>${label}<small>${sections.length}구간</small></summary>${preview}${parts.join('')}</details>`
  })
  return `<section class="materials"><h3>이미지와 첨부파일 · ${files.length}</h3>${rows.join('')}
    <p>이미지에서 읽은 날짜와 숫자는 원본과 대조해 주세요. 원본이 필요한 파일은 검색에 포함되지 않아요.</p></section>`
}

async function openDoc(id, selected, part, fragment) {
  dialog('자료 확인', '<p>불러오는 중…</p>')
  try {
    const doc = await api('/api/documents/' + encodeURIComponent(id))
    if (!modal.open || !modal.querySelector('#modal-title')?.textContent.includes('자료 확인')) return
    const { content, files = [], ...summary } = doc
    docs.set(doc.id, summary)
    const text = content || '수집한 본문이 없어요. 학교 원문에서 이미지와 첨부파일을 확인해 주세요.'
    dialog(
      doc.title,
      `<div class="doc-meta">${badge(doc)} ${dateText(doc.date)}${doc.has_attachment ? ' · 첨부파일 있음' : ''}${bookmark(doc)}</div>
      ${content || !files.length ? `<div class="doc-text">${highlight(text, selected ? '' : fragment)}</div>` : ''}
      ${materials(files, selected, part, fragment)}
      <div class="modal-bottom"><a href="${esc(doc.url)}" target="_blank" rel="noopener noreferrer" class="primary">학교 원문 열기 ${icon('arrow-up-right')}</a></div>`,
    )
    const focus = modal.querySelector('mark') || modal.querySelector('details[open]')
    if (focus) focus.scrollIntoView({ block: 'nearest' })
  } catch (error) {
    modal.close()
    toast(error.message)
  }
}

async function showInfo() {
  try {
    meta = await api('/health')
  } catch {
    return toast('서버 연결을 확인해 주세요.')
  }
  if (!meta) return
  const files = meta.materials || {}
  const pendingFiles = Object.values(files).reduce((a, b) => a + b, 0) - (files.indexed || 0)
  const mode = useServer
    ? server?.llm_mode === 'groq' ? 'Groq · ' + esc(server.model) : server ? '서버 원문 발췌' : '서버 연결 확인 중'
    : meta.llm_mode === 'local' ? '로컬 원문 발췌' : esc(meta.model)
  const needKey = meta.requested_provider === 'gemini' && meta.llm_mode === 'local'
  const { notice, guide, schedule } = meta.counts
  dialog(
    '검색 자료 정보',
    `<div class="info">
    <dl><dt>공지사항 · ${meta.boards.length}개 게시판</dt><dd>${count(notice)}건</dd>
    <dt>홈페이지 및 통학버스 안내</dt><dd>${guide}건</dd>
    <dt>월별 학사일정</dt><dd>${schedule}건</dd>
    <dt>검색 가능한 파일</dt><dd>${count(files.indexed || 0)}개</dd>
    <dt>미수집 · 추출 제외</dt><dd>${count(pendingFiles)}개</dd>
    <dt>임베딩한 구간</dt><dd>${useServer && !server ? '확인 중' : count((useServer ? server : meta).vector_chunks || 0) + '개'}</dd>
    <dt>가장 최근 공지일</dt><dd>${dateText(meta.latest)}</dd>
    <dt>검색 방식</dt><dd>${useServer || meta.search === 'hybrid' ? '키워드 + E5 벡터' : meta.search === 'browser' ? '키워드 · 관련 자료 E5' : '키워드'}</dd>
    <dt>답변 설정</dt><dd>${mode}</dd></dl>
    <p>${useServer ? '서버에서 E5로 문단을 찾아요. Groq 연결 시 AI가 답을 작성하고 인용을 확인할 수 없거나 무료 한도에 도달하면 원문을 표시해요. 스위치를 끄면 이 브라우저에서만 검색해요.' : meta.search === 'browser' ? '이 브라우저에서 원문을 검색해요. 질문을 외부 AI 서비스에 보내지 않아요. 관련 자료는 미리 계산한 E5 문서 유사도로 정렬해요.' : needKey ? 'Gemini API 키가 비어 있어 원문을 발췌해요. .env 파일에 키를 저장하면 다음 질문부터 적용돼요.' : meta.llm_mode !== 'local' ? '질문과 검색된 근거를 설정한 모델에 전송해요. 답변마다 실제 사용한 방식을 표시해요.' : '저장된 자료에서 관련 문장을 찾아 보여 드려요.'}</p></div>`,
  )
}

function help() {
  dialog(
    '이용 안내',
    `<div class="info">
    <h3>질문에 학기와 연도를 넣어 보세요.</h3><p>“2026년 2학기 중간고사 언제야?”처럼 구체적으로 물어보세요. 입력창의 ‘전체 자료’를 눌러 검색 범위를 바꿀 수 있어요.</p>
    <h3>답변의 근거가 궁금하다면</h3><p>출처를 누르면 참고한 쪽과 학교 원문을 볼 수 있어요. ‘이미지·첨부’를 선택하면 문자 인식 결과와 PDF, HWP, HWPX에서 읽은 내용만 검색해요.</p>
    <h3>대화와 저장한 자료</h3><p>최근 대화 30개와 저장한 자료는 이 브라우저에만 보관해요. 질문은 한 번에 하나씩 독립적으로 검색해요. 개인정보는 입력하지 마세요.</p>
    <h3>단축키</h3><p>Ctrl + K로 새 대화를 열고, Enter로 전송해요. 줄바꿈은 Shift + Enter를 눌러 주세요.</p></div>`,
  )
}

async function browse() {
  if (!meta) return
  const boards = ['', ...meta.boards]
  $('#filters').innerHTML = boards
    .map(
      (b) =>
        `<button class="chip ${b === board ? 'chosen' : ''}" data-board="${esc(b)}">${esc(b || '전체')}</button>`,
    )
    .join('')
  const query = new URLSearchParams({ board, offset, limit: pageSize, q: $('#filter').value.trim() })
  pageRequest = query
  try {
    const { items, total } = await api('/api/notices?' + query)
    if (pageRequest !== query) return
    $('#list-count').textContent = '총 ' + count(total) + '건'
    $('#results').innerHTML =
      list(items) || '<div class="empty">검색 결과가 없어요. 다른 제목을 입력해 주세요.</div>'
    const last = Math.ceil(total / pageSize)
    $('#pager').innerHTML =
      last <= 1
        ? ''
        : `<button class="icon-btn" data-page="-1" aria-label="이전 페이지" ${!offset ? 'disabled' : ''}>${icon('chevron-left')}</button>
       ${1 + offset / pageSize} / ${last}
       <button class="icon-btn" data-page="1" aria-label="다음 페이지" ${offset + pageSize >= total ? 'disabled' : ''}>${icon('chevron-right')}</button>`
  } catch (error) {
    toast(error.message)
  }
}

async function showCalendar() {
  if (!events) events = (await api('/api/calendar')).events
  const months = [...new Set(events.map((e) => e.start.slice(0, 7)))]
  if (!months.length) {
    $('#agenda').textContent = '학사일정 자료가 없어요.'
    return
  }
  if (!month) month = months.includes(meta.today.slice(0, 7)) ? meta.today.slice(0, 7) : months.at(-1)
  const at = months.indexOf(month)
  const display = (m) => m.slice(0, 4) + '년 ' + Number(m.slice(5)) + '월'
  $('#months').innerHTML =
    `<button class="icon-btn" data-step="-1" aria-label="이전 달" ${at === 0 ? 'disabled' : ''}>${icon('chevron-left')}</button>
    <select id="month" aria-label="연도와 월">${months.map((m) => `<option value="${m}" ${month === m ? 'selected' : ''}>${display(m)}</option>`).join('')}</select>
    <button class="icon-btn" data-step="1" aria-label="다음 달" ${at === months.length - 1 ? 'disabled' : ''}>${icon('chevron-right')}</button>`
  const change = (value) => {
    month = value
    showCalendar()
  }
  $('#month').onchange = (e) => change(e.target.value)
  $$('[data-step]').forEach(
    (btn) => (btn.onclick = () => change(months[at + Number(btn.dataset.step)])),
  )
  $('#agenda').innerHTML = events
    .filter((e) => e.start.slice(0, 7) <= month && e.end.slice(0, 7) >= month)
    .map(
      (e) =>
        `<button class="event" data-doc="${esc(e.id)}"><time>${dateText(e.start).slice(5)}${e.start !== e.end ? ' ~ ' + dateText(e.end).slice(5) : ''}</time>
    <span>${esc(e.title)}</span>${icon('chevron-right')}</button>`,
    )
    .join('')
}

function source(doc, excerpt = '') {
  docs.set(doc.id, doc)
  const f = doc.evidence
  const target = f ? `data-file="${esc(f.name)}" data-part="${esc(f.part)}"` : ''
  const loc = f
    ? `<small class="evidence">${esc(f.name)} · ${esc(f.location)}${f.method === 'ocr' ? ' · OCR' : ''}</small>`
    : ''
  const quote = doc.quote ? `<span class="quotation">“${esc(doc.quote)}”</span>` : ''
  const fragment = doc.quote || (typeof excerpt === 'string' && excerpt.split('\n\n')[0])
  return `<div class="source"><button class="open" data-doc="${esc(doc.id)}" data-fragment="${esc(fragment || '')}" ${target}>${icon('file-text')}
    <span><small>${esc(doc.board)} ${dateText(doc.date)}</small>${esc(doc.title)}${loc}${quote}</span>
    </button>${bookmark(doc)}</div>`
}

function answerNote(result) {
  const reason = {
    not_configured: '서버에 AI 키가 설정되지 않아',
    invalid_citation: 'AI 답변의 인용문이나 숫자를 확인할 수 없어',
    credentials: 'AI 서비스 인증에 실패해',
    quota: 'AI 호출 한도에 도달해',
    daily_quota: '오늘의 AI 호출 한도에 도달해',
    api_request: 'AI 서비스가 요청을 처리하지 못해',
    network: '서버 연결 오류로',
    model: '선택한 AI 모델을 사용할 수 없어',
  }
  if (result.fallback)
    return `<p class="reason">${reason[result.fallback] || 'AI 답변을 가져오지 못해'} 검색한 원문을 표시합니다.</p>`
  if (result.mode !== 'local' && result.sources.some((s) => s.evidence?.method === 'ocr'))
    return '<p class="reason">이미지에서 읽은 날짜와 숫자는 원본과 대조해 주세요.</p>'
  return ''
}

function renderMessages() {
  if (!active) return
  $('#conversation').innerHTML = active.turns
    .map(({ question, result, error }, i) => {
      const content = result
        ? `
      <div class="answer">${esc(result.answer)}</div>
      ${answerNote(result)}
      ${result.sources.length ? `<h3>참고한 자료</h3>${result.sources.map((s) => source(s, result.mode === 'local' ? result.answer : '')).join('')}` : ''}
      ${result.related?.length ? `<details><summary>관련 자료 ${result.related.length}건</summary>${result.related.map(source).join('')}</details>` : ''}
      <button class="copy" data-copy="${i}">${icon('copy')}답변 복사</button>`
        : error
          ? `<p>답변을 불러오지 못했어요.</p><button class="copy" data-retry="${i}">${icon('rotate-ccw')}다시 시도</button>`
          : '<p class="loading">자료에서 답을 찾고 있어요…</p>'
      return `<article><div class="question">${esc(question)}</div>
      <div class="author"><img src="static/mark.svg" alt="">KYURAG<small>${result ? (result.mode === 'local' ? '원문 검색' : result.mode === 'groq' ? 'Groq AI' + (result.cached ? ' · 저장된 답변' : '') : esc(result.mode)) : ''}</small></div>${content}</article>`
    })
    .join('')
}

function resize() {
  input.style.height = 'auto'
  input.style.height = Math.min(input.scrollHeight, 155) + 'px'
  $('#counter').textContent = input.value.length >= 400 ? input.value.length + ' / 500' : ''
}

async function ask(text, scope = $('#scope').value) {
  const question = text.trim()
  if (!question || pending) return
  const chat = active || { turns: [] }
  active = chat
  const turn = { question, scope }
  chat.turns.push(turn)
  pending = true
  $('#send').disabled = true
  input.value = ''
  go('chat')
  resize()
  $('#groq').disabled = true
  const slow = setTimeout(() => {
    if (active === chat && $('.loading')) $('.loading').textContent = '서버를 깨우고 있어요. 첫 질문은 1분 정도 걸릴 수 있어요.'
  }, 7000)
  try {
    turn.result = await api('/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, scope }),
      signal: AbortSignal.timeout(useServer ? 95000 : 35000),
    })
    if (active === chat || history.includes(chat)) {
      history = [chat, ...history.filter((x) => x !== chat)].slice(0, 30)
      storage.write('history', history)
    }
  } catch {
    turn.error = true
  } finally {
    clearTimeout(slow)
    $('#groq').disabled = false
    pending = false
    $('#send').disabled = false
    if (active === chat && view === 'chat') {
      renderMessages()
      $('#conversation article:last-child').scrollIntoView({ block: 'start' })
    }
    showHistory()
  }
}

document.addEventListener('click', async (e) => {
  const btn = e.target.closest('button')
  if (!btn) return
  const d = btn.dataset
  if ('view' in d) {
    if (btn.closest('.brand')) active = null
    go(d.view)
  }
  if ('doc' in d) openDoc(d.doc, d.file, d.part, d.fragment)
  if ('save' in d) remember(d.save)
  if ('close' in d) modal.close()
  if ('sample' in d) {
    $('#scope').value = 'all'
    $('#scope').onchange()
    ask(samples[d.sample][2], 'all')
  }
  if ('recent' in d) {
    active = history[d.recent]
    go('chat')
  }
  if ('remove' in d) deleteChat(Number(d.remove))
  if ('board' in d) {
    board = d.board
    offset = 0
    browse()
  }
  if ('page' in d) {
    offset += Number(d.page) * pageSize
    browse()
    scrollArea.scrollTop = 0
  }
  if ('retry' in d) {
    if (pending) return
    const turn = active.turns.splice(d.retry, 1)[0]
    ask(turn.question, turn.scope)
  }
  if ('copy' in d) {
    try {
      await navigator.clipboard.writeText(active.turns[d.copy].result.answer)
      toast('답변을 복사했어요.')
    } catch {
      toast('브라우저에서 클립보드 권한을 확인해 주세요.')
    }
  }
})

$$('[data-icon]').forEach((el) => (el.innerHTML = icon(el.dataset.icon)))
$('#suggestions').innerHTML = samples
  .map(([name, label], i) => `<button class="chip" data-sample="${i}">${icon(name)}${label}</button>`)
  .join('')
$('#new').onclick = newChat
$('#menu').onclick = () => {
  if (!mobile.matches) document.body.classList.toggle('collapsed')
  sidebar(true)
}
$('#close-menu').onclick = $('#shade').onclick = () => sidebar(false)
mobile.addEventListener('change', () => sidebar(false))
$('#clear').onclick = () => {
  dialog(
    '대화 기록을 모두 지울까요?',
    '<p>이 브라우저의 최근 대화가 모두 삭제돼요. 저장한 자료는 그대로 남아요.</p><div class="modal-bottom"><button data-close>취소</button><button class="primary" id="confirm">모두 지우기</button></div>',
  )
  $('#confirm').onclick = () => {
    deleteChat()
    modal.close()
  }
}
$('#help').onclick = help
$('#status').onclick = showInfo
$('#theme').onclick = () => {
  const dark = document.documentElement.dataset.theme !== 'dark'
  storage.write('dark', dark)
  theme(dark)
}
$('#filter').oninput = () => {
  clearTimeout(timer)
  timer = setTimeout(() => {
    offset = 0
    browse()
  }, 160)
}
$('#scope').onchange = () => ($('#scope-name').textContent = $('#scope').selectedOptions[0].textContent)
input.oninput = resize
input.onkeydown = (e) => {
  if (e.key === 'Enter' && !e.shiftKey && !e.isComposing && e.keyCode !== 229) {
    e.preventDefault()
    ask(input.value)
  }
}
form.onsubmit = (e) => {
  e.preventDefault()
  ask(input.value)
}
document.addEventListener('keydown', (e) => {
  if (modal.open) return
  if (e.key === 'Escape') sidebar(false)
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault()
    newChat()
  }
})
modal.onclick = (e) => {
  const r = modal.getBoundingClientRect()
  if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)
    modal.close()
}

theme(storage.read('dark', false))
showSaved()
go('chat')
try {
  meta = await api('/health')
  $('#coverage').textContent =
    '검색 자료 ' + count(Object.values(meta.counts).reduce((a, b) => a + b, 0)) + '건'
  if (view === 'notices') browse()
  $('#latest').innerHTML = list((await api('/api/notices?limit=5')).items)
} catch {
  $('#coverage').textContent = '연결 확인 필요'
  $('#latest').innerHTML = '<button class="chip" id="reload">다시 불러오기</button>'
  $('#reload').onclick = () => location.reload()
}
