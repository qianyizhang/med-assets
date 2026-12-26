// Exercise the local guide player against the registered, read-only nine-region study.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { openPacks } from '../../../packages/ultrasound-runtime/regional/packs.ts'
import issues from '../guides/known-issues.json' with { type: 'json' }
import {regions as lessons} from '../guides/guides.js'
import {guideZh, issueZh, stepZh} from '../guides/lessons-zh.js'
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
import lock from '../delivery/candidate-lock.json' with { type: 'json' }
import plan from '../../../docs/ultrasound/v1-reference-selection.json' with { type: 'json' }

let candidate = false
const portable = process.argv[3] === '--portable'
let readJSON = async name => (await fetch(new URL(name, url))).json()
let missing = '**/abdomen-s1233/base.usvol.bin'
let alternate = '**/filling/*.bin'
if (portable) {
  const bytes = async path => new Uint8Array(await (await fetch(new URL(path, url))).arrayBuffer())
  const html = await (await fetch(url)).text()
  const pin = html.match(/name="guides-release" content="([a-f0-9]{64})"/)?.[1]
  const manifest = await bytes('release.json')
  const { read } = await openPacks(manifest, pin, key => bytes('packs/' + key + '.bin'))
  readJSON = async path => JSON.parse(new TextDecoder().decode(await read(path)))
  const index = JSON.parse(new TextDecoder().decode(manifest))
  if (index.candidate) {
    candidate = true
    assert.deepEqual(index.candidate, lock)
    const study = await readJSON('api/volumetric')
    assert.equal(study.presets.length, 116)
    assert.ok(!study.exploratory && study.presets.every(p => !p.registration && !p.capture && !p.prior))
    assert.equal(study.regions.flatMap(r => r.sweeps).length, 116)
  }
  const control = await readJSON('api/filling')
  alternate = '**/packs/' + index.members['filling/' + control.chest.path].pack + '.bin'
  missing = '**/packs/' + index.members['volumetric/abdomen-s1233/base.usvol.bin'].pack + '.bin'
  for (const path of ['api/session', 'scanner/index.html']) {
    assert.equal((await fetch(new URL(path, url))).status, 404)
  }
} else {
  for (const path of ['/api/qualification', '/api/export', '/selected/example']) {
    assert.equal((await fetch(new URL(path, url))).status, 404, path)
  }
  assert.equal((await fetch(new URL('/api/volumetric/candidate', url), { method: 'POST' })).status, 403)
}
const session = await readJSON('api/session')
assert.equal(session.mode, 'standalone')
assert.equal(session.writable, false)
assert.equal(session.volumetric, candidate ? lock.study : guided.cardiac)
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
  const drag = async (x, y, dx, dy, button = 'left', steps = 6) => {
    await page.mouse.move(x, y)
    await page.mouse.down({ button })
    await page.mouse.move(x + dx, y + dy, { steps })
    await page.mouse.up({ button })
    await page.evaluate(
      () => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))),
    )
  }
  // Hold the entry module to inspect the actual first paint, then exercise recovery.
  const openingKeys = page.locator('.openingKeys')
  for (const lang of ['zh', 'en']) {
    const entry = new URL(url)
    entry.searchParams.set('lang', lang)
    const hold = Promise.withResolvers()
    await page.route('**/assets/index-*.js', route => hold.promise.then(() => route.abort()), { times: 1 })
    await page.goto(entry.href, {waitUntil: 'commit'})
    await openingKeys.waitFor()
    assert.deepEqual(await openingKeys.locator('kbd').allTextContents(),
      ['C', 'P', lang === 'zh' ? '滚动滚轮' : 'Scroll', 'M', 'T', 'R', '?'])
    assert.match(await openingKeys.innerText(), lang === 'zh' ? /平移探头/ : /Slide probe/)
    assert.match(await openingKeys.innerText(), lang === 'zh' ? /载入后按/ : /Once loaded, press/)
    hold.resolve()
    await page.locator('#retry').waitFor()
    assert.match(await page.locator('#loadText').innerText(), lang === 'zh' ? /无法载入查看器/ : /viewer could not load/)
    assert.ok(await openingKeys.isHidden())
    assert.ok(await page.locator('.welcome').isVisible())
    assert.ok(await page.locator('#rail').isHidden())
  }
  await Promise.all([page.waitForEvent('domcontentloaded'), click('retry')])
  await ready()
  assert.ok(await openingKeys.isHidden())
  assert.ok(await page.locator('.welcome').isHidden())
  assert.ok(await page.locator('#rail').isVisible())
  const inset = () => page.locator('#locator').evaluate((c) => c.toDataURL())
  const swapLabel = () => page.locator('#swapLabel').innerText()
  const first = await hash()
  await click('prototype')
  assert.equal(await page.locator('#dialogTitle').innerText(), 'Known limitations')
  const summaries = await page.locator('#dialogContent a span').allTextContents()
  for (const issue of Object.values(issues)) assert.ok(summaries.includes(issue.summary))
  await page.keyboard.press('Escape')
  assert.equal(await hash(), first)
  assert.equal(await page.evaluate(() => document.activeElement.id), 'prototype')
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
  await page.locator('#search').pressSequentially('mtprc')
  assert.equal(await page.locator('#search').inputValue(), 'mtprc')
  assert.equal(await active(), 'orbit')
  await page.fill('#search', 'nonsense')
  assert.match(await page.locator('#inspect').innerText(), /No matching/)
  await page.fill('#search', 'left inferior pulmonary')
  assert.equal(await page.locator('#inspect details[open] button').count(), 1)
  await page.keyboard.press('Enter')
  assert.equal(await page.locator('#views').isVisible(), false)
  assert.equal(await page.locator('#part').innerText(), 'Left inferior pulmonary vein')
  assert.ok(await page.locator('#pin').isVisible())
  await click('lang-toggle')
  assert.equal(await page.locator('#part').innerText(), '左下肺静脉')
  assert.equal(await page.locator('#part').getAttribute('title'), 'Left inferior pulmonary vein')
  assert.ok(await page.locator('#pin').isVisible())
  await click('viewButton')
  for (const query of ['左下肺静脉', 'left inferior pulmonary']) {
    await page.fill('#search', query)
    assert.deepEqual(await page.locator('#inspect details[open] button').allTextContents(), ['左下肺静脉'])
  }
  await page.keyboard.press('Escape')
  await click('prototype')
  const zhSummaries = await page.locator('#dialogContent a span').allTextContents()
  for (const id of Object.keys(issues)) assert.ok(zhSummaries.includes(issueZh(id)), id)
  await page.keyboard.press('Escape')
  await click('lang-toggle')
  await click('clear')
  assert.ok(await page.locator('#pin').isHidden())
  assert.deepEqual(await centers(), beforeViews)
  assert.equal(await hash(), first)
  await click('dragButton')
  await page.keyboard.press('p')
  assert.equal(await active(), 'pan')
  assert.equal(await page.locator('#tools').isVisible(), false)
  assert.equal(await page.locator('#actions [aria-pressed=true]').getAttribute('value'), 'pan')
  await page.keyboard.press('Shift+Tab')
  assert.equal(await active(), 'pan')
  await page.keyboard.press('c')
  assert.equal(await active(), 'orbit')
  await click('dragButton')
  await click('shortcuts')
  await page.locator('#dialog').waitFor()
  assert.match(await page.locator('#dialogTitle').innerText(), /Shortcuts/)
  assert.match(await page.locator('.keyHelp').innerText(), /Fixed in space/)
  assert.match(await page.locator('.keyHelp').innerText(), /Press once, then drag/)
  await page.keyboard.press('m')
  assert.equal(await active(), 'orbit')
  await click('close')
  await page.keyboard.press('?')
  await page.locator('.keyHelp').waitFor()
  const help = await page.locator('.keyHelp').innerText()
  for (const action of await openingKeys.locator('div span').allTextContents()) {
    assert.ok(help.includes(action), action)
  }
  await page.keyboard.press('Escape')
  console.log('Verified anatomy groups, search and camera stability')
  // A missing companion must leave the original scan usable. Retry and
  // cycling should share the first successful texture until the next mount.
  let reads = 0
  await page.route(alternate, route => ++reads === 1 ? route.abort() : route.continue())
  await open(page.locator('#fill'))
  assert.equal(reads, 1)
  assert.equal(await hash(), first)
  assert.match(await page.locator('#notice').innerText(), /retry/)
  assert.equal(await page.locator('#eject').getAttribute('aria-pressed'), 'true')
  await open(page.locator('#fill'))
  const filled = await hash()
  assert.notEqual(filled, first)
  await click('eject')
  assert.equal(await hash(), first)
  await click('cycle')
  assert.equal(await hash(), filled)
  await click('cycle')
  await click('eject')
  assert.equal(await hash(), first)
  assert.equal(reads, 2)
  await page.unroute(alternate)
  console.log('Verified deferred phase, missing companion recovery and cycle reuse')
  // A temporary camera tool must remain active until release, even when the
  // guide advances underneath it. Explicit navigation still cancels the drag.
  const twin = page.locator('#twin')
  const box = await twin.boundingBox()
  const mx = box.x + box.width / 2, my = box.y + box.height / 2
  await page.keyboard.press('t')
  for (const [button, action] of [['right', 'orbit'], ['middle', 'pan']]) {
    await click('play')
    await page.mouse.move(mx, my)
    await page.mouse.down({ button })
    await page.mouse.move(mx + 10, my + 10)
    const at = await page.locator('#slider').inputValue()
    await page.waitForFunction(n => document.getElementById('slider').value !== n, at)
    await page.mouse.move(mx + 35, my + 35)
    assert.equal(await active(), action)
    assert.equal(await page.locator('#pivot').isVisible(), action === 'orbit')
    await page.mouse.up({ button })
    assert.equal(await active(), 'tilt')
    await click('watch')
    await open(page.locator('#guides button').first())
    await click('home')
    assert.equal(await hash(), first)
  }
  await page.keyboard.press('c')
  console.log('Verified orbit and pan across playback frames')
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
  await page.route(missing, (route) => route.abort(), { times: 1 })
  await click('regionButton')
  await region('abdomen').click()
  await page.locator('#retry').waitFor()
  assert.ok(await openingKeys.isHidden())
  await open(page.locator('#retry'))
  assert.match(await page.locator('#area').innerText(), /Abdomen/)
  const sources = await readJSON('api/references')
  for (const id of ['abdomen-survey--liver-trans', 'carotid-plaque--right-transverse', 'pregnancy-mid-normal--fluid']) {
    assert.ok(!sources[id])
  }
  let illustrated = 0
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
    const hint = () => page.locator('#practiceHint').innerText()
    assert.match(await hint(), /Press T, then drag up to tilt 10°/)
    assert.notEqual(await hash(), baseline)
    await drag(x + w * 0.5, y + h * 0.5, 0, -77)
    assert.equal(await hash(), baseline)
    assert.match(await hint(), /Angle matched/)
    // Leave two manual offsets. The hint must give the exact correction
    // on one axis and then switch to the other, in either language.
    const steer = (dx, dy) => drag(x + w / 2, y + h / 2, dx, dy)
    await steer(-69, -46)
    assert.match(await hint(), /Press T, then drag right to rock 9°/)
    await click('lang-toggle')
    assert.match(await hint(), /按 T 键，向右拖动，使探头摆动 9°/)
    await steer(69, 0)
    assert.match(await hint(), /按 T 键，向下拖动，使探头倾斜 6°/)
    await steer(0, 46)
    assert.equal(await hash(), baseline)
    await page.keyboard.press('r')
    await steer(39, 0)
    assert.match(await hint(), /按 R 键，向左拖动，使探头旋转 18°/)
    await click('lang-toggle')
    assert.match(await hint(), /Press R, then drag left to rotate 18°/)
    await steer(0, 46)
    assert.equal(await page.locator('#rotate').inputValue(), '18')
    await steer(-39, 0)
    assert.match(await hint(), /Angle matched/)
    assert.equal(await hash(), baseline)
    await click('watch')
    // Changing the event spacing must not select a different surface or
    // produce a different scan. The thyroid opening crosses a sharp edge.
    const slide = async steps => {
      await click('explore')
      await drag(Math.round(x + w / 2), Math.round(y + h / 2), 0, -36, 'left', steps)
      const scan = await hash()
      assert.notEqual(scan, baseline, key)
      const limit = await page.locator('#notice').innerText()
      if (limit) {
        assert.match(limit, /Scan limit/)
        await steer(0, 6)
        assert.notEqual(await hash(), scan)
        assert.ok(await page.locator('#notice').isHidden())
      }
      await click('watch')
      return { scan, limit }
    }
    assert.deepEqual(await slide(6), await slide(9), key)
    await click('explore')
    assert.equal(await active(), 'move')
    assert.equal(await swapLabel(), 'Anatomy')
    const before = await hash()
    assert.equal(before, baseline)
    await page.mouse.click(x + w * 0.28, y + h * 0.48)
    assert.equal(await hash(), before)
    await page.keyboard.press('c')
    assert.equal(await active(), 'orbit')
    await page.mouse.move(x + w * 0.5, y + h * 0.21)
    await page.mouse.down()
    assert.ok(await page.locator('#pivot').isVisible())
    // Selecting M during an orbit changes the next drag without altering this one.
    await page.keyboard.press('m')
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
        const route = new URL(page.url()).hash
        // Exercise the actual locale switch on every saved plane, including
        // stations sharing a preset. Changing the copy must never move the probe.
        const localized = await page.evaluate(() => {
          const el = id => document.getElementById(id)
          const scan = () => el('scan').toDataURL()
          const before = scan()
          el('lang-toggle').click()
          const chinese = ['guide', 'heading', 'cue'].map(id => el(id).textContent)
          const same = before === scan()
          el('lang-toggle').click()
          return {chinese, same: same && before === scan(), route: location.hash}
        })
        const guide = lessons[key].guides[j]
        const stop = stepZh(guide.steps[k])
        assert.deepEqual(localized.chinese, [guideZh(guide), stop.label, stop.cue], route)
        assert.ok(localized.same, route)
        assert.equal(localized.route, route)
        const unavailable = await page.locator('#reference').isDisabled()
        if (['#pregnancy/2/0', '#pregnancy/2/40', '#abdomen/5/2', '#heart/2/3'].includes(route)) {
          assert.ok(unavailable, route)
        }
        if (!candidate && Object.keys(sources).length && ['#pregnancy/2/20', '#abdomen/5/1'].includes(route)) assert.ok(!unavailable, route)
        assert.ok(await page.locator('#cue').evaluate((el) =>
          el.scrollHeight <= el.clientHeight + 1 && el.scrollWidth <= el.clientWidth + 1), route)
        const selection = plan.stops[route]
        if (candidate) {
          assert.equal(!unavailable, !!selection?.clinical, route)
          assert.equal(await page.locator('#illustration').isVisible(), !!selection?.illustration, route)
          if (selection) {
            const pin = selection.clinical || selection.illustration
            assert.ok((await page.locator('#ref').getAttribute('src')).includes(pin), route)
            assert.ok(await page.locator('#still').isVisible(), route)
          }
        }
        if (unavailable && candidate && selection?.illustration) {
          assert.equal(await page.locator('#illustration').getAttribute('aria-pressed'), 'true', route)
        } else if (unavailable) {
          assert.ok(await page.locator('#section').isVisible())
          assert.ok(await page.locator('#source').isHidden())
        } else {
          await page.locator('#ref').evaluate((img) => img.decode())
          assert.match(await page.locator('#source').getAttribute('href'), /^https?:/)
        }
        if (await page.locator('#illustration').isVisible()) {
          illustrated++
          const scan = await hash()
          await click('illustration')
          await page.locator('#ref').evaluate((img) => img.decode())
          assert.match(await page.locator('#refCaption').innerText(), /AI illustration.*Not a patient scan/)
          assert.ok(await page.locator('#source').isHidden())
          await click('still')
          assert.match(await page.locator('#dialogContent').innerText(), /Not a patient scan/)
          const links = candidate ? plan.credits[selection.illustration].conditioning.length * 2 : 0
          assert.equal(await page.locator('#dialogContent a').count(), links)
          await click('close')
          if (unavailable) {
            await click('anatomy')
            assert.ok(await page.locator('#section').isVisible())
          } else {
            await click('reference')
            await page.locator('#ref').evaluate((img) => img.decode())
            assert.ok(await page.locator('#source').isVisible())
          }
          assert.equal(await hash(), scan)
        }
        assert.ok(await page.evaluate(() => document.body.scrollWidth <= innerWidth))
        seen++
      }
    }
    console.log('Verified', await page.locator('#area').innerText())
  }
  assert.equal(illustrated, Object.values(sources).filter(r => r.illustration).length)
  console.log('Guides', visited, 'stops', seen, 'illustrations', illustrated)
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
  await page.keyboard.press('m')
  await drag(cx, cy, 25, 0)
  assert.equal(await active(), 'move')
  await page.keyboard.press('t')
  await drag(cx, cy, 0, 35)
  const tilt = Number(await page.locator('#tilt').inputValue())
  assert.ok(tilt > 0)
  await drag(cx, cy, 0, 35)
  assert.ok(Number(await page.locator('#tilt').inputValue()) > tilt)
  assert.equal(await active(), 'tilt')
  await page.keyboard.press('r')
  await drag(cx, cy, 40, 0)
  assert.ok(Number(await page.locator('#rotate').inputValue()) > 0)
  assert.equal(await active(), 'roll')
  const rotated = await hash()
  await page.keyboard.press('p')
  await drag(cx, cy, 20, 10)
  assert.equal(await active(), 'pan')
  await page.keyboard.press('c')
  await drag(cx, cy, 15, 0)
  assert.equal(await active(), 'orbit')
  assert.equal(await hash(), rotated)
  console.log('Verified persistent tool shortcuts and repeated drags')
  assert.equal(await page.locator('#explore').getAttribute('aria-pressed'), 'true')
  await click('play')
  await ready()
  assert.equal(await hash(), abdomen)
  console.log('Verified direct inspection, popovers and return to the abdomen')
  assert.deepEqual(errors, [])
  if (portable) {
    await checkHost(browser, url, candidate)
    if (candidate) await checkCapabilities(browser, url)
    await page.goto(url.href.slice(0, -1) + '#late/0/1')
    await ready()
    assert.equal(page.url(), url.href + '#late/0/1')
    await click('prototype')
    const license = await page.locator('a[href$="three-LICENSE.txt"]').getAttribute('href')
    assert.match(await (await fetch(new URL(license, url))).text(), /MIT License/)
  }
} finally {
  await browser.close()
}

// Exercise a regular HTTPS origin and nested path without ever contacting a remote host.
async function checkHost(browser, local, candidate) {
  const page = await browser.newPage({viewport: {width: 990, height: 675}, serviceWorkers: 'block'})
  const base = 'https://preview.invalid/gallery/ultrasound/'
  const blocked = []
  const errors = []
  let failMedia = false
  page.setDefaultTimeout(20000)
  page.on('pageerror', e => errors.push(e.message))
  await page.route('**/*', async route => {
    const path = route.request().url()
    if (!path.startsWith(base)) {
      blocked.push(path)
      return route.abort()
    }
    const name = path.slice(base.length)
    if (failMedia && name.startsWith('media/')) return route.abort()
    const response = await fetch(new URL(name, local))
    await route.fulfill({status: response.status, contentType: response.headers.get('content-type') || 'application/octet-stream',
      body: Buffer.from(await response.arrayBuffer())})
  })
  await page.goto(base + '#late/0/1')
  if (!candidate) {
    await page.locator('#retry').waitFor()
    assert.match(await page.locator('#loadText').innerText(), /requires a local server/)
  } else {
    await page.locator('#loading').waitFor({state: 'hidden'})
    await page.locator('#ref').evaluate(img => img.decode())
    assert.equal(await page.locator('#illustration').getAttribute('aria-pressed'), 'true')
    assert.ok(await page.locator('#reference').isDisabled())
    await page.click('#still')
    assert.ok(await page.locator('#dialogContent a').count() >= 2)
    assert.ok(await page.evaluate(() => document.body.scrollWidth <= innerWidth))
    await page.keyboard.press('Escape')
    await page.setViewportSize({width: 390, height: 844})
    await page.click('#lang-toggle')
    assert.equal(await page.evaluate(() => localStorage.getItem('lang')), 'zh')
    await page.reload()
    await page.locator('#loading').waitFor({state: 'hidden'})
    assert.equal(await page.title(), '超声解剖')
    assert.equal(await page.locator('html').getAttribute('lang'), 'zh-Hans')
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth))
    await page.click('#mobileMenu')
    await page.locator('#regionButton').waitFor()
    await page.keyboard.press('Escape')
    assert.equal(await page.locator('#mobileMenu').getAttribute('aria-expanded'), 'false')
    await page.click('#lang-toggle')
    assert.equal(page.url(), base + '#late/0/1')
    assert.equal(await page.title(), 'Ultrasound Anatomy')
    await page.setViewportSize({width: 990, height: 675})
    failMedia = true
    for (const stop of ['#breast/0/1', '#abdomen/1/0']) {
      await page.goto(base + stop)
      await page.locator('#loading').waitFor({state: 'hidden'})
      await page.locator('#section').waitFor()
      assert.ok(await page.locator('#source').isHidden())
      assert.ok(await page.locator('#illustration').isHidden())
      assert.ok(await page.locator('#reference').isDisabled())
    }
  }
  assert.deepEqual(blocked, [])
  assert.deepEqual(errors, [])
  await page.close()
  console.log(candidate ? 'Verified nested host, AI default and media fallback' : 'Private host guard passed')
}

async function checkCapabilities(browser, local) {
  const cases = [
    ['http:', null, /HTTPS/],
    ['https:', () => { delete globalThis.DecompressionStream }, /decompress/],
    ['https:', () => { delete HTMLElement.prototype.showPopover }, /popover/],
    ['https:', () => {
      const get = HTMLCanvasElement.prototype.getContext
      HTMLCanvasElement.prototype.getContext = function(type, ...args) {
        return type === 'webgl2' ? null : get.call(this, type, ...args)
      }
    }, /hardware acceleration/],
    ['https:', () => {
      const get = WebGL2RenderingContext.prototype.getParameter
      WebGL2RenderingContext.prototype.getParameter = function(key) {
        return key === this.MAX_3D_TEXTURE_SIZE ? 256 : get.call(this, key)
      }
    }, /another region/],
  ]
  for (const [protocol, setup, message] of cases) {
    const page = await browser.newPage({serviceWorkers:'block'})
    page.setDefaultTimeout(18000)
    const base = protocol + '//device.invalid/project/guides/'
    if (setup) await page.addInitScript(setup)
    await page.route('**/*', async route => {
      const path = route.request().url()
      if (!path.startsWith(base)) return route.abort()
      const response = await fetch(new URL(path.slice(base.length), local))
      await route.fulfill({status:response.status, contentType:response.headers.get('content-type') || 'application/octet-stream',
        body:Buffer.from(await response.arrayBuffer())})
    })
    await page.goto(base)
    await page.locator('#retry').waitFor()
    assert.match(await page.locator('#loadText').innerText(), message)
    if (message.source === 'another region') {
      await page.click('#regionButton')
      await page.click('[data-region="early"]')
      await page.locator('#loading').waitFor({state:'hidden'})
      assert.match(await page.locator('#area').innerText(), /Early/)
    }
    await page.close()
  }
  console.log('Verified HTTPS, deflate, popover, WebGL and 256-voxel device fallback messages')
}
