// Source-only checks. Private study pixels and preset identities are checked in guides.mjs.
import assert from 'node:assert/strict'
import test from 'node:test'
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
import {guideZh, stepZh, issueZh} from '../guides/lessons-zh.js'
import {messages} from '../guides/messages.js'
import {t} from '../guides/i18n.js'
import selection from '../../../packages/ultrasound-runtime/regional/guided-studies.json' with {type:'json'}
import axes from '../../../packages/ultrasound-runtime/regional/regional-orientation.json' with { type: 'json' }
import paths from '../../../packages/ultrasound-runtime/regional/probe-paths.json' with { type: 'json' }
import issues from '../guides/known-issues.json' with { type: 'json' }
import { bindGuides, regions, referenceId, target } from '../guides/guides.js'

const catalog = Object.values(regions)
const guides = catalog.flatMap((region) => region.guides)
const stops = guides.flatMap((guide) => guide.steps)
const ids = new Set(stops.map((step) => step.id))

test('Chinese lessons cover every guide, distinct station and published limitation', () => {
  const han = /\p{Script=Han}/u
  const seen = new Set()
  for (const guide of guides) {
    assert.match(guideZh(guide), han, guide.title)
    for (const step of guide.steps) {
      const text = stepZh(step)
      assert.match(text?.label, han, step.label)
      assert.match(text?.cue, han, step.cue)
      assert.ok(!seen.has(text), 'Duplicate station translation key: ' + step.id + ' ' + step.label)
      seen.add(text)
    }
  }
  for (const id of Object.keys(issues)) assert.match(issueZh(id), han, id)
})

test('localized UI keys resolve and preserve all named parameters', () => {
  const html = readFileSync(new URL('../guides/index.html', import.meta.url), 'utf8')
  for (const [,key] of html.matchAll(/data-i18n[\w-]*="([^"]+)"/g)) assert.ok(t(key), key)
  const parameters = s => [...s.matchAll(/\{(\w+)\}/g)].map(m => m[1]).sort()
  for (const [key, {en, zh}] of Object.entries(messages)) {
    assert.ok(en && zh, key)
    assert.deepEqual(parameters(zh), parameters(en), key)
  }
  assert.throws(() => t('practiceHint'), /Missing parameter/)
  assert.throws(() => t('missing-key'), /Unknown Guides message/)
})

test('v1 candidate pins the ordered teaching content and its runtime independently of trials', () => {
  for (const key of ['cardiac', 'filling', 'references', 'renderer', 'illustrations', 'guideCatalog']) {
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
        assert.ok(step.cue?.trim(), step.id)
        assert.doesNotMatch(step.cue, /caliper|measur|checklist|withhold|diagnos|velocity|grading/i)
        if (step.related) assert.ok(ids.has(step.related), step.related)
        if (guide.registered) assert.ok(paths.views[step.id].steps[step.index], step.label)
      }
    }
  }
})

test('each visibility issue identifies a reachable stop and a concrete retest', () => {
  for (const [id, issue] of Object.entries(issues)) {
    assert.ok(ids.has(id), id)
    assert.ok(issue.summary.trim() && issue.retest.trim(), id)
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

test('comparison exclusions apply to individual stops even when a sweep reuses the preset', () => {
  const refs = (region, guide) => regions[region].guides[guide].steps.map(referenceId)
  assert.deepEqual(refs('pregnancy', 2), [null, 'pregnancy-mid-normal--bladder', null])
  assert.equal(refs('abdomen', 5)[1], 'aaa-positive-sac')
  assert.equal(refs('abdomen', 5)[2], null)
  assert.equal(refs('heart', 2)[3], null)
})

test('the v1 comparison proposal is specific to the frozen inputs and exact guide stops', async () => {
  const { default: proposal } = await import('../../../docs/ultrasound/v1-reference-selection.json', {
    with: { type: 'json' },
  })
  assert.deepEqual(proposal.pins, selection)
  assert.equal(proposal.status, 'candidate')
  assert.equal(proposal.fallback, 'anatomy')
  const remaining = new Set(Object.keys(proposal.stops))
  assert.equal(remaining.size, 29)
  for (const [key, region] of Object.entries(regions)) {
    for (const [g, guide] of region.guides.entries()) {
      for (const [s, step] of guide.steps.entries()) {
        const route = '#' + [key, g, guide.registered ? step.index : s].join('/')
        if (!remaining.delete(route)) continue
        const { preset, ...images } = proposal.stops[route]
        assert.equal(preset, step.id, route)
        assert.ok(referenceId(step), route)
        assert.ok(Object.keys(images).length, route)
        for (const [role, pin] of Object.entries(images)) {
          assert.ok(['clinical', 'illustration'].includes(role), route)
          assert.match(pin, /^[a-f0-9]{64}$/, route)
        }
      }
    }
  }
  assert.deepEqual([...remaining], [])
})
