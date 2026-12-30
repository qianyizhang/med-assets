// One filtered export set drives all four representations of the inventory.
import {
  applyFilter,
  assetLink,
  declared,
  fileResults,
  galleryRoles,
  kinds,
  lifecycle,
  local,
  products,
  quantity,
  revisionsOf,
  roles,
  select,
  stageName,
  summarize,
  useMatches,
  views,
} from './catalog.js'
import {
  $,
  $$,
  esc,
  link,
  option,
  keys,
  label,
  attachCopy,
  details,
  num,
  go,
  searchBox,
  chooser,
  table,
  unique,
  labels,
} from './widgets.js'
const storage = {
  verified: 'Verified locally',
  cache: 'Recovery cache',
  missing: 'Unavailable locally',
  recovery: 'Recovery declared',
}
const reviews = {
  selected: 'Teaching register',
  passed: 'At target',
  exempt: 'Accepted exemption',
  open: 'Assessment open',
  teaching: 'Teaching assessment',
  ultrasound: 'Workbench review',
  none: 'No recorded assessment',
}
const scopes = {
  extra: 'Additional maintained',
  default: 'Default revision',
  provisional: 'Direct drafts in Guides',
  support: 'Supporting drafts in Guides',
  archive: 'Archive match',
  unlinked: 'No product linked',
  unknown: 'No indexed use',
}
const scroll = new Map()
const allProducts = Object.fromEntries(Object.entries(products).map(([id, p]) => [id, p.title]))

export function browse({ main, data, byKey, items, tile, observe }, params) {
  const filters = { state: 'maintained', ...Object.fromEntries(params) }
  const extras = ['format', 'stage', 'review', 'storage', 'scope', 'region', 'lineage', 'gallery']
  const regions = Object.fromEntries(data.regions.map((r) => [r.id, r.title]))
  regions.filling = 'Fetal heart · filling control'
  const formats = unique([
    ...items.flatMap((a) => a.exports.map((e) => e.format)),
    ...data.unregistered.map((v) => v.path.split('.').pop().toLowerCase()),
  ]).sort()
  const groups = unique(items.flatMap((a) => a.anatomy)).sort()
  if (filters.view === 'assets') delete filters.view
  const fields = {
    view: views,
    kind: kinds,
    lineage: lifecycle,
    gallery: galleryRoles,
    stage: roles,
    product: allProducts,
    storage,
    scope: scopes,
    review: reviews,
    region: regions,
    format: labels(formats),
    anatomy: labels(groups),
  }
  for (const key of Object.keys(filters)) {
    if (key === 'state') {
      if (filters.state !== 'all' && !Object.hasOwn(lifecycle, filters.state))
        filters.state = 'maintained'
    } else if (key !== 'q' && !Object.hasOwn(fields[key] || {}, filters[key])) delete filters[key]
  }
  const activeExtra = () => extras.filter((k) => filters[k]).length
  const moreOpen = Boolean(activeExtra()) && main.clientWidth >= 730
  const stateSelect =
    '<label class="field"><span>Revision status</span><select id="state">' +
    Object.entries({ ...lifecycle, all: 'All statuses' })
      .map(([v, text]) => option(v, text, filters.state))
      .join('') +
    '</select></label>'
  main.innerHTML =
    '<div class="library"><aside aria-label="Anatomy"><h3>Anatomy</h3><div id="domains"></div><select class="compact-nav" id="anatomy" aria-label="Anatomy"></select></aside><section class="browse">' +
    '<div class="heading"><h1>Inventory</h1><div class="switch" id="view" role="group" aria-label="Group results by">' +
    Object.entries(views)
      .map(([id, name]) => '<button data-view="' + id + '">' + name + '</button>')
      .join('') +
    '</div><span id="results" role="status"></span></div>' +
    '<div class="facet-bar">' +
    searchBox('search', 'Search names, parts, paths or IDs', filters.q) +
    stateSelect +
    chooser('product', 'Product', allProducts, filters.product, 'All products') +
    chooser('kind', 'Kind', kinds, filters.kind, 'All kinds') +
    '<button id="more" aria-controls="extra" aria-expanded="' +
    moreOpen +
    '">Filters</button><button id="reset">Reset</button></div>' +
    '<div id="extra" ' +
    (moreOpen ? '' : 'hidden') +
    '>' +
    chooser('lineage', 'Asset status', lifecycle, filters.lineage, 'All assets') +
    chooser('stage', 'Dependency', roles, filters.stage, 'All roles') +
    chooser('region', 'Guides region', regions, filters.region, 'All regions') +
    chooser('gallery', 'Gallery role', galleryRoles, filters.gallery, 'All roles') +
    chooser('review', 'Assessment', reviews, filters.review) +
    chooser('storage', 'Availability', storage, filters.storage) +
    chooser('format', 'Format', labels(formats), filters.format) +
    chooser('scope', 'Show only', scopes, filters.scope, 'No restriction') +
    '</div>' +
    '<div id="filter-note"></div><div id="cards"></div></section></div>'
  const panel = $('.browse')
  const domains = $('#domains')
  const controls = ['state', 'product', 'kind', ...extras]
  const clear = () => {
    for (const key of Object.keys(filters)) delete filters[key]
    filters.state = 'maintained'
    $('#search').value = ''
    $('#extra').hidden = true
    $('#more').setAttribute('aria-expanded', 'false')
    draw()
    $('#search').focus()
  }
  function draw(initial = false, typing = false) {
    const q = filters.q?.trim()
    if (typing && q && byKey.has(q) && !select(items, filters).length) {
      // A complete export key also works from a narrower or different status.
      const { a, e } = byKey.get(q)
      for (const key of Object.keys(filters)) if (key !== 'q' && key !== 'view') delete filters[key]
      filters.state = e.status || 'all'
      if (!declared(a) || (filters.view === 'assessments' && !e.reviews.length)) delete filters.view
    }
    for (const b of $$('#view button'))
      b.setAttribute('aria-pressed', String(b.dataset.view === (filters.view || 'assets')))
    if (!initial) history.replaceState(null, '', assetLink(filters))
    for (const k of controls) $('#' + k).value = filters[k] || ''
    $('#more').textContent = activeExtra() ? 'Filters · ' + activeExtra() : 'Filters'
    const matches = select(items, { ...filters, anatomy: '' })
    const hits = filters.anatomy
      ? matches.filter((a) => a.anatomy.includes(filters.anatomy))
      : matches
    const files = fileResults(data, filters)
    domains.innerHTML = ['', ...groups]
      .map((g) => {
        const n = g ? matches.filter((a) => a.anatomy.includes(g)).length : matches.length
        const on = (filters.anatomy || '') === g
        return (
          '<button class="group ' +
          (on ? 'on' : '') +
          '" aria-pressed="' +
          on +
          '" data-group="' +
          esc(g) +
          '">' +
          esc(g || 'All systems') +
          '<span>' +
          num(n) +
          '</span></button>'
        )
      })
      .join('')
    $('#anatomy').innerHTML = [...domains.children]
      .map((b) =>
        option(
          b.dataset.group,
          b.firstChild.textContent + ' · ' + b.lastChild.textContent,
          filters.anatomy || '',
        ),
      )
      .join('')
    const summary =
      filters.view === 'assessments' && hits.length
        ? quantity(hits.flatMap((a) => a.exports).flatMap((e) => e.reviews).length, 'assessment') +
          ' · ' +
          quantity(hits.length, 'asset')
        : summarize(hits)
    $('#results').textContent =
      [summary, files.length ? quantity(files.length, 'undeclared file') : '']
        .filter(Boolean)
        .join(' · ') || 'No results'
    const note = $('#filter-note')
    note.innerHTML = ''
    if (activeExtra() && $('#extra').hidden)
      note.innerHTML = extras
        .filter((k) => filters[k])
        .map((k) => '<button data-remove="' + k + '">' + esc(fields[k][filters[k]]) + ' ×</button>')
        .join('')
    if (filters.anatomy)
      note.insertAdjacentHTML(
        'afterbegin',
        '<button data-remove="anatomy">' + esc(filters.anatomy) + ' ×</button>',
      )
    if (
      (filters.state !== 'all' || filters.view) &&
      q &&
      !hits.length &&
      (select(items, { state: 'all', q }).length || fileResults(data, { state: 'all', q }).length)
    ) {
      note.innerHTML += go(assetLink({ state: 'all', q }), 'Search all statuses and files')
    }
    const cards = $('#cards')
    cards.classList.toggle('rows', Boolean(filters.view))
    cards.innerHTML =
      (filters.view && hits.length
        ? rollup(hits, filters)
        : hits.map((a) => tile(a, a.exports[0], filters.state === 'all')).join('')) +
        files
          .map(
            ({ path: p, role, availability }) =>
              '<article class="file-result"><strong>Undeclared file</strong><code>' +
              esc(p) +
              '</code><small>' +
              esc(role === availability ? role : role + ' · ' + availability) +
              '</small></article>',
          )
          .join('') ||
      '<div class="empty-state"><h2>No matches</h2><p>Try a different status, name or product.</p><button id="clear">Clear filters</button></div>'
    $$('#cards [data-copy]').forEach((el) =>
      attachCopy(el, 'Copy ID for ' + el.dataset.copy, el.dataset.copy),
    )
    $$('#cards .file-result small').forEach((el, i) =>
      attachCopy(el, 'Copy path for ' + files[i].path, files[i].path, 'path'),
    )
    if ($('#clear')) $('#clear').onclick = clear
    panel.scrollTop = initial ? scroll.get(location.hash) || 0 : 0
    observe()
  }
  $('#anatomy').onchange = (event) => {
    filters.anatomy = event.target.value
    draw()
  }
  domains.onclick = (event) => {
    const btn = event.target.closest('[data-group]')
    if (!btn) return
    filters.anatomy = btn.dataset.group
    draw()
    $('#domains .on').focus()
  }
  $('#more').onclick = () => {
    $('#extra').hidden = !$('#extra').hidden
    $('#more').setAttribute('aria-expanded', String(!$('#extra').hidden))
    draw(true)
  }
  $('#filter-note').onclick = (event) => {
    const k = event.target.dataset.remove
    if (k) {
      delete filters[k]
      draw()
      $('#more').focus()
    }
  }
  $('#search').oninput = (ev) => {
    filters.q = ev.target.value
    draw(false, true)
  }
  $('#reset').onclick = clear
  $('#view').onclick = (ev) => {
    const view = ev.target.dataset.view
    if (view) {
      applyFilter(filters, 'view', view)
      draw()
    }
  }
  for (const key of controls)
    $('#' + key).onchange = (ev) => {
      applyFilter(filters, key, ev.target.value)
      draw()
    }
  draw(true)
  panel.onscroll = () => scroll.set(location.hash, panel.scrollTop)
}
function rollup(hits, filters) {
  if (filters.view === 'assessments') {
    const rows = hits.flatMap((a) =>
      a.exports.flatMap((e) =>
        e.reviews.map((r) => {
          const url =
            link('inspect', a.id, e.key) +
            '?' +
            new URLSearchParams({ assessment: r.evidenceId || r.assessment })
          const origin =
            r.kind === 'ultrasound'
              ? 'Ultrasound workbench'
              : r.selected
                ? 'Teaching register'
                : 'Earlier teaching assessment'
          const context =
            r.kind === 'ultrasound'
              ? [r.case, r.chapter, r.part].filter(Boolean).join(' · ')
              : r.selected
                ? r.outcome
                : 'Outside current register'
          return (
            '<tr><th scope="row"><a href="' +
            esc(url) +
            '">' +
            esc(a.title) +
            '</a><small>' +
            esc(keys(e)) +
            '</small></th><td>' +
            esc(origin) +
            '<small>' +
            esc(context) +
            '</small></td><td>' +
            esc(r.task) +
            '</td><td>' +
            esc(r.date) +
            '</td><td>' +
            go(url, 'Evidence') +
            '</td></tr>'
          )
        }),
      ),
    )
    return table(['Export', 'Assessment', 'Task', 'Reviewed', ''], rows, 'records assessments')
  }
  const byRevision = filters.view === 'revisions'
  const productsFor = (es) =>
    unique(
      es.flatMap((e) =>
        e.uses
          .filter((u) => useMatches(u, filters))
          .map((u) => (filters.product ? stageName(u) : products[u.product]?.title))
          .filter(Boolean),
      ),
    )
  const use = filters.product ? 'Dependency role' : 'Product or use'
  const head = byRevision
    ? ['Asset and revision', 'Lifecycle', use, 'Local files', 'Exports']
    : ['Export', 'Revision', use, 'Local file', '']
  const inspect = (a, e, text) =>
    '<a href="' + link('inspect', a.id, e.key) + '">' + esc(text) + '</a>'
  const rows = hits.flatMap((a) =>
    [...revisionsOf(a.exports).values()].flatMap((es) => {
      const e = es[0]
      const tag =
        label(e.status) +
        '<small>' +
        esc(e.revision) +
        (e.revision === a.default ? ' · Default' : '') +
        '</small>'
      const useOf = (es) => {
        const uses = productsFor(es)
        if (uses.length) return esc(uses.join(' · '))
        const evidence = []
        if (es.some((e) => e.archive?.length)) evidence.push('Frozen playback match')
        const derived = unique(es.flatMap((e) => (e.dependents || []).map((d) => d.revision)))
        if (derived.length) evidence.push('Input to ' + derived.join(', '))
        if (es.some((e) => e.selected)) evidence.push('Teaching register')
        return (
          'No product linked' +
          (evidence.length ? '<small>' + esc(evidence.join(' · ')) + '</small>' : '')
        )
      }
      if (byRevision) {
        const paths = unique(es.map((e) => e.path))
        const available = unique(es.filter(local).map((e) => e.path))
        return (
          '<tr><th scope="row">' +
          inspect(a, e, a.title) +
          '<small>' +
          esc(e.revision) +
          (e.revision === a.default ? ' · Default' : '') +
          '</small></th><td>' +
          label(e.status) +
          '</td><td>' +
          useOf(es) +
          '</td><td>' +
          available.length +
          ' / ' +
          paths.length +
          '</td><td>' +
          details(
            quantity(es.length, 'export'),
            es.map((x) => inspect(a, x, x.id + ' · ' + x.format.toUpperCase())).join(''),
          ) +
          '</td></tr>'
        )
      }
      return es.map(
        (x) =>
          '<tr><th scope="row">' +
          inspect(a, x, a.title + ' / ' + x.id) +
          '<small data-copy="' +
          esc(x.key) +
          '">' +
          esc(x.key) +
          '</small></th><td>' +
          tag +
          '</td><td>' +
          useOf([x]) +
          '</td><td>' +
          esc(x.storage) +
          '<small>' +
          esc(x.format.toUpperCase()) +
          '</small></td><td>' +
          go(link('inspect', a.id, x.key), 'Inspect') +
          '</td></tr>',
      )
    }),
  )
  return table(head, rows, byRevision ? 'records revisions' : 'records exports')
}
