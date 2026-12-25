// Capture each actual guide station, including registered intermediate cuts and the separate fork.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { writeDeck } from '../../../packages/review-deck/build.mjs'
import issues from '../guides/known-issues.json' with { type: 'json' }
import { regions, bindGuides, referenceId } from '../guides/guides.js'
import selection from '../../../packages/ultrasound-runtime/regional/guided-studies.json' with { type: 'json' }

if (!process.argv[3]) throw Error('Usage: node sites/workbench/tests/teaching-deck.mjs URL|--render OUTPUT')
const output = resolve(process.argv[3])
const sha = (data) => createHash('sha256').update(data).digest('hex')
assert.equal(sha(JSON.stringify(regions)), selection.guideCatalog)

async function capture(origin) {
  assert.equal(origin.hostname, '127.0.0.1')
  assert.equal(origin.protocol, 'http:')
  async function get(path) {
    const response = await fetch(new URL(path, origin), { redirect: 'error' })
    assert.ok(response.ok, path)
    return Buffer.from(await response.arrayBuffer())
  }
  const raw = await get('/api/volumetric')
  assert.equal(sha(raw), selection.cardiac)
  const manifest = JSON.parse(raw)
  const presets = new Map(manifest.presets.map((p) => [p.id, p]))
  const refs = JSON.parse(await get('/api/references'))
  bindGuides(manifest)
  mkdirSync(join(output, 'frames'), { recursive: true, mode: 0o700 })
  const record = { study: selection.cardiac, catalog: selection.guideCatalog, stops: [] }
  function save(id, label, bytes, ext = 'png') {
    const hash = sha(bytes)
    const src = 'frames/' + hash + '.' + ext
    writeFileSync(join(output, src), bytes, { mode: 0o600 })
    return { id, label, src, sha256: hash }
  }
  const { chromium } = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || 'playwright')
  const browser = await chromium.launch({
    executablePath: process.env.MODEL_SURVEY_BROWSER,
    chromiumSandbox: true,
    args: ['--use-angle=metal'],
  })
  try {
    const page = await browser.newPage({ viewport: { width: 1320, height: 840 }, reducedMotion: 'reduce' })
    const errors = []
    page.on('pageerror', (e) => errors.push(e.message))
    const canvas = async (id) =>
      Buffer.from(await page.locator('#' + id).evaluate((c) => c.toDataURL().split(',')[1]), 'base64')
    for (const [key, region] of Object.entries(regions)) {
      for (const [g, guide] of region.guides.entries()) {
        for (const [s, step] of guide.steps.entries()) {
          const preset = presets.get(step.id)
          const route = '#' + [key, g, guide.registered ? step.index : s].join('/')
          await page.goto(new URL(route, origin).href)
          await page.waitForFunction(
            ({ cue, position }) =>
              document.getElementById('loading').hidden &&
              document.getElementById('cue').textContent === cue &&
              +document.getElementById('slider').value === position,
            { cue: step.cue, position: step.index },
            { timeout: 30000 },
          )
          assert.equal(await page.locator('#heading').textContent(), step.label)
          assert.equal(new URL(page.url()).hash, route)
          const refID = referenceId(step)
          const ref = refID && refs[refID]
          const binding = refID ? presets.get(refID).registration.reference : {
            quality: 'withheld', limits: 'Use the tissue slice. The clinical comparison does not support this stop.',
          }
          const path = guide.path || step.path
          const i = step.index - (step.start ?? 0)
          const offsets = [0, ...(path ? [-1, 1].filter((delta) => path.steps[i + delta]) : [])]
          const variants = []
          for (const delta of offsets) {
            if (delta)
              await page.locator('#slider').evaluate((slider, n) => {
                slider.value = n
                slider.dispatchEvent(new Event('input'))
              }, step.index + delta)
            await page.waitForFunction(
              (n) =>
                document.getElementById('loading').hidden &&
                document.getElementById('position').textContent === n,
              path ? i + delta + 1 + ' / ' + path.steps.length : 'Still',
            )
            // Crossing a stop boundary can reopen the clinical panel and leave the hidden map stale.
            if (await page.locator('#section').isHidden()) await page.locator('#anatomy').click()
            assert.ok(await page.locator('#section').isVisible(), route)
            const scan = save(
              ['before', 'station', 'after'][delta + 1],
              path ? 'Frame ' + (i + delta + 1) : 'Saved plane',
              await canvas('scan'),
            )
            const map = save('tissue', 'Tissue slice', await canvas('map'))
            assert.notEqual(scan.sha256, map.sha256)
            variants.push({ ...scan, overlay: map.src, layerDigest: map.sha256 })
          }
          let clinical, target
          if (ref) {
            const bytes = await get(ref.image)
            clinical = {
              ...save('clinical', 'Clinical', bytes, ref.image.split('.').at(-1)),
              credit: [ref.credit, ref.license, ref.url].join(' · '),
            }
            if (ref.illustration) target = save('ai', 'AI illustration · OpenAI', await get(ref.illustration))
          }
          const row = {
            route,
            key,
            region: region.name + ' · ' + region.subtitle,
            guide: guide.title,
            label: step.label,
            cue: step.cue,
            id: step.id,
            refID,
            position: step.index,
            variants,
            clinical,
            target,
            binding,
            prior: preset.registration.priorDisposition,
            source: preset.registration.sourceAcquisition,
          }
          record.stops.push(row)
        }
      }
      console.log(key, record.stops.length)
    }
    assert.equal(record.stops.length, 123)
    assert.deepEqual(errors, [])
  } finally {
    await browser.close()
  }
  writeFileSync(join(output, 'capture.json'), JSON.stringify(record), { mode: 0o600 })
}

if (process.argv[2] !== '--render') await capture(new URL(process.argv[2]))
const read = (name) => JSON.parse(readFileSync(join(output, name)))
const record = read('capture.json')
assert.equal(record.study, selection.cardiac)
assert.equal(record.catalog, selection.guideCatalog)
assert.equal(record.stops.length, 123)
const notes = existsSync(join(output, 'review.json')) ? read('review.json') : {}
const queues = new Map()
function scope(name, id) {
  if (!queues.has(name)) queues.set(name, [])
  queues.get(name).push(id)
}
const views = record.stops.map((s) => {
  const note = notes[s.route]
  if (note?.draft) assert.ok(!s.target && note.draft.sha256)
  if (note?.mismatch) assert.ok(!s.clinical && s.binding.quality === 'mismatch' && note.mismatch.sha256)
  if (note) {
    assert.equal(note.scanSha256, s.variants[0].sha256, 'Refresh review for ' + s.route)
    assert.equal(note.cue, s.cue, s.route)
    assert.equal(note.id, s.id, s.route)
  }
  const id = s.id + '-' + s.route.slice(1).replaceAll('/', '-')
  const issue = issues[s.id]
  const attention = issue?.retest || note?.attention
  if (attention) scope('Priority review', id)
  if (issue) scope('Known issues', id)
  if (s.target) scope('AI in Guides', id)
  if (note?.mismatch) scope('Excluded examples', id)
  if (note?.tier === 'real-local') scope('Private references', id)
  scope(s.region, id)
  const anchor = s.variants[0]
  // Compare the station to the next cut, or the previous cut at the end of a sweep.
  const neighbor = s.variants.find((v) => v.id === 'after') || s.variants.find((v) => v.id === 'before')
  if (neighbor) anchor.control = neighbor.id
  const references = [
    {
      id: 'slice',
      src: anchor.overlay,
      sha256: anchor.layerDigest,
      label: 'Tissue at stop',
      credit: 'Regional simulation · fixed at the named stop',
    },
  ]
  if (s.clinical) references.unshift(s.clinical)
  if (note?.mismatch) references.push(note.mismatch)
  const flags = [issue ? 'Known issue' : attention ? 'Recheck' : note?.review ? 'Reviewed' : 'Pending review']
  if (s.prior === 'regressed' || s.prior === 'incompatible') flags.push('Historical · ' + s.prior)
  if (s.binding.quality === 'mismatch') flags.push('Clinical excluded')
  if (note?.tier === 'real-local') flags.push('Local only')
  if (s.refID && s.refID !== s.id) flags.push('Related plane')
  if (!s.refID) flags.push('Anatomy only')
  const details = [
    { title: 'Guide stop', body: s.route + '  ·  ' + s.id },
    {
      title: 'Image selection',
      body: s.target
        ? 'AI illustration enabled locally. Public eligibility pending.'
        : note?.draft
          ? 'Private benchmark draft only. This image stays outside the learner selection.'
          : 'No AI illustration selected.',
    },
  ]
  if (note?.review) details.push({ title: 'Independent review', body: note.review })
  if (s.binding.limits) details.push({ title: 'Clinical scope', body: s.binding.limits })
  if (s.binding.primaryClinical)
    details.push({ title: 'Clinical source', body: s.refID + ' · ' + s.binding.primaryClinical })
  return {
    id,
    title: s.guide + ' · ' + s.label,
    group: s.region,
    question: s.cue,
    flags,
    details,
    check:
      attention ||
      'Find the landmark in grayscale. Check the tissue map and neighboring cuts. Record any misleading boundary.',
    limit:
      (issue ? 'Kept in v1.0 · ' + issue.summary + ' ' : 'Private review · Anatomy and probe practice only. ') +
      (note?.mismatch
        ? 'This clinical example is excluded from Guides. '
        : !s.clinical
          ? 'No clinical comparison in Guides. '
          : '') +
      (s.target || note?.draft ? 'AI images illustrate anatomy only. ' : '') +
      (note?.review ? 'Independent visual review only.' : 'Independent review pending.'),
    variants: s.variants,
    references,
    target: s.target || note?.draft,
    missing: 'No matched AI illustration for this station.',
  }
})
const scopes = [...queues].map(([name, ids]) => ({ name, ids }))
scopes.sort((a, b) => Number(b.name === 'Priority review') - Number(a.name === 'Priority review'))
const deck = {
  id: 'us-anatomy-v1-teaching',
  title: 'Ultrasound · Teaching review',
  record: 'capture.json',
  ...(existsSync(join(output, 'archives.json')) ? { archives: read('archives.json') } : {}),
  labels: {
    scan: 'Simulation',
    clinical: 'Compare',
    target: 'Illustration',
    control: 'Neighbor',
    layer: 'Tissue',
    plain: 'B-mode',
  },
  views,
  scopes,
}
writeDeck(deck, join(output, 'index.html'))
console.log('Verified', views.length, 'stops and', views.filter((v) => v.target).length, 'illustrations')
