// Source commitments and the review queue share links to exact exports.
import {
  assetLink,
  directInput,
  provisional,
  quantity,
  revisionsOf,
  roles,
  select,
  selected,
  stageName,
} from './catalog.js'
import {
  $,
  $$,
  esc,
  link,
  option,
  details,
  path,
  keys,
  go,
  thumb,
  searchBox,
  heading,
  chooser,
  line,
  table,
  menu,
  unique,
  mark,
  labels,
} from './widgets.js'

const missing = (key) => '<span class="caution">Missing export' + path(key) + '</span>'

export function sources({ main, data, byKey, observe, screen }, id) {
  const list = data.plan.sources
  const filtered = new URLSearchParams(location.hash.split('?')[1]).get('q') || ''
  const chosen =
    list.find((s) => s.title === id) ||
    (!id &&
      (list.find((s) => s.pairs.some((p) => p.problems.length)) ||
        list.find((s) => s.pairs.some((p) => p.fitted) && s.pairs.length > 2) ||
        list[0]))
  if (!chosen) {
    screen(
      '<h1>' +
        (id ? 'Unknown source' : 'No registered sources') +
        '</h1>' +
        go(id ? '#relationships' : '#similar', id ? 'Return to sources' : 'Discover relationships'),
    )
    return
  }
  const group = chosen.pairs
  const donors = unique(
    group.flatMap((p) => [p.donor, ...Object.values(p.organs || {})]).filter(Boolean),
  )
  const members = unique(group.flatMap((p) => [p.left, p.right])).filter((k) => !donors.includes(k))
  const fit = group.some((p) => p.fitted)
  const card = (k) => {
    const obj = byKey.get(k)
    if (!obj) return missing(k)
    const { a, e } = obj
    return (
      '<a class="member" href="' +
      link('inspect', a.id, k) +
      '">' +
      thumb(a, e) +
      '<span><strong>' +
      esc(a.title) +
      '</strong><small>' +
      esc(keys(e)) +
      '</small></span></a>'
    )
  }
  const cell = (k) => {
    const obj = byKey.get(k)
    if (!obj) return missing(k)
    const { a, e } = obj
    return esc(a.title) + '<small>' + esc(e.revision + ' / ' + e.id) + '</small>'
  }
  const lookup = searchBox('sourceFilter', 'Find a source or export', filtered)
  const renderLinks = () => {
    const needle = $('#sourceFilter').value.trim().toLowerCase()
    const results = list.filter(
      (s) =>
        !needle ||
        [
          s.title,
          ...s.pairs.flatMap((p) => [
            p.left,
            p.right,
            p.donor,
            p.verification,
            byKey.get(p.left)?.a.title,
            byKey.get(p.right)?.a.title,
          ]),
        ]
          .join(' ')
          .toLowerCase()
          .includes(needle),
    )
    $('#sourceList').innerHTML =
      results
        .map(
          (s) =>
            '<a class="group ' +
            (s === chosen ? 'on' : '') +
            '" ' +
            (s === chosen ? 'aria-current="page"' : '') +
            ' href="' +
            esc(
              link('sources', s.title) + (needle ? '?' + new URLSearchParams({ q: needle }) : ''),
            ) +
            '">' +
            esc(s.title) +
            '<span>' +
            s.pairs.length +
            '</span></a>',
        )
        .join('') || '<p>No matching sources. Clear the search to see all.</p>'
    const links = $$('#sourceList a')
    $('#sourceNav').innerHTML =
      (links.some((a) => a.classList.contains('on'))
        ? ''
        : option('', links.length ? 'Choose a source' : 'No matching sources', '')) +
      links
        .map((a) =>
          option(
            a.getAttribute('href'),
            a.firstChild.textContent + ' · ' + a.lastChild.textContent,
            a.classList.contains('on') ? a.getAttribute('href') : '',
          ),
        )
        .join('')
    $('#sourceTotal').textContent =
      quantity(results.length, 'source') +
      ' · ' +
      quantity(
        results.reduce((n, s) => n + s.pairs.length, 0),
        'pair',
      )
  }
  main.innerHTML =
    '<div class="library source-list"><aside><h2>Shared sources</h2>' +
    lookup +
    '<p id="sourceTotal" role="status"></p><div id="sourceList"></div><select id="sourceNav" data-navigate class="compact-nav" aria-label="Source"></select></aside>' +
    '<section class="browse">' +
    heading(chosen.title, go('#similar/maintenance', 'Full maintenance plan')) +
    '<div class="strategy">' +
    unique(group.map((p) => p.verification))
      .map((v) => '<p>' + esc(v) + '</p>')
      .join('') +
    '</div>' +
    (donors.length
      ? '<h2>Source ' +
        (donors.length === 1 ? 'export' : 'exports') +
        '</h2><div class="member-grid">' +
        donors.map(card).join('') +
        '</div>'
      : '') +
    '<h2>' +
    (fit ? 'Fitted outputs' : 'Linked exports') +
    ' · ' +
    members.length +
    '</h2><div class="member-grid">' +
    members.map(card).join('') +
    '</div>' +
    '<h2>' +
    quantity(group.length, 'maintenance pair') +
    '</h2>' +
    table(
      ['First export', 'Second export', 'Decision', ''],
      group.map(
        (p) =>
          '<tr><td>' +
          cell(p.left) +
          '</td><td>' +
          cell(p.right) +
          '</td><td>' +
          esc(p.choice) +
          (p.problems.length
            ? '<small class="caution">' + esc(p.problems.join(' · ')) + '</small>'
            : '') +
          '</td><td>' +
          (byKey.has(p.left) && byKey.has(p.right)
            ? go(link('similar', p.left, p.right), 'Compare')
            : '') +
          '</td></tr>',
      ),
      'evidence-table',
    ) +
    '</section></div>'
  const aside = $('#sourceList')
  $('#sourceFilter').oninput = () => {
    const q = $('#sourceFilter').value
    history.replaceState(
      null,
      '',
      location.hash.split('?')[0] + (q ? '?' + new URLSearchParams({ q }) : ''),
    )
    renderLinks()
  }
  renderLinks()
  const current = $('#sourceList .on')
  if (current) aside.scrollTop = Math.max(0, current.offsetTop - aside.clientHeight / 2)
  observe()
}
export function reviewPage(
  { main, data, byKey, observe, catalog, all, exports, actions, drafts },
  id,
) {
  const consolidations = data.plan.consolidations
  const exemptions = all.filter((e) => selected(e).some((r) => r.outcome === 'Exemption'))
  const direct = drafts.filter(provisional)
  const active = ['drafts', 'exemptions', 'promotion', 'consolidations'].includes(id) ? id : 'open'
  const deferred = data.promotion.filter((p) => p.state === 'On promotion')
  const tabs = [
    ['open', 'Open checks', actions.length],
    ['drafts', 'Drafts in Guides', drafts.length],
    ['exemptions', 'Teaching exemptions', exemptions.length],
    ['promotion', 'On promotion', deferred.length],
    ['consolidations', 'Consolidations', consolidations.length],
  ]
  const title = tabs.find((t) => t[0] === active)?.[1] || 'Open checks'
  const nav = menu(
    'Review queue',
    tabs.map(([v, text, n]) => [link('maintenance', v), text, n, v === active]),
  )
  const pairRow = (p) => {
    const a = byKey.get(p.left),
      b = byKey.get(p.right)
    const preferred = byKey.get(p.preferred)
    const text =
      '<strong>' +
      esc(a?.a.title || 'Missing export') +
      ' ↔ ' +
      esc(b?.a.title || 'Missing export') +
      '</strong>' +
      '<small>' +
      esc(a ? keys(a.e) : p.left) +
      ' · ' +
      esc(b ? keys(b.e) : p.right) +
      '</small>' +
      (p.preferred
        ? '<p><b>Preferred</b> · ' +
          (preferred ? esc(keys(preferred.e)) : missing(p.preferred)) +
          '</p>'
        : '')
    return (
      '<article class="case-row"><div>' +
      text +
      '<p>' +
      esc(p.message || p.reason) +
      '</p></div>' +
      (a && b ? go(link('similar', p.left, p.right), 'Compare') : '') +
      '</article>'
    )
  }
  const itemRow = (e, inner, key = e?.key) => {
    const a = byKey.get(key)?.a
    if (!a || !e)
      return '<article class="case-row"><div>' + missing(key) + inner + '</div></article>'
    return (
      '<article class="case-row"><div><a class="member" href="' +
      link('inspect', a.id, e.key) +
      '">' +
      thumb(a, e) +
      '<span><strong>' +
      esc(a.title) +
      '</strong><small>' +
      esc(keys(e)) +
      '</small></span></a>' +
      inner +
      '</div>' +
      go(link('inspect', a.id, e.key), 'Inspect') +
      '</article>'
    )
  }
  let content = ''
  if (active === 'drafts') {
    const mode = new URLSearchParams(location.hash.split('?')[1]).get('filter')
    const filter = ['direct', 'support'].includes(mode) ? mode : 'all'
    const supporting = drafts.filter((e) => !directInput(e))
    const revisions = revisionsOf(
      filter === 'direct' ? direct : filter === 'support' ? supporting : [...direct, ...supporting],
    )
    const choice = (key, text) =>
      '<a href="#maintenance/drafts' +
      (key === 'all' ? '' : '?filter=' + key) +
      '" ' +
      (key === filter ? 'aria-current="page"' : '') +
      '>' +
      esc(text) +
      '</a>'
    content =
      '<p>Direct inputs supply regional geometry, display meshes or contact surfaces. Supporting exports appear only in recipes or acquisition references. Draft status stays with the revision.</p>' +
      '<div class="switch">' +
      choice('all', 'All · ' + drafts.length) +
      choice('direct', 'Direct · ' + direct.length) +
      choice('support', 'Supporting only · ' + (drafts.length - direct.length)) +
      '</div>' +
      '<div class="section-line lower"><span>' +
      quantity(revisions.size, 'revision') +
      '</span>' +
      go(
        assetLink({
          view: 'exports',
          state: 'draft',
          product: 'guides',
          scope: filter === 'direct' ? 'provisional' : filter === 'support' ? 'support' : '',
        }),
        'View export list',
      ) +
      '</div>' +
      [...revisions.values()]
        .map((es) => {
          const e = es[0],
            r = e.draftReview
          const usage = unique(
            es.flatMap((x) => x.uses.filter((u) => u.product === 'guides').map(stageName)),
          )
          return itemRow(
            e,
            '<p class="usage">' +
              esc(usage.join(' · ')) +
              '</p>' +
              (r
                ? '<p>' + esc(r.reason) + '</p><p><b>Recheck</b> · ' + esc(r.recheck) + '</p>'
                : '<p class="caution">Review required</p>') +
              details(
                quantity(es.length, 'linked export'),
                es
                  .map((v) =>
                    line(
                      link('inspect', byKey.get(v.key).a.id, v.key),
                      v.id,
                      unique(
                        v.uses.filter((u) => u.product === 'guides').map((u) => roles[u.stage]),
                      ).join(' · '),
                    ),
                  )
                  .join(''),
              ),
          )
        })
        .join('')
  } else if (active === 'exemptions') {
    content =
      '<p>Accepted for a specific task. The original score and reopening condition stay with the export.</p>' +
      exemptions
        .map((e) =>
          itemRow(
            e,
            selected(e)
              .filter((r) => r.outcome === 'Exemption')
              .map((r) => '<p>' + esc(r.task) + '</p>' + exceptions(r))
              .join(''),
          ),
        )
        .join('')
  } else if (active === 'consolidations') {
    content =
      '<p>These decisions identify a preferred selection. Preserve the earlier controls for replay and recovery. No file changes are pending here.</p>' +
      consolidations.map(pairRow).join('')
  } else if (active === 'promotion') {
    content =
      '<p>Review these comparisons if both exports become maintained.</p>' +
      deferred.map(pairRow).join('')
  } else {
    content =
      (actions.length
        ? '<div class="section-line">' +
          chooser(
            'kind',
            'Filter checks',
            labels(unique(actions.map((f) => f.kind))),
            '',
            'All checks',
          ) +
          '</div><div id="issues"></div>'
        : '<div class="clear-state">' +
          mark +
          '<div><h2>No open checks</h2><p>No issues recorded for files, dependencies, assessments or source decisions. Geometry and release checks run separately.</p></div></div>') +
      '<section class="review-next"><h2>Reviewed limits</h2>' +
      line('#maintenance/drafts', 'Drafts linked to Guides', quantity(drafts.length, 'export')) +
      line(
        '#maintenance/exemptions',
        'Accepted teaching exemptions',
        quantity(exemptions.length, 'task'),
      ) +
      line('#maintenance/promotion', 'Recheck on promotion', quantity(deferred.length, 'pair')) +
      line(
        '#maintenance/consolidations',
        'Saved consolidation decisions',
        quantity(consolidations.length, 'pair'),
      ) +
      '</section>' +
      '<section class="review-next"><h2>Inventory checks</h2>' +
      line(
        assetLink({ state: 'draft', view: 'revisions' }),
        'All draft revisions',
        quantity(revisionsOf(all.filter((e) => e.status === 'draft')).size, 'revision'),
      ) +
      line(
        assetLink({ state: 'draft', lineage: 'draft' }),
        'Draft-only assets',
        quantity(catalog.filter((a) => a.status === 'draft').length, 'asset'),
      ) +
      line(
        assetLink({ state: 'draft', lineage: 'maintained' }),
        'Maintained assets with drafts',
        quantity(select(catalog, { state: 'draft', lineage: 'maintained' }).length, 'asset'),
      ) +
      line(
        assetLink({ view: 'exports', scope: 'unlinked' }),
        'Maintained exports without a product link',
        quantity(exports.filter((e) => !e.uses.some((u) => u.product)).length, 'export'),
      ) +
      '</section>' +
      details(
        'Other files · ' + data.unregistered.length,
        '<p>Files outside the declared inventory can include intentional sources and delivery copies. A missing reader does not establish safe retirement.</p>' +
          data.unregistered
            .map((r) => '<p>' + esc(r.role) + ' · ' + esc(r.availability) + '</p>' + path(r.path))
            .join(''),
      )
  }
  main.innerHTML =
    '<div class="library review-list">' +
    nav +
    '<section class="browse">' +
    heading(title, go('#relationships', 'Source maintenance')) +
    content +
    '</section></div>'
  if ($('#issues')) {
    const show = () => {
      $('#issues').innerHTML = actions
        .filter((f) => !$('#kind').value || f.kind === $('#kind').value)
        .map((f) =>
          f.left
            ? pairRow(f)
            : itemRow(
                f.e,
                '<p><b>' + esc(f.kind) + '</b> · ' + esc(f.message) + '</p>' + path(f.evidence),
                f.key,
              ),
        )
        .join('')
      observe()
    }
    $('#kind').onchange = show
    show()
  } else observe()
}
export function exceptions(r) {
  return Object.entries(r.exemptions || {})
    .map(
      ([index, x]) =>
        '<div class="exemption"><strong>' +
        ['Fidelity', 'Form', 'Readability', 'Economy'][index] +
        ' · ' +
        esc(r.scores[index]) +
        ' / 4</strong><p>' +
        esc(x.reason) +
        '</p><p><b>Permitted use</b> · ' +
        esc(x.permittedUse) +
        '</p><p><b>Reopen when</b> · ' +
        esc(x.reopen) +
        '</p></div>',
    )
    .join('')
}
