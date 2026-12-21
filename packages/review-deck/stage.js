function frame(kind) {
  if (kind === 'scan') return flipped() ? arm().control : arm().scan
  if (kind === 'control') return flipped() ? arm().scan : arm().control
}
function title(kind) {
  return kind === 'clinical'
    ? labels.clinical
    : kind === 'target'
      ? labels.target
      : (kind === 'scan') !== flipped()
        ? labels.scan
        : labels.control
}
function desc(kind) {
  if (kind === 'clinical') return ref().label
  if (kind === 'target') return r().target?.label || 'No substitute'
  const same =
    kind === 'control' &&
    arm().control &&
    (overlay
      ? arm().scan.layerDigest === arm().control.layerDigest
      : arm().scan.digest === arm().control.digest)
  return (
    frame(kind).label +
    (same ? ' · Identical file' : '') +
    (frame(kind).overlay ? ' · ' + (overlay ? labels.layer : labels.plain) : '')
  )
}
function imageMarkup(kind) {
  const img = (src, alt, cls = '') => `<img class="${cls}" src="${esc(src)}" alt="${esc(alt)}">`
  if (kind === 'clinical') {
    const { src, label, box } = ref()
    const alt = title(kind) + ' · ' + label
    if (!box || !CSS.supports('object-view-box', 'xywh(0px 0px 1px 1px)')) return img(src, alt)
    // Fit the panel itself so adjacent panels never appear in the letterbox.
    const region = box.map((value) => value + 'px').join(' ')
    return `<span class="detail"><img src="${esc(src)}" alt="${esc(alt)}"
      style="object-view-box:xywh(${region});--ratio:${box[2] / box[3]}"></span>`
  }
  if (kind === 'target')
    return img(r().target.src, title(kind)) + (trace ? img(r().target.overlay, 'Target labels', 'mask') : '')
  const a = frame(kind)
  return img(overlay ? a.overlay : a.src, title(kind) + ' · ' + a.label)
}

function activate(k) {
  if (!onScreen().includes(k)) return
  active = k
  document.querySelectorAll('figure').forEach((f) => f.classList.toggle('active', f.dataset.kind === k))
  const text = $('sequenceHint')
  if (text)
    text.textContent =
      lengthOf(k) > 1 ? 'Rotate ' + (k === 'clinical' ? 'reference' : 'variant') : 'Single image'
  sync()
}
const lengthOf = (k) => (k === 'clinical' ? r().clinical.length : k === 'scan' ? visibleVariants().length : 1)
const pos = (k) => (k === 'clinical' ? clinical : visibleVariants().indexOf(variant))
function selectVariant(j) {
  const prior = r()
  variant = visibleVariants()[j]
  if (r() !== prior) {
    clinical = 0
    original = hold = false
    if (!r().target?.overlay) trace = false
    drawInspector()
  }
  if (!arm().control) original = false
  if (!arm().scan.overlay) overlay = false
}
function rotate(k, delta, value) {
  const len = lengthOf(k)
  if (len < 2) {
    announce('Only one ' + title(k).toLowerCase() + ' available')
    return
  }
  const keep = document.activeElement.id
  const j = value ?? (pos(k) + delta + len) % len
  if (k === 'clinical') {
    clinical = j
    $('credit').textContent = ref().credit
  } else selectVariant(j)
  active = k
  drawStage()
  if (keep && $(keep)) focus(keep)
  sync()
  announce(`${code(k)} · ${j + 1} of ${len} · ${desc(k)}`)
}
const hasLayer = (k) => (k === 'target' ? !!r().target?.overlay : k !== 'clinical' && !!arm().scan.overlay)
function toggleLabels(k) {
  if (k && !hasLayer(k)) {
    notify('No overlay for this panel')
    return
  }
  if (k === 'target') trace = !trace
  else if (k) overlay = !overlay
  else {
    const next = !complete()
    overlay = !!arm().scan.overlay && next
    trace = !!r().target?.overlay && next
  }
  drawTiles()
  sync()
  announce(
    k ? title(k) + ' labels ' + (layer(k) ? 'on' : 'off') : complete() ? 'Overlays on' : 'Overlays off',
  )
}
function choosePanel(k) {
  if (mode && k !== 'scan' && k !== secondary()) {
    if (k === 'target' && !r().target) {
      notify('Target unavailable')
      return
    }
    side = k
    drawStage()
  }
  activate(k)
  focus('stage')
  announce(title(k) + ' · ' + code(k))
}

function stepper(k) {
  const n = lengthOf(k)
  if (n < 2) return ''
  const count = pos(k) + 1 + ' / ' + n
  const choices = visibleVariants().map((j) => r().choices[j])
  const position =
    k === 'scan'
      ? `<div class="position"><span aria-hidden="true">${count}${icon('down')}</span>
  ${dropdown(
    'arm',
    'Image variant',
    choices.map((c) => c.scan.label),
    pos(k),
    choices.map((c) => c.scan.id),
  )}</div>`
      : `<span>${count}</span>`
  return `<div class="step">${button('back-' + k, icon('back'), 'Previous ' + title(k).toLowerCase())}${position}${button('forward-' + k, icon('next'), 'Next ' + title(k).toLowerCase())}</div>`
}

function panelTitle(k) {
  if (mode === 1 && k !== 'scan') {
    const roles = ['control', 'clinical', 'target'].filter(
      (role) => role === 'clinical' || (role === 'control' ? arm().control : r().target),
    )
    if (roles.length > 1)
      return dropdown('compare', 'Compare with', roles.map(title), roles.indexOf(k), roles)
  }
  const shortcut = k === 'control' ? '' : key({ clinical: 'C', scan: 'S', target: 'T' }[k])
  return button('pick-' + k, esc(title(k)) + shortcut, 'Focus ' + title(k))
}

function tile(k) {
  const empty = k === 'target' && !r().target,
    n = lengthOf(k),
    label = title(k)
  const layerButton =
    k !== 'control' && hasLayer(k)
      ? button(
          'layer-' + k,
          icon('overlay'),
          k === 'target' ? 'Target overlay' : title(k) + ' overlay · linked to comparison',
          layer(k),
        )
      : ''
  const seek =
    n > 1
      ? `<input type="range" min="0" max="${n - 1}" value="${pos(k)}" aria-label="${esc(label)} sequence" aria-valuetext="${esc(desc(k))}" id="range-${k}">`
      : ''
  return `<figure class="${k}${k === active ? ' active' : ''}" data-kind="${k}" aria-label="${esc(label)}">
 <div class="tilehead">${panelTitle(k)}<div class="line">${stepper(k)}${layerButton}</div></div>
 ${empty ? `<div class="empty">${icon('info')}<b>Target unavailable</b><span>${esc(r().missing)}</span></div>` : button('zoom-' + k, imageMarkup(k) + icon('expand'), 'Enlarge ' + label, null, 'class="mat"')}
 <figcaption>${seek}<div class="caption"><span title="${esc(desc(k))}">${esc(desc(k))}</span>${empty ? '' : button('copy-' + k, '#' + esc(identity(k)) + icon('copy'), 'Copy reference · ' + code(k))}</div></figcaption></figure>`
}

function drawTiles() {
  const s = secondary(),
    keepId = document.activeElement.id
  $('tiles').innerHTML = tile('scan') + (mode === 0 ? tile('clinical') + tile('target') : tile(s))
  if ($('swap')) $('swap').setAttribute('aria-pressed', flipped())
  for (const id of ['overlay', 'zoomLayer'])
    if ($(id)) $(id).setAttribute('aria-pressed', complete() ? 'true' : overlay || trace ? 'mixed' : 'false')
  if (zoom) updateZoom()
  $('fault').textContent = ''
  if (keepId && $(keepId) && document.activeElement === document.body) focus(keepId)
}
function acquisitionPicker() {
  const list = acquisitions(idx)
  if (list.length < 2) return ''
  const choices = list.map(({ acquisition: a }, index) =>
    button('acq-' + index, esc(a.label), a.id + ' · ' + a.status, a.id === r().acquisition.id),
  )
  return `<div class="acquisitions line" role="group" aria-label="Acquisition"><small>Acquisition ${key('A')}</small>${choices.join('')}</div>`
}
function drawStage() {
  if (!onScreen().includes(active)) active = 'scan'
  const v = r(),
    order = ids(),
    i = order.indexOf(idx)
  $('stage').innerHTML =
    `<div class="intro"><div class="between"><h1>${esc(v.title)} <small>${esc(v.group)}</small></h1>
 <div class="step">${button('prev', icon('back'), 'Previous view', null, i > 0 ? '' : 'disabled')}<span>${i < 0 ? 'Outside filter' : i + 1 + ' / ' + order.length}</span>${button('next', icon('next'), 'Next view', null, i === order.length - 1 ? 'disabled' : '')}</div></div>
 <p>${esc(v.question)}</p>${acquisitionPicker()}</div>
 <div id="fault" role="alert"></div><div class="board"><div id="tiles" class="${names[mode].toLowerCase()}"></div></div>
 <div class="hints">
 ${shortcuts ? `<span>${key('↑')} ${key('↓')} <span id="sequenceHint">${lengthOf(active) > 1 ? 'Rotate ' + (active === 'clinical' ? 'reference' : 'variant') : 'Single image'}</span></span>` : ''}
 ${arm().control ? button('swap', shortcuts ? 'Swap · hold ' + key('Space') : 'Swap images', 'Swap primary and control', flipped()) : ''}
 ${hasLayer('scan') || hasLayer('target') ? button('overlay', icon('overlay') + 'All overlays ' + key('O'), 'Toggle all available overlays', complete()) : ''}
 ${shortcuts ? `<span>${key('←')} ${key('→')} Views</span><span>${key('F')} Focus</span>` : 'Shortcuts paused'}</div>`
  drawTiles()
  for (const item of [arm().scan, arm().control].filter(Boolean)) {
    for (const path of [item.src, item.overlay].filter(Boolean)) {
      const img = new Image()
      img.src = path
    }
  }
}
function updateZoom() {
  $('dlgtitle').textContent =
    title(zoom) +
    '  ·  ' +
    code(zoom) +
    (lengthOf(zoom) > 1 ? '    ' + (pos(zoom) + 1) + ' / ' + lengthOf(zoom) : '')
  $('big').innerHTML = imageMarkup(zoom)
  $('description').textContent =
    zoom === 'clinical' ? (ref().box ? ref().label + ' · ' : '') + ref().credit : desc(zoom)
}
function showDialog(kind) {
  zoom = kind
  dialog.className = kind ? 'zoom' : 'help'
  const close = button('close', icon('close'), 'Close')
  const help = [
    ...(views.some((v) => v.acquisition && v.variantGroups)
      ? [['A / Shift A', 'Next or previous acquisition in this view']]
      : []),
    ['S C T', 'Focus primary, reference or target'],
    ['↑  ↓', 'Previous or next variant in the active panel'],
    ['Shift O', 'Toggle the active overlay · paired scans stay linked'],
    ['←  →', 'Previous or next view'],
    ['[   ]', 'Toggle queue or inspector'],
    ['F', 'Hide or restore both panels'],
    ['O', 'Toggle all available labels'],
    ['Space', 'Hold to swap image and control'],
    ['1  2  3', 'Reviewed, Flagged, Revisit'],
    ['N', 'Write a note'],
    ['?', 'Keyboard shortcuts'],
    ['Esc', 'Close or leave the current control'],
  ]
  dialog.innerHTML = kind
    ? `<div class="between"><b id="dlgtitle"></b><div class="line"><span role="status" id="dialogStatus"></span>${button('copyZoom', icon('copy'), 'Copy image reference')}${!hasLayer(kind) ? '' : button('zoomLayer', icon('overlay') + 'Overlay ' + key('O'), 'Overlay all available labels', overlay)}${close}</div></div><button id="big" class="mat" aria-label="Close enlarged image"></button><p id="description"></p>`
    : `<div class="between"><h2 id="dlgtitle">Keyboard shortcuts</h2>${close}</div>${help.map(([k, v]) => `<div class="between"><span>${v}</span><kbd>${k}</kbd></div>`).join('')}
 <p>Space activates a keyboard-focused button. Press Esc to return to the comparison stage. Typing in a note leaves all shortcuts inactive.</p><label><input type="checkbox" id="enabled" ${shortcuts ? 'checked' : ''}> Enable review shortcuts</label>`
  if (kind) {
    updateZoom()
    if ($('zoomLayer'))
      $('zoomLayer').setAttribute('aria-pressed', complete() ? 'true' : trace || overlay ? 'mixed' : 'false')
  }
  dialog.showModal()
  if (kind) {
    $('dlgtitle').tabIndex = -1
    focus('dlgtitle')
  }
}
