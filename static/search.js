import { schedule } from './schedule.js'

const compact = (text) =>
  text
    .normalize('NFKC')
    .toLowerCase()
    .replace(/[^a-z0-9가-힣]/g, '')
const unique = (list) => [...new Set(list)]
const grams = (s) => Array.from({ length: Math.max(0, s.length - 1) }, (_, i) => s.slice(i, i + 2))
const formats = new Set(['pdf', 'hwp', 'hwpx', 'jpg', 'png'])
const general = new Set(
  '기간 방법 신청 신청일 마감 마감일 첨부파일 첨부 이용 안내 확인 일정 기준 대상 연결 조건 절차 시간 얼마 뽑아'.split(
    ' ',
  ),
)
const replacements = [
  [/와이\s*파이|wi[- ]?fi|무선\s*인터넷/g, 'wifi'],
  [/수강\s*신청/g, '수강신청'],
  [/국장|국가\s*장학금?/g, '국가장학금'],
  [/긱사|인성관/g, '기숙사'],
  [/셔틀(?:버스)?|통학\s*버스|스쿨버스/g, '통학버스'],
  [/비번/g, '비밀번호'],
  [/큐알\s*(?:코드)?|qr\s*코드/g, 'qr'],
  [/졸업\s*요건/g, '졸업기준요건'],
  [/장학금/g, '장학'],
  [/20\d\d(?:학년도|년도|년)?|[1-2]학기|건양대(?:학교)?/g, ' '],
]
const endings =
  /(알려줘|알려주세요|인가요|하려면|하는법|하는지|하나요|하죠|인거야|이에요|예요|일까|이야|해줘|(?<=..)(?:이랑|은|는|을|를|좀|가|이|도|야|에|의|요|랑|로|와|할))$/
const stop =
  /^(언제.*|어디.*|어떻.*|어떡.*|어떤|뭐.*|알려.*|찾아.*|궁금.*|관련|대해|있는.*|있어.*|있나.*|이번|오늘|올해|학교|나요|줘요|좀요|까지|회까지|명까지|번까지|점까지|부터|몇일|어케|가능해?|추천|공지사항|공지|해주세요|최신|최근)$/
function terms(q) {
  let text = q.toLowerCase()
  for (const [pattern, value] of replacements) text = text.replace(pattern, value)
  return unique(
    (text.match(/[가-힣a-z0-9]+/g) || [])
      .map((s) => s.replace(endings, ''))
      .filter((s) => s.length > 1 && !stop.test(s)),
  )
}

function source(doc, evidence) {
  const { id, title, date, url, kind, board, has_attachment } = doc
  return { id, title, date, url, kind, board, has_attachment, ...(evidence ? { evidence } : {}) }
}
const answer = (text, sources = [], related = []) => ({ answer: text, sources, related, mode: 'local' })
const count = (s, token) => {
  let n = 0,
    offset = -1
  while ((offset = s.indexOf(token, offset + 1)) !== -1) n++
  return n
}

// 제목과 본문을 분리하고, 가능성이 있는 문서에서만 두 글자 단위 빈도를 계산한다.
function lexical(unit, tokens, idf, unseen) {
  let total = 0
  for (const token of tokens) {
    const tf = 5 * count(unit.title, token) + count(unit.body, token)
    if (tf) total += ((idf[token] ?? unseen) * tf * 2.2) / (tf + 1.2 * unit.norm)
  }
  return total / Math.max(1, tokens.length)
}

function prepare(doc, evidence, index) {
  const file = evidence && doc.files.find((f) => f.name === evidence.name)
  const content = evidence ? file.parts[evidence.part].text : doc.content
  const title = compact(doc.title + (evidence?.name || ''))
  const body = compact(content)
  const stub =
    body.length < 90 &&
    /바로가기|하러가기|링크클릭|신청링크/.test(body) &&
    !/\d{1,2}[./월]\s*\d{1,2}|[0-9]+시/.test(content)
  const skip = (!body || stub) && doc.files.some((f) => f.parts?.some((p) => p.method !== 'qr'))
  return {
    doc,
    evidence,
    index,
    title,
    body,
    content,
    skip,
    years: title.match(/20\d\d/g) || [doc.date.slice(0, 4)],
    norm: 0.35 + 0.65 * Math.min((title.length + body.length) / 420, 3),
  }
}

export class Search {
  constructor({ docs, units, idf }, events, vectors) {
    this.idf = idf
    this.docs = new Map(docs.map((doc) => [doc.id, doc]))
    this.notices = docs
      .filter((d) => d.kind === 'notice')
      .sort((a, b) => b.date.localeCompare(a.date) || b.id - a.id)
    this.events = events
    this.latest = Date.parse(this.notices[0].date)
    this.units = units.map(([key, evidence], index) => prepare(this.docs.get(key), evidence, index))
    this.vectors = vectors?.length === units.length * 64 ? vectors : null
  }
  noticesPage(params) {
    const board = params.get('board'),
      needle = compact(params.get('q') || '')
    const items = this.notices.filter(
      (d) => (!board || board === d.board) && (!needle || compact(d.title).includes(needle)),
    )
    const offset = Number(params.get('offset')) || 0,
      limit = Number(params.get('limit')) || 20
    return { total: items.length, items: items.slice(offset, offset + limit).map((d) => source(d)) }
  }
  similarity(a, b) {
    if (!this.vectors) return 0
    let dot = 0
    for (let i = 0; i < 64; i++) dot += this.vectors[a * 64 + i] * this.vectors[b * 64 + i]
    return dot / (127 * 127)
  }
  retrieve(q, scope) {
    const all = terms(q)
    const ext = all.filter((w) => formats.has(w))
    let words = all.filter((w) => !formats.has(w))
    if (words.includes('통학버스') && /요금|운임|얼마|비용/.test(q)) words = ['통학버스', '무료']
    const focus = words.filter((w) => !general.has(w))
    if (!focus.length) return []
    const year = q.match(/20\d\d/)?.[0],
      term = compact(q).match(/[12]학기/)?.[0]
    const tokens = unique(grams(words.join('')))
    const ranks = []
    const unseen = Math.log((this.units.length + 1) / 2)
    for (const u of this.units) {
      const { doc, evidence: e, title, body } = u
      if (u.skip || (scope === 'files' ? !e : scope !== 'all' && scope !== doc.kind)) continue
      if (ext.length && !ext.includes(e?.name.toLowerCase().split('.').pop())) continue
      if (
        year &&
        !u.years.includes(year) &&
        !(scope === 'files' && body.includes(year) && !/20\d\d\s*(?:년|학년도|학기|-)/.test(q))
      )
        continue
      if (term && title.includes('학기') && !title.includes(term)) continue
      const found = focus.filter((w) => title.includes(w) || body.includes(w))
      if (focus.some((w) => w.endsWith('학과') && w.length > 2 && !found.includes(w))) continue
      if (
        !found.length &&
        !focus.some(
          (w) => w.length >= 4 && (title.includes(w.slice(0, 3)) || title.includes(w.slice(-3))),
        )
      )
        continue
      if (focus.length > 1 && found.length * 2 < focus.length) continue
      if (
        found.length * 2 === focus.length &&
        (!found.some((w) => w.length >= 3 && title.includes(w)) ||
          (focus[0].length >= 4 && !found.includes(focus[0])))
      )
        continue
      const titleHits = words.filter((w) => title.includes(w)).length
      let score = 8 * titleHits + 5 * found.length + 12 * Number(words.includes(title))
      score += lexical(u, tokens, this.idf, unseen)
      if (e) {
        if (e.method === 'qr' && !words.includes('qr')) continue
        score += /첨부|이미지/.test(q) ? 8 : -1
        if (q.includes('신청') && /기간|언제|마감|기한/.test(q) && body.includes('신청기간')) score += 5
        if (/쪽$|구역$/.test(e.location)) score += 3
        if (e.confidence < 0.8) score -= 8
      }
      if (doc.kind === 'guide') {
        score += titleHits || found.length === focus.length ? 8 : 1
        if (!year && !term && found.length === focus.length && /어디서|어떻게|방법|절차/.test(q))
          score += 10
        if (/공지|모집|최신/.test(q)) score -= 13
      } else {
        score -= Math.min(15, (this.latest - Date.parse(doc.date)) / 86400000 / 36)
        if (term && title.includes(term)) score += 5
      }
      ranks.push({ u, score })
    }
    ranks.sort((a, b) => b.score - a.score || b.u.doc.date.localeCompare(a.u.doc.date))
    if (!ranks.length) return []
    const best = ranks[0]
    // E5 문서 간 유사도는 관련 자료에만 반영하므로 첫 출처는 변하지 않는다.
    const others = ranks.slice(1).filter((hit) => hit.score >= best.score - 14)
    for (const hit of others) hit.score += 6 * this.similarity(best.u.index, hit.u.index)
    others.sort((a, b) => b.score - a.score)
    const seen = new Set([best.u.doc.id])
    const hits = [best.u]
    for (const { u } of others) {
      if (seen.has(u.doc.id)) continue
      seen.add(u.doc.id)
      hits.push(u)
      if (hits.length === 3) break
    }
    return hits
  }
  answer(question, scope = 'all', today) {
    const q = compact(question)
    if (['all', 'notice'].includes(scope) && /최근|최신/.test(q)) {
      const topic = q.replace(/최근|최신|공지사항|공지|알려줘|보여줘|건양대/g, '')
      const board = this.notices.find((d) => topic && compact(d.board).startsWith(topic))?.board
      if (!topic || board) {
        const notices = this.notices.filter((d) => !board || d.board === board).slice(0, 5)
        return answer(
          notices.map((d) => d.date + '  ' + d.title).join('\n'),
          notices.map((d) => source(d)),
        )
      }
    }
    if (/^(안녕(하세요|하십니까)?|하이|반가워|hello|hi)$/.test(q))
      return answer('안녕하세요! 건양대 공지나 학사일정에 대해 물어보세요.')
    if (/학식|오늘의메뉴|오늘식단/.test(q))
      return answer('일별 식단은 수집한 자료에 없어요. 학교 식당의 식단표를 확인해 주세요.')
    if (['schedule', 'all'].includes(scope)) {
      const matches = schedule(this.events, question, today, scope === 'schedule')
      if (matches?.length === 0)
        return answer('해당 기간의 학사일정을 찾지 못했어요. 연도와 학기를 확인해 주세요.')
      if (matches) {
        const sources = unique(matches.map((e) => e.id)).map((id) => source(this.docs.get(id)))
        const lines = matches.map((e) => e.label)
        if (scope === 'all' && matches.length === 1 && matches[0].title.endsWith('수강신청')) {
          const guide = [...this.docs.values()].find((d) => d.title === '수강신청')
          const first = guide?.content.slice(0, 30)
          if (first?.includes(matches[0].start.slice(0, 4)) && first.includes(matches[0].title)) {
            lines.push(...guide.content.split('\n').filter((s) => s.startsWith('수강신청 기간')))
            sources.push(source(guide))
          }
        }
        return answer(lines.join('\n'), sources)
      }
    }
    const [best, ...rest] = this.retrieve(question, scope)
    if (!best)
      return answer('관련 자료를 찾지 못했어요. 공지 제목이나 학기, 학과명을 넣어 다시 질문해 주세요.')
    let text =
      excerpt(best, question) ||
      '「' + best.doc.title + '」의 세부 내용은 학교 원문과 첨부파일에서 확인해 주세요.'
    if (best.evidence?.method === 'ocr')
      text += '\n\n이미지에서 읽은 내용이라 날짜와 숫자는 원문에서 확인해 주세요.'
    return answer(
      text,
      [source(best.doc, best.evidence)],
      rest.map((u) => source(u.doc, u.evidence)),
    )
  }
}

function fileExcerpt(rows, q, words) {
  for (const [intent, pattern] of [
    [/이메일|메일주소/, /[\w.+-]+@[\w.-]+\.\w+/],
    [/무단|벌점/, /벌점\s*\d+\s*점/],
    [/최대/, /최대\s*\d+\s*(학점|명|점|회)/],
    [/필수서류/, /필수\s*서류.{4,}\(/],
  ]) {
    if (!intent.test(q)) continue
    const hits = rows.filter((row) => pattern.test(row))
    if (unique(hits.map((s) => compact(s.match(pattern)[0]))).length === 1 && hits[0].length < 220) {
      const i = rows.indexOf(hits[0])
      return rows
        .slice(
          Math.max(0, i - Number(hits[0].length < 24)),
          i + 1 + Number(hits[0].length > 34 && /[가-힣]$/.test(hits[0])),
        )
        .join('\n')
    }
  }
  if (!/기간|마감|기한|언제|몇시|일정|발표일|접수일|신청일|일이랑|오전|오후/.test(q)) return ''
  const deadline = rows.findIndex((line) => /\b(deadline|closing date|apply by)\b/i.test(line))
  if (deadline !== -1) return rows.slice(deadline, deadline + 2).join('\n')
  const stamp = /(?<!\d)(?:1[0-2]|0?[1-9])\s*[월./]\s*(?:[12]\d|3[01]|0?[1-9])(?!\d)/
  let from = 0,
    best = '',
    score = 0
  for (let i = 0; i < rows.length; i++) {
    const row = rows[i],
      next = rows[i + 1] || ''
    if (!stamp.test(row)) continue
    if (stamp.test(next) && (/^(?:\d+시)?\s*[~∼～]/.test(next) || /[~∼～]$/.test(row))) continue
    let anchor = i,
      points = 0
    for (let j = Math.max(from, i - 4); j <= i; j++) {
      const phrase = compact(rows[j])
      if (rows[j].startsWith('※') || phrase.length > 28) continue
      const hit = words.reduce((n, w) => n + (phrase.includes(w) ? Math.min(6, w.length) : 0), 0)
      if (hit >= points) {
        anchor = j
        points = hit
      }
    }
    from = i + 1
    if (!points) continue
    let text = rows.slice(anchor, i + 1).join('\n')
    if (/^[\s\]\[)]*(?:[01]?\d|2[0-3])\s*[:시]\s*[0-5]\d/.test(next)) {
      text += '\n' + next
      points += 2
    }
    if (text.split('(').length > text.split(')').length && next.includes(')') && !stamp.test(next))
      text += '\n' + next
    if (/[~∼]/.test(text)) points++
    if (text.length <= 270 && points > score) {
      score = points
      best = text
    }
  }
  return best
}

function excerpt(unit, question) {
  const text = unit.content.trim()
  if (!text || (!unit.evidence && text.length < 15)) return ''
  const rows = text.split('\n'),
    words = terms(question)
  if (unit.evidence) {
    const fragment = fileExcerpt(rows, compact(question), words)
    if (fragment) return fragment
  }
  if (text.length <= 360) return text
  if (
    unit.doc.title === '통학버스시간표' &&
    question.includes('시간표') &&
    !/방학|주말|서울|호차/.test(question)
  ) {
    const routes = [...text.matchAll(/((?:논산|대전)캠퍼스 승강장)\n((?:\d\d:\d\d\n){5,})/g)]
    if (routes.length)
      return [
        rows[0] + ' · 캠퍼스 간 순환버스',
        ...routes.slice(0, 2).map((r) => r[1] + ' 출발\n' + r[2].trim().split('\n').join(' · ')),
        '다른 노선과 방학 운행 시간은 원문에서 확인해 주세요.',
      ].join('\n\n')
  }
  if (unit.doc.title === '교내장학금' && question.includes('평점') && !question.includes('신입생')) {
    const section = text.match(/성적우수 장학금\(재학생\) 선발기준\n([\s\S]+?)\n하단/)
    if (section)
      return (
        '성적우수 장학금(재학생) 선발기준\n' +
        section[1]
          .split('\n')
          .filter((s) => /학년별|요건|취득|학점|과목|봉사|평점/.test(s))
          .join('\n')
      )
  }
  const normalized = rows.map(compact)
  const how = /방법|절차|어떻게|어디서/.test(question) && /신청|발급|절차/.test(question)
  let winner = 0,
    high = -Infinity,
    method = false
  for (const [i, row] of normalized.entries()) {
    const instruction = how && /^(신청방법|증명발급이용방법|수강신청방법)/.test(row)
    const vicinity = normalized.slice(Math.max(0, i - 2), i + 3).join('')
    const heading =
      row.length < 15 &&
      words.some((w) => w.length >= 4 && !unit.title.includes(w) && row.startsWith(w))
    let score = instruction
      ? 25
      : words.reduce((n, w) => n + (row.includes(w) ? 1 + Math.min(6, w.length) : 0), 0) +
        Math.min(1, row.length / 28) -
        (row.length < 5 ? 2 : 0)
    score += heading ? 14 : 0
    for (const w of words) if (vicinity.includes(w)) score += Math.min(5, w.length)
    if (score > high) {
      winner = i
      high = score
      method = instruction
    }
  }
  let first = winner
  while (!method && first > 0 && rows.slice(first - 1, winner + 1).join('\n').length < 187) first--
  let part = rows.slice(first).join('\n')
  if (rows[winner].length > 360) {
    const positions = words.map((w) => part.indexOf(w)).filter((n) => n >= 0)
    if (positions.length) part = part.slice(Math.max(0, Math.min(...positions) - 65))
  }
  if (part.length > 360) {
    const cut = Math.max(part.lastIndexOf('\n', 359), part.lastIndexOf('. ', 358) + 1)
    part = cut > 223 ? part.slice(0, cut) : part.slice(0, 360).trimEnd() + '…'
  }
  return part.replace(/(?<=\S)\n(?=[^\n]{1,12}(?:\n|$))/g, ' ').trim()
}
