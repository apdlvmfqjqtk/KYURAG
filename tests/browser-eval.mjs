// node tests/browser-eval.mjs [공개 주소] [결과 경로]
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { performance } from 'node:perf_hooks'
import { Search } from '../static/search.js'

const cases = ['benchmark', 'validation', 'holdout'].flatMap((key) =>
  JSON.parse(readFileSync('tests/' + key + '.json', 'utf8')),
)
let answer, close
const url = process.argv[2]
if (url) {
  const { createRequire } = await import('node:module')
  const { chromium } = createRequire(import.meta.url)('playwright')
  const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME_PATH })
  close = () => browser.close()
  try {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 } })
    const errors = []
    page.on('pageerror', (e) => errors.push(e.message))
    await page.goto(url, { waitUntil: 'networkidle' })
    await page.waitForSelector('.notice')
    const sizes = await page.evaluate(() =>
      performance.getEntriesByType('resource').map((r) => [r.name.split('/').pop(), r.transferSize]),
    )
    if (sizes.some(([key]) => key === 'records.bin')) throw new Error('첫 화면에서 전체 자료를 받음')
    console.log(
      'home',
      sizes.reduce((n, [, size]) => n + size, 0),
      'bytes',
    )
    await page.evaluate(() => {
      window.testWorker = new Worker(new URL('static/worker.js', location.href), { type: 'module' })
    })
    answer = (q) =>
      page.evaluate(
        (question) =>
          new Promise((resolve, reject) => {
            const timer = setTimeout(() => reject(Error('worker timeout')), 25000)
            const w = window.testWorker
            w.onmessage = ({ data }) => {
              clearTimeout(timer)
              data.error ? reject(Error(data.error)) : resolve(data.result)
            }
            w.onerror = (e) => reject(Error(e.message))
            w.postMessage({
              id: 1,
              path: '/chat',
              today: '2026-12-25',
              payload: { question, scope: 'all' },
            })
          }),
        q,
      )
    if (errors.length) throw Error(errors.join(','))
  } catch (e) {
    await close()
    throw e
  }
} else {
  const load = (name) => readFileSync('_site/' + name)
  const search = new Search(
    JSON.parse(gunzipSync(load('records.bin'))),
    JSON.parse(load('calendar.json')).events,
    new Int8Array(load('similarity.bin')),
  )
  answer = (q) => search.answer(q, 'all', '2026-12-25')
}
try {
  const results = [],
    times = []
  for (const [, q] of cases) {
    const start = performance.now()
    results.push(await answer(q))
    times.push(performance.now() - start)
  }
  const first = times.shift()
  times.sort((a, b) => a - b)
  console.log(
    'first',
    first.toFixed(1),
    'ms; warm p50',
    times[29].toFixed(2),
    'p95',
    times[56].toFixed(2),
    'ms',
  )
  if (!process.argv[3]) mkdirSync('.local',{recursive:true})
  writeFileSync(process.argv[3] || '.local/pages-answers.json', JSON.stringify(results))
} finally {
  if (close) await close()
}
