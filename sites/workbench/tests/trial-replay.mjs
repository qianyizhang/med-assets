// Replay an isolated v2 Scanner trial against independent, ordered scan and map pins.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { serve } from './loopback.mjs'

const digest = (bytes) => createHash('sha256').update(bytes).digest('hex')

export function checkPlan(bytes, proof) {
  assert.equal(digest(bytes), proof.digest, 'Trial manifest changed')
  const study = JSON.parse(bytes)
  assert.equal(study.schemaVersion, 2)
  const ids = [...study.presets, ...(study.exploratory ?? [])].map((p) => p.id)
  const paths = study.regions.flatMap((region) => region.sweeps)
  assert.ok(ids.length, 'Empty trial')
  assert.deepEqual(Object.keys(proof.images).sort(), ids.sort(), 'Incomplete preset evidence')
  assert.deepEqual(paths.map((s) => s.id).sort(), ids, 'Incomplete sweep coverage')
  for (const { id, kind, steps, target } of paths) {
    assert.ok(['slide', 'fan'].includes(kind), 'Use the registered path check for ' + id)
    assert.ok(target > 0 && target < steps.length - 1, 'Missing neighbors for ' + id)
    const frames = proof.images[id]
    assert.ok(Array.isArray(frames) && frames.length === steps.length, 'Incomplete frames for ' + id)
    for (const { scan, map } of frames) {
      assert.match(scan, /^[0-9a-f]{64}$/)
      assert.match(map, /^[0-9a-f]{64}$/)
      assert.notEqual(scan, map, 'Map repeats grayscale for ' + id)
    }
  }
  return paths
}

async function replay(study, proof) {
  const paths = checkPlan(readFileSync(resolve(study, 'manifest.json')), proof)
  const { chromium } = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || 'playwright')
  await serve('workbench', ['scanner', '--no-open', '--study', study, '--port', '0'], async (url) => {
    const session = await (await fetch(new URL('/api/session', url))).json()
    assert.equal(session.volumetric, proof.digest)
    assert.equal(session.writable, false)
    const browser = await chromium.launch({
      executablePath: process.env.MODEL_SURVEY_BROWSER,
      chromiumSandbox: true,
      args: ['--use-angle=metal'],
    })
    try {
      const page = await browser.newPage({ reducedMotion: 'reduce' })
      const errors = []
      page.on('pageerror', (e) => errors.push(e.message))
      const viewer = page.locator('.volume-scanner[data-drawn=true]')
      const verify = async (pin, description) => {
        const png = await viewer.locator('canvas').first().evaluate((c) => c.toDataURL().split(',')[1])
        assert.equal(digest(Buffer.from(png, 'base64')), pin, description)
      }
      let count = 0
      for (const { id, target } of paths) {
        await page.goto(new URL('#/volumetric?view=' + encodeURIComponent(id), url).href)
        await page.waitForFunction(
          (key) => document.querySelector('.volume-scanner[data-drawn=true]')?.dataset.preset === key,
          id,
        )
        const frames = proof.images[id]
        await verify(frames[target].scan, id + ' opening')
        for (const [i, frame] of frames.entries()) {
          await page.locator('#station').evaluate((slider, index) => {
            slider.valueAsNumber = index + 1
            slider.dispatchEvent(new Event('input'))
          }, i)
          const label = id + ' frame ' + (i + 1)
          await verify(frame.scan, label + ' grayscale')
          await page.selectOption('#mode', '3')
          await verify(frame.map, label + ' map')
          await page.selectOption('#mode', '0')
          await verify(frame.scan, label + ' return')
          count++
        }
        await page.getByRole('button', { name: 'Saved preset', exact: true }).click()
        await verify(frames[target].scan, id + ' saved preset')
      }
      assert.deepEqual(errors, [])
      console.log(browser.version(), paths.length, 'sweeps,', count, 'matched scan and map pairs')
    } finally {
      await browser.close()
    }
  })
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  if (process.argv.length !== 4) throw Error('Usage: node trial-replay.mjs STUDY PROOF.json')
  await replay(resolve(process.argv[2]), JSON.parse(readFileSync(process.argv[3])))
}
