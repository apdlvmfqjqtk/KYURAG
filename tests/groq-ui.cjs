// 기본 검사는 공개 주소를 사용한다. --preview는 배포 전 UI와 서버 중단 시 동작만 확인한다.
const { chromium } = require('playwright')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const site = 'https://apdlvmfqjqtk.github.io/KYURAG/'
const api = 'https://kyurag.onrender.com'
const preview = process.argv.includes('--preview')
const offline = process.argv.includes('--offline') || preview

;(async () => {
  const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME_PATH })
  try {
    const errors = []
    for (const width of [390, 1440, 320]) {
      const page = await browser.newPage({ viewport: { width, height: 880 } })
      page.setDefaultTimeout(15000)
      page.on('pageerror', e => errors.push(e.message))
      let remote = 0
      page.on('request', r => { if (r.url().startsWith(api)) remote++ })
      if (preview) {
        await page.route(site + '**', r => {
          const path = new URL(r.request().url()).pathname.substring('/KYURAG/'.length) || 'index.html'
          return r.fulfill({ path: '_site/' + path })
        })
      }
      if (offline) await page.route(api + '/health', r => r.abort())
      await page.goto(site, {waitUntil: 'networkidle'})
      const toggle = page.locator('#groq')
      assert.equal(await toggle.getAttribute('aria-checked'), 'true')
      await page.locator('.notice').first().waitFor()
      assert.ok(await toggle.isVisible())
      await page.locator('textarea').fill('가'.repeat(500))
      assert.ok(await page.evaluate(() => document.body.scrollWidth <= innerWidth))
      await page.locator('textarea').fill('')
      if (process.env.SNAPSHOT) {
        fs.mkdirSync('.local',{recursive:true})
        await page.screenshot({ path: '.local/groq-home-' + width + '.png' })
      }
      const ask = async q => {
        await page.locator('textarea').fill(q)
        await page.locator('#send').click()
        await page.waitForSelector('.answer', { timeout: 110000 })
      }
      if (width === 390) {
        const reply = offline ? null : page.waitForResponse(api + '/chat', {timeout:110000})
        await ask('기숙사 재학생 선발 기준')
        assert.ok(remote > 0)
        if (!offline) {
          const result = await (await reply).json()
          assert.equal(result.mode,'groq',result.fallback)
          assert.equal(await page.locator('#server-label').innerText(), 'Groq AI')
          assert.ok(result.sources[0].quote)
          assert.equal(await page.locator('.answer').first().innerText(), result.answer)
          assert.match(await page.locator('.author small').first().innerText(), /Groq AI/)
          await page.waitForSelector('.quotation')
          console.log('Live Groq',result.sources[0].id, result.cached ? 'cached' : 'fresh')
        } else {
          assert.match(await page.locator('.reason').innerText(),/연결 오류/)
          assert.match(await page.locator('.author small').innerText(),/원문 검색/)
        }
        if (process.env.SNAPSHOT) await page.screenshot({path:'.local/groq-answer.png'})
        await page.locator('.source .open').first().click()
        await page.waitForSelector('dialog[open] .doc-text')
        await page.keyboard.press('Escape')
        await page.reload()
        await page.waitForSelector('.notice')
      }
      const before = remote
      await toggle.click()
      await ask('2026년 2학기 기말고사 언제야?')
      assert.equal(remote,before)
      assert.match(await page.locator('.answer').innerText(), /12월 7일/)
      console.log(width,'OK')
      await page.close()
    }
    assert.deepEqual(errors,[])
  } finally {
    await browser.close()
  }
})().catch(e => {console.error(e); process.exitCode=1})
