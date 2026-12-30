import { guideFor } from './inspection.js'

const $ = (q) => document.querySelector(q),
  $$ = (q) => [...document.querySelectorAll(q)]
const esc = (x) =>
  String(x ?? '').replace(
    /[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
  )
const main = $('#main'),
  notice = $('#notice')
const link = (page = '', id = '', key = '') =>
  '#' + page + (id ? '/' + encodeURIComponent(id) : '') + (key ? '/' + encodeURIComponent(key) : '')
const option = (val, text, selected) =>
  '<option value="' +
  esc(val) +
  '" ' +
  (val === selected ? 'selected' : '') +
  '>' +
  esc(text) +
  '</option>'
const metric = (label, val) =>
  val ? '<div class="metric"><span>' + esc(label) + '</span><strong>' + esc(val) + '</strong></div>' : ''
const count = (n) => n.toLocaleString('en')
const size = (b) => (b > 1e6 ? (b / 1e6).toFixed(1) + ' MB' : Math.round(b / 1e3) + ' kB')
const keys = (e) => e.revision + ' / ' + e.id + ' · ' + e.format.toUpperCase()
const types = {
  glb: 'model',
  mesh: 'model',
  webp: 'image',
  png: 'image',
  svg: 'image',
  blend: 'preview',
  u8: 'data',
}
const view = (e) => e.reviews.flatMap((r) => r.views).find((v) => v.url) ?? e.relatedView
const label = (s) => '<span class="badge ' + esc(s) + '">' + esc(s) + '</span>'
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
  query = '',
  group = '',
  state = '',
  format = '',
  listScroll = 0
const find = (id) => items.find((x) => x.id === id)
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
  abort.signal.addEventListener('abort', () => io.disconnect(), { once: true })
}
const quantity = (n, unit) => count(n) + ' ' + unit + (n === 1 ? '' : 's')
function inventory(shown) {
  const lessons = shown.filter((a) => a.kind === 'lesson').length
  const diagrams = shown.filter((a) => a.kind === 'diagram').length
  const assets = shown.filter((a) => a.kind !== 'lesson' && a.kind !== 'diagram')
  const exports = assets.reduce((n, a) => n + a.exports.length, 0)
  return (
    [
      assets.length && quantity(assets.length, '3D asset') + ' with ' + quantity(exports, 'export'),
      lessons && quantity(lessons, 'lesson'),
      diagrams && quantity(diagrams, 'diagram'),
    ]
      .filter(Boolean)
      .join(' · ') || 'No results'
  )
}
function tile(a) {
  const e =
    a.exports.find((x) => x.key === query.trim()) ??
    a.exports.find((x) => x.format === format) ??
    a.exports[0]
  return (
    '<a class="tile" title="' +
    esc(a.title + ' · ' + keys(e)) +
    '" href="' +
    link('inspect', a.id, e?.key) +
    '"><div class="photo"><img alt="" data-id="' +
    esc(a.id) +
    '" data-key="' +
    esc(e?.key) +
    '" data-message="' +
    esc(e?.storage === 'verified' ? 'No rendered preview' : e?.storage) +
    '"><span class="type">' +
    (isModel(e) ? icon : '') +
    esc(e?.format.toUpperCase()) +
    '</span></div><div class="caption"><strong>' +
    esc(a.title) +
    '</strong><small>' +
    esc(a.collection) +
    ' <b>·</b> ' +
    esc(e?.status ? quantity(a.exports.length, 'export') : e?.revision) +
    '</small></div></a>'
  )
}
function filtered() {
  const q = query.toLowerCase().trim()
  const exact = items.find((a) => a.exports.some((e) => e.key === query.trim()))
  const owner = items.find((a) => a.id === query.trim())
  return items.filter(
    (a) =>
      (!group || group === a.collection) &&
      (!state || a.status === state) &&
      (!format || a.exports.some((e) => e.format === format)) &&
      (exact
        ? a === exact &&
          a.exports.some((e) => e.key === query.trim() && (!format || e.format === format))
        : owner ? a === owner : !q || a.search.includes(q)),
  )
}
function renderCards() {
  const shown = filtered()
  const needle = query.trim().toLowerCase()
  const files = state || group ? [] : data.unregistered.filter(({ path }) =>
    (!format || path.toLowerCase().endsWith('.' + format)) &&
    (needle ? path.toLowerCase().includes(needle) : Boolean(format)),
  )
  const fileCards = files.map(({ path, role, availability }) =>
    '<article class="file-result"><strong>Undeclared file</strong><code>' + esc(path) +
    '</code><small>' + esc(role === availability ? role : role + ' · ' + availability) +
    '</small></article>',
  )
  $('#results').textContent = [
    shown.length || !files.length ? inventory(shown) : '',
    files.length ? quantity(files.length, 'undeclared file') : '',
  ].filter(Boolean).join(' · ')
  $('#cards').innerHTML =
    shown.map(tile).concat(fileCards).join('') || '<p>No matching assets. <button id="clear">Clear filters</button></p>'
  $$('#cards .file-result small').forEach((label, i) =>
    attachCopy(label, 'Copy path for ' + files[i].path, files[i].path, 'path'),
  )
  if ($('#clear'))
    $('#clear').onclick = () => {
      query = state = format = group = ''
      library()
    }
  observe()
}
function library() {
  const groups = [...new Set(items.map((a) => a.collection))].sort()
  const choices = (key, values, value, all) =>
    '<select id="' +
    key +
    '" aria-label="' +
    all +
    '">' +
    option('', all, value) +
    values
      .sort()
      .map((v) => option(v, v, value))
      .join('') +
    '</select>'
  main.innerHTML =
    '<div class="library"><aside><h3>Collections</h3>' +
    ['', ...groups]
      .map(
        (g) =>
          '<button class="group ' +
          (g === group ? 'on' : '') +
          '" data-group="' +
          esc(g) +
          '">' +
          esc(g || 'All items') +
          '<span>' +
          items.filter((a) => !g || a.collection === g).length +
          '</span></button>',
      )
      .join('') +
    '</aside><section class="browse"><div class="heading"><h1>' +
    esc(group || 'Asset library') +
    '</h1><span id="results" role="status"></span></div><div class="filters"><input id="search" type="search" aria-label="Search assets" placeholder="Search anatomy, IDs or file paths…" value="' +
    esc(query) +
    '">' +
    choices('state', [...new Set(items.map((a) => a.status))], state, 'All states') +
    choices(
      'format',
      [...new Set([
        ...items.flatMap((a) => a.exports.map((e) => e.format)),
        ...data.unregistered.map(({ path }) => path.split('.').pop().toLowerCase()),
      ])],
      format,
      'All formats',
    ) +
    '</div><div id="cards"></div></section></div>'
  $$('.group').forEach(
    (b) =>
      (b.onclick = () => {
        group = b.dataset.group
        library()
        $('.group.on').focus()
      }),
  )
  $('#search').oninput = (ev) => {
    query = ev.target.value
    if ((group || state || format) && items.some((a) => a.exports.some((e) => e.key === query.trim()))) {
      group = state = format = ''
      listScroll = 0
      library()
      $('#search').focus()
      return
    }
    renderCards()
  }
  $('#state').onchange = (ev) => {
    state = ev.target.value
    renderCards()
  }
  $('#format').onchange = (ev) => {
    format = ev.target.value
    renderCards()
  }
  renderCards()
  $('.browse').scrollTop = listScroll
  $('.browse').onscroll = (ev) => {
    listScroll = ev.target.scrollTop
  }
}
function bar(a, page, e) {
  return (
    '<div class="bar"><a href="#">← Library</a><h2>' +
    esc(a.title) +
    '</h2>' +
    label(a.status) +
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
    a.exports.map((x) => option(x.key, keys(x) + (x.selected ? ' · Teaching' : ''), e.key)).join('') +
    '</select>'
  )
}

function attachCopy(select, label, fixedKey, noun = 'ID') {
  const selectedKey = () => fixedKey ?? select.value
  const button = document.createElement('button')
  button.className = 'copy-id'
  button.type = 'button'
  button.setAttribute('aria-label', label)
  button.innerHTML =
    '<svg width="15" height="15" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><rect x="5" y="5" width="9" height="9" rx="1.5"/><path d="M3 11H2a1 1 0 0 1-1-1V2a1 1 0 0 1 1-1h8a1 1 0 0 1 1 1v1"/></svg><span aria-live="polite">Copy ID</span>'
  const caption = button.lastElementChild
  let timer
  function reset() {
    clearTimeout(timer)
    caption.textContent = 'Copy ' + noun
    button.title = label + ' · ' + selectedKey()
  }
  reset()
  select.addEventListener('change', reset)
  button.onclick = async () => {
    const key = selectedKey()
    try {
      await navigator.clipboard.writeText(key)
      if (!button.isConnected || key !== selectedKey()) return
      clearTimeout(timer)
      caption.textContent = 'Copied'
      timer = setTimeout(reset, 1600)
    } catch {
      if (!button.isConnected || key !== selectedKey()) return
      const dialog = document.createElement('dialog')
      dialog.className = 'manual-copy'
      dialog.innerHTML =
        '<form method="dialog"><label>Copy the selected ' + noun + ' with ⌘C or Ctrl+C<input readonly></label><button>Done</button></form>'
      const field = dialog.querySelector('input')
      field.value = key
      dialog.onclose = () => dialog.remove()
      document.body.append(dialog)
      dialog.showModal()
      field.select()
    }
  }
  select.after(button)
  return button
}
const details = (title, html, open = false) =>
  html
    ? '<details ' + (open ? 'open' : '') + '><summary>' + esc(title) + '</summary>' + html + '</details>'
    : ''
const path = (p) => (p ? '<code>' + esc(p) + '</code>' : '')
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

function info(a, e) {
  const prov = e.provenance || {}
  const evidence = e.reviews
    .map(
      (r) =>
        '<article><strong>' +
        esc(r.task) +
        '</strong><p>' +
        esc([r.reviewer, r.date].filter(Boolean).join(' · ')) +
        '</p>' +
        r.scores
          .map((s, i) =>
            metric(
              ['Fidelity', 'Form', 'Readability', 'Economy'][i],
              s === null ? 'Unrated' : s + ' / 4',
            ),
          )
          .join('') +
        r.views
          .filter((v) => v.url)
          .map(
            (v) =>
              '<a href="' +
              v.url +
              '" target="_blank" rel="noopener"><img class="evidence" alt="' +
              esc(v.label || 'Review image') +
              '" src="' +
              v.url +
              '"></a>' +
              (v.preview?.sha256 !== v.sha256 ? '<small>Verified display copy</small>' : ''),
          )
          .join('') +
        path(r.owner) +
        '</article>',
    )
    .join('')
  return (
    guidance(e) +
    '<h3>Current export</h3>' +
    (e.status
      ? '<a class="similar-link" href="' + link('similar', e.key) + '">Find similar assets →</a>'
      : '') +
    metric('Revision', e.revision) +
    metric('Default', a.default) +
    metric('Lifecycle', e.status) +
    metric('Release', e.version) +
    metric('Use', e.selected ? 'Teaching selection' : e.role) +
    metric(e.checkoutPath ? 'Recovery cache' : 'Local file', e.storage) +
    metric('Delivery', e.listed ? 'Indexed' : '') +
    metric('Size', e.bytes && size(e.bytes)) +
    metric('Triangles', e.triangles && count(e.triangles)) +
    metric('Coordinates', e.frame?.convention) +
    metric('Axes', e.frame?.axes?.join(' · ')) +
    '<p>' +
    esc(e.reason || a.description) +
    '</p>' +
    details('Review evidence · ' + e.reviews.length, evidence, true) +
    details(
      'Named parts · ' + e.parts.length,
      e.parts.map((p) => '<p>' + esc(p.label) + '</p>').join(''),
    ) +
    details(
      'Used by · ' + e.uses.length,
      e.uses.map((u) => '<p>' + esc(u.stage) + ' · ' + esc(u.title) + '</p>' + path(u.owner)).join(''),
    ) +
    details(
      'Source and recipe',
      '<p>' +
        esc(prov.source) +
        '</p><p>' +
        esc(prov.license) +
        '</p>' +
        path(e.recipe) +
        path(a.guide) +
        path(a.owner) +
        path(e.path) +
        path(e.sha256) +
        path(e.recovery?.route || e.recovery?.member),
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
    items
      .filter((x) => x.collection === a.collection || x === a)
      .map(tile)
      .join('') +
    '</div></section><aside class="info">' +
    info(a, e) +
    '</aside></div>'
  $('#primary').onchange = (ev) => (location.hash = link('inspect', a.id, ev.target.value))
  attachCopy($('#primary'), 'Copy ID')
  const activeTile = $$('#rail .tile').find((tile) => tile.querySelector('img').dataset.id === a.id)
  if (activeTile) {
    activeTile.setAttribute('aria-current', 'true')
    activeTile.scrollIntoView({ block: 'nearest', inline: 'center' })
  }
  observe()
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
                : 'No local model · ' + row.storage,
          ) +
          '</p>'
      if (url) host.firstChild.onerror = () => (host.textContent = 'Preview unavailable')
      tools.textContent =
        (view(row)?.url ? (row.relatedView ? 'Related revision preview · ' : 'Saved evidence · ') : '') +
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
    secondary.innerHTML = candidates.map(({ x, y }) => option(y.key, x.title + ' · ' + keys(y))).join('')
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
          y.upstream?.some((r) => r.asset === a.id && r.revision === e.revision && r.export === e.id),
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
        u.title,
        '<p>' +
          esc(u.stage) +
          ' · ' +
          esc(u.id) +
          '</p>' +
          path(u.owner) +
          (links ? '<h3>Also used here</h3>' + links : ''),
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
    (children + users || '<p>No indexed users</p>') +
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
function maintenance() {
  const rows = items.flatMap((a) => a.findings.map((f) => ({ a, f })))
  main.innerHTML =
    '<section class="scroll"><h1>Maintenance</h1><p>Checks need investigation. A missing reader alone cannot establish safe retirement. <a href="#similar">Review similar assets →</a> · <a href="#similar/maintenance">Maintenance plan →</a></p><div class="filters"><select aria-label="Filter findings" id="kind">' +
    option('', 'All findings') +
    [...new Set(rows.map((r) => r.f.kind))].map((k) => option(k, k)).join('') +
    '</select></div><div id="issues"></div>' +
    details(
      'Outside the registry · ' + data.unregistered.length,
      data.unregistered.map((r) => metric(r.role, r.path)).join(''),
    ) +
    '</section>'
  const update = () =>
    ($('#issues').innerHTML =
      rows
        .filter(({ f }) => !$('#kind').value || f.kind === $('#kind').value)
        .map(
          ({ a, f }) =>
            '<a class="issue" href="' +
            link('inspect', a.id, a.exports.find((e) => e.key === f.key || e.path === f.evidence)?.key) +
            '">' +
            label(f.severity) +
            '<strong>' +
            esc(a.title) +
            '</strong><span>' +
            esc(f.kind) +
            ' · ' +
            esc(f.message) +
            path(f.evidence) +
            '</span></a>',
        )
        .join('') || '<p>No findings</p>')
  $('#kind').onchange = update
  update()
}
function route() {
  if (!items.length) return
  abort?.abort()
  abort = new AbortController()
  const [page, id, key, presentation] = location.hash
    .slice(1)
    .split('/')
    .map((v) => {
      try {
        return decodeURIComponent(v)
      } catch {
        return v
      }
    })
  const a = id ? find(id) : current || items[0]
  const e = key ? a?.exports.find((y) => y.key === key) : !id && current === a ? focusKey : a?.exports[0]
  $$('nav a').forEach((el) => {
    const active =
      el.dataset.page === (['relationships', 'maintenance', 'similar'].includes(page) ? page : 'library')
    el.toggleAttribute('aria-current', active)
    if (el.dataset.page === 'relationships') el.href = link('relationships', a?.id, e?.key)
  })
  if (!page) library()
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
          })
      })
      .catch((error) => {
        if (!signal.aborted)
          main.innerHTML = '<p class="empty">' + esc(error.message) + ' · Refresh to retry.</p>'
      })
  } else if (page === 'maintenance') maintenance()
  else if (!a || !e)
    main.innerHTML = '<p class="empty">Unknown export. <a href="#">Return to library</a></p>'
  else {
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
    data = await response.json()
    items = data.items
    for (const a of items)
      a.search = [
        a.title,
        a.id,
        a.collection,
        ...a.exports.flatMap((e) => [
          e.key,
          e.path,
          e.provenance?.source,
          ...e.parts.map((p) => p.label),
        ]),
      ]
        .join(' ')
        .toLowerCase()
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
    current = find(current?.id)
    focusKey = current?.exports.find((e) => e.key === focusKey?.key) ?? current?.exports[0]
    notice.textContent = ''
    route()
  } catch (err) {
    notice.textContent = err.message + ' · Refresh to retry.'
    if (!data) main.innerHTML = ''
  } finally {
    btn.disabled = false
  }
}
$('#refresh').onclick = () => refresh(true)
window.addEventListener('hashchange', route)
refresh(false)
