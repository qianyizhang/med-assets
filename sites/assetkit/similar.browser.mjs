import assert from 'node:assert/strict'
import { mkdir } from 'node:fs/promises'
const { chromium } = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || 'playwright')
const [base, out] = process.argv.slice(2)
assert.equal(new URL(base).hostname, '127.0.0.1')
await mkdir(out, { recursive: true })
const browser = await chromium.launch({
  executablePath: process.env.MODEL_SURVEY_BROWSER,
  chromiumSandbox: true,
  args: ['--enable-unsafe-swiftshader'],
})
const A = 'anatomy:heart:cardiac-atlas@shared-source-r01:cardiac-static-ed'
const B = 'anatomy:heart:opaque-exterior@static-r02:exterior'
const url = base + '#similar/' + encodeURIComponent(A) + '/' + encodeURIComponent(B)
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })
  const errors = []
  page.on('console', (m) => {
    if (m.type() === 'error') console.log(m.text().slice(0, 140))
  })
  page.on('pageerror', (e) => {
    console.log(e.message)
    errors.push(e.message)
  })
  page.setDefaultTimeout(22000)
  const shot = (name) => page.screenshot({ path: out + '/' + name + '.png' })
  async function ready(n) {
    await page.waitForFunction((n) => {
      if (document.querySelector('main>.empty')?.innerText.includes('retry'))
        throw Error(document.querySelector('main').innerText)
      const canvases = [...document.querySelectorAll('#models canvas')]
      return canvases.length === n && canvases.every((x) => x.width > 100)
    }, n)
    assert.ok(await page.evaluate(() => document.body.scrollWidth <= innerWidth))
  }
  const mode = async (name, n) => {
    await page.getByRole('button', { name, exact: true }).press('Enter')
    await ready(n)
  }
  await page.goto(base + '#similar')
  const report = await (await page.request.get(base + '/similarity.json')).json()
  const fresh = report.pairs.filter((p) => p.shortlist && /^(Open|Reopened)$/.test(p.state))
  const deferred = report.pairs.filter((p) => p.state === 'Investigate')
  const entry = !fresh.length && deferred.length ? 'investigate' : 'pending'
  const initial = fresh.length || deferred.length
    ? page.locator('.review-state')
    : page.getByText(/No pending pairs on the shortlist/)
  await initial.waitFor()
  assert.equal(await page.locator('#scope').inputValue(), entry)
  if (deferred.length) {
    await page.locator('#scope').selectOption('investigate')
    await page.getByText('Decision needed', { exact: true }).waitFor()
    await page.getByText('Record decision', { exact: true }).click()
    assert.equal(await page.locator('#decision select[name="choice"]').inputValue(), 'Investigate')
    await page.getByText('Record decision', { exact: true }).click()
    await page.locator('#findPair').fill(deferred[0].review.note)
    await page.locator('.pair-row').first().waitFor()
    await page.locator('#findPair').fill('')
  }
  const cardiacPair = page.locator('.pair-row[href="' + new URL(url).hash + '"]')
  const reopened = fresh.some((p) => p.left === A && p.right === B && p.state === 'Reopened')
  assert.equal(await cardiacPair.count(), reopened ? 1 : 0)
  await shot('pending')
  await page.locator('#scope').selectOption(reopened ? 'pending' : 'decided')
  await page.locator('#findPair').fill(A)
  const matches = page.locator('.pair-row').filter({ hasText: 'Opaque cardiac exterior' })
  const labels = await matches.allInnerTexts()
  assert.equal(new Set(labels).size, labels.length)
  if (labels.length > 1) assert.match(await cardiacPair.innerText(), /static-r02/)
  await cardiacPair.click()
  await page.waitForURL(url)
  await ready(2)
  await page.getByText('152,216 matching triangles').waitFor()
  await shot('similar')
  if (reopened) {
    assert.equal(await page.locator('.review-state').innerText(), 'Reopened')
    await page.getByText(/Evidence changed.*Previous decision/).waitFor()
    assert.equal(await page.locator('#decision select[name="choice"]').inputValue(), '')
    assert.equal(await page.getByRole('link', { name: /preset on/ }).count(), 0)
  } else {
    assert.equal(await page.locator('.review-state').innerText(), 'Reviewed · Presentation')
    await page.getByText('Both exports remain maintained teaching selections.').waitFor()
  }
  await mode('Difference', 1)
  await shot('difference')
  await mode('Overlay', 1)
  await shot('overlay')
  await mode('Shared only', 2)
  await shot('shared')
  for (let i = 0; i < 24; i++) await page.locator('#models canvas').first().press('ArrowRight')
  await shot('posterior')
  await page.setViewportSize({ width: 1050, height: 760 })
  await shot('laptop')
  await page.locator('nav a[data-page="similar"]').click()
  await page.waitForFunction(() => document.querySelector('#findPair')?.value === '')
  await initial.waitFor()
  await page.locator('#scope option[value="' + entry + '"]:checked').waitFor({ state: 'attached' })
  await page.locator('#scope').selectOption('shortlist')
  await page.locator('#findPair').fill('kidney')
  await page.locator('.pair-row').filter({ hasText: /kidney/i }).first().click()
  await page
    .locator('.pair-head')
    .filter({ hasText: /kidney/i })
    .waitFor()
  await page.locator('.review-state').waitFor()
  await shot('survey-kidney')
  // Exercise a verified subset independently of changed cardiac reader pins.
  const source = 'anatomy:hra:eye-anterior-segment@hra-v1-3-r01:diagnostic'
  const view = 'anatomy:hra:eye-anterior-segment@eye-order-r01:teaching'
  await page.goto(base + '#similar/' + encodeURIComponent(view) + '/' + encodeURIComponent(source))
  await page.getByText('Edit decision').click()
  assert.equal(await page.locator('#decision select[name="choice"]').inputValue(), 'Presentation')
  await page.getByText('Edit decision').click()
  await page.getByRole('link', { name: /preset on B/ }).click()
  const preset = page.getByLabel('Presentation preset')
  await preset.locator('option').filter({ hasText: /3 objects/ }).first().waitFor({ state: 'attached' })
  assert.ok(page.url().endsWith('/' + encodeURIComponent(view)))
  assert.match(await preset.locator('option:checked').innerText(), /3 objects/)
  for (let i = 0; i < 24; i++) await page.locator('canvas').first().press('ArrowRight')
  await shot('preset')
  await preset.selectOption('')
  assert.ok(page.url().endsWith('/' + encodeURIComponent(source)))
  await page.getByText('Find similar assets →').click()
  await page.locator('#candidates .pair-row').first().waitFor()
  await page.goto(url)
  await ready(2)
  if (process.argv.includes('--survey')) {
    const verify = page.locator('#verifyPairs')
    if (await verify.isVisible()) {
      await verify.click()
      await verify.waitFor({ state: 'hidden', timeout: 120000 })
    }
    await page.locator('#scope').selectOption('subset')
    assert.ok(await page.locator('#candidates .pair-row').count())
    await shot('contained')
  }
  await page.goto(
    base +
      '#similar/' +
      encodeURIComponent('anatomy:workshop:s1233-body@r1:stomach') +
      '/' +
      encodeURIComponent('assembly:workshop:breathing@missing:stomach'),
  )
  await page.getByText(/no longer registered/).waitFor()
  await page.getByRole('link', { name: 'Open pending reviews →' }).click()
  await initial.waitFor()
  assert.deepEqual(errors, [])
  console.log('Similarity browser checks passed')
} finally {
  await browser.close()
}
