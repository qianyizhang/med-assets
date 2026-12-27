// Compile a private replay driver against the pinned stage, keeping all
// test hooks out of the normal Vite build. Fail closed on source drift.
import { build } from 'vite'
import { createHash } from 'node:crypto'
import { readFileSync, mkdirSync, writeFileSync } from 'node:fs'
import { resolve, join } from 'node:path'
import { strict as assert } from 'node:assert'

// Bind replay to the actual inputs, even after a squash or a shallow checkout.
const pins = {
  'stage.js': 'f7139e6edadeeb3ccbc0f081354b02114740448cc5d033d4742c258d24617c53',
  'probe-grip.js': 'e9e9a55c5e227605b93fa9437c0d25c40ee36e7053593cdb496fe67c0cf55bbc',
}
const root = resolve(import.meta.dirname, '../../guides')
const hash = bytes => createHash('sha256').update(bytes).digest('hex')
const files = Object.keys(pins).map(f => join(root, f))
const sources = {}
for (const [name, expected] of Object.entries(pins)) {
  const actual = hash(readFileSync(join(root, name)))
  assert.equal(actual, expected, 'changed Guides input: ' + name + ' — use the study checkout')
  sources['sites/workbench/guides/' + name] = actual
}
const pin = hash(JSON.stringify(sources))
for (const file of ['surface.mjs', 'constrained.mjs', 'statistics.mjs', 'summarize.mjs', '../guide-motion-metrics.mjs', 'replay.mjs', 'run.mjs', 'build.mjs']) {
  sources[file] = hash(readFileSync(join(import.meta.dirname, file)))
}
const replace = (s, a, b) => {
  assert.equal(s.split(a).length, 2, 'ambiguous replay hook ' + a)
  return s.replace(a, () => b)
}
function instrument(stage) {
  const start = stage.indexOf('  let slideState')
  const end = stage.indexOf('  function queue(e)')
  assert.ok(start > 0 && end > start)
  let slide = stage.slice(start, end)
  slide = replace(slide, 'const { normal } = surfacePatch(point, vector(seed.normal))', `
    const normal = fit ? fit(point, vector(seed.normal), vector(initial.width))
                       : surfacePatch(point, vector(seed.normal)).normal
    if (!normal) return actions.notice(t('noSkin'))`)
  slide = replace(slide, 'const patch = surfacePatch(at, n)', `
    let patch
    if (fit) {
      const width = new T.Vector3(1, 0, 0).applyQuaternion(probeFrame)
      if (follow) width.applyQuaternion(change)
      const normal = fit(at, n, width)
      if (!normal) return
      patch = { normal, incomplete: false }
    } else patch = surfacePatch(at, n)`)
  slide = replace(slide, 'const surfaceTurn =', 'let longest = 0, alignment = 1; const surfaceTurn =')
  slide = replace(slide, 'at = vector(hit.contact)', `
    const previous = at
    at = vector(hit.contact)
    longest = Math.max(longest, previous.distanceTo(at))
    alignment = Math.min(alignment, facet.dot(n))
    if (fit && longest > Math.sqrt(10) + 1e-6) return`)
  slide = replace(slide, 'turn: change, maxTurn, pose', 'turn: change, maxTurn, pose, longest, alignment')
  slide = replace(slide, 'edgeAdjusted = false)', 'edgeAdjusted = false, probeFrame, state)')
  slide = replace(slide, '(delta, edgeAdjusted) => trial(delta, pixels, edgeAdjusted)', '(delta, edgeAdjusted, q, from) => trial(delta, pixels, edgeAdjusted, q, from)')
  const hook = `
    window.prepareGripStudy = point => prepare({
      T, twin, canvas, actions, pose, aperture, hit: probeHit({clientX:point[0],clientY:point[1]}),
      current: () => pose,
      driver({actions, twin, fit, initial, drag}) {
        let frame, queued
        ${slide}
        return (x, y, final) => { queued = [x, y]; flush(final) }
      }
    })
  `
  return "import { prepare } from '../tests/grip-study/replay.mjs'\n" +
    replace(stage, '  return {\n    install,', hook + '  return {\n    install,')
}
function variants(source) {
  let s = replace(source, 'trial(delta, edgeAdjusted)', 'trial(delta, edgeAdjusted, orientation, state)')
  s = replace(s, 'if (!follow || pose.lensRadiusMm', "if (twin.omit === 'edge' || !follow || pose.lensRadiusMm")
  s = replace(s, 'if (previous && previous.target', "if (twin.omit !== 'trail' && previous && previous.target")
  s = replace(s, 'if (lifting) samples.push', "if (twin.omit !== 'short' && lifting) samples.push")
  s = replace(s, 'const candidate = predict(step)', 'const candidate = predict(step); candidate.delta = delta')
  s = replace(s, 'adjusted: true', 'adjusted: true, delta')
  s = replace(s, 'const [x, y] = tangentStep(column(u), column(v), error)',
    'const du = column(u), dv = column(v); const [x, y] = tangentStep(du, dv, error)')
  s = replace(s, 'const best = options => options.filter', `
    const best = options => twin.choose ? twin.choose({
      options, skin, support, target, error, state,
      refine(sample) {
        const residual = target.clone().sub(sample.point)
        const [a, b] = tangentStep(du, dv, residual)
        const step = sample.delta.clone().addScaledVector(u, a * mmPerPixel)
          .addScaledVector(v, b * mmPerPixel).clampLength(0, 3.5 * pixels * mmPerPixel)
        if (step.distanceToSquared(sample.delta) > 1e-6) return evaluate(step)
      }
    }) : options.filter`)
  // Forecast with a private candidate frame. No target, trail, warning or
  // orientation from a speculative step may reach the next real event.
  s = replace(s, '    const error = target.clone().sub(screen)', `
    const error = target.clone().sub(screen)
    const next = search(state, screen, orientation, edgeAdjusted, target, false)
    function search(state, screen, orientation, edgeAdjusted, target, preview) {
    const error = target.clone().sub(screen)`)
  s = replace(s, '    if (next) {', '    return next\n    }\n    if (next) {')
  s = replace(s, 'options, skin, support, target, error, state,', `
      options, skin, support, target, error, state,
      guard: !preview && twin.tracking ? (original, corrected) => {
        const goal = target.clone().addScaledVector(direction, pixels)
        const forecast = c => search(c.step, c.point, c.q, edgeAdjusted || c.adjusted, goal, true)?.point
        return twin.tracking({original, corrected, forecast, direction, pixels, goal})
      } : null,`)
  return s
}
const out = resolve(process.argv[2])
mkdirSync(out, {recursive:true})
process.chdir(root)
await build({
  root, build: {outDir: join(out, 'build'), emptyOutDir: false},
  plugins: [{name:'private-grip-comparison', enforce:'pre', transform(code, path) {
    if (path === files[0]) return instrument(code)
    if (path === files[1]) return variants(code)
  }}],
})
writeFileSync(join(out, 'inputs.json'), JSON.stringify({pin, sources, entry:hash(readFileSync(join(out,'build/index.html')))}, null, 2))
