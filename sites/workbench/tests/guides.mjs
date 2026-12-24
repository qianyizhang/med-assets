// Exercise the local guide player against the registered, read-only nine-region study.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import guided from '../../../packages/ultrasound-runtime/regional/guided-studies.json' with { type: 'json' }
import cardiac from '../../../packages/ultrasound-runtime/regional/cardiac.json' with { type: 'json' }
import orientation from '../../../packages/ultrasound-runtime/regional/regional-orientation.json' with { type: 'json' }
import paths from '../../../packages/ultrasound-runtime/regional/probe-paths.json' with { type: 'json' }

for (const { up, front } of Object.values(orientation)) {
  assert.ok(Math.abs(Math.hypot(...up) - 1) < 1e-5)
  assert.ok(Math.abs(Math.hypot(...front) - 1) < 1e-5)
  assert.ok(Math.abs(up.reduce((sum, v, i) => sum + v * front[i], 0)) < 1e-5)
}
const url = new URL(process.argv[2])
assert.equal(url.hostname, '127.0.0.1')
assert.equal(url.protocol, 'http:')
const session = await (await fetch(new URL('/api/session', url))).json()
assert.equal(session.mode, 'standalone')
assert.equal(session.writable, false)
for (const path of ['/api/qualification', '/api/export', '/selected/example']) {
  assert.equal((await fetch(new URL(path, url))).status, 404, path)
}
assert.equal((await fetch(new URL('/api/volumetric/candidate', url), { method: 'POST' })).status, 403)
assert.equal(session.volumetric, guided.cardiac)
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
  const drag = async (x, y, dx, dy, button = 'left') => {
    await page.mouse.move(x, y)
    await page.mouse.down({ button })
    await page.mouse.move(x + dx, y + dy, { steps: 6 })
    await page.mouse.up({ button })
    await page.evaluate(
      () => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))),
    )
  }
  await page.goto(url.href)
  await ready()
  const inset = () => page.locator('#locator').evaluate((c) => c.toDataURL())
  const swapLabel = () => page.locator('#swapLabel').innerText()
  const first = await hash()
  const active = () => page.locator('#dragButton').getAttribute('data-tool')
  const centers = () =>
    page.locator('#names button').evaluateAll((tags) => tags.map((tag) => [tag.style.left, tag.style.top]))
  const beforeViews = await centers()
  await click('viewButton')
  await page.selectOption('#scope', 'veins')
  await click('viewButton')
  await page.selectOption('#scope', 'chambers')
  assert.deepEqual(await centers(), beforeViews)
  await click('viewButton')
  await page.fill('#search', 'nonsense')
  assert.match(await page.locator('#inspect').innerText(), /No matching/)
  await page.fill('#search', 'left inferior pulmonary')
  assert.equal(await page.locator('#inspect details[open] button').count(), 1)
  await page.keyboard.press('Enter')
  assert.equal(await page.locator('#views').isVisible(), false)
  assert.equal(await page.locator('#part').innerText(), 'Left inferior pulmonary vein')
  assert.ok(await page.locator('#pin').isVisible())
  await click('clear')
  assert.ok(await page.locator('#pin').isHidden())
  assert.deepEqual(await centers(), beforeViews)
  assert.equal(await hash(), first)
  await click('dragButton')
  await click('shortcuts')
  await page.locator('#dialog').waitFor()
  assert.match(await page.locator('#dialogTitle').innerText(), /Shortcuts/)
  assert.match(await page.locator('.keyHelp').innerText(), /Fixed in space/)
  await click('close')
  console.log('Verified anatomy groups, search and camera stability')
  await click('fill')
  assert.notEqual(await hash(), first)
  await click('eject')
  assert.equal(await hash(), first)
  const regions = page.locator('#regions button'),
    guides = page.locator('#guides button'),
    stops = page.locator('#stops button')
  const order = ['early', 'first', 'pregnancy', 'late', 'abdomen', 'heart', 'breast', 'carotid', 'thyroid']
  assert.deepEqual(await regions.evaluateAll((items) => items.map((item) => item.dataset.region)), order)
  const region = (key) => page.locator('#regions [data-region="' + key + '"]')
  await page.locator('#regionButton').press('Enter')
  await page.keyboard.press('Tab')
  for (const key of order) {
    assert.equal(await region(key).evaluate((button) => button === document.activeElement), true, key)
    if (key !== order.at(-1)) await page.keyboard.press('Tab')
  }
  for (const [width, height] of [[950, 560], [1440, 900], [1101, 746]]) {
    await page.setViewportSize({ width, height })
    await page.waitForFunction(() => {
      const menu = document.querySelector('#regionMenu').getBoundingClientRect()
      return menu.height > 0 && menu.top >= 8 && menu.bottom <= innerHeight - 7 &&
        menu.left >= 8 && menu.right <= innerWidth - 7
    })
  }
  await page.keyboard.press('Escape')
  assert.ok(await page.locator('#regionMenu').isHidden())
  // A failed volume fetch must expose recovery instead of showing stale anatomy as the new region.
  await page.route('**/abdomen-s1233/base.usvol.bin', (route) => route.abort(), { times: 1 })
  await click('regionButton')
  await region('abdomen').click()
  await page.locator('#retry').waitFor()
  await open(page.locator('#retry'))
  assert.match(await page.locator('#area').innerText(), /Abdomen/)
  let seen = 0,
    visited = 0
  for (const key of order) {
    await click('regionButton')
    await open(region(key))
    const baseline = await hash()
    const { x, y, width: w, height: h } = await page.locator('#twin').boundingBox()
    await click('practice')
    assert.ok(await page.locator('#goal').isVisible())
    assert.equal(await active(), 'tilt')
    assert.notEqual(await hash(), baseline)
    await drag(x + w * 0.5, y + h * 0.5, 0, -77)
    assert.equal(await hash(), baseline)
    assert.match(await page.locator('#practiceHint').innerText(), /Angle matched/)
    await click('watch')
    await click('explore')
    assert.equal(await active(), 'move')
    assert.equal(await swapLabel(), 'Anatomy')
    const before = await hash()
    assert.equal(before, baseline)
    await page.mouse.click(x + w * 0.28, y + h * 0.48)
    assert.equal(await hash(), before)
    await page.keyboard.down('c')
    assert.equal(await active(), 'orbit')
    assert.ok(await page.locator('#pivot').isVisible())
    await page.mouse.move(x + w * 0.5, y + h * 0.21)
    await page.mouse.down()
    await page.keyboard.up('c')
    assert.equal(await active(), 'orbit')
    await page.mouse.move(x + w * 0.5, y + h * 0.83, { steps: 12 })
    await page.mouse.up()
    assert.equal(await active(), 'move')
    assert.equal(await hash(), before)
    await click('home')
    await page.keyboard.down('f')
    await page.keyboard.down('f')
    await page.keyboard.up('f')
    assert.equal(await page.locator('#orientation').inputValue(), 'world')
    assert.equal(await page.locator('#orientationName').innerText(), 'Fixed in space')
    const still = await inset()
    assert.equal(await hash(), before)
    await drag(x + w * 0.34, y + h * 0.48, w * 0.08, 0)
    const fixed = await hash()
    assert.notEqual(fixed, before)
    assert.ok((await inset()) !== still, 'Detail should follow the moving scan')
    await click('focus')
    assert.equal(await swapLabel(), 'Body & probe')
    assert.equal(await active(), 'move')
    assert.equal(await hash(), fixed)
    const body = await inset()
    await drag(x + w * 0.4, y + h * 0.5, 18, 6)
    assert.ok((await inset()) !== body, 'Body inset should follow the moving probe')
    const after = await hash()
    await click('focus')
    assert.equal(await swapLabel(), 'Anatomy')
    assert.equal(await hash(), after)
    await click('focus')
    assert.equal(await hash(), after)
    await click('play')
    await ready()
    await click('explore')
    assert.equal(await swapLabel(), 'Anatomy')
    await click('angleButton')
    await page.selectOption('#orientation', 'skin')
    await page.keyboard.press('Escape')
    assert.equal(await hash(), before)
    await drag(x + w * 0.34, y + h * 0.48, w * 0.08, 0)
    assert.notEqual(await hash(), fixed)
    await click('play')
    await ready()
    await click('explore')
    await drag(x + w * 0.34, y + h * 0.48, w * 0.29, 0)
    const moved = await hash()
    assert.notEqual(moved, before)
    // Camera movement is independent of the acoustic plane, even on skin.
    await drag(x + w * 0.27, y + h * 0.42, 50, 20, 'right')
    assert.equal(await hash(), moved)
    await click('angleButton')
    let last = moved
    for (const axis of ['tilt', 'rock', 'rotate']) {
      await page.locator('#' + axis).fill('8')
      const changed = await hash()
      assert.notEqual(changed, last, axis)
      last = changed
    }
    await click('neutral')
    assert.equal(await hash(), moved)
    await page.keyboard.press('Escape')
    assert.equal(await page.locator('#angles').isVisible(), false)
    await click('focus')
    assert.equal(await page.locator('#views').isVisible(), false)
    assert.equal(await hash(), moved)
    await click('play')
    await ready()
    assert.equal(await hash(), baseline)
    if (key === 'heart') {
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
        if (await page.locator('#reference').isDisabled()) {
          assert.ok(await page.locator('#section').isVisible())
          assert.ok(await page.locator('#source').isHidden())
        } else {
          await page.locator('#ref').evaluate((img) => img.decode())
          assert.match(await page.locator('#source').getAttribute('href'), /^https?:/)
        }
        assert.ok(await page.evaluate(() => document.body.scrollWidth <= innerWidth))
        seen++
      }
    }
    console.log('Verified', await page.locator('#area').innerText())
  }
  console.log('Guides', visited, 'stops', seen)
  assert.equal(visited, 44)
  assert.equal(seen, 123)
  // Compare every B-mode frame with the corresponding Workbench path.
  await click('regionButton')
  await open(region('pregnancy'))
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
  assert.equal(await page.locator('#slider').inputValue(), '62')
  await page.goto(new URL('#pregnancy/4/0', url).href)
  await page
    .locator('#heading')
    .filter({ hasText: /^Abdomen$/ })
    .waitFor()
  await ready()
  const panel = page.locator('#views')
  const abdomen = await hash()
  assert.equal(await active(), 'orbit')
  const bounds = await page.locator('#twin').boundingBox()
  const cx = bounds.x + bounds.width * 0.49,
    cy = bounds.y + bounds.height * 0.46
  await page.mouse.move(cx, cy)
  await page.locator('#hover').waitFor()
  const name = await page.locator('#hover').textContent()
  await page.mouse.click(cx, cy)
  assert.equal(await page.locator('#part').textContent(), name)
  await click('isolate')
  await click('clear')
  await drag(cx, cy, 55, -30)
  assert.equal(await hash(), abdomen)
  await page.locator('#viewButton').press('Enter')
  await panel.waitFor()
  await click('plane')
  assert.equal(await page.locator('#plane').getAttribute('aria-checked'), 'false')
  await click('plane')
  await page.fill('#search', 'stomach')
  await page.locator('#inspect button[value="wall-stomach"]').click()
  assert.equal(await page.locator('#part').innerText(), 'Stomach')
  await click('clear')
  await click('viewButton')
  await page.selectOption('#scope', 'body')
  assert.equal(await page.locator('#watch').getAttribute('aria-pressed'), 'true')
  await click('focus')
  assert.equal(await active(), 'orbit')
  await page.keyboard.down('m')
  await drag(cx, cy, 25, 0)
  await page.keyboard.up('m')
  assert.equal(await active(), 'orbit')
  assert.equal(await page.locator('#explore').getAttribute('aria-pressed'), 'true')
  await click('play')
  await ready()
  assert.equal(await hash(), abdomen)
  console.log('Verified direct inspection, popovers and return to the abdomen')
  assert.deepEqual(errors, [])
} finally {
  await browser.close()
}
