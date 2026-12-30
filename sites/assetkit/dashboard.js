// Overview and Products share the same projections. Product sets may overlap.
import {
  assetLink,
  declared,
  directInput,
  extra,
  galleryRoles,
  guideDraft,
  inventory,
  kinds,
  lifecycle,
  local,
  products,
  quantity,
  reviewRows,
  roles,
  select,
  selected,
  stageName,
} from './catalog.js'
import {
  $,
  esc,
  link,
  num,
  go,
  button,
  thumb,
  searchBox,
  heading,
  line,
  table,
  menu,
  unique,
  mark,
  arrow,
} from './widgets.js'
import { browse } from './inventory.js'
import { sources, reviewPage } from './maintenance.js'

export function dashboard(ui) {
  const { main, data, byKey, items, tile, observe } = ui
  const catalog = items.filter(declared)
  const all = inventory(catalog).exports
  const active = select(catalog, { state: 'maintained' })
  const { assets, exports, revisions } = inventory(active)
  const actions = reviewRows(data)
  const registered = all.flatMap(selected)
  const registerAssets = select(catalog, { review: 'selected' }).length
  const drafts = all.filter(guideDraft)
  const pairs = data.plan.sources.flatMap((g) => g.pairs)
  const sourceAssets = unique(
    pairs
      .flatMap((p) => [p.left, p.right])
      .map((k) => byKey.get(k)?.a.id)
      .filter(Boolean),
  )
  const verified = exports.filter(local).length
  const files = unique(exports.filter(local).map((e) => e.checkoutPath || e.path)).length
  const to = (f, body, title = '') =>
    '<a href="' +
    esc(assetLink(f)) +
    '"' +
    (title ? ' aria-label="' + esc(title) + '"' : '') +
    '>' +
    body +
    '</a>'
  const screen = (body) => {
    main.innerHTML = '<div class="page"><section class="inner">' + body + '</section></div>'
    observe()
  }
  const productRows = Object.entries(products).map(([id, p]) => ({
    id,
    ...p,
    ...inventory(select(catalog, { product: id })),
  }))
  function productTable() {
    const columns = Object.keys(lifecycle).filter(
      (state) =>
        state !== 'retired' || productRows.some((p) => p.exports.some((e) => e.status === state)),
    )
    return (
      '<div class="tabular"><table class="products"><thead><tr><th rowspan="2" scope="col">Product or use</th><th rowspan="2" scope="col">3D assets</th><th colspan="' +
      columns.length +
      '" scope="colgroup">Exports by revision</th></tr><tr>' +
      columns.map((state) => '<th scope="col">' + lifecycle[state] + '</th>').join('') +
      '</tr></thead><tbody>' +
      productRows
        .map((p) => {
          const sample = p.assets.find((a) => a.id === p.image) || p.assets[0]
          const art =
            sample?.exports.find((e) => e.format === 'glb' && local(e)) || sample?.exports[0]
          return (
            '<tr><th scope="row"><a href="' +
            link('products', p.id) +
            '">' +
            thumb(sample, art) +
            '<span>' +
            esc(p.title) +
            '<small>' +
            esc(p.description) +
            '</small></span></a></th><td>' +
            to(
              { state: 'all', product: p.id },
              num(p.assets.length),
              p.title + ' · ' + quantity(p.assets.length, 'asset') + ' across all revisions',
            ) +
            '</td>' +
            columns
              .map((state) => {
                const n = p.exports.filter((e) => e.status === state).length
                return (
                  '<td class="col-' +
                  state +
                  '">' +
                  (n
                    ? to(
                        { state, product: p.id, view: 'exports' },
                        num(n),
                        p.title + ' · ' + n + ' ' + state + ' exports',
                      )
                    : '<span class="zero">0</span>') +
                  '</td>'
                )
              })
              .join('') +
            '</tr>'
          )
        })
        .join('') +
      '</tbody></table></div>'
    )
  }
  function overview() {
    const multi = assets.filter((a) => new Set(a.exports.map((e) => e.revision)).size > 1).length
    const extraCount = assets.reduce((n, a) => n + a.exports.filter((e) => extra(a, e)).length, 0)
    const byKind = Object.groupBy(assets, (a) => a.kind)
    const breakdown = Object.keys(kinds)
      .filter((kind) => byKind[kind])
      .map((kind) => quantity(byKind[kind].length, kind))
      .join(', ')
    const tileStat = (filters, n, title, detail) =>
      to(
        filters,
        '<strong>' + num(n) + '</strong><b>' + title + '</b><small>' + detail + '</small>',
      )
    const passed = registered.filter((r) => r.outcome === 'At target').length
    const accepted = registered.filter((r) => r.outcome === 'Exemption').length
    const open = registered.length - passed - accepted
    const ratio = registered.length ? (100 * passed) / registered.length : 0
    const pending = data.promotion.filter((p) => p.state === 'On promotion').length
    const reviewTotal = all.flatMap((e) => e.reviews).filter((r) => r.kind === 'ultrasound').length
    screen(
      heading(
        'Maintained assets',
        '<form id="quick">' +
          searchBox('jumpSearch', 'Search all assets or paste an ID') +
          '<button aria-label="Run search">↵</button></form>',
      ) +
        '<div class="totals">' +
        tileStat({}, assets.length, '3D assets', breakdown) +
        tileStat(
          { view: 'revisions' },
          revisions,
          'Revisions',
          multi + ' assets have multiple revisions',
        ) +
        tileStat(
          { view: 'exports' },
          exports.length,
          'Exports',
          extraCount + ' outside default revisions',
        ) +
        '<a class="quality-line" href="' +
        esc(
          assetLink({
            view: 'exports',
            storage: verified === exports.length ? 'verified' : 'missing',
          }),
        ) +
        '">' +
        '<strong class="' +
        (verified === exports.length ? 'good' : 'caution') +
        '">' +
        (verified === exports.length ? mark : '') +
        num(verified) +
        ' <span>/ ' +
        num(exports.length) +
        '</span></strong><b>Verified locally</b><small>' +
        quantity(files, 'distinct local file') +
        '</small></a></div>' +
        '<div class="overview-body"><section><div class="section-line"><h2>Product coverage</h2>' +
        go('#products', 'Explore products') +
        '</div>' +
        '<p>All revision statuses. The same asset can serve several products.</p>' +
        productTable() +
        '<div class="section-line lower">' +
        go(assetLink({ state: 'all' }), 'All assets and history') +
        go(assetLink({ kind: 'lesson', state: 'all' }), 'Lessons') +
        go(assetLink({ kind: 'diagram', state: 'all' }), 'Diagrams') +
        '</div></section>' +
        '<div class="notebook">' +
        '<section><div class="section-line"><h2>Review queue</h2>' +
        go('#maintenance', 'View queue') +
        '</div>' +
        '<a class="queue-state ' +
        (actions.length ? 'flag' : '') +
        '" href="#maintenance">' +
        (actions.length ? quantity(actions.length, 'open check') : mark + 'No open checks') +
        '</a>' +
        '<a href="#maintenance/drafts" class="line"><span>Drafts linked to Guides</span><b>' +
        num(drafts.length) +
        arrow +
        '</b></a>' +
        '<a href="#maintenance/promotion" class="line"><span>Checks on promotion</span><b>' +
        pending +
        arrow +
        '</b></a></section>' +
        '<section><div class="section-line"><h2>Teaching register</h2>' +
        go(
          assetLink({ state: 'all', review: 'selected', view: 'assessments' }),
          quantity(registered.length, 'task'),
        ) +
        '</div>' +
        '<div class="score" aria-hidden="true"><i style="width:' +
        ratio +
        '%"></i><i style="width:' +
        (registered.length ? (100 * accepted) / registered.length : 0) +
        '%"></i></div>' +
        '<div class="legend">' +
        to(
          { state: 'all', view: 'assessments', review: 'passed' },
          '<i></i>' + passed + ' at target',
        ) +
        '<a href="#maintenance/exemptions"><i></i>' +
        accepted +
        ' exemptions</a>' +
        (open
          ? to({ state: 'all', view: 'assessments', review: 'open' }, '<i></i>' + open + ' open')
          : '') +
        '</div>' +
        line(
          assetLink({ state: 'all', review: 'selected' }),
          'Selected 3D assets',
          registerAssets,
        ) +
        '</section><section class="review-library">' +
        line(
          assetLink({ state: 'all', view: 'assessments', review: 'ultrasound' }),
          'Ultrasound workbench reviews',
          reviewTotal,
        ) +
        '</section>' +
        '<section><div class="section-line"><h2>Shared sources</h2>' +
        go('#relationships', 'Inspect') +
        '</div>' +
        '<p>' +
        num(data.plan.registered) +
        ' maintenance pairs across ' +
        quantity(sourceAssets.length, 'asset') +
        '.</p>' +
        button('#similar/maintenance', 'Compare exports') +
        '</section></div></div>',
    )
    $('#quick').onsubmit = (ev) => {
      ev.preventDefault()
      const q = $('#jumpSearch').value.trim()
      const match = byKey.get(q)
      location.hash = match ? link('inspect', match.a.id, q) : assetLink({ state: 'all', q })
    }
  }
  function productPage(id) {
    if (!id) id = 'guides'
    const p = productRows.find((p) => p.id === id)
    if (!p) {
      screen('<h1>Unknown product</h1>' + go('#products', 'Return to products'))
      return
    }
    const f = { state: 'all', product: id }
    const counts = Object.entries(lifecycle)
      .flatMap(([state, name]) => {
        const es = p.exports.filter((e) => e.status === state)
        return es.length
          ? [
              to(
                { state, product: id, view: 'exports' },
                '<strong>' + es.length + '</strong>' + name,
              ),
            ]
          : []
      })
      .join('')
    const sections = {
      guides:
        'Regional sources, packed surfaces, earlier acquisitions and their recipe inputs have different roles. A source match alone establishes no teaching qualification.',
      gallery:
        'Gallery recommendations belong to catalog routes. A retained export can still appear on a recommended route. Public availability is checked separately.',
      exams:
        'Worked visits and case simulations are preserved for Exams development. These models can also supply a regional study.',
      body: 'The lesson player uses 3D layers and rendered plates. The teaching register is a broader selection across systems.',
      replay:
        'Standalone sweep and recipe bindings belong to the earlier player. The sealed playback inventory is separate evidence of matching bytes.',
      'bio-os':
        'Prepared copies travel with the offline films. Recipe inputs remain with their source packages. Check Film Studio for the affected cuts and review times.',
      workshop:
        'The breathing build uses individual organ GLBs from the original Workshop. These recipe inputs remain available for replay.',
    }
    const breakdown = Object.keys(roles)
      .flatMap((stage) => {
        const hits = inventory(select(p.assets, { product: id, stage }))
        const name = stageName({ product: id, stage, contexts: [] })
        return hits.exports.length
          ? [
              line(
                assetLink({ ...f, stage, view: 'exports' }),
                name,
                quantity(hits.exports.length, 'export'),
              ),
            ]
          : []
      })
      .join('')
    const guides =
      id === 'guides'
        ? '<div class="section-line"><h2>Regional study</h2><span>' +
          quantity(data.regions.length, 'region') +
          ' · ' +
          quantity(
            data.regions.reduce((n, r) => n + Object.keys(r.targets).length, 0),
            'preset',
          ) +
          '</span></div>' +
          '<p>Each fraction shows exact AssetKit matches among the distinct parts and digests recorded for that role. Transformed study geometry can have its own bytes.</p>' +
          table(
            ['Region', 'Presets', 'Sources', 'Display', 'Contact'],
            data.regions.map((r) => {
              const cell = (role) => {
                const c = r.coverage?.[role]
                return !c
                  ? '—'
                  : c.matched
                    ? to(
                        { ...f, stage: role, region: r.id, view: 'exports' },
                        c.matched + ' / ' + c.total,
                        r.title + ' · ' + roles[role] + ' matches',
                      )
                    : '0 / ' + c.total
              }
              return (
                '<tr><th scope="row">' +
                to({ ...f, region: r.id }, esc(r.title)) +
                '</th><td>' +
                Object.keys(r.targets).length +
                '</td><td>' +
                cell('regional-source') +
                '</td><td>' +
                cell('display') +
                '</td><td>' +
                cell('contact') +
                '</td></tr>'
              )
            }),
          ) +
          line(
            assetLink({ ...f, region: 'filling', view: 'exports' }),
            'Fetal heart · separate filling control',
            quantity(
              select(p.assets, { region: 'filling' }).flatMap((a) => a.exports).length,
              'export',
            ),
          )
        : ''
    const gallery =
      id === 'gallery'
        ? Object.entries(galleryRoles)
            .map(([gallery, title]) => {
              const es = inventory(select(p.assets, { ...f, gallery })).exports
              const historical = es.filter((e) => e.status === 'retained').length
              return (
                line(
                  assetLink({ ...f, gallery, view: 'exports' }),
                  title,
                  quantity(es.length, 'export'),
                ) +
                (gallery === 'recommended-revision' && historical
                  ? line(
                      assetLink({ ...f, gallery, view: 'exports', state: 'retained' }),
                      'Retained on recommended routes',
                      quantity(historical, 'export'),
                    )
                  : '')
              )
            })
            .join('')
        : ''
    const more =
      id === 'body'
        ? line(
            assetLink({ kind: 'lesson', state: 'all' }),
            'Body Systems lessons',
            'View lessons',
          ) +
          line(
            assetLink({ review: 'selected', state: 'all' }),
            'Teaching register',
            quantity(registerAssets, 'asset'),
          ) +
          line(
            assetLink({ view: 'assessments', review: 'teaching', state: 'all' }),
            'All teaching assessments',
            quantity(
              all.flatMap((e) => e.reviews).filter((r) => r.kind === 'teaching').length,
              'review',
            ),
          )
        : id === 'guides'
          ? line('#maintenance/drafts', 'Draft links and limits', quantity(drafts.length, 'export'))
          : id === 'replay'
            ? line(
                assetLink({ state: 'all', scope: 'archive' }),
                'Matching frozen playback bytes',
                'View archive matches',
              )
            : ''
    const featured = (p.examples ?? []).flatMap((asset) => {
      const a = p.assets.find((item) => item.id === asset)
      const e = a?.exports.find((e) => local(e) && e.inspection?.url)
      return e ? [{ a, e }] : []
    })
    const models = p.assets.flatMap((a) => {
      const e = a.exports.find(
        (e) =>
          local(e) && ['mesh', 'glb'].includes(e.format) && (id !== 'guides' || directInput(e)),
      )
      return e ? [{ a, e }] : []
    })
    const examples = [...featured, ...models].slice(0, 4)
    main.innerHTML =
      '<div class="library products-view">' +
      menu(
        'Products',
        productRows.map((v) => [link('products', v.id), v.title, v.assets.length, v.id === id]),
      ) +
      '<section class="browse">' +
      heading(p.title, button(assetLink(f), 'Browse assets')) +
      '<p class="definition">' +
      esc(sections[id]) +
      '</p><div class="product-counts">' +
      to(f, '<strong>' + p.assets.length + '</strong>3D assets') +
      to({ ...f, view: 'exports' }, '<strong>' + p.exports.length + '</strong>Exports') +
      counts +
      '</div>' +
      '<div class="product-columns"><section><h2>Dependency roles</h2><p>One export can serve several roles.</p>' +
      breakdown +
      gallery +
      more +
      '</section>' +
      '<section><h2>' +
      (id === 'guides' ? 'Direct inputs' : 'Linked assets') +
      '</h2><div class="four">' +
      (examples.map(({ a, e }) => tile(a, e, true)).join('') || '<p>No local model previews</p>') +
      '</div></section></div>' +
      guides +
      '</section></div>'
    observe()
  }

  return {
    overview,
    productPage,
    browse: (params) => browse(ui, params),
    sources: (id) => sources({ ...ui, screen }, id),
    reviewPage: (id) => reviewPage({ ...ui, catalog, all, exports, actions, drafts }, id),
  }
}
