// 첫 화면은 최신 공지 다섯 건만 받고, 검색에 필요한 큰 파일은 워커에서 한 번 읽는다.
const kst = () => new Date(Date.now() + 9 * 3600000).toISOString().slice(0, 10)
let startup,
  calendar,
  worker,
  counter = 0
const tasks = new Map()

async function read(url) {
  const response = await fetch(url)
  if (!response.ok) throw new Error('자료를 가져오지 못했어요. 다시 시도해 주세요.')
  return response.json()
}

function dispatch(path, options) {
  if (!worker) {
    worker = new Worker(new URL('./worker.js', import.meta.url), { type: 'module' })
    worker.onmessage = ({ data }) => {
      const task = tasks.get(data.id)
      if (!task) return
      tasks.delete(data.id)
      if (data.error) task.reject(new Error(data.error))
      else task.resolve(data.result)
    }
    worker.onerror = () => {
      worker?.terminate()
      worker = undefined
      for (const task of tasks.values()) task.reject(new Error('검색 모듈을 다시 불러와 주세요.'))
      tasks.clear()
    }
  }
  return new Promise((resolve, reject) => {
    const id = ++counter
    const payload = options?.body ? JSON.parse(options.body) : {}
    tasks.set(id, { resolve, reject })
    options?.signal?.addEventListener(
      'abort',
      () => {
        if (tasks.delete(id)) reject(new Error('검색 시간이 초과됐어요.'))
      },
      { once: true },
    )
    worker.postMessage({ id, path, payload, today: kst() })
  })
}

const host = 'https://kyurag.onrender.com'
let checking
function probe(observe) {
  checking ??= fetch(host + '/health', { signal: AbortSignal.timeout(65000), cache: 'no-store' })
    .then(async (response) => {
      if (!response.ok) throw Error('서버 준비 중')
      const info = await response.json()
      if (info.app !== 'KYURAG') throw Error('서버 확인 필요')
      observe(info)
    })
    .finally(() => { checking = undefined })
  return checking
}

async function serverAnswer(options, observe) {
  // 무료 서버가 잠들었을 때 CORS 사전 요청이 먼저 실패하지 않도록 준비 상태를 확인한다.
  await probe(observe)
  const res = await fetch(host + '/chat', options)
  if (!res.ok) throw Error('응답 실패')
  const data = await res.json()
  if (typeof data.answer !== 'string' || !Array.isArray(data.sources)) throw Error('응답 형식 오류')
  return data
}

export async function request(path, options, useServer = false, observe = () => {}) {
  if (useServer && path === '/health') probe(observe).catch(() => observe(null))
  if (path === '/chat' && useServer) {
    try {
      return await serverAnswer(options, observe)
    } catch {
      observe(null)
      const local = await dispatch(path, { body: options.body })
      return { ...local, fallback: 'network' }
    }
  }
  if (path === '/health' || path === '/api/notices?limit=5') {
    startup ??= read('start.json').catch((e) => {
      startup = undefined
      throw e
    })
    const data = await startup
    if (path === '/health') return { ...data.health, today: kst() }
    return { items: data.latest, total: data.health.counts.notice }
  }
  if (path === '/api/calendar') {
    calendar ??= read('calendar.json').catch((e) => {
      calendar = undefined
      throw e
    })
    return calendar
  }
  return dispatch(path, options)
}
