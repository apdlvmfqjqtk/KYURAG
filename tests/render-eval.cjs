// Groq가 꺼진 서버에 실제 공개 웹 화면을 통해 질문한다. 모델 호출이나 브라우저 재검색은 허용하지 않는다.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const { chromium } = require('playwright')
const site = 'https://apdlvmfqjqtk.github.io/KYURAG/'
const server = 'https://kyurag.onrender.com'
const cases = ['benchmark', 'validation', 'holdout'].flatMap(name =>
  JSON.parse(fs.readFileSync('tests/' + name + '.json', 'utf8')),
)

;(async () => {
  const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME_PATH })
  try {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 } })
    page.setDefaultTimeout(95000)
    const errors = []
    page.on('pageerror', e => errors.push(e.message))
    await page.goto(site)
    await page.waitForSelector('.notice')
    assert.equal(await page.locator('#groq').getAttribute('aria-checked'), 'true')
    const health = await page.evaluate(async api => (await fetch(api + '/health')).json(), server)
    assert.equal(health.llm_mode, 'local', 'Groq가 켜진 서버는 python -m kyurag.groq_eval 사용')
    assert.equal(health.search, 'hybrid')
    await page.waitForFunction(() => document.querySelector('#server-label').textContent === 'E5 검색')
    const answers = []
    for (const [, question] of cases) {
      await page.locator('textarea').fill(question)
      const response = page.waitForResponse(r => r.url() === server + '/chat' && r.request().method() === 'POST')
      await page.locator('#send').click()
      const result = await response
      assert.equal(result.status(), 200)
      assert.equal(result.request().postDataJSON().question, question)
      const data = await result.json()
      assert.equal(data.mode, 'local')
      assert.ok(!data.fallback || data.fallback === 'not_configured')
      await page.waitForFunction(n => document.querySelectorAll('.answer').length === n, answers.length + 1)
      assert.equal(await page.locator('.answer').last().textContent(), data.answer)
      if (data.sources.length) {
        const first = await page.locator('article').last().locator('.source .open').first().getAttribute('data-doc')
        assert.equal(first, data.sources[0].id)
      }
      answers.push(data)
      if (answers.length % 10 === 0) console.log(answers.length, 'OK')
    }
    assert.deepEqual(errors, [])
    fs.mkdirSync('.local', {recursive:true})
    fs.writeFileSync('.local/render-answers.json', JSON.stringify({health, answers}))
    console.log(health.today, health.vector_chunks, 'E5')
  } finally {
    await browser.close()
  }
})().catch(e => { console.error(e); process.exitCode = 1 })
