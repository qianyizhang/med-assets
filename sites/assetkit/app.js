import { $, $$, esc, link, option, keys, label, attachCopy, details, path } from './widgets.js'
import { exceptions } from './maintenance.js'
import { dashboard } from './dashboard.js'
import { searchIndex, products, kinds, stageName, quantity, select } from './catalog.js'
import { guideFor } from './inspection.js'

const main = $('#main'),
  notice = $('#notice')
const metric = (label, val) =>
  val
    ? '<div class="metric"><span>' + esc(label) + '</span><strong>' + esc(val) + '</strong></div>'
    : ''
const count = (n) => n.toLocaleString('en')
const size = (b) => (b > 1e6 ? (b / 1e6).toFixed(1) + ' MB' : Math.round(b / 1e3) + ' kB')
const types = {
  glb: 'model',
  mesh: 'model',
  webp: 'image',
  png: 'image',
  svg: 'image',
  blend: 'preview',
  u8: 'data',
}
const view = (e) =>
  e.reviews.flatMap((r) => r.views).find((v) => v.url) ?? e.inspection ?? e.relatedView
const icon =
  '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M12 2 22 7.5v10L12 23 2 17.5v-10zM2 7.5l10 5 10-5M12 12.5V23"/></svg>'
const first = [
  'anatomy:heart:opaque-exterior',
  'anatomy:bp3d:brain-exterior',
  'anatomy:hra:liver',
  'anatomy:hra:female-lung-pair',
  'anatomy:hra:kidney-left',
  'anatomy:workshop:bronchial-first-fork',
  'anatomy:bp3d:small-intestine',
  'anatomy:hra:eye-anterior-segment',
]
let activeObserver,
  items = [],
  data,
  current,
  focusKey,
  abort,
  viewer,
  dash,
  dirty = false,
  origin = { url: '#assets', title: 'Assets' }
let itemsById = new Map()
const find = (id) => itemsById.get(id)
const isModel = (e) => types[e.format] === 'model' && e.url
function placeholder(img) {
  img.hidden = true
  const box = img.parentElement
  if (box)
    box.insertAdjacentHTML(
      'beforeend',
      '<span class="placeholder">' + esc(img.dataset.message || 'Preview unavailable') + '</span>',
    )
}
function loadViewer() {
  return (viewer ??= import('./viewer.js'))
}
function observe() {
  activeObserver?.disconnect()
  const io = (activeObserver = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue
        const img = entry.target
        io.unobserve(img)
        const exports = find(img.dataset.id)?.exports
        const e = img.dataset.key ? exports?.find((e) => e.key === img.dataset.key) : exports?.[0]
        if (!e) continue
        img.onerror = () => placeholder(img)
        if (isModel(e))
          loadViewer()
            .then((v) => v.thumbnail(e, img, () => placeholder(img)))
            .catch(() => placeholder(img))
        else if (types[e.format] === 'image' && e.url) img.src = e.url
        else if (view(e)) img.src = view(e).url
        else placeholder(img)
      }
    },
    { rootMargin: '160px' },
  ))
  $$('img[data-id]').forEach((img) => io.observe(img))
}
function tile(a, e = a.exports[0], showState = false) {
  const formats = e?.format?.toUpperCase() || ''
  const history = itemsById.get(a.id)?.exports || a.exports
  const hidden = history.filter((x) => x.status && x.status !== e.status)
  const other =
    hidden.length && e.status === 'maintained'
      ? [...new Set(hidden.map((v) => v.status))]
          .map((status) =>
            quantity(hidden.filter((v) => v.status === status).length, status + ' export'),
          )
          .join(' · ')
      : ''
  const mixed = new Set(a.exports.map((x) => x.status)).size > 1
  const subtitle = e.status
    ? quantity(a.exports.length, 'export') + (mixed && showState ? ' across statuses' : '')
    : kinds[a.kind]
  return (
    '<a class="tile" title="' +
    esc(a.title + ' · ' + keys(e)) +
    '" href="' +
    link('inspect', a.id, e.key) +
    '"><div class="photo"><img alt="" data-id="' +
    esc(a.id) +
    '" data-key="' +
    esc(e.key) +
    '" data-message="' +
    esc(e.storage === 'verified' ? 'No rendered preview' : e.storage) +
    '"><span class="type">' +
    (isModel(e) ? icon : '') +
    esc(formats) +
    '</span>' +
    (showState && e.status ? label(e.status) : '') +
    '</div><div class="caption"><strong>' +
    esc(a.title) +
    '</strong><small>' +
    esc((a.anatomy.join(' · ') || a.collection) + ' · ' + subtitle) +
    '</small>' +
    (!showState && other ? '<span class="other-history">Also ' + esc(other) + '</span>' : '') +
    '</div></a>'
  )
}
function bar(a, page, e) {
  return (
    '<div class="bar"><a href="' +
    esc(origin.url) +
    '">← ' +
    esc(origin.title) +
    '</a><h2>' +
    esc(a.title) +
    '</h2>' +
    (e.status ? label(e.status) : label(kinds[a.kind])) +
    '<div class="spacer"></div><a href="' +
    link(page === 'inspect' ? 'relationships' : 'inspect', a.id, e.key) +
    '">' +
    (page === 'inspect' ? 'Relationships →' : 'Inspect model →') +
    '</a></div>'
  )
}
function dropdown(a, e, id) {
  return (
    '<select aria-label="Choose export" id="' +
    id +
    '">' +
    [...new Set(a.exports.map((x) => x.status))]
      .map((status) => {
        const options = a.exports
          .filter((x) => x.status === status)
          .map((x) => option(x.key, keys(x) + (x.selected ? ' · Teaching' : ''), e.key))
          .join('')
        return status ? '<optgroup label="' + esc(status) + '">' + options + '</optgroup>' : options
      })
      .join('') +
    '</select>'
  )
}

function guidance(e) {
  const guide = guideFor(e)
  if (!guide || !isModel(e)) return ''
  const [label, key] = guide.related || []
  const target = key && find(key.split('@')[0])
  return (
    '<section class="guide"><strong>' +
    esc(guide.title) +
    '</strong><p>' +
    esc(guide.note) +
    '</p><div>' +
    guide.views
      .map(([name], i) => '<button disabled data-angle="' + i + '">' + esc(name) + '</button>')
      .join('') +
    '</div>' +
    (target?.exports.some((x) => x.key === key)
      ? '<a href="' + link('inspect', target.id, key) + '">' + esc(label) + ' →</a>'
      : '') +
    '</section>'
  )
}

function evidenceFor(r, focused) {
  const context =
    r.kind === 'ultrasound'
      ? [r.case, r.chapter, r.part].filter(Boolean).join(' · ')
      : r.selected
        ? 'Teaching register · ' + r.outcome
        : 'Teaching assessment'
  const views = r.views
    .map((v) =>
      v.url
        ? '<a href="' +
          v.url +
          '" target="_blank" rel="noopener"><img loading="lazy" class="evidence" alt="' +
          esc(v.label || 'Review image') +
          '" src="' +
          v.url +
          '"></a>' +
          (v.preview?.sha256 !== v.sha256 ? '<small>Verified display copy</small>' : '')
        : '<p>Image unavailable · ' +
          esc(v.archive ? 'Archived' : v.availability || 'Check local copy') +
          '</p>' +
          path(v.path),
    )
    .join('')
  return (
    '<article' +
    (focused ? ' class="chosen-evidence" tabindex="-1"' : '') +
    '><small>' +
    esc(context) +
    '</small><strong>' +
    esc(r.task) +
    '</strong>' +
    '<p>' +
    esc([r.reviewer, r.date].filter(Boolean).join(' · ')) +
    '</p>' +
    (r.scope ? '<p>' + esc(r.scope) + '</p>' : '') +
    r.scores
      .map((s, i) =>
        metric(
          ['Fidelity', 'Form', 'Readability', 'Economy'][i],
          s == null ? 'Unrated' : s + ' / 4',
        ),
      )
      .join('') +
    (r.limits || []).map((x) => '<p>' + esc(x) + '</p>').join('') +
    details(
      'Score evidence',
      (r.observations || [])
        .filter(Boolean)
        .map((x) => '<p>' + esc(x) + '</p>')
        .join(''),
    ) +
    views +
    path(r.rubric?.path || r.rubric) +
    path(r.owner) +
    '</article>'
  )
}
function inputDetails(u) {
  const region = data.regions.find((r) => 'guides:' + r.id === u.id)
  const presets = u.presets
    .map((id) => {
      const target = region?.targets[id]
      return path([id, target?.volume, target?.patch].filter(Boolean).join(' · '))
    })
    .join('')
  return (
    '<p><b>' +
    esc(products[u.product]?.title || 'Package') +
    '</b> · ' +
    esc(stageName(u)) +
    '</p><p>' +
    esc(u.title) +
    '</p>' +
    (u.contexts.length ? u.contexts.map(path).join('') : '') +
    details(quantity(u.presets.length, 'preset'), presets) +
    path(u.owner)
  )
}
function info(a, e) {
  const prov = e.provenance || {}
  const selected = e.reviews.find((r) => r.selected)
  const target = new URLSearchParams(location.hash.split('?')[1]).get('assessment')
  const isTarget = (r) => Boolean(target && (r.evidenceId || r.assessment) === target)
  const evidence = e.reviews.map((r) => evidenceFor(r, isTarget(r))).join('')
  const gallery = [...new Set(e.uses.filter((u) => u.product === 'gallery').map(stageName))]
  const related = data.plan.sources.filter((s) =>
    s.pairs.some((p) =>
      [p.left, p.right, p.donor, ...Object.values(p.organs || {})].includes(e.key),
    ),
  )
  const draft = e.draftReview
  const purposes = [...new Set(e.uses.map((u) => products[u.product]?.title).filter(Boolean))]
  const stages = [...new Set(e.uses.filter((u) => u.product === 'guides').map(stageName))]
  return (
    guidance(e) +
    '<h3>Current export</h3>' +
    (e.status
      ? '<a class="similar-link" href="' + link('similar', e.key) + '">Find similar assets →</a>'
      : '') +
    metric('Revision', e.revision) +
    metric('Default revision', a.default) +
    metric('Revision status', e.status) +
    metric('Asset status', a.status) +
    metric('Release', e.version) +
    metric('Role', e.role) +
    metric('Use', purposes.join(' · ')) +
    metric('Guides role', stages.join(' · ')) +
    metric('Gallery role', gallery.join(' · ')) +
    metric(e.checkoutPath ? 'Recovery cache' : 'Local file', e.storage) +
    metric('Delivery', e.listed ? 'Indexed' : '') +
    metric('Size', e.bytes && size(e.bytes)) +
    metric('Triangles', e.triangles && count(e.triangles)) +
    metric('Coordinates', e.frame?.convention) +
    metric('Axes', e.frame?.axes?.join(' · ')) +
    (e.reason || a.description ? '<p>' + esc(e.reason || a.description) + '</p>' : '') +
    (draft
      ? '<div class="provisional"><strong>Draft review</strong><p>' +
        esc(draft.reason) +
        '</p><p>Recheck · ' +
        esc(draft.recheck) +
        '</p>' +
        path(draft.evidence) +
        '</div>'
      : '') +
    (selected ? metric('Teaching register', selected.outcome) + exceptions(selected) : '') +
    details(
      'Shared sources · ' + related.length,
      related
        .map((s) => '<p><a href="' + link('sources', s.title) + '">' + esc(s.title) + ' →</a></p>')
        .join(''),
    ) +
    details('Dependencies · ' + e.uses.length, e.uses.map(inputDetails).join('')) +
    details(
      'Frozen playback matches · ' + (e.archive?.length || 0),
      e.archive?.length
        ? '<p>Matching bytes in the sealed catalog. Current use and recovery availability are separate.</p>' +
            e.archive.map(path).join('')
        : '',
    ) +
    (target && !e.reviews.some(isTarget)
      ? '<p class="caution">The linked assessment is no longer attached to this export.</p>'
      : '') +
    details(
      'Review evidence · ' + e.reviews.length,
      evidence,
      e.reviews.length === 1 || Boolean(target),
    ) +
    details(
      'Named parts · ' + e.parts.length,
      e.parts.map((p) => '<p>' + esc(p.label) + '</p>').join(''),
    ) +
    details(
      'Source and recipe',
      '<p>' +
        esc(prov.source) +
        '</p><p>' +
        esc(prov.license) +
        '</p>' +
        path(e.recipe) +
        path(a.owner) +
        path(e.path) +
        path(e.sha256) +
        path(e.recovery?.route || e.recovery?.member) +
        (a.guides || []).map(path).join('') +
        (a.sources || []).map(path).join(''),
      !evidence,
    )
  )
}
function inspect(a, e, presentation) {
  main.innerHTML =
    bar(a, 'inspect', e) +
    '<div class="work"><section class="desk"><div class="tools">' +
    dropdown(a, e, 'primary') +
    '<button id="compare">Compare</button></div><div id="views"></div><div id="hint"></div><div id="rail">' +
    select(items, { kind: a.kind, state: e.status })
      .filter((x) => x.id === a.id || x.anatomy.some((t) => a.anatomy.includes(t)))
      .map((x) => tile(x, x.id === a.id ? e : x.exports[0]))
      .join('') +
    '</div></section><aside class="info">' +
    info(a, e) +
    '</aside></div>'
  $('#primary').onchange = (ev) => (location.hash = link('inspect', a.id, ev.target.value))
  attachCopy($('#primary'), 'Copy ID')
  const activeTile = $$('#rail .tile').find((tile) => tile.querySelector('img').dataset.id === a.id)
  if (activeTile) {
    activeTile.setAttribute('aria-current', 'true')
    const rail = $('#rail')
    rail.scrollLeft =
      activeTile.offsetLeft - rail.offsetLeft - (rail.clientWidth - activeTile.clientWidth) / 2
  }
  observe()
  const chosen = $('.chosen-evidence')
  if (chosen) {
    chosen.focus({ preventScroll: true })
    chosen.scrollIntoView({ block: 'start' })
  }
  const panel = $('#views')
  const signal = abort.signal
  let secondary,
    secondaryCopy,
    controllers = [],
    stages = []
  const draw = async (row, index) => {
    const controller = new AbortController()
    controllers[index] = controller
    signal.addEventListener('abort', () => controller.abort(), { once: true })
    const wrap = document.createElement('div')
    wrap.className = 'pane'
    wrap.innerHTML = '<div class="viewport">Loading…</div><div class="controls"></div>'
    panel.append(wrap)
    const host = wrap.firstElementChild,
      tools = wrap.lastElementChild
    if (!isModel(row)) {
      const url = types[row.format] === 'image' ? row.url : view(row)?.url
      host.innerHTML = url
        ? '<img alt="Rendered preview" src="' + url + '">'
        : '<p class="empty">' +
          esc(
            row.format === 'u8'
              ? 'Volume data · No surface preview'
              : row.format === 'blend'
                ? 'Blender source · No rendered preview'
                : ['json', 'json.gz', 'mjs'].includes(row.format)
                  ? 'No saved inspection available · ' + row.storage
                  : 'No local model · ' + row.storage,
          ) +
          '</p>'
      if (url) host.firstChild.onerror = () => (host.textContent = 'Preview unavailable')
      if (url && view(row) === row.inspection && row.inspection) {
        host.firstChild.alt = row.inspection.caption
        tools.textContent = 'Saved inspection · ' + row.inspection.caption + ' · ' + row.storage
        return
      }
      tools.textContent =
        (view(row)?.url
          ? row.relatedView
            ? 'Related revision preview · '
            : 'Saved evidence · '
          : '') +
        (row.storage === 'missing' ? 'Model absent locally' : row.storage) +
        (row.recovery ? ' · Recovery declared' : '')
      return
    }
    try {
      const api = await loadViewer()
      if (controller.signal.aborted) return
      const stage = await api.stage(row, host, controller.signal, (camera, target) => {
        if ($('#sync')?.checked) stages[1 - index]?.sync(camera, target)
      })
      if (controller.signal.aborted) return
      stages[index] = stage
      if (index === 0) {
        for (const button of $$('[data-angle]')) {
          const [, direction] = guideFor(row).views[Number(button.dataset.angle)]
          button.onclick = () => stage.orient(direction)
          button.disabled = false
        }
      }
      tools.innerHTML =
        '<button>Reset</button><label><input type="checkbox"> Wire</label><input type="range" min="8" max="100" value="100" aria-label="Opacity"><select aria-label="Isolate part">' +
        option('-1', 'All parts', '-1') +
        stage.parts.map((p, i) => option(i, p.name)).join('') +
        '</select>' +
        (stage.clips.length ? '<button class="play">Play</button>' : '')
      tools.firstChild.onclick = stage.reset
      const isolate = tools.querySelector('select')
      let preset
      const setPresetLink = (target) => {
        if (index !== 0) return
        const url = link('inspect', a.id, e.key) + (target ? '/' + encodeURIComponent(target) : '')
        history.replaceState(null, '', url)
      }
      if (row.presentations?.length) {
        preset = document.createElement('select')
        preset.setAttribute('aria-label', 'Presentation preset')
        preset.innerHTML =
          option('', 'Full model', '') +
          row.presentations
            .map((p, i) =>
              option(
                i,
                (row.presentations.length === 1 ? p.label : p.title) +
                  ' · ' +
                  p.objects.length +
                  ' objects',
              ),
            )
            .join('')
        isolate.before(preset)
        preset.onchange = () => {
          isolate.value = '-1'
          if (!preset.value) {
            setPresetLink()
            stage.isolate(-1)
            return
          }
          const selected = row.presentations[Number(preset.value)]
          if (stage.present(selected.objects)) setPresetLink(selected.export)
          else {
            setPresetLink()
            preset.value = ''
            stage.isolate(-1)
            notice.textContent = 'Presentation unavailable. Refresh to recheck the objects.'
          }
        }
      }
      if (index === 0 && presentation) {
        const position = row.presentations?.findIndex((p) => p.export === presentation) ?? -1
        if (position >= 0) {
          preset.value = String(position)
          preset.onchange()
        } else {
          notice.textContent = 'Preset unavailable. Showing the full model.'
          setPresetLink()
        }
      }
      isolate.onchange = (ev) => {
        if (preset) {
          preset.value = ''
          setPresetLink()
        }
        stage.isolate(+ev.target.value)
      }
      const [wire, alpha] = tools.querySelectorAll('input')
      wire.onchange = alpha.oninput = () => stage.style(wire.checked, alpha.value / 100)
      const play = tools.querySelector('.play')
      if (play)
        play.onclick = () => {
          const go = play.textContent === 'Play'
          stage.play(go)
          play.textContent = go ? 'Pause' : 'Play'
        }
    } catch (err) {
      host.textContent = '3D unavailable · ' + err.message
      if (view(row)) tools.innerHTML = '<a href="' + view(row).url + '">Open review image</a>'
    }
  }
  draw(e, 0)
  const candidates = items.flatMap((x) =>
    x.exports.filter((y) => y.key !== e.key && isModel(y)).map((y) => ({ x, y })),
  )
  candidates.sort(
    (b, c) =>
      Number(c.x === a) - Number(b.x === a) ||
      Number(c.x.collection === a.collection) - Number(b.x.collection === a.collection),
  )
  const compare = $('#compare')
  compare.disabled = !isModel(e) || !candidates.length
  compare.onclick = () => {
    if (secondary) {
      controllers[1].abort()
      stages[1] = null
      panel.lastChild.remove()
      secondary.remove()
      secondaryCopy.remove()
      secondary = null
      $('#hint').innerHTML = ''
      compare.textContent = 'Compare'
      return
    }
    secondary = document.createElement('select')
    secondary.setAttribute('aria-label', 'Comparison export')
    secondary.innerHTML = candidates
      .map(({ x, y }) => option(y.key, x.title + ' · ' + keys(y)))
      .join('')
    compare.before(secondary)
    secondaryCopy = attachCopy(secondary, 'Copy comparison ID')
    compare.textContent = 'Close comparison'
    secondary.onchange = () => {
      if (panel.children.length > 1) {
        controllers[1].abort()
        stages[1] = null
        panel.lastChild.remove()
      }
      const row = candidates[secondary.selectedIndex].y
      const same =
        e.frame &&
        JSON.stringify(e.frame) === JSON.stringify(row.frame) &&
        JSON.stringify(e.affine) === JSON.stringify(row.affine) &&
        e.provenance.subject &&
        e.provenance.subject === row.provenance.subject
      $('#hint').innerHTML =
        '<label><input type="checkbox" id="sync" ' +
        (same ? 'checked' : '') +
        '> Link cameras</label> · ' +
        (same ? 'Matching declared frame' : 'Frame or source differs or is unknown') +
        ' · Fitted independently, no physical scale comparison' +
        '<a class="similar-link" href="' +
        link('similar', e.key, row.key) +
        '">Review pair →</a>'
      draw(row, 1)
    }
    secondary.onchange()
    secondary.focus()
  }
}

function graph(a, e) {
  const node = (text, subtitle, url, more) =>
    url
      ? '<a class="node" href="' +
        url +
        '"><strong>' +
        esc(text) +
        '</strong><small>' +
        esc(subtitle) +
        '</small></a>'
      : details(text, '<p>' + esc(subtitle) + '</p>' + path(more))
  const parent = (e.upstream || [])
    .map((ref) =>
      node(
        find(ref.asset)?.title || ref.asset,
        ref.revision + ' · ' + ref.export,
        link('relationships', ref.asset, ref.asset + '@' + ref.revision + ':' + ref.export),
      ),
    )
    .join('')
  const children = items
    .flatMap((x) =>
      x.exports
        .filter((y) =>
          y.upstream?.some(
            (r) => r.asset === a.id && r.revision === e.revision && r.export === e.id,
          ),
        )
        .map((y) => node(x.title, keys(y), link('relationships', x.id, y.key))),
    )
    .join('')
  const users = e.uses
    .map((u) => {
      const linked = items.flatMap((x) =>
        x.exports
          .filter((y) => y.key !== e.key && y.uses.some((other) => other.id === u.id))
          .map((y) => ({ x, y })),
      )
      const links = linked
        .map(({ x, y }) => node(x.title, keys(y), link('relationships', x.id, y.key)))
        .join('')
      return details(
        (products[u.product]?.title || 'Recipe') + ' · ' + u.title + ' · ' + stageName(u),
        inputDetails(u) + (links ? '<h3>Also used here</h3>' + links : ''),
      )
    })
    .join('')
  const choices = items.map((x) => option(x.id, x.title, a.id)).join('')
  main.innerHTML =
    bar(a, 'relationships', e) +
    '<section class="scroll"><div class="tools"><select id="choose" aria-label="Asset">' +
    choices +
    '</select>' +
    dropdown(a, e, 'primary') +
    '</div><div class="flow"><div><h3>Sources</h3>' +
    (parent ||
      node(
        e.provenance?.source || 'No upstream asset declared',
        e.provenance?.license,
        null,
        e.recipe || a.owner,
      )) +
    '</div><div><h3>Current export</h3>' +
    tileWithExport(a, e) +
    path(e.key) +
    '</div><div><h3>Downstream</h3>' +
    (children + users + details('Frozen playback paths', (e.archive || []).map(path).join('')) ||
      '<p>No indexed users</p>') +
    '</div></div></section>'
  $('#choose').onchange = (ev) => (location.hash = link('relationships', ev.target.value))
  $('#primary').onchange = (ev) => (location.hash = link('relationships', a.id, ev.target.value))
  attachCopy($('#primary'), 'Copy ID')
  observe()
}

function tileWithExport(a, e) {
  const src = types[e.format] === 'image' ? e.url : view(e)?.url
  return (
    '<a class="tile" href="' +
    link('inspect', a.id, e.key) +
    '"><div class="photo">' +
    (isModel(e)
      ? '<img data-id="' + esc(a.id) + '" data-key="' + esc(e.key) + '" alt="">'
      : src
        ? '<img src="' + src + '" alt="">'
        : 'No preview') +
    '</div><div class="caption"><strong>' +
    esc(a.title) +
    '</strong><small>' +
    esc(keys(e)) +
    '</small></div></a>'
  )
}
function route() {
  if (!items.length) return
  if (dirty) {
    refresh(true)
    return
  }
  activeObserver?.disconnect()
  abort?.abort()
  abort = new AbortController()
  const [raw, params = ''] = location.hash.slice(1).split('?')
  const [page, id, key, presentation] = raw.split('/').map((v) => {
    try {
      return decodeURIComponent(v)
    } catch {
      return v
    }
  })
  const relation = ['sources', 'relationships', 'similar'].includes(page)
  if (
    ['assets', 'products', 'maintenance', 'sources', 'library', 'overview', ''].includes(page) ||
    (page === 'relationships' && !id)
  ) {
    origin = {
      url: location.hash || '#',
      title:
        {
          library: 'Assets',
          assets: 'Assets',
          products: 'Products',
          maintenance: 'Review queue',
          sources: 'Sources',
          relationships: 'Sources',
        }[page] || 'Overview',
    }
  }
  const a = id ? find(id) : current || items[0]
  const e = key
    ? a?.exports.find((y) => y.key === key)
    : !id && current === a
      ? focusKey
      : a?.exports[0]
  const active = relation
    ? 'relationships'
    : ['inspect', 'library'].includes(page)
      ? 'assets'
      : page || 'overview'
  $$('header nav a').forEach((el) => {
    if (el.dataset.page === active) el.setAttribute('aria-current', 'page')
    else el.removeAttribute('aria-current')
  })
  const tabs = $('#related')
  tabs.hidden = !relation
  if (relation) {
    const target = a && page === 'relationships' && id ? a : current || items[0]
    const currentKey = target === current ? focusKey?.key : target.exports[0].key
    const part =
      page === 'similar' ? 'similar' : page === 'relationships' && id ? 'graph' : 'sources'
    tabs.innerHTML = [
      ['sources', '#relationships', 'Shared sources'],
      ['graph', link('relationships', target.id, currentKey), 'Dependencies'],
      ['similar', '#similar', 'Similar assets'],
    ]
      .map(
        ([name, href, label]) =>
          '<a data-page="' +
          name +
          '" href="' +
          href +
          '" ' +
          (part === name ? 'aria-current="page"' : '') +
          '>' +
          label +
          '</a>',
      )
      .join('')
  }
  main.scrollTop = 0
  main.dataset.page = page || 'overview'
  document.title = 'AssetKit · ' + ($('header [aria-current]')?.textContent || 'Local library')
  if (!page || page === 'overview') dash.overview()
  else if (page === 'assets' || page === 'library') dash.browse(new URLSearchParams(params))
  else if (page === 'products') dash.productPage(id)
  else if (page === 'maintenance') dash.reviewPage(id)
  else if (page === 'sources' || (page === 'relationships' && !id)) dash.sources(id)
  else if (page === 'similar') {
    const signal = abort.signal
    main.innerHTML = '<p class="empty">Screening local geometry…</p>'
    import('./similar.js')
      .then(({ render }) => {
        if (!signal.aborted)
          return render({
            main,
            items,
            id,
            key,
            signal,
            esc,
            link,
            keys,
            details,
            attachCopy,
            loadViewer,
            size,
            saved: () => {
              dirty = true
            },
          })
      })
      .catch((error) => {
        if (!signal.aborted)
          main.innerHTML = '<p class="empty">' + esc(error.message) + ' · Refresh to retry.</p>'
      })
  } else if (!a || !e || !['inspect', 'relationships'].includes(page)) {
    main.innerHTML =
      '<p class="empty">Unknown export or page. <a href="#assets">Return to assets</a></p>'
  } else {
    current = a
    focusKey = e
    if (page === 'relationships') graph(a, e)
    else inspect(a, e, presentation)
  }
}
async function refresh(reload) {
  const btn = $('#refresh')
  btn.disabled = true
  if (reload) notice.textContent = 'Checking local files…'
  try {
    const response = await fetch(reload ? '/refresh.json' : '/library.json')
    if (!response.ok) throw Error('Inventory could not be verified')
    const next = await response.json()
    if (!next.plan || !Array.isArray(next.regions))
      throw Error('Restart the AssetKit server to load the current dashboard')
    data = next
    items = data.items
    itemsById = new Map(items.map((a) => [a.id, a]))
    const byKey = searchIndex(items)
    const rank = (a) =>
      first.includes(a.id)
        ? first.indexOf(a.id)
        : a.exports[0]?.selected
          ? 10
          : a.kind === 'diagram'
            ? 11
            : a.kind === 'lesson'
              ? 12
              : 13
    items.sort((a, b) => rank(a) - rank(b) || a.title.localeCompare(b.title))
    dash = dashboard({ main, data, byKey, items, tile, observe })
    current = find(current?.id)
    focusKey = current?.exports.find((e) => e.key === focusKey?.key) ?? current?.exports[0]
    dirty = false
    notice.textContent = ''
    route()
  } catch (err) {
    notice.textContent =
      err.message + (data ? ' · Last snapshot shown. Refresh to retry.' : ' · Refresh to retry.')
    if (!data)
      main.innerHTML =
        '<p class="empty">Could not read the local records. Check AssetKit validation and retry.</p>'
  } finally {
    btn.disabled = false
  }
}
main.addEventListener('change', (ev) => {
  if (ev.target.matches('select[data-navigate]') && ev.target.value) location.hash = ev.target.value
})
// A filter updates the current hash in place. Remember the final query when
// opening a detail view, including a keyboard-activated link.
main.addEventListener('click', (event) => {
  if (
    event.target.closest('a') &&
    !['inspect', 'similar'].includes(main.dataset.page) &&
    (main.dataset.page !== 'relationships' || $('#sourceList'))
  )
    origin.url = location.hash || '#'
})
$('#refresh').onclick = () => refresh(true)
window.addEventListener('hashchange', route)
refresh(false)
