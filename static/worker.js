import { Search } from './search.js'

async function load(name) {
  const res = await fetch(new URL('../' + name, import.meta.url))
  if (!res.ok) throw new Error(name)
  return res
}

async function init() {
  const [records, events, semantic] = await Promise.all([
    load('records.bin').then((r) =>
      new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).json(),
    ),
    load('calendar.json').then((r) => r.json()),
    load('similarity.bin')
      .then((r) => r.arrayBuffer())
      .then((data) => new Int8Array(data))
      .catch(() => null),
  ])
  return new Search(records, events.events, semantic)
}

let engine
self.onmessage = async ({ data: { id, path, payload, today } }) => {
  try {
    engine ??= init().catch((e) => {
      engine = undefined
      throw e
    })
    const index = await engine
    let result
    if (path === '/chat') result = index.answer(payload.question, payload.scope, today)
    else if (path.startsWith('/api/notices?'))
      result = index.noticesPage(new URLSearchParams(path.split('?')[1]))
    else if (path.startsWith('/api/documents/'))
      result = index.docs.get(decodeURIComponent(path.split('/').pop()))
    if (!result) throw new Error('자료 없음')
    self.postMessage({ id, result })
  } catch {
    self.postMessage({ id, error: '검색 자료를 열 수 없어요. 브라우저를 새로고침해 주세요.' })
  }
}
