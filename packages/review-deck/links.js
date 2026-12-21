let active = 'scan',
  trace = false,
  invalid = false,
  toastTimer,
  returnTo = '',
  offlineDialog = false
Object.assign(paths, {
  copy: 'M9 8h11v13H9zM15 5V3H4v13h2',
  link: 'M9 15l6-6m-4-2 2-2a4.5 4.5 0 1 1 6 6l-2 2m-4 4-2 2a4.5 4.5 0 1 1-6-6l2-2',
})
const layer = (k) => (k === 'target' ? trace : k === 'clinical' ? false : overlay)
const onScreen = () => (mode ? ['scan', secondary()] : ['scan', 'clinical', 'target'])
const nameOf = (k) =>
  k === 'clinical'
    ? labels.clinical.toLowerCase()
    : k === 'target'
      ? 'target'
      : (k === 'scan') !== flipped()
        ? labels.scan.toLowerCase().replaceAll(' ', '-')
        : 'control'
const identity = (k) =>
  k === 'clinical'
    ? ref().id
    : k === 'target'
      ? r().target?.digest.slice(0, 10) || 'unavailable'
      : frame(k).id
const code = (k) => nameOf(k) + '#' + identity(k)
const sourceDigest = (k) =>
  k === 'clinical' ? ref().digest : k === 'target' ? r().target.digest : frame(k).digest
const layerDigest = (k) => (k === 'target' ? r().target.layerDigest : frame(k).layerDigest)
const complete = () =>
  (!arm().scan.overlay || overlay) && (!r().target?.overlay || trace) && (overlay || trace)
function route(panel = active, peek = false) {
  const q = new URLSearchParams({
    view: r().id,
    layout: names[mode].toLowerCase(),
    simulation: arm().scan.id,
    clinical: ref().id,
    target: r().target?.digest.slice(0, 10) || 'missing',
  })
  if (r().acquisition) q.set('acquisition', r().acquisition.id)
  if (arm().control) q.set('control', arm().control.id)
  if (mode) q.set('with', secondary())
  if (peek ? flipped() : original) q.set('show', 'control')
  if (overlay || trace) q.set('layers', complete() ? 'all' : overlay ? 'scan' : 'target')
  q.set('panel', panel)
  q.set('scope', scopes[scope].name)
  q.set('rails', String(rails))
  q.set('v', snapshot)
  return '#' + q
}
function sync(push = false) {
  if (invalid) return
  const hash = route()
  if (hash !== location.hash) history[push ? 'pushState' : 'replaceState'](null, '', hash)
}
function loadRoute() {
  if (dialog.open) closeDialog()
  invalid = false
  hold = false
  statusFilter = 0
  search = ''
  const raw = location.hash.slice(1)
  // Earlier campaign links used just #view-id.
  const q = new URLSearchParams(raw)
  const legacy = raw && !raw.includes('=')
  const key = legacy ? [...q.keys()][0] : q.get('view')
  scope = raw ? scopes.findIndex((s) => s.name === q.get('scope')) : 0
  if (scope < 0) scope = scopes.length - 1
  const alias = key && views.flatMap((_, i) => acquisitions(i)).find((v) => v.acquisition.alias === key)
  const i = raw
    ? views.findIndex((v, j) => v.id === key || (alias && acquisitions(j).includes(alias)))
    : ids()[0]
  function lost(what) {
    invalid = true
    document.querySelector('header').textContent = deck.title
    $('queue').hidden = $('inspector').hidden = true
    $('stage').innerHTML =
      `<section class="lost"><h1>Comparison unavailable</h1><p>${esc(what)} does not match this deck. No substitute was selected.</p><code>${esc(location.hash.slice(1, 500))}</code>${button('reset', 'Open the queue')}</section>`
    document.title = 'Comparison unavailable'
  }
  if (q.get('v') !== snapshot && Object.hasOwn(deck.archives || {}, q.get('v'))) {
    return location.replace(deck.archives[q.get('v')] + location.search + location.hash)
  }
  if (i < 0) return lost('The requested view')
  if (!ids().includes(i)) scope = scopes.length - 1
  if (q.has('v') && q.get('v') !== snapshot) return lost('This evidence revision')
  if (alias && q.has('acquisition') && q.get('acquisition') !== alias.acquisition.id)
    return lost('The acquisition alias')
  const requested = alias || acquisitions(i).find((entry) => entry.acquisition.id === q.get('acquisition'))
  if (q.has('acquisition') && (!requested || q.getAll('acquisition').length !== 1))
    return lost('The acquisition')
  const a = q.has('simulation')
    ? views[i].choices.findIndex((c) => c.scan.id === q.get('simulation'))
    : requested
      ? views[i].choices.findIndex((c) => c.scan.id === requested.initial)
      : initialVariant(i)
  if (a < 0) return lost('The simulation')
  const v = atVariant(i, a)
  if (requested && requested.acquisition.id !== v.acquisition.id)
    return lost('The acquisition and simulation')
  const c = q.has('clinical') ? v.clinical.findIndex((p) => p.id === q.get('clinical')) : 0
  if (c < 0) return lost('The clinical reference')
  if (q.has('target') && q.get('target') !== (v.target?.digest.slice(0, 10) || 'missing'))
    return lost('The generated target')
  if (q.has('control') && q.get('control') !== v.choices[a].control?.id) return lost('The comparison control')
  const m = names.findIndex((n) => n.toLowerCase() === (q.get('layout') || 'focal'))
  if (m < 0) return lost('The requested layout')
  const mask = q.get('layers') || 'off',
    other = q.get('with') || (v.choices[a].control ? 'control' : 'clinical')
  if (
    !['off', 'scan', 'target', 'all'].includes(mask) ||
    (mask === 'target' && !v.target?.overlay) ||
    (mask === 'scan' && !v.choices[a].scan.overlay) ||
    (mask === 'all' && !v.target?.overlay && !v.choices[a].scan.overlay)
  )
    return lost('The requested overlay')
  if (
    !['control', 'clinical', 'target'].includes(other) ||
    (other === 'control' && !v.choices[a].control) ||
    (other === 'target' && !v.target)
  )
    return lost('The comparison panel')
  if (q.has('show') && (!v.choices[a].control || q.get('show') !== 'control'))
    return lost('The original scan')
  mode = m
  idx = i
  variant = a
  clinical = c
  side = other
  original = q.get('show') === 'control'
  overlay = !!arm().scan.overlay && ['all', 'scan'].includes(mask)
  trace = !!v.target?.overlay && ['all', 'target'].includes(mask)
  active = q.get('panel') || 'scan'
  if (!onScreen().includes(active)) return lost('The active panel')
  rails = q.has('rails') && /^[0-3]$/.test(q.get('rails')) ? +q.get('rails') : defaultRails()
  if (innerWidth <= 825 && rails === 3) rails = 0
  draw()
  sync()
}
function notify(t) {
  const out = (dialog.open && $('dialogStatus')) || $('toast')
  clearTimeout(toastTimer)
  out.textContent = t
  toastTimer = setTimeout(() => {
    out.textContent = ''
  }, 2300)
}
function reference(k) {
  const alias = code(k),
    text = `${deck.title} / ${r().id} / ${r().acquisition ? r().acquisition.id + ' / ' : ''}${alias} · ${desc(k)}`
  return (
    text +
    `\n${deck.route}${route(k, true)}\nSHA-256 ${sourceDigest(k)}` +
    (layer(k) ? `\nLabels SHA-256 ${layerDigest(k)}` : '')
  )
}
async function copyValue(id, value, ok) {
  try {
    await navigator.clipboard.writeText(value)
    notify(ok)
  } catch {
    if (dialog.open) closeDialog()
    returnTo = id
    offlineDialog = true
    dialog.className = 'help'
    dialog.innerHTML = `<div class="between"><h2 id="dlgtitle">Copy manually</h2>${button('close', icon('close'), 'Close')}</div><p role="alert">Clipboard unavailable. Copy the selected text with ⌘C or Ctrl+C.</p><textarea readonly id="manual" rows="7"></textarea>`
    $('manual').value = value
    dialog.showModal()
    $('manual').select()
  }
}
