// Exercise the local guide player against the registered, read-only three-region study.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import cardiac from '../app/src/cardiac.json' with { type: 'json' }
import paths from '../app/src/probe-paths.json' with { type: 'json' }

const url = new URL(process.argv[2])
assert.equal(url.hostname, '127.0.0.1')
assert.equal(url.protocol, 'http:')
const session = await (await fetch(new URL('/api/session', url))).json()
assert.equal(session.writable, false)
assert.equal(session.volumetric, cardiac.bundle)
const { chromium } = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || 'playwright')
const browser = await chromium.launch({
  executablePath: process.env.MODEL_SURVEY_BROWSER,
  chromiumSandbox: true,
  args: ['--use-angle=metal'],
})
try {
  const page = await browser.newPage({ viewport: { width: 1101, height: 746 }, reducedMotion: 'reduce' })
  page.setDefaultTimeout(18000)
  const errors = []
  page.on('pageerror', (error) => errors.push(error.message))
  const ready = () => page.locator('#loading').waitFor({ state: 'hidden' })
  const click = (id) => page.locator('#' + id).click()
  const hash = async () => {
    const data = await page.locator('#scan').evaluate((c) => c.toDataURL().split(',')[1])
    return createHash('sha256').update(Buffer.from(data, 'base64')).digest('hex')
  }
  const open = async (item) => {
    await item.click()
    await ready()
  }
  const drag = async (x, y, dx, dy) => {
    await page.mouse.move(x, y)
    await page.mouse.down()
    await page.mouse.move(x + dx, y + dy, { steps: 6 })
    await page.mouse.up()
    await page.evaluate(
      () => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))),
    )
  }
  await page.goto(url.href)
  await ready()
  const first = await hash()
  await click('fill')
  assert.notEqual(await hash(), first)
  await click('eject')
  assert.equal(await hash(), first)
  const regions = page.locator('#regions button'),
    guides = page.locator('#guides button'),
    stops = page.locator('#stops button')
  assert.equal(await regions.count(), 3)
  // A failed volume fetch must expose recovery instead of showing stale anatomy as the new region.
  await page.route('**/abdomen-s1233/base.usvol.bin', (route) => route.abort(), { times: 1 })
  await regions.nth(1).click()
  await page.locator('#retry').waitFor()
  await open(page.locator('#retry'))
  assert.match(await page.locator('#area').innerText(), /Abdomen/)
  let seen = 0,
    visited = 0
  for (let i = 0; i < 3; i++) {
    await open(regions.nth(i))
    const baseline = await hash()
    const { x, y, width: w, height: h } = await page.locator('#twin').boundingBox()
    await click('practice')
    assert.notEqual(await hash(), baseline)
    await drag(x + w * 0.5, y + h * 0.5, 0, -77)
    assert.equal(await hash(), baseline)
    await click('watch')
    await click('explore')
    const before = await hash()
    await drag(x + w * 0.34, y + h * 0.48, w * 0.29, 0)
    const moved = await hash()
    assert.notEqual(moved, before)
    await click('orbit')
    await drag(x + w * 0.27, y + h * 0.42, 50, 20)
    assert.equal(await hash(), moved)
    await click('tilt')
    await drag(x + w * 0.55, y + h * 0.45, 28, -27)
    const tilted = await hash()
    assert.notEqual(tilted, moved)
    await click('roll')
    await drag(x + w * 0.47, y + h * 0.51, 62, 0)
    assert.notEqual(await hash(), tilted)
    await click('focus')
    await click('play')
    await ready()
    assert.equal(await hash(), baseline)
    if (i === 2) {
      for (const value of ['normal-0-2', 'normal-0-5', '']) {
        await page.selectOption('#echoPhase', value)
        await ready()
        assert.equal((await hash()) === baseline, value === '')
      }
    }
    for (let j = 0; j < (await guides.count()); j++) {
      await open(guides.nth(j))
      visited++
      for (let k = 0; k < (await stops.count()); k++) {
        await open(stops.nth(k))
        await page.locator('#ref').evaluate((img) => img.decode())
        assert.match(await page.locator('#source').getAttribute('href'), /^https?:/)
        assert.ok(await page.evaluate(() => document.body.scrollWidth <= innerWidth))
        seen++
      }
    }
    console.log('Verified', await page.locator('#area').innerText())
  }
  console.log('Guides', visited, 'stops', seen)
  assert.equal(visited, 16)
  assert.equal(seen, 52)
  // Compare every B-mode frame with the corresponding Workbench path.
  await open(regions.nth(0))
  for (const [title, id, expected] of [
    ['Fetal heart', '3vt', cardiac.chestSequence],
    ['Fetal pelvis', 'bladder', 'b204d439e0cddacba1553fbd161c2fde0f7631c66a12d09f62aeb482f2ed692f'],
  ]) {
    await open(page.getByRole('button', { name: title, exact: true }))
    const path = paths.views['pregnancy-mid-normal--' + id]
    const sequence = createHash('sha256')
    const position = page.locator('#slider')
    for (let n = 0; n < path.steps.length; n++) {
      if (n) await position.press('ArrowRight')
      assert.equal(await position.inputValue(), String(n))
      sequence.update(await hash())
    }
    assert.equal(sequence.digest('hex'), expected)
    console.log('Matched', title, path.steps.length)
  }
  // Same-tab links change only the fragment. Do not leave the previous region on screen.
  await page.goto(new URL('#heart/1/2', url).href)
  await page.getByRole('heading', { name: 'RV outflow', exact: true }).waitFor()
  await ready()
  assert.match(await page.locator('#area').innerText(), /Heart/)
  await page.reload()
  await ready()
  assert.equal(await page.locator('#slider').inputValue(), '2')
  assert.deepEqual(errors, [])
} finally {
  await browser.close()
}
