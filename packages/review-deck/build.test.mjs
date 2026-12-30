import { test } from 'node:test'
import { createHash } from 'node:crypto'
import assert from 'node:assert/strict'
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { tmpdir } from 'node:os'
import { Script } from 'node:vm'
import { scaffold } from './scaffold.mjs'
import { writeDeck } from './build.mjs'
import { writeTeachingReview } from './teaching.mjs'

function setup(t, options) {
  const root = mkdtempSync(join(tmpdir(), 'review-deck-'))
  t.after(() => rmSync(root, { recursive: true, force: true }))
  const dir = join(root, 'example')
  scaffold(dir, options)
  const page = join(dir, 'index.html')
  const input = JSON.parse(readFileSync(join(dir, 'deck.json'), 'utf8'))
  const render = () => writeDeck(input, page, { root: dir })
  const read = () => readFileSync(page, 'utf8')
  const data = () => JSON.parse(read().split('id="deck">')[1].split('</script>')[0])
  return { input, dir, render, read, data }
}
test('teaching review and evidence deck follow the same current image and source', (t) => {
  const { input, dir, read } = setup(t, { teaching: true })
  const build = () => writeTeachingReview(input, dir, { root: dir })
  const manifest = () =>
    JSON.parse(read().split('id="review" type="application/json">')[1].split('</script>')[0])
  const evidence = () =>
    JSON.parse(readFileSync(join(dir, 'deck.html'), 'utf8').split('id="deck">')[1].split('</script>')[0])
  const first = read()
  build()
  assert.equal(read(), first)
  const v = input.views[0]
  v.variants.reverse()
  v.review.cause = '</script><img onerror="fail()">'
  input.views.push({ ...v, id: 'another', review: { ...v.review, severity: 'Misleading' } })
  build()
  new Script(read().split('<script>')[1].split('</script>')[0])
  assert(!read().includes(v.review.cause))
  const [item] = manifest().items
  const deck = evidence()
  assert.equal(item.cause, v.review.cause)
  assert.equal(item.initial, 'offset')
  assert.equal(item.initial, deck.views[0].initial)
  assert.equal(item.variants[1].overlay, deck.views[0].choices[1].scan.overlay)
  assert.equal(item.references[0].src, deck.views[0].clinical[0].src)
  assert.deepEqual(deck.scopes.find((s) => s.name === 'Misleading').ids, ['another'])
  assert.equal(deck.views[0].flags[0], 'Limited')
  assert(deck.views[0].details.some((d) => d.body === v.review.recheck))
})

test('invalid teaching evidence leaves both previous pages intact', (t) => {
  const { input, dir, read } = setup(t, { teaching: true })
  const [view] = input.views
  const [ref] = view.references
  const [, trial] = view.variants
  const pages = () => [read(), readFileSync(join(dir, 'deck.html'), 'utf8')]
  const original = pages()
  for (const [object, key, value] of [
    [view.review, 'severity', 'Reviewed'],
    [view.review, 'recheck', ' '],
    [view.review, 'confidence', undefined],
    [view.review, 'test', ''],
    [view, 'initial', 'aligned'],
    [view, 'initial', undefined],
    [ref, 'scope', ''],
    [ref, 'kind', 'unknown'],
    [ref, 'url', 'javascript:alert(1)'],
    [ref, 'locator', [0, 50, 10, 10]],
    [trial, 'locator', [1, 2, NaN, 4]],
    [trial, 'observation', undefined],
    [trial, 'src', 'missing.svg'],
    [trial, 'layerDigest', 'stale'],
    [ref, 'sha256', 'changed'],
  ]) {
    const old = object[key]
    object[key] = value
    assert.throws(() => writeTeachingReview(input, dir, { root: dir }), key)
    assert.deepEqual(pages(), original)
    object[key] = old
  }
})
test('fresh scaffold rebuilds offline and preserves exact image and control identities', (t) => {
  const { input, dir, render, read, data } = setup(t)
  assert.throws(() => scaffold(dir), /EEXIST/)
  const base = read(),
    initial = data()
  render()
  assert.equal(base, read())
  const { scan, control } = initial.views[0].choices[0]
  assert.equal(control.id, 'offset')
  assert.notEqual(scan.digest, control.digest)
  assert.equal(control.digest, initial.views[0].clinical[0].digest)
  assert.equal(initial.scopes.at(-1).name, 'All views')
  new Script(base.split('<script>')[1].split('</script>')[0])
  input.views[0].title = '</script><img onerror="fail()">'
  render()
  assert(!read().includes(input.views[0].title))
  assert.equal(data().views[0].title, input.views[0].title)
  const before = data().snapshot
  writeFileSync(join(dir, 'after.svg'), readFileSync(join(dir, 'before.svg')))
  render()
  assert.notEqual(data().snapshot, before)
})
test('reference details retain the complete credited image and a distinct identity', (t) => {
  const { input, render, data } = setup(t)
  const refs = input.views[0].references
  const detail = { ...refs[0], id: 'panel-a', label: 'Panel A', box: [0, 50, 40, 80] }
  refs.unshift(detail)
  render()
  const [part, full] = data().views[0].clinical
  assert.deepEqual(part.box, detail.box)
  assert.equal(part.digest, full.digest)
  assert.notEqual(part.id, full.id)
  for (const box of [
    null,
    [],
    [0, 0, 0, 0],
    [20, 0, 80, 0],
    [0, 1, 1.5, 99],
    [-1, 0, 1, 0],
    ['5', 0, 0, 1],
    [0, NaN, 0, 0],
  ]) {
    detail.box = box
    assert.throws(render, /Invalid reference box/)
  }
  detail.box = part.box
  detail.credit = 'Different'
  assert.throws(render, /Missing complete reference/)
})
test('additional acquisitions keep their evidence, comparisons and scope openings together', (t) => {
  const { input, render, data } = setup(t)
  const v = input.views[0]
  v.variants.push(
    { ...v.variants[0], id: 'second', control: 'second-offset' },
    { ...v.variants[1], id: 'second-offset' },
  )
  const group = {
    ids: ['second', 'second-offset'],
    check: 'Compare the second position.',
    limit: 'Second position only.',
    references: [{ ...v.references[0], id: 'second-ref', src: 'after.svg' }],
    target: { ...v.target, src: 'before.svg' },
  }
  v.variantGroups = [group]
  const scope = { name: 'Other position', ids: [v.id], openings: { [v.id]: 'second' } }
  input.scopes = [scope]
  render()
  const base = data()
  const [first] = base.views
  assert.equal(first.initial, 'aligned')
  assert.equal(first.variantGroups[0].clinical[0].id, 'second-ref')
  assert.notEqual(first.variantGroups[0].target.digest, first.target.digest)
  assert.equal(base.scopes[0].openings[v.id], 'second')
  scope.openings[v.id] = 'second-offset'
  render()
  assert.notEqual(data().snapshot, base.snapshot)
  for (const [object, key, value] of [
    [v, 'variantGroups', [group, group]],
    [group, 'ids', []],
    [group, 'ids', ['offset']],
    [group, 'ids', ['aligned', 'offset']],
    [group, 'ids', ['second']],
    [group, 'ids', ['invalid']],
    [group, 'references', []],
    [group, 'target', undefined],
    [group, 'check', ''],
    [scope, 'openings', { [v.id]: 'unknown' }],
    [scope, 'openings', { unknown: 'second' }],
    [scope, 'openings', []],
  ]) {
    const old = object[key]
    object[key] = value
    assert.throws(render)
    object[key] = old
  }
})

test('invalid selectors, files or identities leave the previous page intact', (t) => {
  const { input, dir, render, read } = setup(t)
  const base = read(),
    v = input.views[0],
    img = v.variants[0]
  for (const [target, key, value] of [
    [input, 'views', [v, v]],
    [v, 'initial', 'unknown'],
    [img, 'control', 'unknown'],
    [img, 'control', img.id],
    [img, 'overlay', 'before.svg'],
    [img, 'sha256', 'bad'],
    [img, 'src', 'not-found.png'],
    [img, 'src', 'https://example.com'],
    [v, 'evidence', 'javascript:alert(1)'],
    [input, 'scopes', [{ name: 'Test', ids: ['unknown'] }]],
    [v, 'target', null],
  ]) {
    const old = target[key]
    target[key] = value
    assert.throws(render)
    target[key] = old
    assert.equal(read(), base)
  }
  writeFileSync(join(dir, 'after.svg'), 'version https://git-lfs.github.com/spec/v1\n')
  assert.throws(render, /Restore image/)
})

test('a routed view needs distinct acquisition IDs, evidence, openings and matching controls', (t) => {
  const { input, dir, render, read, data } = setup(t)
  const earlier = data()
  const archive = read()
  writeFileSync(join(dir, 'earlier.html'), archive)
  const pin = createHash('sha256').update(archive).digest('hex')
  input.archives = { [earlier.snapshot]: { path: 'earlier.html', sha256: pin } }
  const v = input.views[0]
  v.acquisition = { id: 'case/right', label: 'Right', status: 'Pending comparison' }
  const second = {
    acquisition: { ...v.acquisition, id: 'case/left', label: 'Left' },
    group: 'Left',
    ids: ['other', 'peer'],
    initial: 'other',
    references: v.references,
    target: v.target,
    check: 'Compare the left side.',
    limit: 'Left only.',
  }
  v.variantGroups = [second]
  v.variants.push(
    { ...v.variants[0], id: 'other', control: 'peer' },
    { ...v.variants[1], id: 'peer', control: 'other' },
  )
  render()
  const saved = data()
  assert.equal(saved.archives[earlier.snapshot], 'earlier.html')
  assert.equal(saved.views[0].variantGroups[0].acquisition.id, 'case/left')
  assert.equal(saved.views[0].variantGroups[0].initial, 'other')
  assert.notEqual(saved.snapshot, earlier.snapshot)
  for (const [o, key, value] of [
    [v, 'acquisition', null],
    [second, 'acquisition', null],
    [second, 'initial', 'offset'],
    [second, 'initial', undefined],
    [second.acquisition, 'id', '../route'],
    [second.acquisition, 'id', 'case/right'],
    [second.acquisition, 'id', 'case/left/leg'],
    [second.acquisition, 'status', ''],
    [v.variants[1], 'control', 'peer'],
    [v.variants[0], 'layerDigest', 'stale'],
    [input.archives[earlier.snapshot], 'path', '../earlier.html'],
    [input.archives[earlier.snapshot], 'sha256', 'stale'],
  ]) {
    const old = o[key]
    o[key] = value
    assert.throws(render)
    assert.deepEqual(data(), saved)
    o[key] = old
  }
})
