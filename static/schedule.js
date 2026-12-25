// 달력의 start/end는 실제 날짜이며 1~2월은 학년도와 달력 연도가 다르다.
const topics = [
  '수강신청',
  '중간고사',
  '기말고사',
  '종강',
  '개강',
  '성적발표',
  '성적공람',
  '이의신청',
  '계절학기',
  '등록기간',
  '학위수여',
  '휴업일',
  '학적변동',
  '개교기념일',
]
const aliases = {
  기말시험: '기말고사',
  중간시험: '중간고사',
  개강일: '개강',
  종강일: '종강',
  졸업식: '학위수여',
  성적조회: '성적발표',
  등록금납부: '등록기간',
  겨울계절학기: '동계계절학기',
  여름계절학기: '하계계절학기',
}

export function schedule(events, question, today, forced) {
  let q = question.replace(/\s/g, '').replace(/(20\d\d)-([12])(?!\d|학기|월)/g, '$1년$2학기')
  for (const [key, value] of Object.entries(aliases)) q = q.replaceAll(key, value)
  if (/성적(은|이)?(언제|나오는|발표)/.test(q)) q = '성적발표' + q
  const subject = topics.find((t) => q.includes(t))
  const [ty, tm] = today.split('-').map(Number)
  const academic = ty - Number(tm < 3),
    current = tm >= 3 && tm <= 7 ? 1 : 2
  const month = q.includes('이번달') ? tm : Number(q.match(/(?<!\d)(1[0-2]|0?[1-9])월/)?.[1])
  if (!forced && !subject && !q.includes('학사일정') && !(month && q.includes('일정'))) return null
  if (
    !forced &&
    subject &&
    /방법|어디|사이트|학점|메뉴|매뉴얼|로그인|서류|대상|문의|링크|특강|비용|신청서/.test(q)
  )
    return null
  if (forced && !subject && !month && !q.includes('학사일정')) return []
  const explicit = Number(q.match(/20\d{2}/)?.[0])
  let year = explicit || (month ? ty : academic)
  if (q.includes('내년')) year = ty + 1
  if (q.includes('작년')) year = ty - 1
  let term = Number(q.match(/([12])학기/)?.[1])
  const block = q.toUpperCase().match(/[1-4]TERM/)?.[0]
  if (q.includes('다음학기')) {
    term = 3 - current
    year = academic + Number(current === 2)
  }
  if (q.includes('이번학기')) term = current
  if (
    !term &&
    !month &&
    !explicit &&
    !block &&
    ['개강', '종강', '중간고사', '기말고사', '성적발표'].includes(subject)
  )
    term = current
  const upcoming =
    subject === '수강신청' && !term && !month && !explicit && !/작년|내년|올해|정정|포기/.test(q)
  const chosen = []
  for (const event of events) {
    const [y, m] = event.start.split('-').map(Number)
    const title = event.title.replaceAll(' ', '')
    const eventYear = Number(title.match(/(20\d\d)학년도/)?.[1])
    if (upcoming) {
      if (event.end < today) continue
    } else if (month) {
      if (y !== year + Number(month < 3 && q.includes('학년도')) || m !== month) continue
    } else if (subject && eventYear) {
      if (eventYear !== year) continue
    } else if (!event.id.startsWith('haksa_' + year + '_')) continue
    if (block && !title.includes(block + (subject || ''))) continue
    if (term && !title.includes(term + '학기')) continue
    if (subject) {
      const season = q.match(/동계|하계/)?.[0]
      if (season && !title.includes(season)) continue
      if (q.includes('계절학기') && !title.includes('계절학기')) continue
      if (subject === '계절학기' && title.includes('성적') && !q.includes('성적')) continue
      if (!title.includes(subject)) continue
      if (!block && ['기말고사', '중간고사'].includes(subject) && !title.includes('학기' + subject))
        continue
      if (subject === '수강신청') {
        const action = q.match(/포기|정정/)?.[0]
        if (action ? !title.includes(action) : /정정|포기/.test(title)) continue
      }
      if (!month && !block && /^\dTERM/.test(title)) continue
    } else if (!month && !term && !explicit && m !== tm) continue
    chosen.push(event)
    if (upcoming) break
  }
  return chosen
}
