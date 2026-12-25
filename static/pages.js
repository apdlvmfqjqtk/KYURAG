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

export async function request(path, options) {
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
