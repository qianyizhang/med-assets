import assert from 'node:assert/strict'
import { mkdir } from 'node:fs/promises'
const { chromium } = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || 'playwright')
const [address, out] = process.argv.slice(2)
const base = new URL(address).href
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
      const issue = document.querySelector('#models')?.innerText.trim()
      if (issue) throw Error(issue)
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
  const report = await (await page.request.get(new URL('/similarity.json', base).href)).json()
  const scope = page.getByRole('combobox', { name: 'Scope', exact: true })
  const status = page.getByRole('combobox', { name: 'Review status', exact: true })
  const relation = page.getByRole('combobox', { name: 'Relationship', exact: true })
  const search = page.getByRole('searchbox', { name: 'Search pairs' })
  const planOnly = page.getByLabel('Maintenance plan only')
  const initial = page.locator('.review-state')
  const rowCount = async (n) => {
    await page
      .locator('#pairCount strong')
      .filter({ hasText: new RegExp('^' + n + ' pairs? ·') })
      .waitFor()
    assert.equal(await page.locator('#candidates .pair-row').count(), Math.min(n, 45))
  }
  await initial.waitFor()
  assert.equal(await scope.inputValue(), 'maintained')
  assert.equal(await status.inputValue(), 'all')
  assert.equal(await relation.inputValue(), 'all')
  const shortlist = report.pairs.filter((p) => p.shortlist)
  const maintained = shortlist.filter((p) => p.maintained)
  const reopened = maintained.some((p) => p.left === A && p.right === B && p.state === 'Reopened')
  await rowCount(maintained.length)
  await ready(2)
  await shot('maintained')
  await search.focus()
  for (const control of [scope, status, relation, planOnly]) {
    await page.keyboard.press('Tab')
    assert.ok(await control.evaluate((el) => el === document.activeElement))
  }
  // A wrapped plan count and a cropped first row are easy to miss on a tall screen.
  await page.setViewportSize({ width: 880, height: 690 })
  const largeText = await page.addStyleTag({
    content: '.queue :is(label, input, select, summary, button) {font-size: 120% !important}',
  })
  await page.locator('#discovery summary').click()
  await page.locator('#signalFilter').press('Tab')
  assert.ok(
    await page
      .locator('#planTotal')
      .evaluate((el) => el.clientHeight <= parseFloat(getComputedStyle(el).lineHeight) + 1),
  )
  assert.ok(
    await page
      .locator('#candidates .pair-row')
      .first()
      .evaluate(
        (el) => el === document.activeElement && el.getBoundingClientRect().bottom <= innerHeight,
      ),
  )
  await largeText.evaluate((el) => el.remove())
  await page.locator('#discovery summary').click()
  await page.setViewportSize({ width: 1440, height: 900 })
  await status.selectOption('open')
  await rowCount(maintained.filter((p) => p.state === 'Open').length)
  if (!maintained.some((p) => p.state === 'Open')) {
    assert.equal(await page.locator('#case canvas, #decision, .review-state').count(), 0)
    await page.getByText(/No unreviewed pairs/).waitFor()
    await shot('empty')
  }
  await status.selectOption('investigate')
  await rowCount(maintained.filter((p) => p.state === 'Investigate').length)
  await status.selectOption('reopened')
  await rowCount(maintained.filter((p) => p.state === 'Reopened').length)
  await status.selectOption('all')
  await scope.selectOption('draft')
  await page
    .locator('.revision-group')
    .filter({ hasText: /cardiac-parts-r01.*cardiac-parts-r02.*11/ })
    .waitFor()
  await rowCount(14)
  await ready(2)
  await shot('draft-group')
  await search.fill('fetal heart development review')
  await rowCount(11)
  const partNames = await page.locator('#candidates .pair-row strong').allTextContents()
  assert.equal(new Set(partNames).size, 11)
  await search.fill('')
  await rowCount(14)
  await status.selectOption('reviewed')
  await relation.selectOption('duplicate')
  await rowCount(1)
  await page
    .locator('#case')
    .getByText(/ventricular-septum/)
    .first()
    .waitFor()
  await ready(2)
  await shot('draft')
  await page.getByText('Edit decision', { exact: true }).click()
  await page.locator('#decision textarea').fill('Local unsaved note for the draft comparison')
  await status.selectOption('open')
  await rowCount(0)
  await status.selectOption('reviewed')
  await page.locator('#decision textarea').waitFor()
  assert.equal(
    await page.locator('#decision textarea').inputValue(),
    'Local unsaved note for the draft comparison',
  )
  await relation.selectOption('all')
  await scope.selectOption('historical')
  await rowCount(122)
  await ready(2)
  await shot('historical')
  await scope.selectOption('all')
  await rowCount(shortlist.length)
  await page.getByRole('button', { name: 'Show more' }).click()
  assert.equal(await page.locator('.pair-row').count(), 90)
  await page.locator('#discovery summary').click()
  await page.getByLabel('Include weaker leads').check()
  await status.selectOption('open')
  await rowCount(report.pairs.filter((p) => !p.shortlist).length)
  await page.getByLabel('Discovery signal').selectOption('source')
  await rowCount(report.pairs.filter((p) => !p.shortlist && p.signals.source).length)
  await page.getByRole('button', { name: 'Reset filters' }).press('Enter')
  await rowCount(maintained.length)
  await search.fill('zzz missing pair zzz')
  await rowCount(0)
  assert.equal(await page.locator('#case canvas, #decision').count(), 0)
  await search.fill('')
  await rowCount(maintained.length)
  assert.equal(await search.evaluate((el) => el === document.activeElement), true)
  const cardiacPair = page.locator('.pair-row[href="' + new URL(url).hash + '"]')
  await status.selectOption(reopened ? 'reopened' : 'reviewed')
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
  assert.equal(await scope.inputValue(), 'maintained')
  await scope.selectOption('all')
  await page.locator('#findPair').fill('kidney')
  await page
    .locator('.pair-row')
    .filter({ hasText: /kidney/i })
    .first()
    .click()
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
  await preset
    .locator('option')
    .filter({ hasText: /3 objects/ })
    .first()
    .waitFor({ state: 'attached' })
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
    const cold = !(await relation.locator('option[value="subset"]').innerText()).includes(' · ')
    if (cold)
      await page.route(
        '**/similarity.json?verify=shortlist',
        (r) => r.fulfill({ status: 503, body: 'Unavailable' }),
        { times: 1 },
      )
    await relation.selectOption('subset')
    if (cold) {
      await page.getByText('Geometry check failed.', { exact: true }).waitFor()
      assert.equal(await page.locator('#case canvas, #decision').count(), 0)
      await page.getByRole('button', { name: 'Retry check' }).press('Enter')
    }
    await page
      .locator('#pairCount strong')
      .filter({ hasText: /^12 pairs/ })
      .waitFor({ timeout: 120000 })
    assert.equal(await page.locator('#candidates .pair-row').count(), 12)
    await ready(2)
    await shot('contained')
    await relation.selectOption('partial')
    await rowCount(19)
    await relation.selectOption('near')
    await rowCount(4)
    await relation.selectOption('same')
    await rowCount(2)
    await relation.selectOption('sourceOnly')
    await rowCount(107)
    await relation.selectOption('different')
    await rowCount(19)
    await relation.selectOption('unavailable')
    await rowCount(0)
    await scope.selectOption('historical')
    await rowCount(1)
    await page
      .getByText(/Geometry unavailable/)
      .first()
      .waitFor()
    await page.getByRole('button', { name: 'Reset filters' }).click()
    await rowCount(maintained.length)
  }
  // Source contracts remain separately navigable from all discovered candidates.
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto(base + '#similar/maintenance')
  await page.locator('#planOnly:checked').waitFor({ state: 'attached' })
  const plan = report.pairs.filter((p) => p.maintenance)
  assert.equal(plan.length, 144)
  await page.getByText('144 pairs · 146 exports · 61 assets').waitFor()
  await page.getByText('37 geometry pairs · 107 shared source only', { exact: true }).waitFor()
  await page.getByText('Source & maintenance', { exact: true }).waitFor()
  await rowCount(144)
  await page.locator('#morePairs').press('Enter')
  assert.equal(await page.locator('.pair-row').count(), 90)
  await shot('full-plan')
  await relation.selectOption('sourceOnly')
  await search.fill('eye-exterior-courses')
  await page
    .locator('.pair-row')
    .filter({ hasText: /extraocular/i })
    .click()
  await page
    .locator('.relationship')
    .filter({ hasText: /Shared source · Geometry unconfirmed/ })
    .waitFor()
  await page
    .locator('.plan')
    .getByText(/Seven parts per side/)
    .waitFor()
  await ready(2)
  await page.getByText(/Source parts in default scene · 7 of 14/).waitFor()
  await page.getByText('Component differences · 7', { exact: true }).press('Enter')
  await page.getByRole('button', { name: /Inspect Inferior oblique muscle.r/ }).press('Enter')
  await ready(2)
  await page
    .locator('#fitNote')
    .filter({ hasText: /Inferior oblique muscle.r/ })
    .waitFor()
  await shot('eye-detail')
  await mode('Side by side', 2)
  await mode('Source parts', 2)
  assert.equal(await page.locator('.pair-row').count(), 1)
  assert.equal(await page.getByRole('button', { name: 'Shared only' }).count(), 0)
  await page.getByText('Edit decision', { exact: true }).click()
  assert.deepEqual(await page.locator('#decision select[name="choice"] option').allTextContents(), [
    'Choose…',
    'Share components',
    'Variant',
    'Investigate',
  ])
  assert.equal(await page.locator('#decision select[name="preferred"]').count(), 0)
  await shot('eye-source')
  await search.fill('0.148 mm')
  await page
    .locator('.pair-row')
    .filter({ hasText: /limited-falx/ })
    .press('Enter')
  await page
    .locator('.plan')
    .getByText(/0.214% separation/)
    .waitFor()
  await page.getByText('Reviewed · Variant', { exact: true }).waitFor()
  await ready(2)
  await shot('falx')
  await search.fill('')
  await relation.selectOption('all')
  for (const [term, total] of [
    ['oral floor', '12,544'],
    ['right cuff and muscle', '9,072'],
    ['right calf, Achilles', '22,519'],
  ]) {
    await page.locator('#findPair').fill(term)
    await page.locator('.pair-row').first().press('Enter')
    await page.getByText(total + ' matching triangles', { exact: true }).waitFor()
    await page.getByText('Reviewed · Share components', { exact: true }).waitFor()
    await ready(2)
    await page.getByText(/Matched objects only/).waitFor()
  }
  await shot('calf')
  await page.locator('#findPair').fill('FJ1263')
  const tooth = page.locator('.pair-row').filter({ hasText: 'gingiva' })
  await tooth.press('Enter')
  await page.getByText('26 matched objects', { exact: false }).waitFor()
  await page
    .locator('.plan')
    .getByText(/cross in 22 of 26 neighboring tooth pairs/)
    .waitFor()
  await page.getByText('Component differences · 2', { exact: true }).press('Enter')
  await page.getByText('Reversed winding', { exact: true }).waitFor()
  await page.getByText('Different topology', { exact: true }).waitFor()
  await ready(2)
  await shot('dentition')
  await page.getByRole('button', { name: /Inspect FJ1263/ }).press('Enter')
  await ready(2)
  await page
    .locator('#fitNote')
    .filter({ hasText: /Reversed winding.*FJ1263/ })
    .waitFor()
  await page.waitForFunction(() => document.activeElement?.tagName === 'CANVAS')
  await shot('molar')
  await page.getByRole('button', { name: /Inspect FJ1275/ }).press('Enter')
  await ready(2)
  await page
    .locator('#fitNote')
    .filter({ hasText: /Different topology.*FJ1275/ })
    .waitFor()
  await page.waitForFunction(() => document.activeElement?.tagName === 'CANVAS')
  await mode('Side by side', 2)
  await page.locator('#findPair').fill('ulna')
  await page
    .locator('.pair-row')
    .filter({ hasText: /median nerve/i })
    .filter({ hasText: /capsule/i })
    .click()
  await ready(2)
  await page.getByText('Component differences · 1', { exact: true }).press('Enter')
  await page.getByText('Changed triangulation', { exact: true }).waitFor()
  await page.getByText('Recipes and evidence', { exact: false }).press('Enter')
  await page.getByText('tools/z_limb.py', { exact: true }).waitFor()
  await shot('maintenance')
  await page.setViewportSize({ width: 1050, height: 760 })
  await ready(2)
  await shot('maintenance-laptop')
  await page.locator('#findPair').fill('284 and 286')
  await page.locator('.pair-row').first().press('Enter')
  await page.getByText(/maximum separation/).waitFor()
  assert.equal(await page.getByRole('button', { name: 'Shared only' }).count(), 0)
  await page.locator('#findPair').fill('')
  await planOnly.uncheck()
  await page.locator('.pair-row').first().waitFor()
  // The retained selection can live beyond the first page. Keep it visible.
  await page.locator('#pairCount strong').filter({ hasText: new RegExp('^' + maintained.length + ' pairs') }).waitFor()
  const kept = maintained.findIndex(p => p.review?.note.includes('284 and 286'))
  assert.ok(kept > 0)
  assert.equal(await page.locator('.pair-row').count(), Math.max(45, kept + 1))
  assert.match(await page.locator('.pair-row[aria-current]').innerText(), /umbilical-vein/)
  for (const [term,expected] of [['5,448-face','5,448'], ['bilateral source once','3,408']]) {
    await search.fill(term)
    await page.locator('.pair-row').first().press('Enter')
    await page.getByText(expected+' matching triangles').waitFor()
    await mode('Difference',1)
    await shot('subset-'+expected.replace(',',''))
    await mode('Shared only',2)
  }
  await search.fill('lungs and liver in motion')
  await page.locator('.pair-row').first().press('Enter')
  await page.getByText(/Blender motion is checked/).waitFor()
  await page.getByText('Reviewed · Share components', { exact: true }).waitFor()
  await page.goto(
    base +
      '#similar/' +
      encodeURIComponent('anatomy:workshop:s1233-body@r1:stomach') +
      '/' +
      encodeURIComponent('assembly:workshop:breathing@missing:stomach'),
  )
  await page.getByText(/no longer registered/).waitFor()
  await page.getByRole('link', { name: 'Open maintained pairs →' }).click()
  await initial.waitFor()
  assert.deepEqual(errors, [])
  console.log('Similarity browser checks passed')
} finally {
  await browser.close()
}
