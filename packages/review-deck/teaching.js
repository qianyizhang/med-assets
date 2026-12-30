'use strict'
const $ = (id) => document.getElementById(id)
const { items, levels, layer, title, revision } = JSON.parse($('review').textContent)
const controls = $('filter'),
  refSelect = document.createElement('select')
refSelect.id = 'referenceChoice'
refSelect.setAttribute('aria-label', 'Reference example')
const scope = document.createElement('span')
$('refTools').append(scope, refSelect)
$('title').textContent = title
$('revision').textContent = revision
controls.add(new Option('All ' + items.length, ''))
for (const name of [...levels].reverse()) {
  const count = items.filter((v) => v.severity === name).length
  if (count) controls.add(new Option(count + ' ' + name.toLowerCase(), name))
}
let current, queue, position
function image(id, src, alt, box) {
  const el = $(id),
    tag = el.nextElementSibling
  tag.classList.toggle('active', !!box)
  if (box) {
    const [x, y, w, h] = box
    Object.assign(tag.style, { left: x - w / 2 + '%', top: y - h / 2 + '%', width: w + '%', height: h + '%' })
  }
  el.alt = alt
  if (el.getAttribute('src') !== src) el.src = src
  $('locate').disabled = !document.querySelector('.marker.active')
}
function resize() {
  for (const id of ['reference', 'scan']) {
    const el = $(id),
      photo = el.parentElement,
      mat = photo.parentElement
    if (!el.naturalWidth) continue
    const ratio = el.naturalWidth / el.naturalHeight,
      w = Math.min(mat.clientWidth, mat.clientHeight * ratio)
    photo.style.width = w + 'px'
    photo.style.height = w / ratio + 'px'
  }
}
function keepSelected() {
  const nav = $('queue'),
    here = nav.querySelector('[aria-current]')
  if (!here) return
  if (innerWidth > 920) {
    nav.scrollLeft = 0
    if (here.offsetTop + here.offsetHeight > nav.scrollTop + nav.clientHeight)
      nav.scrollTop = here.offsetTop + here.offsetHeight - nav.clientHeight + 8
    if (here.offsetTop < nav.scrollTop) nav.scrollTop = here.offsetTop - 8
  } else nav.scrollLeft = here.offsetLeft - 5
}
window.addEventListener('resize', () => {
  resize()
  keepSelected()
})
for (const id of ['reference', 'scan']) $(id).onload = resize
function showReference() {
  const ref = current.references[refSelect.selectedIndex]
  $('refLabel').className = ref.kind
  $('refLabel').textContent = ref.label
  scope.textContent = ref.scope
  $('look').textContent = ref.look
  image('reference', ref.src, ref.label + ' · ' + current.title, ref.locator)
}
function showVariant() {
  const v = current.variants[$('variant').selectedIndex]
  const overlay = !!v.overlay && $('map').getAttribute('aria-pressed') === 'true'
  $('map').hidden = !v.overlay
  $('map').setAttribute('aria-pressed', String(overlay))
  $('map').textContent = overlay ? 'Plain image' : layer
  const role = { current: 'Current view', neighbor: 'Neighboring view', trial: 'Exploratory trial' }[v.role]
  $('rightLabel').textContent = role
  $('rightType').textContent = overlay ? layer : v.role === 'current' ? 'Saved' : 'Comparison'
  image('scan', overlay ? v.overlay : v.src, current.title + ' · ' + v.label, v.locator)
  $('problem').textContent = v.role === 'current' ? current.limit : v.observation
}
function sources() {
  const area = $('sourceText')
  area.replaceChildren()
  for (const r of current.references) {
    const p = document.createElement('p')
    const label = document.createElement(r.url ? 'a' : 'b')
    label.textContent = r.label
    if (r.url) {
      label.href = r.url
      label.target = '_blank'
      label.rel = 'noreferrer'
    }
    p.append(label, ' · ' + r.credit)
    area.append(p)
  }
  for (const d of current.details) {
    const p = document.createElement('p'),
      name = document.createElement('b')
    name.textContent = d.title
    p.append(name, ' · ' + d.body)
    area.append(p)
  }
}
function draw() {
  const id = location.hash.slice(1)
  current = id ? items.find((v) => v.id === id) : items[0]
  if (!current) {
    $('app').hidden = true
    $('app').style.display = 'none'
    $('deck').target = '_self'
    $('deck').href = 'index.html'
    $('deck').textContent = 'Unknown view · Open the queue'
    return
  }
  $('app').hidden = false
  $('app').style.display = ''
  $('deck').target = '_blank'
  $('deck').textContent = 'Evidence deck ↗'
  if (controls.value && current.severity !== controls.value) controls.value = ''
  queue = items.filter((v) => !controls.value || v.severity === controls.value)
  position = queue.indexOf(current)
  const nav = $('queue')
  nav.replaceChildren()
  let group
  for (const v of queue) {
    if (group !== v.group) {
      const h = document.createElement('h3')
      h.textContent = v.group
      nav.append(h)
      group = v.group
    }
    const a = document.createElement('a'),
      dot = document.createElement('i')
    a.href = '#' + v.id
    a.title = v.severity + ' · ' + v.title
    a.setAttribute('aria-label', a.title)
    dot.className = 's' + (levels.indexOf(v.severity) + 1)
    a.append(v.title, dot)
    if (v === current) a.setAttribute('aria-current', 'page')
    nav.append(a)
  }
  keepSelected()
  for (const k of ['question', 'cause', 'test']) $(k).textContent = current[k]
  $('severity').textContent = 'Saved view · ' + current.severity
  $('pass').textContent = current.recheck
  $('reason').textContent = current.confidence
  $('trail').textContent = current.title
  $('position').textContent = position + 1 + ' / ' + queue.length
  $('prev').disabled = position === 0
  $('next').disabled = position === queue.length - 1
  $('severity').className = 's' + (levels.indexOf(current.severity) + 1)
  $('deck').href = 'deck.html#' + current.id
  document.title = current.title + ' · ' + title
  $('sources').open = false
  $('variant').replaceChildren(...current.variants.map((v) => new Option(v.label, v.id)))
  $('variant').value = current.initial
  $('map').setAttribute('aria-pressed', 'false')
  refSelect.replaceChildren(...current.references.map((r) => new Option(r.label)))
  refSelect.hidden = current.references.length < 2
  showReference()
  showVariant()
  sources()
  window.scrollTo(0, 0)
}
function go(step) {
  const v = queue[position + step]
  if (v) location.hash = v.id
}
$('prev').onclick = () => go(-1)
$('next').onclick = () => go(1)
controls.onchange = () => {
  const first = items.find((v) => v.severity === controls.value)
  if (first && current?.severity !== controls.value) location.hash = first.id
  else draw()
}
refSelect.onchange = showReference
$('variant').onchange = showVariant
$('map').onclick = () => {
  $('map').setAttribute('aria-pressed', String($('map').getAttribute('aria-pressed') !== 'true'))
  showVariant()
}
$('locate').onclick = () => {
  const active = document.body.classList.toggle('highlight')
  $('locate').setAttribute('aria-pressed', String(active))
  $('locate').textContent = active ? 'Hide locators' : 'Locate landmarks'
}
$('severity').onclick = $('help').onclick = () => $('rubric').showModal()
for (const [but, id, lab, txt] of [
  ['scanOpen', 'scan', 'rightLabel', 'problem'],
  ['refOpen', 'reference', 'refLabel', 'look'],
])
  $(but).onclick = () => {
    $('zoomTitle').textContent =
      current.title +
      ' · ' +
      $(lab).textContent +
      (id === 'scan' ? ' · ' + current.variants[$('variant').selectedIndex].label : '')
    $('zoomImage').src = $(id).src
    $('zoomImage').alt = $(id).alt
    $('zoomCaption').textContent = $(txt).textContent + (id === 'reference' ? ' ' + scope.textContent : '')
    $('zoom').showModal()
  }
window.addEventListener('hashchange', draw)
document.addEventListener('keydown', (e) => {
  if (
    !current ||
    e.ctrlKey ||
    e.altKey ||
    e.metaKey ||
    e.target.closest('select,dialog,input,textarea') ||
    document.querySelector('dialog[open]')
  )
    return
  if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
    e.preventDefault()
    go(e.key === 'ArrowLeft' ? -1 : 1)
  }
})
draw()
