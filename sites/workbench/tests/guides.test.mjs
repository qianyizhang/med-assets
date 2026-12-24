// Source-only checks. Private study pixels and preset identities are checked in guides.mjs.
import assert from 'node:assert/strict'
import test from 'node:test'
import axes from '../app/src/regional-orientation.json' with { type: 'json' }
import paths from '../app/src/probe-paths.json' with { type: 'json' }
import { bindGuides, regions, target } from '../guides/guides.js'

const catalog = Object.values(regions)
const guides = catalog.flatMap((region) => region.guides)
const stops = guides.flatMap((guide) => guide.steps)
const ids = new Set(stops.map((step) => step.id))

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
  assert.throws(() => bindGuides(study), /Missing guide unlisted/)
  study.regions[0].sweeps.shift()
  assert.throws(() => bindGuides(study), /Missing sweep/)
})
