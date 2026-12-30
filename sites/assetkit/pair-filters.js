// One lifecycle, review state and display relationship per pair. Discovery
// signals can overlap and stay outside these three dimensions.
export const scopes = {
  maintained: 'Maintained',
  draft: 'Draft',
  historical: 'Historical',
  all: 'All',
}
export const statuses = {
  all: 'All statuses',
  open: 'Unreviewed',
  reopened: 'Reopened',
  investigate: 'Needs decision',
  reviewed: 'Reviewed',
}
export const relationships = {
  all: 'All relationships',
  duplicate: 'Duplicate file',
  same: 'Equivalent geometry',
  subset: 'Geometric subset',
  partial: 'Partial overlap',
  near: 'Near-duplicate geometry',
  sourceOnly: 'Shared source only',
  different: 'Unconfirmed',
  unavailable: 'Unavailable',
}
export const signals = {
  all: 'All signals',
  geometry: 'Geometry or bytes',
  source: 'Shared input',
  tasks: 'Teaching tasks',
  lineage: 'Across lineages',
}
export const choices = {
  scope: scopes,
  reviewStatus: statuses,
  relationship: relationships,
  signalFilter: signals,
}
export function defaults() {
  return {
    scope: 'maintained',
    reviewStatus: 'all',
    relationship: 'all',
    signalFilter: 'all',
    planOnly: false,
    includeLeads: false,
    findPair: '',
  }
}

export function scopeOf(pair, exports) {
  const states = [pair.left, pair.right].map((key) => exports.get(key).e.status)
  if (states.every((s) => s === 'maintained')) return 'maintained'
  if (states.some((s) => s === 'retained' || s === 'retired')) return 'historical'
  return 'draft'
}

export function statusOf(pair) {
  if (pair.state === 'Investigate') return 'investigate'
  if (pair.state === 'Reopened') return 'reopened'
  return pair.review && pair.state !== 'Open' ? 'reviewed' : 'open'
}

export function relationshipOf(pair) {
  if (pair.fileRelation === 'Duplicate file') return 'duplicate'
  if (
    pair.maintenance?.sourceProof &&
    pair.state !== 'Reopened' &&
    !pair.sourceProblem &&
    !pair.maintenance.missing.length &&
    (!pair.check || pair.check.relationship === 'Unconfirmed' || pair.maintenance.sourceProof.motion)
  )
    return 'sourceOnly'
  if (!pair.check) return null
  return (
    Object.keys(relationships).find((key) => relationships[key] === pair.check.relationship) ?? null
  )
}

export function needsMeasurement(value) {
  return !['all', 'duplicate', 'sourceOnly'].includes(value)
}

function signalMatch(s, kind) {
  if (kind === 'all') return true
  if (kind === 'lineage') return !s.lineage
  if (kind === 'geometry') return s.bytes || s.shape || s.nodes || s.components || s.close
  return Boolean(s[kind])
}

function contains(p, exports, q) {
  if (!q) return true
  return [
    p.left,
    p.right,
    p.state,
    p.review?.note,
    p.maintenance?.source,
    p.maintenance?.relationship,
    p.signals.components,
    ...[p.left, p.right].flatMap((k) => {
      const { a, e } = exports.get(k)
      return [a.title, e.revision, e.id, e.id.replaceAll('-', ' ')]
    }),
  ]
    .join(' ')
    .toLowerCase()
    .includes(q)
}

// Counts for a selector include every other active filter, never the selector
// itself. Unmeasured pairs do not count as negative geometry findings.
export function selectPairs(pairs, exports, state) {
  const results = []
  const counts = Object.fromEntries(
    Object.entries(choices).map(([field, values]) => [
      field,
      Object.fromEntries(Object.keys(values).map((key) => [key, 0])),
    ]),
  )
  const q = state.findPair.trim().toLowerCase()
  let planCount = 0
  for (const p of pairs) {
    if (!state.includeLeads && !p.shortlist) continue
    if (!contains(p, exports, q)) continue
    const scope = scopeOf(p, exports),
      status = statusOf(p),
      relation = relationshipOf(p)
    const inScope = state.scope === 'all' || scope === state.scope
    const inStatus = state.reviewStatus === 'all' || status === state.reviewStatus
    const inRelation = state.relationship === 'all' || relation === state.relationship
    const matchesSignal = signalMatch(p.signals, state.signalFilter)
    if (p.maintenance && inScope && inStatus && inRelation && matchesSignal) planCount++
    if (state.planOnly && !p.maintenance) continue
    if (inStatus && inRelation && matchesSignal) {
      counts.scope.all++
      counts.scope[scope]++
    }
    if (!inScope) continue
    if (inRelation && matchesSignal) {
      counts.reviewStatus.all++
      counts.reviewStatus[status]++
    }
    if (!inStatus) continue
    if (matchesSignal) {
      counts.relationship.all++
      if (relation) counts.relationship[relation]++
    }
    if (!inRelation) continue
    for (const k in signals) if (signalMatch(p.signals, k)) counts.signalFilter[k]++
    if (matchesSignal) results.push(p)
  }
  return { results, counts, planCount }
}
