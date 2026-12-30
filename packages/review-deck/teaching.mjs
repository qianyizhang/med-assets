// A reading page and its evidence deck share one manifest and the same local files.
import { readFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { renderDeck, writePage } from './build.mjs'

const levels = ['Limited', 'Unusable', 'Misleading']
function required(value, field) {
  if (typeof value !== 'string' || !value.trim()) throw Error('Missing teaching ' + field)
  return value
}
function locator(rect) {
  if (rect === undefined) return
  if (!Array.isArray(rect) || rect.length !== 4 || !rect.every(Number.isFinite))
    throw Error('Invalid landmark locator')
  const [x, y, w, h] = rect
  if (w <= 0 || h <= 0 || x < w / 2 || x > 100 - w / 2 || y < h / 2 || y > 100 - h / 2)
    throw Error('Landmark locator outside image')
  return rect
}

function prepare(view) {
  const r = view.review
  if (!r || !levels.includes(r.severity)) throw Error('Invalid teaching severity for ' + view.id)
  if (view.variantGroups?.length) throw Error('Use one acquisition per teaching view')
  if (!view.initial || !view.variants.some((v) => v.id === view.initial))
    throw Error('Name the current variant')
  for (const k of ['cause', 'confidence', 'test', 'recheck']) required(r[k], k)
  const references = view.references.map((ref) => {
    if (!['acquired', 'illustration', 'ai', 'simulation'].includes(ref.kind))
      throw Error('Invalid teaching reference kind')
    required(ref.look, 'reference cue')
    required(ref.scope, 'reference scope')
    required(ref.label, 'reference label')
    locator(ref.locator)
    if (ref.url !== undefined && new URL(ref.url).protocol !== 'https:') throw Error('Expected HTTPS source')
    return {
      ...ref,
      label:
        {
          acquired: 'Acquired',
          illustration: 'Illustration',
          ai: 'AI illustration',
          simulation: 'Simulation',
        }[ref.kind] +
        ' · ' +
        ref.label,
    }
  })
  if (!references.some((ref) => !ref.box)) throw Error('Provide a complete teaching reference')
  const variants = view.variants.map((v) => {
    const current = v.id === view.initial
    if (!current && !['neighbor', 'trial'].includes(v.role))
      throw Error('Declare a neighbor or trial for ' + v.id)
    if (current && v.role && v.role !== 'current') throw Error('Current variant has conflicting role')
    locator(v.locator)
    if (!current) required(v.observation, 'variant observation')
    return { ...v, role: current ? 'current' : v.role }
  })
  return {
    ...view,
    references,
    variants,
    flags: [r.severity, ...(view.flags ?? [])],
    details: [
      { title: 'Cause · ' + r.confidence, body: r.cause },
      { title: 'Test evidence', body: r.test },
      { title: 'Recheck', body: r.recheck },
      ...references.map((ref) => ({ title: ref.label, body: ref.look + ' ' + ref.scope })),
      ...variants.filter((v) => v.role !== 'current').map((v) => ({ title: v.label, body: v.observation })),
      ...(view.details ?? []),
    ],
  }
}

export function writeTeachingReview(input, directory, options) {
  const views = input.views.map(prepare)
  const revision = required(input.revision, 'revision')
  const scopes = levels
    .slice()
    .reverse()
    .map((name) => ({
      name,
      ids: views.filter((v) => v.review.severity === name).map((v) => v.id),
    }))
    .filter((s) => s.ids.length)
  const deck = {
    ...input,
    views,
    scopes: [{ name: 'Teaching review', ids: views.map((v) => v.id) }, ...scopes, ...(input.scopes ?? [])],
  }
  const output = resolve(directory, 'deck.html')
  // Resolve every image, pin, control, credit, and view ID before replacing either page.
  const evidence = renderDeck(deck, output, options)
  const items = views.map(
    ({ id, title, question, group, initial, limit, variants, references, review, details }) => ({
      id,
      title,
      question,
      group,
      initial,
      limit,
      details,
      severity: review.severity,
      cause: review.cause,
      confidence: review.confidence,
      test: review.test,
      recheck: review.recheck,
      variants: variants.map(({ id, label, src, overlay, role, observation, locator }) => ({
        id,
        label,
        src,
        overlay,
        role,
        observation,
        locator,
      })),
      references: references
        .filter((ref) => !ref.box)
        .map(({ label, kind, look, scope, credit, url, locator, src }) => ({
          label,
          kind,
          look,
          scope,
          credit,
          url,
          locator,
          src,
        })),
    }),
  )
  const data = JSON.stringify({
    title: input.title,
    revision,
    items,
    levels,
    layer: input.labels?.layer || 'Overlay',
  }).replaceAll('<', '\\u003c')
  const read = (name) => readFileSync(new URL('./teaching.' + name, import.meta.url), 'utf8')
  const page = read('html')
    .replace('/*STYLE*/', () => read('css'))
    .replace('/*SCRIPT*/', () => read('js'))
    .replace('/*DATA*/', () => data)
  writePage(output, evidence)
  writePage(resolve(directory, 'index.html'), page)
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const source = process.argv[2]
  if (!source) throw Error('Usage: node packages/review-deck/teaching.mjs DIRECTORY/deck.json')
  writeTeachingReview(JSON.parse(readFileSync(source, 'utf8')), dirname(source))
}
