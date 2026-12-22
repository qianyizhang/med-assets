const $ = (s) => document.querySelector(s)
const checkedLabels = {
  same: 'Same surfaces',
  subset: 'Contained',
  partial: 'Partial match',
  different: 'Not confirmed',
  unavailable: 'Unavailable',
}
const fmt = (n) => n.toLocaleString('en')
const queueLabels = [
  ['pending', 'New or changed'],
  ['investigate', 'Needs your decision'],
  ['decided', 'Reviewed'],
  ['shortlist', 'Full shortlist'],
]
const needsReview = (p) => ['Open', 'Reopened', 'Investigate'].includes(p.state)
const pending = (p) => p.shortlist && ['Open', 'Reopened'].includes(p.state)
const investigate = (p) => p.state === 'Investigate'
const reviewed = (p) => Boolean(p.review) && !needsReview(p)
const queues = { pending, investigate, decided: reviewed }
function queueFor(pair) {
  return Object.keys(queues).find((key) => queues[key](pair)) ?? 'all'
}
let scope = 'pending',
  query = '',
  drafts = new Map()
async function request(path, signal, init = {}) {
  const response = await fetch(path, { signal, ...init })
  if (!response.ok) throw Error('Source or review changed. Refresh and check this pair again.')
  return response.json()
}
function labels(s) {
  return [
    s.bytes && 'Identical bytes',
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
  if (p.check) return checkedLabels[p.check.result]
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
function evidence(pair, xs, ui) {
  const { esc, details, size } = ui,
    g = pair.geometry,
    s = pair.signals
  const match = g && g.faces > 0
  const unique = (title, names) =>
    details(title + ' · ' + names.length, names.map((n) => '<p>' + esc(n) + '</p>').join(''))
  const facts = g
    ? '<strong class="match">' +
      (match ? fmt(g.faces) + ' matching triangles' : 'No confirmed surface match') +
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
      details(
        'Alignment & limits',
        '<p>B → A scale ×' +
          g.scale.toPrecision(6) +
          '. Translation in A coordinates ' +
          g.offset.map((n) => n.toPrecision(4)).join(', ') +
          '.</p>' +
          '<p>Static starting pose. Positive uniform scale and translation only. A match requires corresponding triangle corners within one millionth of the matched span. Reordered triangles can miss.</p>' +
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
    a.sha256 === b.sha256
      ? 0
      : pair.review?.preferred === pair.left
        ? b.bytes
        : pair.review?.preferred === pair.right
          ? a.bytes
          : Math.max(a.bytes, b.bytes)
  const cost = !total
    ? 'Identical payloads · 0 additional unique bytes to remove.'
    : xs.some(({ e }) => e.checkoutPath || (e.recovery && e.storage === 'missing'))
      ? 'A previous export already uses on-demand recovery. Removing its catalog entry would not shrink the checkout.'
      : reviewed(pair) && ['Variant', 'Alternative', 'Unrelated', 'Presentation'].includes(pair.state)
        ? 'The review keeps the current files. Check readers and recovery before changing them.'
        : 'Removing a distinct file could save up to ' +
          size(total) +
          ' before replacement costs. Recovery and reader obligations still apply.'
  return (
    '<section class="evidence-panel">' +
    facts +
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
    '<label>Keep as source<select name="preferred"><option value="">Undecided</option>' +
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
    '</select></label>' +
    '<label>Reason<textarea name="note" rows="7" required maxlength="1200" placeholder="What should we preserve or change?">' +
    esc(chosen.note) +
    '</textarea></label>' +
    '<div id="saving" role="status"></div><button class="save" ' +
    (!pair.canSave ? 'disabled' : '') +
    '>Save decision</button>' +
    '<p>' +
    (pair.canSave
      ? 'Writes the local review record only. Assets and routes stay unchanged.'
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
    form.elements.namedItem('preferred').required = ['Presentation', 'Consolidate', 'Retire'].includes(
      v.choice,
    )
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

export async function render(ui) {
  const { main, items, id, key, signal, esc, link, keys, attachCopy, loadViewer } = ui
  const all = new Map(
    items.flatMap((a) => a.exports.filter((e) => e.status).map((e) => [e.key, { a, e }])),
  )
  if ((id && !all.has(id)) || (key && !all.has(key))) {
    main.innerHTML =
      '<p class="empty">One of these exports is no longer registered. <a href="#similar">Open pending reviews →</a></p>'
    return
  }
  if (!id) {
    scope = 'pending'
    query = ''
  }
  const focus = id && !key ? id : null
  if (focus) {
    query = id
    scope = 'all'
  }
  const report = await request('/similarity.json', signal)
  if (signal.aborted) return
  const pairs = report.pairs
  const possible = pairs
  if (!id && !possible.some(pending) && possible.some(investigate)) scope = 'investigate'
  const chosen = key ? [id, key].sort() : null
  const matched = chosen && pairs.find((p) => p.left === chosen[0] && p.right === chosen[1])
  const focused = focus ? pairs.find((p) => p.left === id || p.right === id) : null
  if (
    key &&
    all.has(key) &&
    query &&
    ![id, key, matched?.state, matched?.review?.note, name(all.get(id)), name(all.get(key))]
      .join(' ')
      .toLowerCase()
      .includes(query.toLowerCase())
  )
    query = ''
  const selected = focus
    ? focused
    : chosen
      ? matched || { left: chosen[0], right: chosen[1] }
      : possible.find((p) => p.state === 'Reopened') ||
        possible.find(pending) ||
        possible.find(investigate)
  if (matched && scope in queues && !queues[scope](matched)) scope = queueFor(matched)
  if (
    selected &&
    (!all.has(selected.right) || !all.has(selected.left) || selected.left === selected.right)
  )
    throw Error('Pick two distinct registered exports')
  const pinned = selected && href(link, selected)
  main.innerHTML =
    '<div class="similar"><aside class="queue"><h2>Similar assets</h2>' +
    '<input type="search" id="findPair" aria-label="Search pairs" placeholder="Search pairs, IDs or reasons" value="' +
    esc(query) +
    '">' +
    '<select aria-label="Queue" id="scope">' +
    [
      ...queueLabels,
      ...Object.entries(checkedLabels).map(([k, v]) => [k, v]),
      ['all', 'All candidates'],
      ['open', 'All pending'],
      ['geometry', 'Geometry & bytes'],
      ['source', 'Shared input'],
      ['tasks', 'Teaching tasks'],
      ['lineage', 'Across lineages'],
    ]
      .map(
        ([v, title]) =>
          '<option value="' + v + '" ' + (scope === v ? 'selected' : '') + '>' + title + '</option>',
      )
      .join('') +
    '</select>' +
    '<button id="verifyPairs" title="Compare the triangle corners of each shortlisted pair">Check shortlist</button><p id="pairCount" role="status"></p><div id="candidates"></div></aside><section class="comparison"><div id="case"></div></section><aside id="judgment"></aside></div>'
  let limit = 45
  function list() {
    const q = query.toLowerCase().trim()
    const filters = {
      ...Object.fromEntries(Object.keys(checkedLabels).map((k) => [k, (p) => p.check?.result === k])),
      shortlist: (p) => p.shortlist,
      ...queues,
      open: needsReview,
      geometry: (p) => p.signals.bytes || p.signals.shape || p.signals.nodes,
      lineage: (p) => !p.signals.lineage,
      all: () => true,
    }
    for (const [v, label] of queueLabels) {
      $('#scope option[value="' + v + '"]').textContent =
        label + ' · ' + fmt(possible.filter(filters[v]).length)
    }
    const results = possible.filter((p) => p.check)
    const checked = results.length > 0 && possible.every((p) => !p.shortlist || p.check)
    const verify = $('#verifyPairs')
    verify.hidden = checked
    for (const o of $('#scope').options)
      if (o.value in checkedLabels) {
        o.disabled = !checked
        o.textContent =
          checkedLabels[o.value] +
          (checked ? ' · ' + results.filter((x) => x.check.result === o.value).length : '')
      }
    if (!checked && scope in checkedLabels) {
      scope = 'shortlist'
      $('#scope').value = scope
    }
    const filtered = possible.filter(
      (p) =>
        (filters[scope] ? filters[scope](p) : p.signals[scope]) &&
        (!q ||
          [p.left, p.right, p.state, p.review?.note, name(all.get(p.left)), name(all.get(p.right))]
            .join(' ')
            .toLowerCase()
            .includes(q)),
    )
    const position = filtered.findIndex((p) => href(link, p) === pinned)
    if (position >= limit) limit = position + 1
    $('#pairCount').textContent =
      fmt(filtered.length) +
      (filtered.length === 1 ? ' pair' : ' pairs') +
      ' · ' +
      fmt(report.measured) +
      ' of ' +
      fmt(report.scanned) +
      ' exports screened'
    const box = $('#candidates')
    // Different export pairs can share both asset titles.
    const titles = (p) => JSON.stringify([all.get(p.left).a.title, all.get(p.right).a.title])
    const counts = new Map()
    for (const p of filtered) {
      const label = titles(p)
      counts.set(label, (counts.get(label) ?? 0) + 1)
    }
    box.innerHTML =
      filtered
        .slice(0, limit)
        .map((p) => {
          const url = href(link, p)
          const sameAsset = all.get(p.left).a === all.get(p.right).a
          const showKeys = !sameAsset && counts.get(titles(p)) > 1
          return (
            '<a class="pair-row" href="' +
            url +
            '" ' +
            (pinned === url ? 'aria-current="true"' : '') +
            '>' +
            (sameAsset
              ? '<strong>' + esc(all.get(p.left).a.title) + '</strong>'
              : '') +
            [p.left, p.right]
              .map(
                (k) =>
                  '<span title="' +
                  esc(name(all.get(k))) +
                  '">' +
                  esc(sameAsset ? keys(all.get(k).e) : all.get(k).a.title) +
                  '</span>' +
                  (showKeys ? '<code>' + esc(keys(all.get(k).e)) + '</code>' : ''),
              )
              .join('') +
            '<small>' +
            esc(caption(p)) +
            ' · ' +
            esc(p.state) +
            '</small></a>'
          )
        })
        .join('') || '<p>No matching pairs. Use Compare on an asset to review a custom pair.</p>'
    if (filtered.length > limit) {
      box.insertAdjacentHTML('beforeend', '<button id="morePairs">Show more</button>')
      $('#morePairs').onclick = () => {
        limit += 45
        list()
      }
    }
    box.insertAdjacentHTML(
      'beforeend',
      ui.details(
        'Unavailable · ' + Object.keys(report.unavailable).length,
        Object.entries(report.unavailable)
          .map(([k, v]) => '<code>' + esc(k) + ' · ' + esc(v) + '</code>')
          .join(''),
      ) +
        ui.details(
          'Missing reviewed exports',
          report.orphaned.map((r) => '<code>' + esc(r.left) + ' · ' + esc(r.right) + '</code>').join(''),
        ),
    )
  }
  $('#verifyPairs').onclick = async (ev) => {
    const button = ev.currentTarget
    button.disabled = true
    button.textContent = 'Checking surfaces…'
    try {
      const verified = await request('/similarity.json?verify=shortlist', signal)
      if (signal.aborted) return
      const checks = new Map(verified.pairs.map((p) => [href(link, p), p.check]))
      for (const p of possible) p.check = checks.get(href(link, p))
      list()
    } catch {
      button.textContent = 'Retry checks'
      button.disabled = false
    }
  }
  $('#findPair').oninput = (ev) => {
    query = ev.target.value
    list()
  }
  $('#scope').onchange = (ev) => {
    scope = ev.target.value
    list()
    if (!$('.pair-row[aria-current]') && $('.pair-row')) location.hash = $('.pair-row').hash
  }
  list()
  const row = $('.pair-row[aria-current]')
  row?.scrollIntoView({ block: 'nearest' })
  if (!selected) {
    $('#case').innerHTML = focus
      ? '<p>No automatic candidates. Use Compare to choose two exports.</p>'
      : '<p>No pending pairs on the shortlist. Choose Reviewed or All candidates to explore other pairs.</p>'
    return
  }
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
    const form = reviewForm(value, report.options, ui)
    const receipt = done || investigate(value) ? decisionSummary(value, xs, ui) : ''
    $('#judgment').innerHTML =
      '<div class="review-state' +
      (investigate(value) ? ' owner' : '') +
      '">' +
      (investigate(value) ? 'Needs your decision' : (done ? 'Reviewed · ' : '') + esc(value.state)) +
      '</div>' +
      (saved ? '<p role="status">Saved locally. Refresh to update inspector presets.</p>' : '') +
      (receipt
        ? receipt +
          '<details' +
          (drafts.has(value.token) ? ' open' : '') +
          '><summary>' + (done ? 'Edit decision' : 'Record decision') + '</summary>' +
          form +
          '</details>'
        : form)
    connectForm(
      value,
      async () => {
        const updated = await request(caseUrl, signal)
        if (signal.aborted) return
        const prior = possible.find((p) => p.left === updated.left && p.right === updated.right)
        if (prior) Object.assign(prior, updated, { shortlist: true })
        else possible.unshift({ ...updated, shortlist: true })
        if (scope in queues || scope === 'open') {
          scope = queueFor(updated)
          $('#scope').value = scope
        }
        list()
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
  async function mode(value) {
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
      split: 'Linked cameras · Static poses',
      shared: 'Matched objects only · Original materials',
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
            { fit, side: i, mode: value, second: joined ? xs[1].e : null },
          )
          if (!local.aborted) stages[i] = stage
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
  await mode('split')
}
