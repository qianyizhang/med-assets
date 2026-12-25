// Reconstruct every packed member, even variants not opened during browser checks.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {lstat, readFile, readdir} from 'node:fs/promises'
import {join} from 'node:path'
import {openPacks, verify} from '../../../packages/ultrasound-runtime/regional/packs.ts'
import {regions} from '../guides/guides.js'
import {category, viewsFor} from '../guides/anatomy.js'
import {roleZh, groupZh, tissueZh} from '../guides/anatomy-zh.js'
import {referenceZh} from '../guides/references-zh.js'
import selection from '../../../docs/ultrasound/v1-reference-selection.json' with {type:'json'}
import lock from './candidate-lock.json' with {type:'json'}

const root = process.argv[2]
const expected = process.argv[4]
if (process.argv.length !== 3 && (process.argv.length !== 5 || process.argv[3] !== '--expect' || !/^[a-f0-9]{64}$/.test(expected)))
  throw Error('Usage: node verify.mjs DIRECTORY [--expect RELEASE_SHA256]')
const hash = bytes => createHash('sha256').update(bytes).digest('hex')

async function inventory() {
  const files = {}
  async function walk(prefix = '') {
    for (const name of await readdir(join(root, prefix))) {
      const path = prefix + name
      const stat = await lstat(join(root, path))
      if (stat.isDirectory()) await walk(path + '/')
      else if (!stat.isFile()) throw Error('Unexpected link or special file ' + path)
      else if (path !== 'inventory.json') files[path] = hash(await readFile(join(root, path)))
    }
  }
  await walk()
  const raw = await readFile(join(root, 'inventory.json'))
  if (expected) await verify(raw, expected)
  assert.deepEqual(files, JSON.parse(raw), 'Output files differ from the release inventory')
  console.log('Verified complete release', hash(raw))
}

const html = await readFile(join(root, 'index.html'), 'utf8')
const pin = html.match(/name="guides-release" content="([a-f0-9]{64})"/)?.[1]
const raw = await readFile(join(root, 'release.json'))
const {read, names} = await openPacks(raw, pin, key => readFile(join(root, 'packs', key + '.bin')))
const {candidate} = JSON.parse(raw)
if (expected || names.includes('api/session')) await inventory()
for (let i = 0; i < names.length; i += 8) await Promise.all(names.slice(i, i + 8).map(read))
const json = async path => JSON.parse(new TextDecoder().decode(await read(path)))

// The real pack can contain roles and tissue names absent from the source-only fixtures.
async function checkChineseStudy(study, refs) {
  const roles = new Set(), groups = new Set(), tissues = new Set(['Muscle', 'Blood space', 'Renal tissue'])
  const addTissues = list => list.forEach(item => tissues.add(item.name))
  addTissues((await json('api/filling')).chest.tissues)
  for (const path of names) {
    if (path.startsWith('volumetric/') && path.endsWith('.json')) addTissues((await json(path)).tissues)
  }
  for (const [key, {id}] of Object.entries(regions)) {
    const region = study.regions.find(item => item.id === id)
    for (const detail of region.details ?? []) addTissues(detail.tissues)
    for (const name of Object.values(viewsFor(key))) groups.add(name)
    for (const variant of [region, ...region.variants]) {
      for (const {role} of variant.displayMeshes) {
        roles.add(role)
        groups.add(category(role, key))
      }
    }
  }
  const check = (name, value) => assert.match(value, /\p{Script=Han}/u, 'Missing Chinese text for ' + name)
  for (const role of roles) check(role, roleZh(role))
  for (const group of groups) check(group, groupZh(group))
  for (const tissue of tissues) check(tissue, tissueZh(tissue))
  for (const row of Object.values(refs)) {
    for (const text of [row.title, row.limits, row.changes, ...(row.conditioning ?? []).map(r => r.changes)]) {
      if (text) check(text, referenceZh(text))
    }
  }
  console.log('Verified Chinese labels and reference notes for', roles.size, 'roles and', groups.size, 'groups')
}
if (names.includes('api/session')) {
  const session = await json('api/session')
  await verify(await read('api/volumetric'), session.volumetric)
  const refs = await json('api/references')
  if (candidate) {
    assert.deepEqual(candidate, lock)
    assert.equal(session.volumetric, lock.study)
    await verify(await read('api/references'), lock.comparisons)
    const study = await json('api/volumetric')
    await checkChineseStudy(study, refs)
    assert.ok(!study.exploratory && study.presets.every(p => !p.registration && !p.capture && !p.prior))
    const issues = JSON.parse(await readFile(new URL('../guides/known-issues.json', import.meta.url)))
    const scripts = (await readdir(join(root, 'assets'))).filter(name => name.endsWith('.js'))
    for (const name of scripts) {
      const js = await readFile(join(root, 'assets', name), 'utf8')
      assert.ok(!Object.values(issues).some(issue => js.includes(issue.retest)), 'Private retest in player')
    }
    assert.equal(hash(await readFile(new URL('../../../docs/ultrasound/v1-reference-selection.json', import.meta.url))), lock.selection)
    assert.equal(hash(await readFile(new URL('../guides/known-issues.json', import.meta.url))), lock.issues)
    assert.deepEqual(Object.keys(refs).sort(), Object.keys(selection.stops).sort())
    for (const [route, row] of Object.entries(selection.stops)) {
      const ref = refs[route]
      for (const [key, role] of [['image', 'clinical'], ['illustration', 'illustration']]) {
        const image = ref[key]?.split('/').at(-1).split('.')[0]
        assert.equal(image, row[role], route)
      }
      if (row.illustration) assert.deepEqual(ref.conditioning, selection.credits[row.illustration].conditioning)
      if (row.clinical) assert.ok(ref.credit && ref.licenseUrl && ref.url && ref.changes)
    }
    assert.deepEqual((await readdir(join(root, 'media'))).map(name => name.split('.')[0]).sort(),
      Object.keys(selection.credits).sort())
  }
  const files = new Set()
  for (const ref of Object.values(refs)) {
    if (ref.image) files.add(ref.image)
    if (ref.illustration) files.add(ref.illustration)
  }
  for (const path of files) {
    const match = /^\.\/media\/([a-f0-9]{64})\.(png|jpeg|webp|gif)$/.exec(path)
    if (!match) throw Error('Unexpected media path')
    await verify(await readFile(join(root, path)), match[1])
  }
  console.log('Verified', files.size, 'comparison files')
}
console.log('Verified all', names.length, 'decoded release members')
