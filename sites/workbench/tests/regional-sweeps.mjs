// Replay every emitted station through the Workbench controls, including experimental views.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
const origin = new URL(process.argv[2])
assert.equal(origin.hostname, '127.0.0.1')
assert.equal(origin.protocol, 'http:')
const read = async (path) => Buffer.from(await (await fetch(new URL(path, origin))).arrayBuffer())
const session = JSON.parse(await read('/api/session'))
assert.equal(session.writable, false)
const raw = await read('/api/volumetric')
assert.equal(createHash('sha256').update(raw).digest('hex'), session.volumetric)
const manifest = JSON.parse(raw)
assert.equal(manifest.schemaVersion, 2)
const { chromium } = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || 'playwright')
const browser = await chromium.launch({
  executablePath: process.env.MODEL_SURVEY_BROWSER,
  chromiumSandbox: true,
  args: ['--use-angle=metal'],
})
try {
  const page = await browser.newPage({ viewport: { width: 1360, height: 900 }, reducedMotion: 'reduce' })
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  let total = 0,
    paths = 0
  for (const region of manifest.regions) {
    for (const sweep of region.sweeps) {
      const { id, target, steps, kind } = sweep
      await page.goto(new URL('#/volumetric?view=' + id, origin).href)
      const loaded = page.locator('.volume-scanner[data-preset="' + id + '"][data-drawn=true]')
      await loaded.waitFor({ timeout: 18000 })
      await page.getByRole('button', { name: 'Saved preset', exact: true }).click()
      await loaded.waitFor()
      const result = await page.locator('.probe-sweep input').evaluate(
        async (slider, { count, target }) => {
          const scanner = slider.closest('.volume-scanner')
          const image = scanner.querySelector('canvas')
          const saved = image.toDataURL()
          const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set
          const frame = () => new Promise((resolve) => requestAnimationFrame(resolve))
          const seen = new Set()
          let matched = false
          for (let n = 0; n < count; n++) {
            set.call(slider, String(n + 1))
            slider.dispatchEvent(new Event('input', { bubbles: true }))
            await frame()
            const limit = performance.now() + 4000
            while (scanner.dataset.drawn !== 'true' || slider.valueAsNumber !== n + 1) {
              if (performance.now() > limit) throw Error('Station did not draw ' + n)
              await frame()
            }
            const data = image.toDataURL()
            if (n === target) matched = data === saved
            seen.add(data)
          }
          return { matched, unique: seen.size }
        },
        { count: steps.length, target },
      )
      if (kind !== 'registered') assert.ok(result.matched, 'Changed saved pose ' + id)
      assert.ok(result.unique > 1, 'Static scan ' + id)
      assert.deepEqual(errors, [])
      paths++
      total += steps.length
      console.log(id, steps.length, result.unique, result.matched ? 'saved' : 'registered')
    }
  }
  assert.equal(paths, manifest.presets.length + (manifest.exploratory?.length ?? 0))
  console.log('Verified', manifest.regions.length, 'regions', paths, 'paths', total, 'stations')
} finally {
  await browser.close()
}
