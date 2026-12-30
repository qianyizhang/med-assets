import {
  choices,
  defaults,
  needsMeasurement,
  relationshipOf,
  relationships,
  scopeOf,
  selectPairs,
  statusOf,
  statuses,
} from './pair-filters.js'

const $ = (s) => document.querySelector(s)
const fmt = (n) => n.toLocaleString('en')
const count = (n, label) => fmt(n) + ' ' + label + (n === 1 ? '' : 's')
const reviewed = (p) => statusOf(p) === 'reviewed'
const investigate = (p) => statusOf(p) === 'investigate'
const drafts = new Map()
let filters = defaults()

async function request(path, signal, init = {}) {
  const response = await fetch(path, { signal, ...init })
  if (!response.ok) throw Error('Source or review changed. Refresh and check this pair again.')
  return response.json()
}
function labels(s) {
  return [
    s.bytes && 'Identical bytes',
    s.components && fmt(s.components.length) + ' shared part IDs',
    s.close && 'Similar sampled positions',
    s.shape && 'Shape signature',
    s.nodes && fmt(s.nodes) + ' shared names',
    s.views && 'View overlap ' + (s.views * 100).toFixed(1) + '%',
    s.source && 'Shared input',
    s.anatomy && 'Related anatomy',
    s.tasks && 'Similar tasks',
    s.lineage && 'Same lineage',
  ].filter(Boolean)
}
function caption(p) {
  const kind = relationshipOf(p)
  if (kind) return relationships[kind]
  if (p.maintenance && p.state !== 'Reopened' && !p.sourceProblem) return p.maintenance.relationship
  return p.signals.bytes
    ? 'Identical bytes'
    : p.signals.nodes
      ? p.signals.nodes + ' shared names'
      : labels(p.signals)[0] || 'Manual comparison'
}
function name(x) {
  return x.a.title + ' · ' + x.e.revision + ' / ' + x.e.id
}
function href(link, p) {
  return link('similar', p.left, p.right)
}
function sideEvidence(x, index, ui) {
  const { esc, details, link, size } = ui,
    { a, e } = x
  const uses = e.uses
    .map(
      (u) =>
        '<p><strong>' +
        esc(u.stage) +
        '</strong> · ' +
        esc(u.title) +
        '</p><code>' +
        esc(u.owner) +
        '</code>',
    )
    .join('')
  return (
    '<div class="source"><b>' +
    (index ? 'B' : 'A') +
    ' · <a href="' +
    link('inspect', a.id, e.key) +
    '">' +
    esc(a.title) +
    '</a></b><code>' +
    esc(e.key) +
    '</code>' +
    '<p>' +
    esc(e.status) +
    ' · ' +
    size(e.bytes) +
    ' · ' +
    esc(e.storage) +
    (e.checkoutPath ? ' · Recovery cache' : '') +
    (e.selected ? ' · Teaching selection' : '') +
    (e.listed ? ' · Delivery indexed' : '') +
    '</p>' +
    '<p>' +
    esc(e.provenance.subject || 'Source subject unknown') +
    ' · ' +
    esc(e.frame?.convention || 'Frame unknown') +
    '</p>' +
    (e.reviews.map((r) => '<p>' + esc(r.task) + '</p><code>' + esc(r.owner) + '</code>').join('') ||
      '<p>No indexed teaching assessment</p>') +
    details('Consumers · ' + e.uses.length, uses || '<p>None indexed</p>') +
    details(
      'Source & file',
      '<code>' +
        esc(e.provenance.source) +
        '</code><code>' +
        esc(e.path) +
        '</code><code>' +
        esc(e.sha256) +
        '</code>',
    ) +
    '</div>'
  )
}
function maintenanceEvidence(pair, { esc, details }) {
  const plan = pair.maintenance
  if (!plan) return ''
  const missing = plan.missing
    .map((path) => '<p class="warning">Missing ' + esc(path) + '</p>')
    .join('')
  const command = plan.projection
    ? '<code>uv run python tools/rebuild_shared_parts.py --group ' +
      esc(plan.projection.name) +
      '</code>'
    : ''
  const proof = plan.sourceProof
  const pin = proof
    ? (proof.donor ? '<p>Donor export</p><code>' + esc(proof.donor) + '</code>' : '') +
      (proof.parts ? '<p>' + proof.parts.map(esc).join(' · ') + '</p>' : '') +
      (proof.motion ? '<p>Check frames 1–121 with the motion recipe</p>' : '') +
      (proof.fitted ? '<p>Index order must match the donor. Check placement in the saved case.</p>' : '') +
      '<p>Shared input SHA-256</p><code>' + esc(proof.sha256) + '</code>'
    : ''
  return (
    '<section class="plan"><h3>Source &amp; maintenance</h3><strong>' +
    esc(plan.source) +
    '</strong>' +
    (pair.sourceProblem ? '<p class="warning">' + esc(pair.sourceProblem) + '</p>' : '') +
    missing +
    (pair.state === 'Reopened'
      ? '<p class="warning">Evidence changed. Recheck before relying on the previous result.</p>'
      : '') +
    '<p>' +
    esc(plan.verification) +
    '</p>' +
    details(
      'Recipes and evidence · ' + plan.inputs.length,
      command + pin + plan.inputs.map((path) => '<code>' + esc(path) + '</code>').join(''),
    ) +
    '</section>'
  )
}

function differenceDetails(g, esc, details, ready) {
  if (!g?.differences?.length) return ''
  return details(
    'Component differences · ' + g.differences.length,
    g.differences
      .map(
        (d, i) =>
          '<p><b>' +
          esc(d.kind) +
          '</b> · ' +
          esc(d.a === d.b ? d.a : d.a + ' ↔ ' + d.b) +
          (d.triangles ? ' · ' + d.triangles.map(fmt).join(' vs ') + ' triangles' : '') +
          (d.changedFaces
            ? ' · ' + fmt(d.changedFaces) + ' changed, ' + fmt(d.reversedFaces) + ' reversed'
            : '') +
          (ready && d.viewSpan
            ? ' <button type="button" data-inspect="' +
              i +
              '" aria-label="Inspect ' +
              esc(d.a) +
              '">Inspect part</button>'
            : '') +
          '</p>',
      )
      .join(''),
  )
}

function evidence(pair, xs, ui) {
  const { esc, details, size } = ui,
    g = pair.geometry,
    s = pair.signals
  const match = g && g.faces > 0
  const unique = (title, names) =>
    details(title + ' · ' + names.length, names.map((n) => '<p>' + esc(n) + '</p>').join(''))
  const facts = g
    ? '<p class="relationship">' +
      (pair.maintenance?.sourceProof && g.relationship === 'Unconfirmed'
        ? pair.sourceProblem || pair.maintenance.missing.length || pair.state === 'Reopened'
          ? 'Source needs review · Geometry unconfirmed'
          : 'Shared source · Geometry unconfirmed'
        : esc(g.relationship)) +
      ' · ' +
      esc(pair.fileRelation) +
      '</p>' +
      '<strong class="match">' +
      (match
        ? fmt(g.faces) + ' matching triangles'
        : g.nearError != null
          ? (100 * g.nearError).toFixed(3) + '% maximum separation'
          : 'No confirmed surface match') +
      '</strong>' +
      '<p>' +
      fmt(g.shared.length) +
      ' matched objects · ' +
      fmt(g.onlyA.length) +
      ' unmatched in A · ' +
      fmt(g.onlyB.length) +
      ' unmatched in B</p>' +
      (match
        ? '<p>Matched ' +
          ((100 * g.faces) / g.totalA).toFixed(1) +
          '% of A and ' +
          ((100 * g.faces) / g.totalB).toFixed(1) +
          '% of B.</p>'
        : '') +
      (g.boundary ? '<p>Native boundary · ' + fmt(g.boundary[0]) + ' same winding · ' + fmt(g.boundary[1]) + ' opposite winding</p>' : '') +
      differenceDetails(
        g,
        esc,
        details,
        xs.every((x) => x.e.url),
      ) +
      details(
        'Alignment & limits',
        '<p>B → A scale ×' +
          g.scale.toPrecision(6) +
          '. Translation in A coordinates ' +
          g.offset.map((n) => n.toPrecision(4)).join(', ') +
          '.</p>' +
          '<p>Static starting pose. Positive uniform scale and translation only. A match requires corresponding triangle corners within one millionth of the matched span. Face order may change. Winding and multiplicity must agree. The near-duplicate screen uses maximum corner separation below 0.2% of fitted span for equal-sized single surfaces.</p>' +
          '<p>Visual alignment does not establish registration, material or motion equivalence.</p>',
      ) +
      unique(
        'Shared objects',
        g.shared.map(([a, b]) => (a === b ? a : a + ' ↔ ' + b)),
      ) +
      unique('A unmatched', g.onlyA) +
      unique('B unmatched', g.onlyB)
    : '<p>Geometry unavailable · ' + esc(pair.unavailable) + '</p>'
  const terms = [
    ['Shared part IDs', s.components],
    ['Anatomy', s.anatomy],
    ['Task terms', s.tasks],
    ['Input hashes', s.source],
  ]
  const signals =
    labels(s)
      .map((v) => '<span class="signal">' + esc(v) + '</span>')
      .join('') || 'Manual review'
  const [a, b] = xs.map((x) => x.e)
  const total =
    pair.fileRelation === 'Duplicate file'
      ? a.bytes
      : pair.fileRelation === 'Shared file'
        ? 0
        : pair.review?.preferred === pair.left
          ? b.bytes
          : pair.review?.preferred === pair.right
            ? a.bytes
            : Math.max(a.bytes, b.bytes)
  const cost = !total
    ? 'One shared file · no redundant storage.'
    : pair.fileRelation === 'Duplicate file'
      ? 'Identical bytes at different paths. Check active readers and restore obligations before sharing one path.'
      : xs.some(({ e }) => e.checkoutPath || (e.recovery && e.storage === 'missing'))
        ? 'A previous export already uses on-demand recovery. Removing its catalog entry would not shrink the checkout.'
        : reviewed(pair) &&
            [
              'Variant',
              'Alternative',
              'Unrelated',
              'Presentation',
              'Derivative',
              'Share components',
            ].includes(pair.state)
          ? 'The review keeps the current files. Check readers and recovery before changing them.'
          : 'Removing a distinct file could save up to ' +
            size(total) +
            ' before replacement costs. Recovery and reader obligations still apply.'
  return (
    '<section class="evidence-panel">' +
    facts +
    (pair.strategy ? '<p class="strategy">' + esc(pair.strategy) + '</p>' : '') +
    maintenanceEvidence(pair, ui) +
    '<h3>Why this pair</h3><div class="signals">' +
    signals +
    '</div>' +
    details(
      'Screening details',
      terms
        .map(([k, v]) => (v ? '<p>' + k + '</p><code>' + esc(v.join(', ')) + '</code>' : ''))
        .join('') +
        '<p>View overlap compares occupied cells in three orthogonal vertex projections. Labels and projections are leads only.</p>',
    ) +
    '<h3>Impact</h3><p>' +
    cost +
    '</p>' +
    xs.map((x, i) => sideEvidence(x, i, ui)).join('') +
    '</section>'
  )
}

function decisionSummary(pair, xs, { esc, link }) {
  const [source, other] = pair.review.preferred === pair.right ? [xs[1], xs[0]] : xs
  const preset =
    pair.state === 'Presentation' && source.e.presentations?.find((p) => p.export === other.e.key)
  const status = xs.every((x) => x.e.selected && x.e.status === 'maintained')
    ? 'Both exports remain maintained teaching selections.'
    : xs[0].e.status === xs[1].e.status
      ? xs[0].e.status === 'draft'
        ? 'Both exports are development drafts.'
        : 'Both exports are ' + esc(xs[0].e.status) + '.'
      : 'Export A is ' + esc(xs[0].e.status) + '. Export B is ' + esc(xs[1].e.status) + '.'
  const action = preset
    ? '<a class="similar-link" href="' +
      link('inspect', source.a.id, source.e.key) +
      '/' +
      encodeURIComponent(other.e.key) +
      '">Open ' +
      esc(preset.label) +
      ' preset on ' +
      (source === xs[0] ? 'A' : 'B') +
      ' →</a>'
    : ''
  return (
    '<section class="decision-summary"><p>' +
    status +
    '</p>' +
    action +
    (investigate(pair) ? '<h3>Decision needed</h3><p>' : '<h3>Reason</h3><p>') +
    esc(pair.review.note) +
    '</p></section>'
  )
}

function reviewForm(pair, options, ui) {
  const { esc } = ui,
    prior = pair.review
  const stored = drafts.get(pair.token)
  const chosen = stored || (pair.state === 'Reopened' ? {} : prior) || {}
  return (
    '<form id="decision"><h3>Decision</h3>' +
    (pair.state === 'Reopened'
      ? '<p class="warning">Evidence changed. Previous decision · ' +
        esc(prior.choice) +
        '<br>' +
        esc(prior.note) +
        '</p>'
      : '') +
    '<label>Disposition<select name="choice" required><option value="">Choose…</option>' +
    options
      .map((v) => '<option ' + (v === chosen.choice ? 'selected' : '') + '>' + esc(v) + '</option>')
      .join('') +
    '</select></label>' +
    (pair.maintenance?.sourceProof
      ? ''
      : '<label>Keep as source<select name="preferred"><option value="">Undecided</option>' +
        [pair.left, pair.right]
          .map(
            (k, i) =>
              '<option value="' +
              esc(k) +
              '" ' +
              (k === chosen.preferred ? 'selected' : '') +
              '>Export ' +
              (i ? 'B' : 'A') +
              '</option>',
          )
          .join('') +
        '</select></label>') +
    '<label>Reason<textarea name="note" rows="7" required maxlength="1200" placeholder="What should we preserve or change?">' +
    esc(chosen.note) +
    '</textarea></label>' +
    '<div id="saving" role="status"></div><button class="save" ' +
    (!pair.canSave ? 'disabled' : '') +
    '>Save decision</button>' +
    '<p>' +
    (pair.canSave
      ? 'Writes the local review record only. Assets and routes stay unchanged.'
      : pair.sourceProblem || pair.maintenance?.missing.length
        ? 'Restore the source evidence and refresh before saving.'
        : 'Both files must be available and verified to save.') +
    '</p></form>'
  )
}

function connectForm(pair, display, ui) {
  const form = $('#decision'),
    save = form.querySelector('button'),
    status = $('#saving')
  const values = () => Object.fromEntries(new FormData(form))
  function validate() {
    const v = values()
    const target = form.elements.namedItem('preferred')
    if (target)
      target.required = ['Presentation', 'Consolidate', 'Derivative', 'Retire'].includes(v.choice)
    form.elements.namedItem('note').setCustomValidity(v.note.trim() ? '' : 'Explain the decision.')
  }
  validate()
  form.oninput = () => {
    drafts.set(pair.token, values())
    validate()
    status.textContent = 'Unsaved'
  }
  form.onsubmit = async (ev) => {
    ev.preventDefault()
    const body = { ...values(), token: pair.token, left: pair.left, right: pair.right }
    if (!body.preferred) delete body.preferred
    save.disabled = true
    for (const el of form.elements) el.disabled = true
    status.textContent = 'Checking current files…'
    try {
      const saved = await request('/similarity/decision', ui.signal, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-AssetKit-Action': 'review' },
        body: JSON.stringify(body),
      })
      drafts.delete(pair.token)
      await display(saved)
    } catch {
      for (const el of form.elements) el.disabled = false
      status.textContent = 'Save unconfirmed. Refresh and check the decision before retrying.'
    }
  }
}

function filterBar() {
  const select = (id, label) =>
    '<label for="' +
    id +
    '">' +
    label +
    '</label><select id="' +
    id +
    '">' +
    Object.entries(choices[id])
      .map(([key, title]) => '<option value="' + key + '">' + title + '</option>')
      .join('') +
    '</select>'
  return (
    '<div class="filter-title"><h2>Similar assets</h2><button type="button" id="resetFilters">Reset filters</button></div>' +
    '<search class="pair-filters" aria-label="Filter comparisons">' +
    '<label for="findPair">Search pairs</label><input type="search" id="findPair" placeholder="Name, ID or reason">' +
    select('scope', 'Scope') +
    select('reviewStatus', 'Review status') +
    select('relationship', 'Relationship') +
    '<label class="toggle" for="planOnly"><input type="checkbox" id="planOnly">Maintenance plan only <span id="planTotal"></span></label>' +
    '<details id="discovery"><summary>Discovery filters</summary>' +
    '<label class="toggle" for="includeLeads"><input type="checkbox" id="includeLeads">Include weaker leads</label>' +
    '<p>Geometry checks cover shortlisted pairs only.</p>' +
    select('signalFilter', 'Discovery signal') +
    '</details></search>' +
    '<div id="pairCount" role="status" aria-atomic="true"></div><div id="candidates"></div>'
  )
}

function renderRows(rows, selected, limit, ui, all) {
  const { esc, link, keys } = ui
  const titles = (p) => JSON.stringify([all.get(p.left).a.title, all.get(p.right).a.title])
  const titleCount = new Map()
  for (const p of rows) titleCount.set(titles(p), (titleCount.get(titles(p)) || 0) + 1)
  const entry = (p, grouped = false) => {
    const a = all.get(p.left),
      b = all.get(p.right)
    const same = a.a === b.a
    const showKeys = !same && titleCount.get(titles(p)) > 1
    const sharedLabel =
      grouped && a.e.id === b.e.id
        ? a.e.parts.length === 1
          ? a.e.parts[0].label
          : a.e.id.replaceAll('-', ' ')
        : ''
    return (
      '<a class="pair-row" href="' +
      href(link, p) +
      '" ' +
      (p === selected ? 'aria-current="true"' : '') +
      '>' +
      (same ? '<strong>' + esc(sharedLabel || a.a.title) + '</strong>' : '') +
      (sharedLabel
        ? ''
        : [p.left, p.right]
            .map((k) => {
              const x = all.get(k)
              return (
                '<span title="' +
                esc(name(x)) +
                '">' +
                esc(same ? keys(x.e) : x.a.title) +
                '</span>' +
                (showKeys ? '<code>' + esc(keys(x.e)) + '</code>' : '')
              )
            })
            .join('')) +
      '<small>' +
      esc(caption(p)) +
      ' · ' +
      esc(reviewed(p) ? p.state : statuses[statusOf(p)]) +
      '</small></a>'
    )
  }
  // Keep repeated draft comparisons together by their two revision IDs.
  const page = rows.slice(0, limit)
  if (filters.scope !== 'draft') return page.map((p) => entry(p)).join('')
  const groups = new Map()
  for (const p of page) {
    const a = all.get(p.left),
      b = all.get(p.right)
    const key = JSON.stringify([a.a.id, a.e.revision, b.a.id, b.e.revision])
    if (!groups.has(key)) groups.set(key, [])
    groups.get(key).push(p)
  }
  return [...groups.values()]
    .map((group) => {
      const a = all.get(group[0].left),
        b = all.get(group[0].right)
      const grouped = group.length > 1 && a.a === b.a && a.e.revision !== b.e.revision
      const heading = grouped
        ? '<h3 class="revision-group">' +
          esc(a.a.title) +
          '<br>' +
          esc(a.e.revision) +
          ' ↔ ' +
          esc(b.e.revision) +
          ' · ' +
          group.length +
          '</h3>'
        : ''
      return heading + group.map((p) => entry(p, grouped)).join('')
    })
    .join('')
}

export async function render(ui) {
  const { main, items, key, signal, esc, link } = ui
  const plan = ui.id === 'maintenance' && !key
  const id = plan ? '' : ui.id
  const all = new Map(
    items.flatMap((a) => a.exports.filter((e) => e.status).map((e) => [e.key, { a, e }])),
  )
  if ((id && !all.has(id)) || (key && !all.has(key)) || (id && id === key)) {
    main.innerHTML =
      '<p class="empty">One of these exports is no longer registered or the pair is invalid. <a href="#similar">Open maintained pairs →</a></p>'
    return
  }
  const report = await request('/similarity.json', signal)
  if (signal.aborted) return
  const pairs = report.pairs
  let selected = null
  if (!id) filters = { ...defaults(), planOnly: plan }
  else if (!key) filters = { ...defaults(), scope: 'all', findPair: id, includeLeads: true }
  else {
    const [left, right] = [id, key].sort()
    selected = pairs.find((p) => p.left === left && p.right === right)
    if (!selected || !selectPairs([selected], all, filters).results.length) {
      filters = {
        ...defaults(),
        scope: scopeOf({ left, right }, all),
        includeLeads: !selected?.shortlist,
      }
    }
    // An explicit Compare link can name a pair outside automatic discovery.
    selected ??= { left, right }
  }
  main.innerHTML =
    '<div class="similar"><aside class="queue" aria-label="Similar assets">' +
    filterBar() +
    '</aside><section class="comparison"><div id="case"></div></section><aside id="judgment"></aside></div>'
  let active,
    detailController,
    searchTimer,
    checking = false,
    checkFailed = false,
    limit = 45
  const box = $('#candidates')
  const total = $('#pairCount')
  const direct = selected && !pairs.includes(selected) ? selected : null
  const measured = () => pairs.every((p) => !p.shortlist || p.check)
  signal.addEventListener(
    'abort',
    () => {
      clearTimeout(searchTimer)
      detailController?.abort()
    },
    { once: true },
  )

  function syncControls() {
    for (const field in filters) {
      const control = $('#' + field)
      if (control.type === 'checkbox') control.checked = filters[field]
      else control.value = filters[field]
    }
    $('#discovery').open = filters.includeLeads || filters.signalFilter !== 'all'
  }
  function saved(pair) {
    if (signal.aborted) return
    ui.saved()
    if (!pairs.includes(selected)) pairs.unshift(selected)
    Object.assign(selected, pair, { shortlist: true })
    // Keep the just-saved decision visible even when its review status changes.
    if (filters.reviewStatus !== 'all') filters.reviewStatus = statusOf(selected)
    if (!selectPairs([selected], all, filters).results.length) filters.findPair = ''
    syncControls()
    list()
  }
  function show(p, empty = '', typing = false) {
    if (p && active === p) return
    active = p
    detailController?.abort()
    $('#case').replaceChildren()
    $('#judgment').replaceChildren()
    $('.comparison').scrollTop = $('#judgment').scrollTop = 0
    if (!p) {
      $('#case').innerHTML = '<p class="empty">' + esc(empty) + '</p>'
      return
    }
    detailController = new AbortController()
    const local = detailController.signal
    $('#case').innerHTML = '<p class="empty">Opening comparison…</p>'
    const load = () =>
      showPair({ ...ui, signal: local }, p, all, report.options, saved).catch((error) => {
        if (!local.aborted) $('#case').innerHTML = '<p class="empty">' + esc(error.message) + '</p>'
      })
    if (typing) {
      const timer = setTimeout(load, 160)
      local.addEventListener('abort', () => clearTimeout(timer), { once: true })
    } else load()
  }

  async function check() {
    if (checking) return
    checking = true
    try {
      const response = await request('/similarity.json?verify=shortlist', signal)
      if (signal.aborted) return
      const checks = new Map(response.pairs.filter((p) => p.check).map((p) => [href(link, p), p]))
      for (const p of pairs) {
        const current = checks.get(href(link, p))
        if (current && p.token === current.token) p.check = current.check
      }
      checkFailed = !measured()
    } catch {
      checkFailed = true
    } finally {
      checking = false
      if (!signal.aborted) list()
    }
  }

  function list(typing = false) {
    if (signal.aborted) return
    clearTimeout(searchTimer)
    const checked = measured()
    if (!checked && needsMeasurement(filters.relationship)) {
      box.replaceChildren()
      total.textContent = checkFailed ? 'Geometry check failed.' : 'Checking shortlisted surfaces…'
      show(
        null,
        checkFailed
          ? 'Could not verify the shortlist. Retry or change the relationship.'
          : 'Checking shortlisted surfaces…',
      )
      if (checkFailed) {
        box.innerHTML = '<button type="button" id="retryCheck">Retry check</button>'
        $('#retryCheck').onclick = () => {
          checkFailed = false
          $('#relationship').focus()
          list()
        }
      } else if (!checking) check()
      return
    }
    const { results, counts, planCount } = selectPairs(pairs, all, filters)
    for (const field in choices) {
      for (const option of $('#' + field).options) {
        const unknown = field === 'relationship' && needsMeasurement(option.value) && !checked
        const suffix =
          unknown || (option.value === 'all' && field !== 'scope')
            ? ''
            : ' · ' + fmt(counts[field][option.value])
        option.textContent = choices[field][option.value] + suffix
      }
    }
    $('#planTotal').textContent = fmt(planCount)
    $('#discovery summary').textContent =
      'Discovery filters' + (filters.includeLeads || filters.signalFilter !== 'all' ? ' · On' : '')
    const exports = new Set(results.flatMap((p) => [p.left, p.right]))
    const assets = new Set([...exports].map((k) => all.get(k).a.id))
    const unreviewed = results.filter((p) => !reviewed(p)).length
    const sourceOnly = results.filter((p) => p.maintenance?.sourceProof).length
    const leads = results.filter((p) => !p.shortlist).length
    const summary = filters.planOnly
      ? count(results.length - sourceOnly, 'geometry pair') +
        ' · ' +
        sourceOnly +
        ' shared source only'
      : leads
        ? count(results.length - leads, 'shortlisted pair') + ' · ' + count(leads, 'weaker lead')
        : count(results.length - unreviewed, 'reviewed pair') + ' · ' + fmt(unreviewed) + ' pending'
    const resultCount =
      '<strong>' +
      count(results.length, 'pair') +
      ' · ' +
      count(exports.size, 'export') +
      ' · ' +
      count(assets.size, 'asset') +
      '</strong><span>' +
      summary +
      '</span>'
    // Change the visible rows immediately. Debounce only the live count and
    // model request so a quick selection can never open the previous search.
    if (typing)
      searchTimer = setTimeout(() => {
        total.innerHTML = resultCount
      }, 160)
    else total.innerHTML = resultCount
    if (!results.includes(selected) && !(direct && selected === direct)) {
      selected = results.find((p) => !reviewed(p)) ?? results[0] ?? null
    }
    const pos = results.indexOf(selected)
    if (pos >= limit) limit = pos + 1
    box.innerHTML = renderRows(results, selected, limit, ui, all)
    if (results.length > limit) {
      box.insertAdjacentHTML('beforeend', '<button type="button" id="morePairs">Show more</button>')
      $('#morePairs').onclick = () => {
        const next = limit
        limit += 45
        list()
        box.querySelectorAll('.pair-row')[next]?.focus()
      }
    }
    const unavailable = Object.entries(report.unavailable).filter(([k]) => exports.has(k))
    box.insertAdjacentHTML(
      'beforeend',
      ui.details(
        'Unavailable · ' + unavailable.length,
        unavailable.map(([k, v]) => '<code>' + esc(k) + ' · ' + esc(v) + '</code>').join(''),
      ) +
        ui.details(
          'Missing reviewed exports',
          report.orphaned
            .map((r) => '<code>' + esc(r.left) + ' · ' + esc(r.right) + '</code>')
            .join(''),
        ),
    )
    const message = filters.findPair
      ? 'No pairs match this search and the selected filters.'
      : filters.reviewStatus === 'open'
        ? 'No unreviewed pairs match these filters.'
        : filters.reviewStatus === 'reopened'
          ? 'No reviewed pairs have reopened in this selection.'
          : filters.reviewStatus === 'investigate'
            ? 'No pairs need a decision in this selection.'
            : 'No pairs match these filters.'
    if (!selected) {
      box.insertAdjacentHTML(
        'afterbegin',
        '<p class="no-results">Try another filter or reset to Maintained.</p>',
      )
    }
    show(selected, message, typing)
  }

  function changed(typing = false) {
    checkFailed = false
    limit = 45
    if (selected === direct) selected = null
    // Implicit results follow the filters. Only an explicit row selection
    // pins an export pair in the URL.
    const route = filters.planOnly ? '#similar/maintenance' : '#similar'
    if (location.hash !== route) history.replaceState(null, '', route)
    box.scrollTop = 0
    list(typing)
  }
  syncControls()
  for (const field of Object.keys(choices)) {
    $('#' + field).onchange = (event) => {
      filters[field] = event.target.value
      changed()
    }
  }
  for (const field of ['planOnly', 'includeLeads']) {
    $('#' + field).onchange = (event) => {
      filters[field] = event.target.checked
      if (filters[field]) {
        const other = field === 'planOnly' ? 'includeLeads' : 'planOnly'
        filters[other] = false
        $('#' + other).checked = false
      }
      changed()
    }
  }
  $('#findPair').oninput = (event) => {
    filters.findPair = event.target.value
    changed(true)
  }
  $('#resetFilters').onclick = () => {
    filters = defaults()
    syncControls()
    changed()
  }
  list()
  if (id && key) box.querySelector('.pair-row[aria-current]')?.scrollIntoView({ block: 'nearest' })
}

async function showPair(ui, selected, all, options, onSaved) {
  const { main, signal, esc, link, keys, attachCopy, loadViewer } = ui
  const xs = [all.get(selected.left), all.get(selected.right)]
  const caseUrl =
    '/similarity.json?' + new URLSearchParams({ left: selected.left, right: selected.right })
  const pair = await request(caseUrl, signal)
  if (signal.aborted) return
  const fit = pair.geometry
  const ready = fit && xs.every((x) => x.e.url)
  const modes = [
    ['split', 'Side by side'],
    ['overlay', 'Overlay'],
    ['difference', 'Difference'],
  ]
  if (fit?.faces) modes.push(['shared', 'Shared only'])
  const planParts =
    pair.maintenance?.projection?.space === 'native-world' &&
    reviewed(pair) &&
    !pair.sourceProblem &&
    !pair.maintenance.missing.length
      ? pair.maintenance.projection.parts
      : []
  // Source evidence can cover both eye scenes. Only frame the parts available
  // in both default scenes, without adding any to the measured matches.
  const sourceParts =
    pair.maintenance?.sourceProof && fit?.relationship === 'Unconfirmed'
      ? fit.differences.filter((d) => planParts.includes(d.a) || planParts.includes(d.b))
      : []
  if (sourceParts.length) modes.push(['source', 'Source parts'])
  $('#case').innerHTML =
    '<div class="pair-head">' +
    xs
      .map(
        ({ a, e }, i) =>
          '<div><b class="side-' +
          i +
          '">' +
          (i ? 'B' : 'A') +
          '</b><a href="' +
          link('inspect', a.id, e.key) +
          '">' +
          esc(a.title) +
          '</a><small>' +
          esc(keys(e)) +
          '</small></div>',
      )
      .join('') +
    '</div>' +
    (ready
      ? '<div class="pair-modes">' +
        modes.map(([v, t]) => '<button data-mode="' + v + '">' + t + '</button>').join('') +
        '<button id="resetPair">Reset</button></div><div id="models"></div><div id="fitNote"></div>'
      : '<p>Preview unavailable. Inspect file status and prior evidence on each export.</p>') +
    '<div id="pairEvidence">' +
    evidence(pair, xs, ui) +
    '</div>'
  main
    .querySelectorAll('.pair-head small')
    .forEach((s, i) => attachCopy(s, 'Copy ID ' + (i ? 'B' : 'A'), xs[i].e.key))
  function present(value, saved = false) {
    const done = reviewed(value)
    const form = reviewForm(value, value.options ?? options, ui)
    const receipt = done || investigate(value) ? decisionSummary(value, xs, ui) : ''
    $('#judgment').innerHTML =
      '<div class="review-state' +
      (investigate(value) ? ' owner' : '') +
      '">' +
      (done ? 'Reviewed · ' + esc(value.state) : statuses[statusOf(value)]) +
      '</div>' +
      (saved ? '<p role="status">Saved locally. Refresh to update inspector presets.</p>' : '') +
      (receipt
        ? receipt +
          '<details' +
          (drafts.has(value.token) ? ' open' : '') +
          '><summary>' +
          (done ? 'Edit decision' : 'Record decision') +
          '</summary>' +
          form +
          '</details>'
        : form)
    connectForm(
      value,
      async () => {
        const updated = await request(caseUrl, signal)
        if (signal.aborted) return
        onSaved(updated)
        present(updated, true)
      },
      ui,
    )
  }
  present(pair)
  if (!ready) return
  let controller,
    stages = []
  signal.addEventListener('abort', () => controller?.abort(), { once: true })
  $('#resetPair').onclick = () => stages.forEach((s) => s?.reset())
  async function mode(value, component = null) {
    controller?.abort()
    controller = new AbortController()
    const local = controller.signal
    stages = []
    const joined = ['difference', 'overlay'].includes(value)
    main
      .querySelectorAll('[data-mode]')
      .forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.mode === value)))
    const panel = $('#models')
    panel.replaceChildren()
    const note = {
      component: component && component.kind + ' · ' + component.a + ' ↔ ' + component.b,
      split: 'Linked cameras · Static poses',
      shared: 'Matched objects only · Original materials',
      source: 'Source parts in default scene · ' + sourceParts.length + ' of ' + planParts.length,
      overlay: 'A in teal · B in orange',
      difference: 'A unmatched in teal · B unmatched in orange · Shared geometry in gray',
    }
    $('#fitNote').textContent =
      note[value] +
      ' · ' +
      (fit.faces ? 'Fitted' : 'Bounds only, unverified') +
      ' B → A ×' +
      fit.scale.toPrecision(5)
    try {
      const api = await loadViewer()
      if (local.aborted) return
      await Promise.all(
        xs.slice(0, joined ? 1 : 2).map(async ({ e }, i) => {
          const host = document.createElement('div')
          host.className = 'viewport'
          panel.append(host)
          const stage = await api.stage(
            e,
            host,
            local,
            (cam, target) => stages[1 - i]?.sync(cam, target),
            {
              fit:
                value === 'source'
                  ? { ...fit, viewCenter: fit.center, viewSpan: fit.span }
                  : component
                    ? { ...fit, viewCenter: component.viewCenter, viewSpan: component.viewSpan }
                    : fit,
              side: i,
              mode: value,
              second: joined ? xs[1].e : null,
            },
          )
          if (local.aborted) return
          const selection = value === 'source' ? sourceParts : component ? [component] : []
          if (selection.length && !stage.present(selection.map((d) => (i ? d.b : d.a)))) {
            throw Error('Selected component is unavailable. Refresh the library.')
          }
          stages[i] = stage
        }),
      )
    } catch (error) {
      if (!local.aborted) {
        controller.abort()
        panel.textContent = error.message
      }
    }
  }
  main.querySelectorAll('[data-mode]').forEach((b) => (b.onclick = () => mode(b.dataset.mode)))
  main.querySelectorAll('[data-inspect]').forEach((button) => {
    button.onclick = async () => {
      await mode('component', fit.differences[Number(button.dataset.inspect)])
      if (!signal.aborted) {
        $('#models canvas')?.focus({ preventScroll: true })
        $('.comparison').scrollTop = 0
      }
    }
  })
  await mode(sourceParts.length ? 'source' : planParts.length && fit.faces ? 'shared' : 'split')
}
