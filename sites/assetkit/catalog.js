// The unit of selection is an export. Only roll up to an asset after all
// conditions hold on that same export, including consumer and revision filters.
export const products = {
  guides: {
    title: 'Ultrasound Guides',
    description: 'Selected study, recipes and acquisition references',
    image: 'anatomy:s1233:liver-window',
  },
  gallery: {
    title: 'Gallery Library',
    description: 'Admitted catalog routes',
    image: 'anatomy:heart:opaque-exterior',
  },
  exams: {
    title: 'Exams development',
    description: 'Worked visits and case simulations',
    image: 'anatomy:s1233:kidney-left',
  },
  body: {
    title: 'Body Systems lessons',
    description: '3D lesson layers and plate inputs',
    image: 'anatomy:workshop:s1233-body',
  },
  'bio-os': {
    title: 'Bio OS',
    description: 'Prepared film models and anatomy sources',
    image: 'anatomy:authored:mitochondrion',
    examples: [
      'assembly:s1233:metabolic-abdomen',
      'anatomy:authored:mitochondrion',
      'anatomy:pdb:6zpo',
      'anatomy:pdb:3j9m',
    ],
  },
  workshop: {
    title: 'Workshop',
    description: 'Organ inputs for breathing motion',
    image: 'anatomy:workshop:s1233-body',
  },
  replay: {
    title: 'Sweep archive',
    description: 'Standalone sweeps and original recipes',
    image: 'anatomy:s1233:aorta',
  },
}
export const roles = {
  'regional-source': 'Regional input',
  display: 'Display geometry',
  contact: 'Contact surface',
  upstream: 'Upstream input',
  acquisition: 'Acquisition reference',
  runtime: 'Runtime',
  recipe: 'Recipe',
  replay: 'Worked replay',
  catalog: 'Catalog',
}
export const galleryRoles = {
  'recommended-revision': 'Recommended revision',
  'listed-revision': 'Listed revision',
  'family-media': 'Family media',
}
export const kinds = {
  model: 'Model',
  assembly: 'Assembly',
  generator: 'Generator',
  rig: 'Rig',
  detail: 'Detail',
  diagram: 'Diagram',
  lesson: 'Lesson',
}
export const lifecycle = {
  maintained: 'Maintained',
  draft: 'Draft',
  retained: 'Retained',
  retired: 'Retired',
}
export const local = (e) => ['verified', 'hydrated'].includes(e.storage)
export const declared = (a) => !['diagram', 'lesson'].includes(a.kind)
export const selected = (e) => e.reviews.filter((r) => r.selected)
export const guideDraft = (e) => e.status === 'draft' && e.uses.some((u) => u.product === 'guides')
export const directInput = (e) =>
  e.uses.some(
    (u) => u.product === 'guides' && ['regional-source', 'display', 'contact'].includes(u.stage),
  )
export const provisional = (e) => guideDraft(e) && directInput(e)
export const support = (e) => guideDraft(e) && !directInput(e)
export function revisionsOf(exports) {
  return Map.groupBy(exports, (e) => e.key.slice(0, e.key.lastIndexOf(':')))
}
export const extra = (a, e) => e.status === 'maintained' && e.revision !== a.default
export const quantity = (n, word) =>
  n.toLocaleString('en') + ' ' + (n === 1 ? word : word === 'assembly' ? 'assemblies' : word + 's')
export function inventory(items) {
  const assets = items.filter(declared)
  const exports = assets.flatMap((a) => a.exports)
  const revisions = assets.reduce((n, a) => n + new Set(a.exports.map((e) => e.revision)).size, 0)
  return { assets, exports, revisions }
}
export function summarize(items) {
  const { assets, exports, revisions } = inventory(items)
  const counts = []
  if (assets.length)
    counts.push(
      quantity(assets.length, '3D asset'),
      quantity(revisions, 'revision'),
      quantity(exports.length, 'export'),
    )
  for (const k of ['lesson', 'diagram']) {
    const n = items.filter((a) => a.kind === k).length
    if (n) counts.push(quantity(n, k))
  }
  return counts.join(' · ')
}
export const stageName = (u) => {
  if (u.product === 'gallery' && u.contexts.length)
    return u.contexts.map((c) => galleryRoles[c] || c).join(' · ')
  if (u.stage === 'runtime' && u.product === 'replay') return 'Sweep playback'
  if (u.stage === 'runtime' && u.product === 'exams') return 'Case simulation'
  return roles[u.stage] || u.stage
}
const reviewTerms = (r) => [r.task, r.case, r.part, r.chapter, r.assessment].join(' ').toLowerCase()
export function searchIndex(items) {
  const byKey = new Map()
  for (const a of items) {
    a.search = [a.title, a.id, ...a.anatomy, ...(a.sources || [])].join(' ').toLowerCase()
    for (const e of a.exports) {
      e.context = [
        e.key,
        e.path,
        e.sha256,
        e.provenance?.source,
        ...e.parts.map((p) => p.label),
        ...e.uses.flatMap((u) => [u.id, u.title, ...u.contexts]),
      ]
        .join(' ')
        .toLowerCase()
      e.search = [e.context, ...e.reviews.map(reviewTerms)].join(' ')
      byKey.set(e.key, { a, e })
    }
  }
  return byKey
}
export const views = {
  assets: 'Assets',
  revisions: 'Revisions',
  exports: 'Exports',
  assessments: 'Assessments',
}
export function applyFilter(f, key, value) {
  f[key] = value
  if (key === 'kind' && ['diagram', 'lesson'].includes(f.kind)) {
    f.state = 'all'
    for (const k of ['product', 'stage', 'region', 'gallery', 'lineage', 'review', 'scope', 'view'])
      delete f[k]
  }
  if (key === 'state' && f.state !== 'all' && ['diagram', 'lesson'].includes(f.kind)) delete f.kind
  if (key === 'region' && f.region) {
    f.product = 'guides'
    delete f.gallery
    delete f.stage
  }
  if (key === 'gallery' && f.gallery) {
    f.product = 'gallery'
    delete f.region
    delete f.stage
    if (['provisional', 'support'].includes(f.scope)) delete f.scope
  }
  if (key === 'scope' && ['provisional', 'support'].includes(f.scope)) {
    f.state = 'draft'
    f.product = 'guides'
    delete f.stage
    delete f.gallery
  }
  if (key === 'scope' && f.scope === 'extra') f.state = 'maintained'
  if (key === 'product') {
    if (f.product !== 'guides') delete f.region
    if (f.product !== 'gallery') delete f.gallery
    delete f.stage
  }
  if (['product', 'state'].includes(key)) {
    if (
      (f.product !== 'guides' ||
        f.state === 'maintained' ||
        f.state === 'retained' ||
        f.state === 'retired') &&
      ['provisional', 'support'].includes(f.scope)
    )
      delete f.scope
    if (!['maintained', 'all'].includes(f.state) && f.scope === 'extra') delete f.scope
  }
  if (key === 'view' && ['diagram', 'lesson'].includes(f.kind)) delete f.kind
  if (key === 'view' && f.view === 'assets') delete f.view
  if (key === 'view' && f.view === 'assessments' && f.review === 'none') delete f.review
  if (key === 'review' && f.view === 'assessments' && f.review === 'none') f.view = 'exports'
}
function assessmentMatches(r, scope) {
  switch (scope) {
    case 'selected':
      return r.selected
    case 'passed':
      return r.selected && r.outcome === 'At target'
    case 'exempt':
      return r.selected && r.outcome === 'Exemption'
    case 'open':
      return r.selected && (r.outcome === 'Open' || r.status === 'blocked')
    case 'teaching':
    case 'ultrasound':
      return r.kind === scope
    default:
      return true
  }
}
export function useMatches(u, f) {
  return (
    (!f.product || u.product === f.product) &&
    (!f.stage || u.stage === f.stage) &&
    (!f.region || u.id === 'guides:' + f.region) &&
    (!f.gallery || (u.product === 'gallery' && u.contexts.includes(f.gallery)))
  )
}
function matches(a, e, f) {
  if (f.state && f.state !== 'all' && f.state !== e.status) return false
  if (f.format && e.format !== f.format) return false
  if ((f.product || f.stage || f.region || f.gallery) && !e.uses.some((u) => useMatches(u, f)))
    return false
  if (f.review && !declared(a)) return false
  if (
    f.review === 'none'
      ? e.reviews.length
      : f.review && !e.reviews.some((r) => assessmentMatches(r, f.review))
  )
    return false
  if (f.storage === 'verified' && !local(e)) return false
  if (f.storage === 'missing' && local(e)) return false
  if (f.storage === 'cache' && !e.checkoutPath) return false
  if (f.storage === 'recovery' && !e.recovery) return false
  if (f.scope === 'extra' && !extra(a, e)) return false
  if (f.scope === 'default' && (!a.default || e.revision !== a.default)) return false
  if (f.scope === 'provisional' && !provisional(e)) return false
  if (f.scope === 'support' && !support(e)) return false
  if (f.scope === 'archive' && !e.archive?.length) return false
  if (f.scope === 'unlinked' && (!e.status || e.uses.some((u) => u.product))) return false
  if (
    f.scope === 'unknown' &&
    (!e.status || e.uses.length || e.selected || e.archive?.length || e.dependents?.length)
  )
    return false
  return true
}
export function select(items, f = {}) {
  const term = (f.q || '').trim()
  const needle = term.toLowerCase()
  const owner = term && items.find((a) => a.id === term)
  const exact = term && !owner && items.some((a) => a.exports.some((e) => e.key === term))
  const hits = []
  for (const a of items) {
    if (
      (f.lineage && a.status !== f.lineage) ||
      (f.view && !declared(a)) ||
      (owner && a !== owner) ||
      (f.kind && a.kind !== f.kind) ||
      (f.anatomy && !a.anatomy.includes(f.anatomy))
    )
      continue
    const whole = !needle || a.search.includes(needle)
    let exports = a.exports.filter(
      (e) => matches(a, e, f) && (exact ? e.key === term : whole || e.search.includes(needle)),
    )
    if (f.view === 'assessments') {
      exports = exports.flatMap((e) => {
        const context = whole || e.context.includes(needle)
        const reviews = e.reviews.filter(
          (r) => assessmentMatches(r, f.review) && (context || reviewTerms(r).includes(needle)),
        )
        return reviews.length ? [{ ...e, reviews }] : []
      })
    }
    if (exports.length) hits.push({ ...a, exports })
  }
  return hits
}
export function fileResults(data, f) {
  if (
    f.view ||
    f.lineage ||
    f.gallery ||
    f.state !== 'all' ||
    f.anatomy ||
    f.kind ||
    f.product ||
    f.stage ||
    f.region ||
    f.review ||
    f.scope ||
    f.storage
  )
    return []
  const q = (f.q || '').trim().toLowerCase()
  return data.unregistered.filter(
    ({ path }) =>
      (!f.format || path.toLowerCase().endsWith('.' + f.format)) &&
      (q ? path.toLowerCase().includes(q) : Boolean(f.format)),
  )
}
export function assetLink(f = {}) {
  const params = new URLSearchParams(
    Object.entries(f).filter(
      ([key, value]) => value && !(key === 'state' && value === 'maintained'),
    ),
  )
  return '#assets' + (params.size ? '?' + params : '')
}
export function reviewRows(data) {
  const rows = data.items.flatMap((a) =>
    a.findings.map((f) => ({
      ...f,
      a,
      e: f.key
        ? a.exports.find((e) => e.key === f.key)
        : a.exports.find((e) => e.path === f.evidence) || a.exports[0],
    })),
  )
  for (const p of data.plan.issues)
    rows.push({ ...p, kind: 'Source plan', severity: 'Check', message: p.problems.join(' · ') })
  for (const p of data.promotion)
    if (p.state !== 'On promotion')
      rows.push({ ...p, kind: 'Promotion', severity: 'Check', message: p.reason })
  return rows.sort(
    (a, b) =>
      Number(b.severity === 'Issue') - Number(a.severity === 'Issue') ||
      a.kind.localeCompare(b.kind),
  )
}
