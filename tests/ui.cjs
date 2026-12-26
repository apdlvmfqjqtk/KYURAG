/* 실행 중인 서버를 대상으로 한다. node tests/ui.cjs [URL] */
const { chromium } = require('playwright')
const assert = require('node:assert/strict')

;(async () => {
  const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME_PATH })
  const url = process.argv[2] || 'http://127.0.0.1:8765/'
  const errors = []
  try {
    for (const width of [1440, 390, 768, 320, 500]) {
      const page = await browser.newPage({ viewport: { width, height: width === 1440 ? 940 : 844 } })
      page.setDefaultTimeout(4000)
      page.on('pageerror', (e) => errors.push(e.message))
      let result = await page.goto(url)
      assert.equal(result.status(), 200)
      const click = (selector) => page.locator(selector).first().click()
      const menu = async (view) => {
        if (width <= 900) await click('#menu')
        await click('aside [data-view="' + view + '"]')
      }
      const fits = async () =>
        assert.equal(
          await page.evaluate(
            () =>
              document.documentElement.scrollWidth <= innerWidth && document.body.scrollWidth <= innerWidth,
          ),
          true,
        )
      await page.waitForSelector('.notice')
      // 반복 UI 검사에서는 생성 API 사용량을 소모하지 않는다.
      const groq = page.locator('#groq')
      if (await groq.isVisible() && await groq.getAttribute('aria-checked') === 'true')
        await groq.click()
      if (width === 1440) {
        await click('#status')
        await page.getByText('가장 최근 공지일').waitFor()
        await page.keyboard.press('Escape')
      }
      await page.evaluate(() => document.fonts.ready)
      await fits()
      if (process.env.SNAPSHOT) await page.screenshot({ path: '.local/home-' + width + '.png' })
      await click('.notice .save')
      await click('.notice .open')
      assert.match(
        await page.locator('dialog[open] a').last().getAttribute('href'),
        /^https:\/\/www.konyang.ac.kr\//,
      )
      await page.keyboard.press('Escape')
      await menu('saved')
      assert.equal(await page.locator('#saved-list .notice').count(), 1)
      await menu('notices')
      await page.locator('#filter').fill('수강신청')
      await page.waitForFunction(
        () =>
          [...document.querySelectorAll('#results .notice .open')].length > 0 &&
          [...document.querySelectorAll('#results .notice .open')].every((x) =>
            x.innerText.replaceAll(' ', '').includes('수강신청'),
          ),
      )
      await fits()
      await menu('calendar')
      await page.waitForSelector('.event')
      await click('.event')
      await click('dialog .save')
      await page.keyboard.press('Escape')
      assert.equal(await page.locator('#saved-list .notice').count(), 2)
      await fits()
      await menu('chat')
      await page.locator('textarea').fill('2026년 2학기 기말고사 언제야?')
      await page.keyboard.press('Enter')
      await page.waitForSelector('.source')
      assert.match(await page.locator('.answer').first().innerText(), /12월 7일/)
      await fits()
      if (process.env.SNAPSHOT)
        await page.screenshot({ path: '.local/chat-' + width + '.png', animations: 'disabled' })
      await page.locator('textarea').fill('기숙사 선발 기준')
      await click('#send')
      await page.waitForFunction(() => document.querySelectorAll('.answer').length === 2)
      await page.reload()
      if (width <= 900) await click('#menu')
      await click('.recent')
      assert.equal(await page.locator('.answer').count(), 2)
      if (width === 1440) {
        await click('#new')
        await page.locator('#scope').selectOption('guide')
        await page.locator('textarea').fill('와이파이 비번')
        await page.keyboard.press('Enter')
        await page.waitForSelector('.source')
        assert.match(await page.locator('.answer').innerText(), /스마트키/)
      }
      if (width === 1440 || width === 390) {
        if (width <= 900) await click('#menu')
        await click('#new')
        assert.equal(await page.locator('#scope option[value="files"]').count(), 1)
        await page.locator('#scope').selectOption('files')
        await page.locator('textarea').fill('2027학년도 1학기 국가장학금 1차 신청 마감일')
        await page.keyboard.press('Enter')
        await page.waitForSelector('.source .evidence')
        await fits()
        await click('.source .open')
        await page.waitForSelector('dialog .material[open] .doc-text')
        await page.waitForSelector('dialog .material[open] mark')
        assert.match(await page.locator('dialog .material[open]').innerText(), /국가장학금/)
        await fits()
        if (process.env.SNAPSHOT) await page.screenshot({ path: '.local/evidence-' + width + '.png' })
        await page.keyboard.press('Escape')
        await click('#status')
        await page.getByText('검색 가능한 파일').waitFor()
        await page.keyboard.press('Escape')
      }
      await click('#theme')
      assert.equal(await page.locator('html').getAttribute('data-theme'), 'dark')
      if (width === 390) {
        await page.goto(new URL('static/demo.html', url).href)
        await click('button[aria-label="공지 도우미 열기"]')
        await page.frameLocator('iframe').locator('textarea').waitFor()
      }
      await page.close()
      console.log(width, 'OK')
    }
    assert.deepEqual(errors, [])
  } finally {
    await browser.close()
  }
})().catch((e) => {
  console.error(e)
  process.exitCode = 1
})
