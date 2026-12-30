import { createHash, randomUUID } from 'node:crypto'
import { readFileSync, writeFileSync, realpathSync, renameSync, statSync } from 'node:fs'
import { dirname, resolve, relative, basename, isAbsolute, sep } from 'node:path'
import { fileURLToPath } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))
const sha = (bytes) => createHash('sha256').update(bytes).digest('hex')
function text(value, field) {
  if (typeof value !== 'string' || !value.trim()) throw Error('Expected text for ' + field)
  return value
}
function id(value) {
  if (!/^[a-zA-Z0-9][a-zA-Z0-9_.-]*$/.test(text(value, 'id'))) throw Error('Invalid ID ' + value)
  return value
}
function list(items, name) {
  if (!Array.isArray(items) || !items.length) throw Error('Missing ' + name)
  const keys = new Set()
  for (const item of items) {
    const key = id(item.id)
    if (keys.has(key)) throw Error('Duplicate ' + name + ' ID ' + key)
    keys.add(key)
  }
  return keys
}

// Input paths are relative to the output page. Never inline user HTML or scripts.
export function renderDeck(input, output, { root = process.cwd() } = {}) {
  const base = dirname(resolve(output)),
    boundary = realpathSync(root),
    hashes = new Map()
  function local(path) {
    if (isAbsolute(text(path, 'relative path')) || /[:?#%\\\x00-\x1f]/.test(path) || path !== path.trim())
      throw Error('Expected a relative local file: ' + path)
    const file = realpathSync(resolve(base, path))
    if (relative(boundary, file).split(sep)[0] === '..' || !statSync(file).isFile())
      throw Error('Outside evidence root or not a file: ' + path)
    return path
  }
  function digest(path) {
    local(path)
    if (!hashes.has(path)) {
      const bytes = readFileSync(resolve(base, path))
      if (
        !bytes.length ||
        bytes.subarray(0, 45).toString().startsWith('version https://git-lfs.github.com/spec/')
      )
        throw Error('Restore image ' + path)
      hashes.set(path, sha(bytes))
    }
    return hashes.get(path)
  }
  function image(item) {
    const { src, overlay } = item
    const hash = digest(src)
    if (item.sha256 && item.sha256 !== hash) throw Error('Image changed: ' + src)
    if (item.layerDigest && (!overlay || digest(overlay) !== item.layerDigest))
      throw Error('Layer changed: ' + src)
    return {
      id: id(item.id),
      label: text(item.label, 'image label'),
      src,
      digest: hash,
      ...(overlay ? { overlay, layerDigest: digest(overlay) } : {}),
    }
  }
  function reference(item, _, references) {
    const ref = { ...image(item), credit: text(item.credit, 'reference credit') }
    if (item.box === undefined) return ref
    const box = item.box
    if (
      !Array.isArray(box) ||
      box.length !== 4 ||
      !box.every((v) => Number.isSafeInteger(v) && v >= 0) ||
      box[2] === 0 ||
      box[3] === 0
    )
      throw Error('Invalid reference box ' + item.id)
    if (!references.some((r) => r.src === item.src && r.credit === item.credit && r.box === undefined))
      throw Error('Missing complete reference for ' + item.id)
    return { ...ref, box }
  }
  // A group supplies all comparison evidence together. A partial override could
  // show a second acquisition beside the first one's target or review limit.
  function comparison(v, context) {
    list(v.references, 'references')
    const target = v.target ? image(v.target) : null
    return {
      check: text(v.check, 'check'),
      limit: text(v.limit, 'limit'),
      context: text(v.context ?? context, 'context'),
      flags: (v.flags ?? []).map((t) => text(t, 'flag')),
      details: (v.details ?? []).map((d) => ({
        title: text(d.title, 'detail title'),
        body: text(d.body, 'detail body'),
      })),
      evidence: v.evidence ? local(v.evidence) : null,
      clinical: v.references.map(reference),
      target,
      missing: target ? null : text(v.missing, 'missing target reason'),
    }
  }
  const routes = new Set()
  const aliasIds = new Set()
  function acquisition(value) {
    if (value === undefined) return {}
    const route = text(value.id, 'acquisition ID')
    if (route.split('/').length !== 2 || routes.has(route)) throw Error('Invalid acquisition ' + route)
    route.split('/').forEach(id)
    routes.add(route)
    if (value.alias !== undefined) {
      if (keys.has(id(value.alias)) || aliasIds.has(value.alias)) throw Error('Duplicate acquisition alias')
      aliasIds.add(value.alias)
    }
    return {
      acquisition: {
        id: route,
        ...(value.alias ? { alias: value.alias } : {}),
        label: text(value.label, 'acquisition label'),
        status: text(value.status, 'acquisition status'),
      },
    }
  }
  const deckId = id(input.id)
  const openings = new Map()
  const keys = list(input.views, 'views')
  const views = input.views.map((v) => {
    const variants = list(v.variants, 'variants')
    openings.set(v.id, variants)
    const items = v.variants.map(image)
    const byId = new Map(items.map((a) => [a.id, a]))
    const choices = v.variants.map((a, i) => {
      const scan = items[i],
        control = a.control == null ? null : byId.get(a.control)
      if (a.control != null && (!control || control === scan))
        throw Error('Invalid control for ' + v.id + '/' + a.id)
      if (control && !!scan.overlay !== !!control.overlay) throw Error('Paired layers disagree for ' + a.id)
      return { scan, control }
    })
    const initial = v.initial ?? items[0].id
    if (!variants.has(initial)) throw Error('Missing initial variant ' + initial)
    const membership = new Map()
    const variantGroups = (v.variantGroups ?? []).map((group) => {
      if (!Array.isArray(group.ids) || !group.ids.length) throw Error('Empty variant group in ' + v.id)
      for (const key of group.ids) {
        if (!variants.has(key) || membership.has(key) || key === initial)
          throw Error('Invalid grouped variant ' + key)
        membership.set(key, group)
      }
      if (!!group.acquisition !== !!v.acquisition || (v.acquisition && !group.ids.includes(group.initial)))
        throw Error('Each acquisition needs its own opening in ' + v.id)
      return {
        ids: group.ids,
        ...(group.group ? { group: text(group.group, 'group') } : {}),
        ...comparison(group, group.group ?? v.group),
        ...(v.acquisition ? { initial: group.initial, ...acquisition(group.acquisition) } : {}),
      }
    })
    for (const { scan, control } of choices)
      if (control && membership.get(scan.id) !== membership.get(control.id))
        throw Error('Control crosses variant groups for ' + scan.id)
    const { target, missing, ...evidence } = comparison(v, v.group)
    return {
      id: v.id,
      title: text(v.title, 'title'),
      group: text(v.group, 'group'),
      question: text(v.question, 'question'),
      ...evidence,
      ...acquisition(v.acquisition),
      ...(v.summary ? { summary: text(v.summary, 'summary') } : {}),
      choices,
      initial,
      target,
      missing,
      ...(variantGroups.length ? { variantGroups } : {}),
    }
  })
  if (routes.size && views.some((v) => !v.acquisition)) throw Error('Every view needs an acquisition')
  const scopes = [...(input.scopes ?? []), { name: 'All views', ids: [...keys] }]
  const names = new Set(['Unmarked', 'Reviewed', 'Flagged', 'Revisit'])
  for (const s of scopes) {
    if (
      names.has(text(s.name, 'scope')) ||
      !Array.isArray(s.ids) ||
      !s.ids.length ||
      new Set(s.ids).size !== s.ids.length ||
      s.ids.some((k) => !keys.has(k))
    )
      throw Error('Invalid scope ' + s.name)
    if (s.openings !== undefined) {
      if (!s.openings || typeof s.openings !== 'object' || Array.isArray(s.openings))
        throw Error('Invalid openings for ' + s.name)
      for (const [key, variant] of Object.entries(s.openings))
        if (!s.ids.includes(key) || !openings.get(key).has(variant))
          throw Error('Invalid opening for ' + s.name + '/' + key)
    }
    names.add(s.name)
  }
  const labels = {
    scan: 'Updated',
    clinical: 'Reference',
    target: 'Target',
    control: 'Original',
    layer: 'Labels',
    plain: 'Image',
  }
  for (const k of Object.keys(labels)) if (input.labels?.[k]) labels[k] = text(input.labels[k], k)
  // Only a pinned, same-deck archive may receive an earlier snapshot URL.
  const archives = {}
  for (const [version, archive] of Object.entries(input.archives ?? {})) {
    if (
      !/^[a-f0-9]{16}$/.test(version) ||
      !/^[a-zA-Z0-9_.-]+\.html$/.test(archive.path) ||
      digest(archive.path) !== archive.sha256
    )
      throw Error('Invalid archive ' + version)
    const old = JSON.parse(
      readFileSync(resolve(base, archive.path), 'utf8').split('id="deck">')[1].split('</script>')[0],
    )
    if (old.id !== deckId || old.snapshot !== version || resolve(base, archive.path) === resolve(output))
      throw Error('Unmatched archive ' + version)
    archives[version] = archive.path
  }
  if (routes.size) labels.subject = text(input.labels?.subject ?? 'view', 'subject')
  const deck = {
    id: deckId,
    title: text(input.title, 'deck title'),
    labels,
    ...(Object.keys(archives).length ? { archives } : {}),
    ...(input.record ? { record: { path: input.record, sha256: digest(input.record) } } : {}),
    scopes,
    views,
    route: relative(boundary, resolve(output)).split(sep).join('/'),
  }
  const identity = routes.size || scopes.some((s) => s.openings) ? { views, scopes } : views
  const payload = JSON.stringify({
    ...deck,
    snapshot: sha(JSON.stringify(identity)).slice(0, 16),
  }).replaceAll('<', '\\u003c')
  const read = (name) => readFileSync(resolve(here, name), 'utf8')
  const runtime = ['icons', 'storage', 'links', 'stage', 'workspace'].map((f) => read(f + '.js')).join('\n')
  return read('shell.html')
    .replace('/*STYLE*/', () => read('deck.css'))
    .replace('/*SCRIPT*/', () => runtime)
    .replace('/*DATA*/', () => payload)
}

export function writePage(output, page) {
  if (!/\.html$/i.test(output)) throw Error('Expected an .html output')
  const temp = resolve(dirname(output), '.' + basename(output) + '.' + randomUUID())
  writeFileSync(temp, page, { flag: 'wx' })
  renameSync(temp, output)
}
export function writeDeck(input, output, options) {
  writePage(output, renderDeck(input, output, options))
}
if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [, , source, output] = process.argv
  if (!source || !output) throw Error('Usage: node packages/review-deck/build.mjs INPUT.json OUTPUT.html')
  writeDeck(JSON.parse(readFileSync(source, 'utf8')), output)
}
