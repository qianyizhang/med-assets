// Local, prepared Guides study. Run from the repo root after workbench:build.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { parseArgs } from 'node:util'
import { regions } from '../guides/guides.js'
import selection from '../../../packages/ultrasound-runtime/regional/guided-studies.json' with { type: 'json' }
import { serve } from './loopback.mjs'
import { observeScene } from './guide-scene.mjs'
import { degrees, distance, review, samePose, sameScan, tolerance, tracking } from './guide-motion-metrics.mjs'

const { values } = parseArgs({ options: { laptop: { type: 'boolean' }, hints: { type: 'boolean' } } })
const viewport = values.laptop ? { width: 1101, height: 746 } : { width: 1440, height: 900 }
const { chromium } = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || 'playwright')
const report = { viewport, tolerance, review, regions: {}, failures: [] }

await serve('workbench', ['guides', '--port', '0'], async url => {
  const session = await (await fetch(url + 'api/session')).json()
  assert.equal(session.writable, false)
  assert.equal(session.volumetric, selection.cardiac)
  report.study = session.volumetric
  report.entry = createHash('sha256').update(await (await fetch(url)).text()).digest('hex')
  const browser = await chromium.launch({
    executablePath: process.env.MODEL_SURVEY_BROWSER, chromiumSandbox: true, args: ['--use-angle=metal'],
  })
  report.browser = browser.version()
  try {
    const page = await browser.newPage({ viewport, reducedMotion: 'reduce' })
    page.setDefaultTimeout(18000)
    page.on('pageerror', e => report.failures.push(e.message))
    for (const region of Object.keys(regions)) {
      const result = report.regions[region] = { review: [], slides: [] }
      try {
        await runRegion(page, url, region, result)
        console.error(region, 'passed, review items', result.review.length)
      } catch (e) {
        report.failures.push(region + ': ' + e.stack)
        console.error(region, e.message)
      }
    }
  } finally {
    await browser.close()
  }
})
console.log(JSON.stringify(report, null, 2))
if (report.failures.length) process.exitCode = 1

async function runRegion(page, url, region, result) {
  const el = id => page.locator('#' + id)
  const click = id => el(id).click()
  const key = k => page.keyboard.press(k)
  const ready = () => el('loading').waitFor({ state: 'hidden' })
  const tick = () => page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => resolve())))
  const sample = point => page.evaluate(p => window.motion.sample(p), point)
  const scan = async () => createHash('sha256').update(await el('scan').evaluate(c => c.toDataURL())).digest('hex')
  const mouse = page.mouse
  // Reload per region so camera state, selection and the observer cannot leak.
  await page.goto(url + '?lang=en&region=' + region + '#' + region + '/0/0')
  await ready()
  assert.equal(await el('guide').innerText(), regions[region].guides[0].title)
  await page.evaluate(observeScene)
  await click('home')
  const baseline = await scan()

  async function drag(start, delta, steps, action, button = 'left', hint, retrace = false) {
    const [x, y] = start, [dx, dy] = delta
    await mouse.move(x, y)
    const samples = [await sample(start)]
    await mouse.down({ button })
    try {
      if (hint) assert.match(await el('hint').innerText(), hint)
      for (let j = 1; j <= (retrace ? 2 : 1) * steps; j++) {
        const i = j <= steps ? j : 2 * steps - j
        const p = [x + dx * i / steps, y + dy * i / steps]
        await mouse.move(...p)
        await tick()
        const state = await sample(p)
        assert.equal(state.tool, action, 'gesture changed before release')
        assert.ok(!state.selected, 'drag selected anatomy')
        samples.push(state)
      }
    } finally {
      await mouse.up({ button })
    }
    await tick()
    const after = await sample()
    assert.ok(!after.selected, 'release selected anatomy')
    assert.equal(after.tool, samples[0].tool, 'temporary tool did not revert')
    return { before: samples[0], after, samples }
  }

  const record = (label, trace, delta, point, options) => {
    const metrics = tracking(trace.samples, delta, point, options)
    if (metrics.flags.length) result.review.push({ label, point, ...metrics })
    return metrics
  }

  // Inspect the same physical point when dragging on a pickable part and
  // beside its silhouette. Clicking it should select it. Dragging should not.
  const anatomy = await page.evaluate(() => window.motion.targets(false))
  await mouse.move(...anatomy.inside)
  await el('hover').waitFor()
  result.part = await el('hover').innerText()
  await mouse.click(...anatomy.inside)
  assert.equal(await el('part').innerText(), result.part)
  await click('clear')
  await mouse.move(...anatomy.off)
  await tick()
  assert.ok(await el('hover').isHidden())
  for (const [tool, action] of [['c', 'orbit'], ['p', 'pan']]) {
    await key(tool)
    const delta = [18, 18]
    let first
    for (const start of [anatomy.inside, anatomy.off]) {
      const direct = start === anatomy.inside
      const hint = action === 'orbit' ? (direct ? /depth you grabbed/ : /scene center/) : /pan the view/
      const trace = await drag(start, delta, 4, action, 'left', hint)
      const { before, after } = trace
      assert.ok(samePose(before, after) && await scan() === baseline, action + ' changed scan')
      // Both gestures must preserve direction. Only a direct grab uses
      // the picked depth, so the two camera positions can differ.
      const shift = action === 'orbit' ? after.look : before.eye.map((v, i) => v - after.eye[i])
      const dot = axis => axis.reduce((s, v, i) => s + v * shift[i], 0)
      assert.ok(dot(before.right) > 0.001 && dot(before.up) < -0.001, action + ' direction')
      if (first) {
        assert.ok(degrees(first.look, after.look) <= tolerance.degrees)
        result[action].backgroundPath = trace.samples.map(s => s.grabbed)
      } else {
        first = after
        result[action] = record(action, trace, delta, 'grabbed', { orbit: action === 'orbit' })
        result[action].path = trace.samples.map(s => s.grabbed)
        assert.ok(result[action].slip < (action === 'orbit' ? 4 : 1), action + ' lost the grabbed point')
      }
      await click('home')
    }
  }

  // Capture lasts past the canvas edge. Release outside must end the pan.
  const box = await el('twin').boundingBox()
  const edge = [Math.round(box.x + 8), Math.round(box.y + box.height / 2)]
  const leave = await drag(edge, [-32, 0], 4, 'pan')
  assert.ok(distance(leave.samples[2].eye, leave.after.eye) > tolerance.mm)
  await mouse.move(...anatomy.inside)
  await tick()
  assert.deepEqual((await sample()).eye, leave.after.eye)
  await click('home')
  await click('explore')
  const probe = await page.evaluate(() => window.motion.targets(true))
  result.targets = { anatomy, probe }
  // A modifier must temporarily change the meaning of the gesture even
  // when starting on the probe. Neither camera control should steer it.
  for (const [modifier, action] of [['Alt', 'orbit'], ['Shift', 'pan']]) {
    await page.keyboard.down(modifier)
    try {
      const { before, after } = await drag(probe.inside, [18, 18], 3, action)
      assert.ok(before.overProbe && samePose(before, after) && await scan() === baseline)
      assert.ok(distance(before.eye, after.eye) > tolerance.mm)
    } finally {
      await page.keyboard.up(modifier)
    }
    await click('home')
  }
  await mouse.move(...probe.inside)
  const startEye = (await sample()).eye
  await mouse.wheel(0, -150)
  await page.waitForFunction(eye => motion.sample().eye.some((v, i) => v !== eye[i]), startEye)
  const zoomed = await sample()
  assert.ok(distance(zoomed.eye, zoomed.contact) < distance(startEye, zoomed.contact))
  await mouse.wheel(0, 150)
  await page.waitForFunction(eye => motion.sample().eye.every((v, i) => Math.abs(v - eye[i]) < 0.01), startEye)
  assert.equal(await scan(), baseline)
  // Check the focused tool's small steps against its visible hint. Restore
  // the pose for the following on/off comparisons, including the camera.
  for (const [shortcut, regex, zh] of [
    ['c', /Drag a part to orbit/, /环绕/], ['p', /pan the view/, /平移/],
    ['t', /↕ to tilt or ↔ to rock/, /上下拖动使探头倾斜，左右拖动使探头摆动/],
    ['r', /↔ to turn/, /左右拖动旋转/], ['m', /Grab the probe/, /沿体表滑动/],
  ]) {
    await key(shortcut)
    assert.match(await el('hint').innerText(), regex)
    await click('lang-toggle')
    assert.match(await el('hint').innerText(), zh)
    await click('lang-toggle')
    await el('twin').focus()
    const before = await sample()
    await key('ArrowRight')
    const after = await sample()
    if (shortcut === 'c' || shortcut === 'p') {
      assert.ok(distance(before.eye, after.eye) > tolerance.mm && samePose(before, after))
      await click('home')
    } else if (shortcut === 'm') {
      assert.ok(after.screen[0] > before.screen[0])
    } else {
      assert.equal(await el(shortcut === 't' ? 'rock' : 'rotate').inputValue(), shortcut === 't' ? '1' : '4')
      await key('ArrowLeft')
      await key('ArrowDown')
      assert.equal(await el('tilt').inputValue(), shortcut === 't' ? '1' : '0')
      await key('ArrowUp')
    }
    if (shortcut !== 'm') assert.equal(await scan(), baseline)
  }
  await click('watch')
  await click('explore')
  for (const [delta, axis] of [[[0, 46], 'tilt'], [[46, 0], 'rock']]) {
    let reference
    for (const start of [probe.inside, probe.off]) {
      await key('t')
      const { before, after } = await drag(start, delta, 4, 'tilt')
      assert.equal(await el(axis).inputValue(), '6')
      assert.ok(distance(before.contact, after.contact) <= tolerance.mm)
      assert.ok(Math.abs(degrees(before.beam, after.beam) - 6) <= tolerance.degrees)
      if (reference) assert.ok(samePose(reference, after), axis + ' depended on start target')
      reference = after
      await drag(start, delta.map(v => -v), 4, 'tilt')
      assert.equal(await scan(), baseline)
    }
  }
  // Turn in place across the silhouette. Re-hit the moving housing at
  // every sample so a nominal crossing cannot count without a real one.
  await key('r')
  for (const entering of [false, true]) {
    const start = entering ? probe.outer : probe.inner
    const dx = entering ? probe.inside[0] - probe.outer[0] : probe.sign * 24
    const { samples, after, before } = await drag(start, [dx, 0], 6, 'roll')
    const hits = samples.map(s => s.overProbe)
    assert.equal(hits[0], !entering)
    assert.ok(hits.includes(entering), 'probe edge was never crossed')
    result[entering ? 'enter' : 'exit'] = hits
    assert.ok(distance(after.contact, before.contact) <= tolerance.mm)
    const turn = Math.round(dx * 0.46)
    assert.equal(Number(await el('rotate').inputValue()), turn)
    assert.ok(Math.abs(degrees(after.width, before.width) - Math.abs(turn)) <= tolerance.degrees)
    await click('watch')
    await click('explore')
    await key('r')
  }

  for (const delta of [[36, 0], [-36, 0], [0, 36], [0, -36], [24, 18]]) {
    const row = { delta, maxLevel: 0 }
    result.slides.push(row)
    for (const direct of [true, false]) {
      const start = direct ? probe.inside : probe.off
      const hint = direct ? /grip on the probe/ : /current skin contact/
      let reference
      // Repetition must agree within a mapping. Grabbing the housing
      // compensates for its rotation and can change how far the contact moves.
      for (const steps of [6, 1, 9]) {
        await click('watch')
        await click('explore')
        const trace = await drag(start, delta, steps, 'move', 'left', hint)
        const { before, after } = trace
        assert.equal(before.overProbe, direct)
        assert.ok(distance(before.contact, after.contact) > tolerance.mm, 'slide did not move')
        assert.notEqual(await scan(), baseline)
        const diff = await el('scan').evaluate(comparePixels, !reference)
        if (reference) {
          assert.ok(samePose(reference, after), 'different pose or boundary ' + delta)
          assert.ok(sameScan(diff), 'different scan ' + JSON.stringify({ direct, delta, steps, diff }))
          row.maxLevel = Math.max(row.maxLevel, diff.max)
          continue
        }
        reference = after
        if (direct) {
          row.limit = after.limit
          row.mm = distance(before.contact, after.contact)
          row.degrees = degrees(before.beam, after.beam)
          row.contact = record('slide ' + delta, trace, delta, 'screen', { beam: true })
          row.grab = record('slide ' + delta, trace, delta, 'grabbed')
          row.path = trace.samples.map(({ screen, grabbed, limit }) => ({ screen, grabbed, limit }))
          // A missing neighbor at the thyroid boundary alone must not
          // steer the grip. Include the blocked endpoint in this check.
          if (region === 'thyroid' && delta[1] === -36) {
            assert.ok(distance(after.grabbed, [start[0], start[1] - 36]) < 11, 'thyroid slide stopped early')
          }
        } else {
          row.relative = record('relative slide ' + delta, trace, delta, 'screen', { beam: true })
        }
        if (after.limit) {
          const reverse = await drag(start, delta.map(v => -v / 6), 1, 'move')
          assert.ok(!reverse.after.limit && distance(after.contact, reverse.after.contact) > tolerance.mm)
        }
      }
      await click('watch')
      await click('explore')
      await key('f')
      const fixed = await drag(start, delta, 6, 'move', 'left', hint)
      assert.ok(degrees(fixed.before.beam, fixed.after.beam) <= tolerance.degrees)
      assert.ok(degrees(fixed.before.width, fixed.after.width) <= tolerance.degrees)
      if (direct) {
        assert.ok(distance(fixed.before.contact, fixed.after.contact) > tolerance.mm)
        row.fixedGrab = record('fixed slide ' + delta, fixed, delta, 'grabbed')
        await el('scan').evaluate(comparePixels, true)
        await click('watch')
        await click('explore')
        const repeat = await drag(start, delta, 1, 'move', 'left', hint)
        assert.ok(samePose(fixed.after, repeat.after), 'fixed grip changed pose ' + delta)
        assert.ok(sameScan(await el('scan').evaluate(comparePixels, false)), 'fixed grip changed scan ' + delta)
      } else {
        assert.ok(distance(fixed.after.contact, reference.contact) <= tolerance.mm)
        assert.equal(fixed.after.limit, reference.limit)
      }
      await key('f')
    }
  }
  await click('watch')
  result.orbited = await checkOrbitGrip(page, region, { click, key, drag, box })
  if (region === 'breast') result.radial = await checkRadial(page, { click, key, drag })
  if (region === 'carotid') {
    result.interruptions = await checkGripChanges(page, { click, key, tick, sample, scan })
    result.neck = await checkNeck(page, { click, key, ready, scan, sample, drag })
  }
  if (values.hints) result.hints = await checkHints(page, region, { click, key, ready, scan, drag, box })
}

// The radial opening used to stop after 2–3 px in Follow skin. Score even
// the blocked part of the stroke and read all 81 imaging-line samples.
async function checkRadial(page, { click, key, drag }) {
  const records = []
  for (const [mode, dx] of [['world', 0], ['skin', 0], ['skin', -12], ['skin', 12]]) {
    await click('explore')
    await click('home')
    if (await page.locator('#orientation').inputValue() !== mode) await key('f')
    const { inside } = await page.evaluate(() => motion.targets(true))
    const { before, after, samples } = await drag(inside, [dx, 36], 6, 'move', 'left', /grip on the probe/, true)
    assert.ok(before.overProbe && samePose(before, after))
    assert.ok(distance(before.grabbed, after.grabbed) < 1, 'radial return')
    let peak = 0
    for (const [i, s] of samples.entries()) {
      assert.equal(s.contactFraction, 1, 'radial edge lifted')
      const fraction = Math.min(i, 12 - i) / 6
      const expected = [inside[0] + dx * fraction, inside[1] + 36 * fraction]
      peak = Math.max(peak, distance(s.grabbed, expected))
      if (!dx) assert.ok(Math.abs(s.grabbed[0] - inside[0]) < 3, 'radial sideways drift')
      if (!i) continue
      const prior = mode === 'world' ? before : samples[i - 1]
      const bound = (mode === 'world' ? 0 : 12) + tolerance.degrees
      assert.ok(degrees(prior.beam, s.beam) <= bound && degrees(prior.width, s.width) <= bound)
    }
    const travel = samples[6].grabbed[1] - inside[1]
    const endGap = distance(samples[6].grabbed, [inside[0] + dx, inside[1] + 36])
    if (mode === 'world') assert.ok(travel >= 6 && samples.some(s => s.limit))
    else {
      assert.ok(peak < 5 && travel <= 37, 'radial grip slipped ' + dx)
      if (values.laptop && dx === -12) assert.ok(endGap < 2.6, 'down-left grip stopped early')
    }
    records.push({ mode, dx, travel, peak, endGap })
    await click('watch')
  }
  return records
}

// The same point on the probe can project onto either side of a curved
// surface. Score the whole path, including blocked samples and the return.
async function checkOrbitGrip(page, region, { click, key, drag, box }) {
  const pivot = [box.x + box.width * 0.23, box.y + box.height * 0.45]
  const cases = [
    [[-56, -24], [-36, 0]], // oblique
    [[-112, 0], [-36, 0]], // near silhouette
    [[-160, 10], [36, 0]], // other side
    [[0, 94], [0, 36]], // elevated
    [[370, 0], [24, 18]], // behind
  ]
  const records = []
  for (const [orbit, delta] of cases) {
    for (const mode of ['world', 'skin']) {
      await click('explore')
      await click('home')
      if (await page.locator('#orientation').inputValue() !== mode) await key('f')
      const camera = await drag(pivot, orbit, 1, 'orbit', 'right')
      assert.ok(degrees(camera.before.look, camera.after.look) > 10)
      const { inside } = await page.evaluate(() => window.motion.targets(true))
      const { before, samples, after } = await drag(inside, delta, 6, 'move', 'left', /grip on the probe/, true)
      assert.ok(before.overProbe)
      let peak = 0
      for (const [i, s] of samples.entries()) {
        const expected = inside.map((v, axis) => v + delta[axis] * Math.min(i, 12 - i) / 6)
        peak = Math.max(peak, distance(s.grabbed, expected))
        assert.ok(distance(before.eye, s.eye) < 1e-6 && distance(before.look, s.look) < 1e-6, 'camera drift')
        assert.ok(s.contactFraction >= before.contactFraction, 'lost aperture after orbit')
        if (mode === 'world') {
          assert.ok(degrees(before.beam, s.beam) <= tolerance.degrees)
          assert.ok(degrees(before.width, s.width) <= tolerance.degrees)
        }
      }
      const back = distance(before.grabbed, after.grabbed)
      assert.ok(back < 1 && samePose(before, after), 'changed branch on return')
      const limited = samples.some(s => s.limit)
      assert.ok(limited || distance(before.contact, samples[6].contact) > tolerance.mm, 'unresponsive grip')
      if (region === 'carotid') {
        assert.equal(before.contactFraction, 1)
        if (orbit[0] === -112) {
          assert.ok(peak <= 36 && limited, 'slide ran away at the silhouette')
        } else {
          assert.ok(peak < (orbit[0] === -56 && mode === 'world' ? 12 : 6), 'orbited grip ' + [orbit, mode, peak])
        }
      }
      records.push({ orbit, delta, mode, peak, back, limited })
      await click('home')
      await click('watch')
    }
  }
  return records
}

// Keep holding the same point. Zoom and resize may move its projection,
// but neither may change the scan or consume the next pointer movement.
async function checkGripChanges(page, { click, key, tick, sample, scan }) {
  const { mouse } = page
  const records = []
  for (const change of ['orientation', 'zoom', 'resize', 'blur']) {
    await click('explore')
    await click('home')
    if (await page.locator('#orientation').inputValue() !== 'world') await key('f')
    const { inside: [x, y] } = await page.evaluate(() => motion.targets(true))
    await mouse.move(x, y)
    await mouse.down()
    try {
      const start = await sample()
      await mouse.move(x + 2, y)
      await tick()
      assert.ok(samePose(start, await sample()), 'click jitter moved the probe')
      await mouse.move(x + 9, y)
      await tick()
      const held = await sample(), image = await scan()
      assert.ok(distance(start.contact, held.contact) > tolerance.mm)
      if (change === 'orientation') await key('f')
      if (change === 'zoom') {
        await mouse.wheel(0, -425)
        await page.waitForFunction(eye => motion.sample().eye.some((v, i) => v !== eye[i]), held.eye)
      }
      if (change === 'resize') {
        await page.setViewportSize({ width: viewport.width - 60, height: viewport.height - 130 })
        await tick() // let ResizeObserver update the camera
      }
      if (change === 'blur') await page.evaluate(() => window.dispatchEvent(new Event('blur')))
      await tick()
      const before = await sample()
      assert.ok(samePose(held, before) && await scan() === image, change + ' changed the held scan')
      await mouse.move(x + 21, y)
      await tick()
      const after = await sample()
      const dx = after.grabbed[0] - before.grabbed[0]
      if (change === 'blur') {
        assert.ok(samePose(before, after) && await scan() === image, 'blur left a captured slide')
      } else {
        assert.ok(Math.hypot(dx - 12, after.grabbed[1] - before.grabbed[1]) < 1, change + ' lost grip')
        assert.ok(degrees(start.beam, after.beam) <= tolerance.degrees)
        assert.ok(degrees(start.width, after.width) <= tolerance.degrees)
        assert.equal(after.contactFraction, 1)
      }
      records.push({ change, dx })
    } finally {
      await mouse.up()
      if (change === 'resize') await page.setViewportSize(viewport)
    }
    await click('home')
    await click('watch')
  }
  await key('f') // restore Follow skin
  return records
}

async function checkNeck(page, { click, key, ready, scan, sample, drag }) {
  const moves = []
  const stop = async i => {
    await page.locator('#stops button').nth(i).click()
    await ready()
  }
  // The transverse grip used to slip 12–14 px. Check the return stroke
  // and the actual loaded aperture, not just the last projected position.
  for (const guide of [0, 1]) {
    await page.locator('#guides button').nth(guide).click()
    await ready()
    const saved = await scan()
    await click('explore')
    await key('f')
    const { inside } = await page.evaluate(() => window.motion.targets(true))
    const { before, samples } = await drag(inside, [-36, 0], 12, 'move')
    const out = tracking(samples, [-36, 0], 'grabbed')
    assert.ok(before.overProbe && out.travel === 36 && out.slip < 4, 'transverse grip')
    const end = [inside[0] - 36, inside[1]]
    const back = await drag(end, [36, 0], 12, 'move')
    assert.ok(back.before.overProbe && distance(before.grabbed, back.after.grabbed) < 4, 'return grip')
    for (const s of [...samples, ...back.samples]) {
      assert.equal(s.contactFraction, 1, 'lost transverse contact')
      assert.ok(!s.limit && degrees(s.beam, before.beam) <= tolerance.degrees)
      assert.ok(degrees(s.width, before.width) <= tolerance.degrees)
    }
    moves.push({ guide, slip: out.slip, returnGap: distance(before.grabbed, back.after.grabbed) })
    await key('f')
    await click('watch')
    assert.equal(await scan(), saved)
  }
  await page.locator('#guides button').first().click()
  await ready()
  await click('explore')
  const transverse = await sample()
  await click('zin')
  const adjusted = await sample()
  await stop(3)
  assert.deepEqual((await sample()).eye, adjusted.eye, 'navigation reset a manual camera')
  const internal = await scan()
  await click('home')
  assert.equal(await scan(), internal)
  assert.ok(degrees((await sample()).look, transverse.look) > 5, 'missing Internal view')
  for (const delta of [[36, 0], [0, -36]]) {
    const { inside } = await page.evaluate(() => window.motion.targets(true))
    const { samples } = await drag(inside, delta, 6, 'move')
    const grip = tracking(samples, delta, 'grabbed')
    assert.ok(grip.travel === 36 && grip.slip < 15, 'Internal grip')
    assert.ok(samples.every(s => s.contactFraction >= 0.98), 'lost Internal contact')
    moves.push({ delta, slip: grip.slip })
    await click('watch')
    await click('explore')
  }
  await stop(0)
  assert.deepEqual((await sample()).eye, transverse.eye)
  await click('watch')
  return moves
}

// Keep pixels in the test tab. Compare all channels including alpha.
function comparePixels(source, save) {
  const c = document.createElement('canvas')
  c.width = source.width
  c.height = source.height
  const ctx = c.getContext('2d')
  ctx.drawImage(source, 0, 0)
  const bytes = ctx.getImageData(0, 0, c.width, c.height).data
  if (save) window.referencePixels = bytes
  const ref = window.referencePixels
  if (ref.length !== bytes.length) throw Error('Scan size changed')
  let max = 0, sum = 0
  for (let i = 0; i < bytes.length; i++) {
    const d = Math.abs(bytes[i] - ref[i])
    max = Math.max(max, d)
    sum += d
  }
  return { max, mean: sum / bytes.length }
}

// Follow the rendered instruction, then compare to the saved image. The
// independent direction table catches a translation or sign change.
async function checkHints(page, region, { click, key, ready, scan, drag, box }) {
  const counts = { tilt: 0, rock: 0, rotate: 0 }
  const center = [box.x + box.width / 2, box.y + box.height / 2]
  const hint = () => page.locator('#practiceHint').innerText()
  const controls = {
    tilt: ['T', '倾斜', 'tilt', 0.13],
    rock: ['T', '摆动', 'tilt', 0.13],
    rotate: ['R', '旋转', 'roll', 0.46],
  }
  const directions = {
    left: ['左', -1, 0], right: ['右', 1, 0], up: ['上', 0, -1], down: ['下', 0, 1],
  }
  for (const [j, guide] of regions[region].guides.entries()) {
    await page.locator('#guides button').nth(j).click()
    await ready()
    for (const [i, step] of guide.steps.entries()) {
      await page.locator('#stops button').nth(i).click()
      await ready()
      const target = await scan()
      await click('practice')
      const text = await hint()
      const match = /^Press ([TR]), then drag (up|down|left|right) to (tilt|rock|rotate) (\d+)°$/.exec(text)
      assert.ok(match, text)
      const [, shortcut, direction, action, amount] = match
      const [expected, verb, tool, rate] = controls[action]
      const [word, dx, dy] = directions[direction]
      assert.equal(shortcut, expected)
      assert.equal(await page.locator('#dragButton').getAttribute('data-tool'), tool)
      assert.notEqual(await scan(), target, step.label)
      await click('lang-toggle')
      assert.equal(await hint(), `按 ${shortcut} 键，向${word}拖动，使探头${verb} ${amount}°`)
      await key(shortcut.toLowerCase())
      const px = Math.round(Number(amount) / rate)
      await drag(center, [dx * px, dy * px], 3, tool)
      assert.match(await hint(), /角度偏差在 2° 以内/)
      await click('lang-toggle')
      assert.match(await hint(), /Angle matched within 2°/)
      assert.equal(await scan(), target, guide.title + ' · ' + step.label)
      await click('watch')
      await ready()
      counts[action]++
    }
  }
  return counts
}
