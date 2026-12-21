const esc = (t) =>
  String(t).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;')
const names = ['Focal', 'Pair'],
  symbols = ['done', 'flag', 'revisit']
let mode = 0,
  idx = 0,
  variant = 0,
  clinical = 0,
  overlay = false,
  original = false,
  hold = false,
  scope = 0,
  side = 'control',
  zoom = '',
  shortcuts = true
// Narrow windows use drawers. Laptops reserve space for guidance first.
const defaultRails = () => (innerWidth <= 825 ? 0 : innerWidth < 1200 ? 2 : 3)
let rails = 0,
  restore = 3
const grouped = views.map((v) => {
  const byId = new Map()
  for (const group of v.variantGroups || []) {
    const comparison = { ...v, ...group }
    for (const id of group.ids) byId.set(id, comparison)
  }
  return byId
})
const atVariant = (i, j) => grouped[i].get(views[i].choices[j].scan.id) || views[i]
const acquisitions = (i) => (views[i].acquisition ? [views[i], ...(views[i].variantGroups || [])] : [])
const visibleVariants = () =>
  r().choices.flatMap((_, j) => (!r().acquisition || atVariant(idx, j) === r() ? [j] : []))
function changeAcquisition(entry) {
  if (!entry || entry.acquisition.id === r().acquisition.id) return
  variant = views[idx].choices.findIndex((c) => c.scan.id === entry.initial)
  clinical = 0
  original = hold = false
  if (!arm().scan.overlay) overlay = false
  if (!r().target?.overlay) trace = false
  active = 'scan'
  draw()
  sync(true)
  announce([entry.acquisition.label, entry.acquisition.status, code('scan')].join(' · '))
}
const r = () => atVariant(idx, variant),
  arm = () => r().choices[variant],
  ref = () => r().clinical[clinical],
  flipped = () => !!arm().control && original !== hold
const secondary = () =>
  (side === 'control' && !arm().control) || (side === 'target' && !r().target) ? 'clinical' : side

let statusFilter = 0,
  search = ''
const indexById = new Map(views.map((v, i) => [v.id, i]))
function initialVariant(i) {
  const v = views[i],
    openings = scopes[scope].openings
  const match = search.trim() && acquisitions(i).find((entry) => matchesAcquisition(entry))
  const id = match ? match.initial : openings && Object.hasOwn(openings, v.id) ? openings[v.id] : v.initial
  return v.choices.findIndex((c) => c.scan.id === id)
}
const matchesAcquisition = (v) =>
  [
    v.acquisition?.id,
    v.acquisition?.alias,
    v.acquisition?.label,
    v.acquisition?.status,
    v.group,
    v.context,
    ...v.flags,
  ]
    .join(' ')
    .toLowerCase()
    .includes(search.trim().toLowerCase())
const ids = () =>
  scopes[scope].ids
    .map((id) => indexById.get(id))
    .filter((i) => {
      const v = atVariant(i, initialVariant(i))
      return (
        (!statusFilter || notes[i].mark === statusFilter - 2) &&
        (matchesAcquisition(v) ||
          [v.id, v.title, v.group, v.question].join(' ').toLowerCase().includes(search.trim().toLowerCase()))
      )
    })

function button(id, body, label = '', pressed = null, attrs = '') {
  return `<button id="${id}" ${label ? `aria-label="${esc(label)}" title="${esc(label)}"` : ''} ${pressed === null ? '' : `aria-pressed="${pressed}"`} ${attrs}>${body}</button>`
}
function dropdown(id, label, values, selected, keys = values.map((_, i) => i)) {
  return `<div class="picker"><select id="${id}" aria-label="${label}">${values.map((t, i) => `<option value="${esc(keys[i])}" ${i === selected ? 'selected' : ''}>${esc(t)}</option>`).join('')}</select>${icon('down')}</div>`
}
function key(t) {
  return shortcuts ? `<kbd>${t}</kbd>` : ''
}
function announce(text) {
  $('announce').textContent = text
}
function drawHeader() {
  const toggle = (id, bit, dir, name, k) =>
    button(
      id,
      icon(dir) + `<span>${name}</span>` + key(k),
      `${name} · ${rails & bit ? 'Hide' : 'Show'}`,
      null,
      `aria-controls="${id === 'left' ? 'queue' : 'inspector'}" aria-expanded="${!!(rails & bit)}"`,
    )
  document.querySelector('header').innerHTML =
    `<div class="line">${toggle('left', 1, 'left', 'Queue', '[')}<div class="brand">${icon('logo')} ${esc(deck.title)} <small>Local preview</small></div></div>
 <div class="modes" role="group" aria-label="Comparison layout">${names.map((n, i) => button('mode' + i, icon(['focal', 'B'][i]) + n, '', mode === i)).join('')}</div>
 <div class="line">${button('link', icon('link') + '<span>Copy link</span>', 'Copy link to this comparison')}${button('fullscreen', icon(rails ? 'expand' : 'restore'), rails ? 'Hide both panels (F)' : 'Restore panels (F)', !rails)}${button('help', icon('key'), 'Keyboard shortcuts (?)')}${toggle('right', 2, 'right', 'Inspector', ']')}</div>`
  document.body.dataset.rails = rails
  $('queue').hidden = !(rails & 1)
  $('inspector').hidden = !(rails & 2)
  document.title = `${names[mode]} · ${r().title} — ${deck.title}`
}

function drawQueue() {
  const order = ids(),
    count = order.filter((i) => notes[i].mark >= 0).length
  const y = $('rows')?.scrollTop || 0
  const searchFocus = document.activeElement.id === 'find'
  const selection = searchFocus ? $('find').selectionStart : 0
  const row = (i) => {
    const v = i === idx && views[i].acquisition ? r() : atVariant(i, initialVariant(i)),
      image = v.acquisition ? v.choices.find((c) => c.scan.id === v.initial) : v.choices[initialVariant(i)],
      s = notes[i].mark
    return button(
      'row' + i,
      `<img loading="lazy" src="${esc(image.scan.src)}" alt=""><span><small>${esc(v.group)}${v.acquisition && v.variantGroups ? ' · ' + (1 + v.variantGroups.length) + ' acquisitions' : ''}</small><b>${esc(v.title)}</b>${v.summary ? '<small class="summary">' + esc(v.summary) + '</small>' : ''}${!v.target ? '<em>Target unavailable</em>' : ''}</span>${s === -1 ? '' : icon(symbols[s])}`,
      `${v.group} · ${v.title} · ${v.summary ? v.summary + ' · ' : ''}${outcomes[s] || 'Unmarked'}`,
      null,
      `aria-current="${idx === i}" data-view="${esc(v.id)}"`,
    )
  }
  $('queue').innerHTML =
    `<div class="qhead"><div class="between"><b>Queue</b><small>${count} / ${order.length} marked</small></div>
 <progress max="${order.length || 1}" value="${count}" aria-label="Marked in current list"></progress>
 ${dropdown(
   'scope',
   'Filter queue',
   scopes.map((s) => s.name + ' · ' + s.ids.length),
   scope,
   scopes.map((s) => s.name),
 )}
 ${dropdown('filter', 'Review status', ['Any status', 'Unmarked', ...outcomes], statusFilter)}
 <input type="search" id="find" aria-label="Find a view" placeholder="Find a view…" value="${esc(search)}">
 </div><div id="rows">${order.map(row).join('') || '<p>No matching views</p>' + button('clear', 'Clear filters')}</div>
 <div class="qfoot"><div class="line">${button('export', icon('export') + 'Notes', 'Export notes as JSON')}${button('marks', 'Marks', 'Export marks as JSON')}</div><small>${views[0].acquisition ? order.length + ' ' + esc(labels.subject) + (order.length === 1 ? '' : 's') + ' · ' + order.reduce((n, i) => n + acquisitions(i).length, 0) + ' acquisition' + (order.length === 1 && acquisitions(order[0]).length === 1 ? '' : 's') : views.length + ' view' + (views.length === 1 ? '' : 's') + ' · ' + views.filter((v) => v.target).length + ' paired · Private marks'}</small></div>`
  $('rows').scrollTop = y
  $('row' + idx)?.scrollIntoView({ block: 'nearest' })
  if (searchFocus) {
    focus('find')
    $('find').setSelectionRange(selection, selection)
  }
}
function filterViews() {
  const order = ids()
  if (order.length && !order.includes(idx)) changeView(order[0], false)
  else if (
    order.length &&
    search.trim() &&
    r().acquisition &&
    !matchesAcquisition(r()) &&
    matchesAcquisition(atVariant(idx, initialVariant(idx)))
  )
    changeView(idx, false, true)
  else {
    drawQueue()
    drawStage()
  }
  sync()
}
function drawInspector() {
  const v = r(),
    n = notes[idx]
  const detail = (d) => `<details><summary>${esc(d.title)}</summary><p>${esc(d.body)}</p></details>`
  $('inspector').innerHTML = `<div class="reading">
 <div class="between"><b>Review</b><small>${esc(v.context)}</small></div>
 ${v.acquisition ? `<div class="acq-context"><b>${esc(v.acquisition.status)}</b><span>${esc(v.acquisition.id)}</span></div>` : ''}
 <div class="flags">${v.flags.map((t) => `<span>${esc(t)}</span>`).join('')}</div>
 <section><div class="between"><h2>What to check</h2>
  ${v.evidence ? `<a class="evidence" href="${esc(v.evidence)}" target="_blank" rel="noopener">Open evidence ↗</a>` : ''}
 </div><p>${esc(v.check)}</p></section>
 <section class="limit"><h2>Review limit</h2><p>${esc(v.limit)}</p></section>
 ${v.details.map(detail).join('')}
 <details><summary>${esc(labels.clinical)} source</summary><p id="credit">${esc(ref().credit)}</p></details>
 </div>
 <div class="dock"><div class="between"><label for="note">${v.acquisition && v.variantGroups ? 'Shared ' + esc(labels.subject) + ' note' : 'Review note'}</label><small id="status" role="status"></small></div>
 <textarea id="note" placeholder="Add a private note…" rows="2">${esc(n.text)}</textarea>
 <div class="marks">${outcomes.map((t, i) => button('mark' + i, t + key(i + 1), t, n.mark === i)).join('')}</div></div>`
  storageStatus('Local only')
}
function draw() {
  drawHeader()
  drawQueue()
  drawStage()
  drawInspector()
}
function changeView(i, push = true, reset = false) {
  if (i == null || (i === idx && !reset)) return
  idx = i
  variant = initialVariant(i)
  clinical = 0
  overlay = trace = original = hold = false
  active = 'scan'
  draw()
  sync(push)
  announce(r().title + ' · ' + labels.plain)
}
function leaveHold() {
  if (!hold) return
  hold = false
  drawTiles()
}
function focus(id) {
  ;($(id) || $('stage')).focus({ preventScroll: true })
}
function act(id, fromKey = false) {
  const prevFocus = document.activeElement.id
  if (id === 'close' || id === 'big') {
    closeDialog()
    return
  }

  if (id === 'reset') {
    history.replaceState(null, '', location.pathname + location.search)
    loadRoute()
    return
  }
  if (invalid) return
  if (id === 'link')
    return copyValue(id, location.href.split('#')[0] + route(active, true), 'Comparison link copied')
  if (id.startsWith('copy-') || id === 'copyZoom') {
    const k = id === 'copyZoom' ? zoom : id.slice(5)
    return copyValue(id, reference(k), code(k) + ' copied')
  }
  if (id === 'overlay' || id === 'zoomLayer' || id === 'local' || id.startsWith('layer-')) {
    toggleLabels(id === 'local' ? active : id.startsWith('layer-') ? id.slice(6) : null)
    if (!zoom && pointer && !fromKey) focus('stage')
    return
  }
  leaveHold()
  if (id.startsWith('pick-')) return choosePanel(id.slice(5))
  if (id.startsWith('forward-') || id.startsWith('back-')) {
    rotate(id.split('-')[1], id.startsWith('forward-') ? 1 : -1)
    if (pointer) focus('stage')
    return
  }

  if (id.startsWith('acq-')) {
    changeAcquisition(acquisitions(idx)[+id.slice(4)])
    focus(pointer ? 'stage' : id)
    return
  }
  if (id === 'help') return showDialog('')
  if (id.startsWith('zoom-')) return showDialog(id.slice(5))
  if (id === 'clear') {
    search = ''
    statusFilter = 0
    filterViews()
    return
  }
  if (id === 'export' || id === 'marks') return exportRecords(id === 'marks')
  if (['left', 'right', 'fullscreen', 'write'].includes(id)) {
    if (id === 'fullscreen') {
      if (rails) {
        restore = rails
        rails = 0
      } else rails = restore
    }
    if (id === 'left') rails ^= 1
    if (id === 'right') rails ^= 2
    if (id === 'write') rails |= 2
    if (innerWidth <= 825 && rails === 3) rails = id === 'left' ? 1 : 2
    drawHeader()
    if (rails & 1) $('row' + idx)?.scrollIntoView({ block: 'nearest' })
    if (id === 'write') return focus('note')
    announce(
      (rails & 1 ? 'Queue open' : 'Queue hidden') +
        ', ' +
        (rails & 2 ? 'inspector open' : 'inspector hidden'),
    )
  }
  if (id.startsWith('mode')) {
    mode = +id.at(-1)
    if (mode && ['clinical', 'target'].includes(active) && !(active === 'target' && !r().target))
      side = active
    drawHeader()
    drawStage()
  }
  if (id === 'swap') {
    original = !original
    activate('scan')
    drawTiles()
  }

  if (id === 'prev' || id === 'next') {
    const order = ids()
    changeView(order[order.indexOf(idx) + (id === 'next' ? 1 : -1)])
  }
  if (id.startsWith('row')) {
    const row = +id.slice(3)
    changeView(row, true, r() !== atVariant(row, initialVariant(row)))
    if (innerWidth <= 825) {
      rails = 0
      drawHeader()
    }
  }

  if (/^mark[0-2]$/.test(id)) {
    const n = notes[idx],
      j = +id.at(-1)
    n.mark = n.mark === j ? -1 : j
    save(markKey(idx), outcomes[n.mark] || '')
    announce(r().title + ' · ' + (outcomes[n.mark] || 'Unmarked'))
    if (!ids().length) {
      statusFilter = 0
      search = ''
    }
    if (!ids().includes(idx)) changeView(ids()[0])
    else {
      drawQueue()
      drawStage()
      for (let i = 0; i < 3; i++) $('mark' + i).setAttribute('aria-pressed', n.mark === i)
    }
  }
  focus(fromKey && prevFocus ? prevFocus : fromKey || pointer ? 'stage' : id)
}

function run(id, fromKey = false) {
  act(id, fromKey)
  sync()
}
function notePanel(e) {
  const fig = e.target.closest('figure')
  if (fig && !invalid) activate(fig.dataset.kind)
}
$('skip').onclick = (e) => {
  e.preventDefault()
  focus('stage')
}
app.addEventListener('focusin', notePanel)
app.addEventListener('pointerdown', notePanel)
let pointer = false

document.addEventListener('pointerdown', () => (pointer = true))
document.addEventListener('click', (e) => {
  const b = e.target.closest('button')
  if (b) run(b.id)
  if (e.target === dialog) {
    const bounds = dialog.getBoundingClientRect()
    if (
      e.clientX < bounds.left ||
      e.clientX > bounds.right ||
      e.clientY < bounds.top ||
      e.clientY > bounds.bottom
    )
      closeDialog()
  }
})

document.addEventListener('input', (e) => {
  if (e.target.id === 'note') {
    notes[idx].text = e.target.value
    save(noteKey(idx), e.target.value)
  }
  if (e.target.id === 'find') {
    search = e.target.value
    filterViews()
  }
  if (e.target.type === 'range') {
    const k = e.target.id.slice(6)
    if (pointer) {
      // Keep the live native slider mounted for the entire pointer drag.
      const slider = e.target,
        j = Number(slider.value)
      if (k === 'scan') {
        selectVariant(j)
        original = false
      } else {
        clinical = j
        $('credit').textContent = ref().credit
      }
      const old = $('tiles')
      if (!onScreen().every((kind) => old.querySelector('.' + kind))) {
        const departing = old.querySelector('figure:not(.scan)')
        if (departing) departing.outerHTML = tile(secondary())
      }
      const stay = slider.closest('figure')
      for (const kind of onScreen()) {
        const el = old.querySelector('.' + kind)
        if (!el) continue
        if (el !== stay) el.outerHTML = tile(kind)
        else {
          const t = document.createElement('template')
          t.innerHTML = tile(k)
          for (const sel of ['.tilehead', '.mat', '.caption'])
            el.querySelector(sel).replaceWith(t.content.querySelector(sel))
          slider.setAttribute('aria-valuetext', desc(k))
        }
      }
      sync()
    } else rotate(k, 0, +e.target.value)
  }
})

document.addEventListener('change', (e) => {
  const id = e.target.id
  if (id === 'enabled') {
    shortcuts = e.target.checked
    draw()
    return
  }
  if (id === 'compare') {
    active = side = e.target.value
    drawStage()
  }
  if (id === 'arm') {
    original = false
    rotate('scan', 0, e.target.selectedIndex)
  }
  if (e.target.type === 'range' && pointer) {
    drawStage()
    focus('stage')
  }
  if (id === 'scope') {
    const prior = initialVariant(idx)
    scope = e.target.selectedIndex
    search = ''
    statusFilter = 0
    if (ids().includes(idx) && (prior !== initialVariant(idx) || r() !== atVariant(idx, initialVariant(idx))))
      changeView(idx, false, true)
    else filterViews()
  }
  if (id === 'filter') {
    statusFilter = e.target.selectedIndex
    filterViews()
  }
  if (['scope', 'filter', 'arm', 'compare'].includes(id)) focus(pointer ? 'stage' : id)
  sync()
})
function closeDialog() {
  const origin = offlineDialog ? returnTo : zoom ? 'zoom-' + zoom : 'help'
  offlineDialog = false
  zoom = ''
  leaveHold()
  dialog.close()
  focus(pointer ? 'stage' : origin)
}
dialog.oncancel = (e) => {
  e.preventDefault()
  closeDialog()
}
window.addEventListener('keydown', (e) => {
  if (invalid) return
  const control = e.target.closest('button,summary,a')
  const typing = e.target.matches('input,textarea,select,[contenteditable]')
  if (e.key === 'Escape' && !dialog.open) {
    leaveHold()
    if (innerWidth <= 825 && !typing) {
      rails = 0
      drawHeader()
      sync()
    }
    focus('stage')
    return
  }
  if (e.key === 'Tab') {
    pointer = false
    leaveHold()
    return
  }
  if (e.target.type === 'range' && ['ArrowUp', 'ArrowDown'].includes(e.key)) {
    if (!e.ctrlKey && !e.metaKey && !e.altKey && shortcuts) {
      e.preventDefault()
      rotate(active, e.key === 'ArrowUp' ? -1 : 1)
    }
    return
  }
  if (
    e.isComposing ||
    (typing && e.target.type !== 'range') ||
    e.altKey ||
    e.ctrlKey ||
    e.metaKey ||
    !shortcuts ||
    (dialog.open && !zoom)
  )
    return
  if (e.target.type === 'range' && ['ArrowLeft', 'ArrowRight'].includes(e.key)) return
  if (e.code === 'Space') {
    if (control) return
    if ((zoom && zoom !== 'scan' && zoom !== 'control') || !arm().control) return
    e.preventDefault()
    if (!e.repeat && !hold) {
      hold = true
      drawTiles()
    }
    return
  }
  if (e.key === 'Enter') {
    pointer = false
    return
  }
  const k = e.key.toLowerCase()

  if (k === 'arrowup' || k === 'arrowdown') {
    e.preventDefault()
    if (!e.repeat) {
      leaveHold()
      rotate(zoom || active, k === 'arrowdown' ? 1 : -1)
    }
    return
  }
  if (dialog.open && k !== 'o') return
  if (k === 'a' && acquisitions(idx).length > 1) {
    e.preventDefault()
    if (!e.repeat) {
      const list = acquisitions(idx)
      const current = list.findIndex((a) => a.acquisition.id === r().acquisition.id)
      changeAcquisition(list[(current + (e.shiftKey ? -1 : 1) + list.length) % list.length])
      focus('stage')
    }
    return
  }
  if (['s', 'c', 't'].includes(k)) {
    e.preventDefault()
    choosePanel({ s: 'scan', c: 'clinical', t: 'target' }[k])
    return
  }
  if (k === 'o' && e.shiftKey) {
    e.preventDefault()
    if (!e.repeat) run('local', true)
    return
  }

  const id = {
    o: 'overlay',
    '[': 'left',
    ']': 'right',
    f: 'fullscreen',
    n: 'write',
    '?': 'help',
    1: 'mark0',
    2: 'mark1',
    3: 'mark2',
    arrowleft: 'prev',
    arrowright: 'next',
  }[k]
  if (!id) return
  e.preventDefault()
  if (!e.repeat) run(id, true)
})
window.addEventListener('keyup', (e) => {
  if (e.code === 'Space') leaveHold()
})
window.addEventListener('blur', leaveHold)
document.addEventListener('visibilitychange', () => {
  if (document.hidden) leaveHold()
})
window.addEventListener(
  'error',
  (e) => {
    if (e.target instanceof HTMLImageElement && e.target.isConnected) {
      const message = 'Missing evidence. Restore the pinned files and reload.'
      if ($('fault')) $('fault').textContent = message
      if (dialog.open) notify(message)
    }
  },
  true,
)
window.addEventListener('hashchange', loadRoute)
loadRoute()
