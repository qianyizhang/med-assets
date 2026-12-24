// Source-only checks. Private study pixels and preset identities are checked in guides.mjs.
import assert from 'node:assert/strict'
import test from 'node:test'
import {createHash} from 'node:crypto'
import selection from '../../../packages/ultrasound-runtime/regional/guided-studies.json' with {type:'json'}
import axes from '../../../packages/ultrasound-runtime/regional/regional-orientation.json' with { type: 'json' }
import paths from '../../../packages/ultrasound-runtime/regional/probe-paths.json' with { type: 'json' }
import { bindGuides, regions, target } from '../guides/guides.js'

const catalog = Object.values(regions)
const guides = catalog.flatMap((region) => region.guides)
const stops = guides.flatMap((guide) => guide.steps)
const ids = new Set(stops.map((step) => step.id))

test('v1 candidate pins the ordered teaching content and its runtime independently of trials', () => {
  for (const key of ['cardiac', 'filling', 'references', 'renderer', 'guideCatalog']) {
    assert.match(selection[key], /^[a-f0-9]{64}$/)
  }
  assert.equal(createHash('sha256').update(JSON.stringify(regions)).digest('hex'), selection.guideCatalog)
})

test('each region and guide has a usable opening and the registered stops have stations', () => {
  assert.deepEqual(catalog.map((r) => r.id).sort(), Object.keys(axes).sort())
  assert.equal(guides.length, 44)
  assert.equal(stops.length, 123)
  assert.equal(ids.size, 116)
  for (const region of catalog) {
    assert.ok(region.guides.length, region.id)
    for (const guide of region.guides) {
      assert.ok(guide.title && guide.steps.length, region.id)
      for (const step of guide.steps) {
        assert.ok(step.id && step.label && step.scope, guide.title)
        if (step.related) assert.ok(ids.has(step.related), step.related)
        if (guide.registered) assert.ok(paths.views[step.id].steps[step.index], step.label)
      }
    }
  }
})

test('the timeline opens on its anchor, changes acquisition at the boundary and rejects gaps', () => {
  const presets = new Map([...ids].map((id) => [id, { id, pose: {}, console: {} }]))
  const study = {
    presets: [...presets.values()],
    regions: catalog.map(({ id, guides }) => ({
      id,
      sweeps: [...new Set(guides.flatMap((g) => g.steps.map((s) => s.id)))].map((id) => ({
        id,
        ...(paths.views[id] ?? { kind: 'slide', target: 1, steps: [{}, {}, {}] }),
      })),
    })),
  }
  bindGuides(study)
  const lobes = regions.thyroid.guides[0]
  assert.equal(lobes.opening, 1)
  assert.equal(target(lobes, 2, presets).step.label, 'Axial')
  assert.equal(target(lobes, 3, presets).step.label, 'Right lobe')
  assert.equal(target(regions.pregnancy.guides[0], 24, presets).step.label, 'Upper chest')
  study.presets.push({ id: 'unlisted' })
  bindGuides(study)
  const first = study.presets.shift()
  assert.throws(() => bindGuides(study), /Missing standard preset/)
  study.presets.unshift(first)
  study.regions[0].sweeps.shift()
  assert.throws(() => bindGuides(study), /Missing sweep/)
})
