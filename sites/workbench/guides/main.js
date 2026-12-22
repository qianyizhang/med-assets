import './style.css'
import { icon } from './icons.js'
import { createStage } from './stage.js'
import { regions, target } from './guides.js'
import { loadSession } from '../app/src/runtime.ts'
import { regionalManifest } from '../app/src/volumetric-data.ts'
import { regionalAssets } from '../app/src/volumetric-assets.ts'
import registration from '../app/src/cardiac.json'
import { cartesian, orient, parsePackedMesh } from '../../../packages/ultrasound-runtime/volumetric/index.js'
import {
  clamp,
  dot,
  unit,
  scale,
  sub,
  cross,
} from '../../../packages/ultrasound-runtime/volumetric/geometry.js'
import {
  FidelityEngine,
  loadDetail,
} from '../../../packages/ultrasound-runtime/volumetric/fidelity/engine.js'

const $ = (id) => document.getElementById(id)
const press = (id, on) => $(id).setAttribute('aria-pressed', String(on))
const zero = () => ({ tilt: 0, rock: 0, rotate: 0 })
const off = { type: 0, center: [0, 0, 0], size: [0, 0, 0] }
const files = regionalAssets()
const locations = new Map()
let manifest, presets, refs, engine, stage, assets, region, run, labels
let kind,
  guide,
  guideID,
  position,
  frame,
  manual,
  angles = zero(),
  mode = 'watch',
  display = 0,
  full = false
let echoState
let busy = false,
  playing = false,
  timer,
  alternate,
  phase = 0,
  phases,
  receipt,
  noticeTimer
for (const b of document.querySelectorAll('[data-icon]'))
  b.insertAdjacentHTML('afterbegin', icon(b.dataset.icon))

async function json(path) {
  const r = await fetch(path)
  if (!r.ok) throw Error('Cannot load ' + path)
  return r.json()
}
function notice(text) {
  clearTimeout(noticeTimer)
  $('notice').hidden = !text
  $('notice').textContent = text
  if (text) noticeTimer = setTimeout(() => notice(''), 2300)
}
function loading(message) {
  busy = !!message
  $('loading').hidden = !busy
  $('loadText').textContent = message
  $('retry').hidden = true
  for (const id of ['world', 'monitor', 'rail']) $(id).inert = busy
  document.querySelector('header').inert = busy
  document.querySelector('footer').inert = busy
}
function failure(error) {
  pause()
  stopCycle()
  console.error(error)
  loading('Could not open the study. ' + error.message)
  $('retry').hidden = false
  $('rail').inert = false
}
function menu() {
  $('regions').replaceChildren()
  for (const [key, r] of Object.entries(regions)) {
    const button = document.createElement('button')
    button.innerHTML = icon(key) + '<span>' + r.name + '<small>' + r.subtitle + '</small></span>'
    button.title = r.name + ' · ' + r.subtitle
    button.setAttribute('aria-label', button.title)
    button.setAttribute('aria-current', String(key === kind))
    button.onclick = () => {
      if (key === kind && !busy) return
      const [id, n] = locations.get(key) || [0, 0]
      select(key, id, n, 'watch')
    }
    $('regions').append(button)
  }
  $('guides').replaceChildren()
  regions[kind].guides.forEach((g, i) => {
    const b = document.createElement('button')
    b.title = g.title
    b.setAttribute('aria-label', g.title)
    b.innerHTML = '<b>' + String(i + 1).padStart(2, '0') + '</b><span>' + g.title + '</span>'
    b.setAttribute('aria-current', String(i === guideID))
    b.onclick = () => select(kind, i, 0, mode)
    $('guides').append(b)
  })
  $('area').textContent = regions[kind].name + ' · ' + regions[kind].subtitle
  $('guide').textContent = guide.title
  $('slider').max = guide.last
  $('stops').replaceChildren()
  for (const step of guide.steps) {
    const b = document.createElement('button')
    b.textContent = step.label
    b.style.left = (100 * step.index) / guide.last + '%'
    b.onclick = () => go(step.index)
    $('stops').append(b)
  }
}
function sync() {
  for (const tool of ['watch', 'practice', 'explore']) press(tool, mode === tool)
  const index = guide.steps.indexOf(frame.step)
  const special = mode === 'explore'
  $('position').textContent = index + 1 + ' / ' + guide.steps.length
  $('step').textContent = special
    ? 'Free scan'
    : (guide.path ? 'Guided sweep' : 'Guide') + '  ·  ' + (index + 1) + ' / ' + guide.steps.length
  $('heading').textContent = frame.step.label
  $('cue').textContent = special ? 'Explore freely. The reference stays at your guide stop.' : frame.step.cue
  $('slider').value = position
  $('slider').style.setProperty('--pct', (position / guide.last) * 100 + '%')
  $('slider').setAttribute(
    'aria-valuetext',
    frame.step.label + ' · ' + (position + 1) + ' of ' + (guide.last + 1),
  )
  ;[...$('stops').children].forEach((b, i) => b.setAttribute('aria-current', String(i === index)))
  $('previous').disabled = position === 0
  $('next').disabled = position === guide.last
  $('practiceHint').hidden = mode !== 'practice'
  document.body.classList.toggle('practicing', mode === 'practice')
  const playText = special
    ? 'Resume guide'
    : mode === 'practice'
      ? 'Show target'
      : playing
        ? 'Pause'
        : position === guide.last
          ? 'Replay'
          : 'Play guide'
  $('play').innerHTML = icon(playing ? 'pause' : special ? 'reset' : 'play') + playText
  $('phase').hidden =
    kind !== 'pregnancy' || !['chambers', 'arches', 'veins', 'valves', 'cut'].includes(frame.step.scope)
  locations.set(kind, [guideID, position])
  const hash = '#' + kind + '/' + guideID + '/' + position
  if (location.hash !== hash) history.replaceState(null, '', hash)
}
function stopCycle() {
  clearInterval(alternate)
  alternate = null
  press('cycle', false)
}
function pause() {
  if (!playing) return
  clearTimeout(timer)
  playing = false
  if (frame && guide) sync()
}
async function valveStates() {
  const control = await json('/api/filling')
  const index = assets.details.findIndex((d) => d.meta.id === 'mid-chest')
  const next = await loadDetail(control.chest, '/filling/' + control.chest.path)
  const slot = 'd' + index + 'Field'
  const textures = engine.assets.get(run).detailTextures
  const normalize = (role) => role.replace(/-(open|closed)$/, '')
  const first = new Map(),
    second = new Map()
  for (const m of assets.displays)
    if (m.role.includes('-valve-')) {
      m.role = normalize(m.role)
      first.set(m.role, m)
    }
  for (const v of control.valves) {
    const role = normalize(v.role)
    if (!first.has(role)) throw Error('Unknown valve')
    const res = await fetch('/filling/' + v.path)
    if (!res.ok) throw Error('Missing valve surface')
    second.set(role, { ...v, ...parsePackedMesh(await res.arrayBuffer()), role })
  }
  const original = textures[slot],
    other = engine.volumeTexture(next, engine.gl.LINEAR)
  return {
    apply(value) {
      textures[slot] = value ? other : original
      stage.valveMeshes(value ? second : first)
      for (const t of (value ? next : assets.details[index]).meta.tissues) labels.set(t.id, t)
    },
    dispose() {
      textures[slot] = original
      engine.gl.deleteTexture(other.tex)
    },
  }
}
function phaseTo(value) {
  phase = value
  if (!phases) return
  phases.apply(phase)
  press('eject', !phase)
  press('fill', phase === 1)
}
async function load(key, preset) {
  const next = regions[key].id + ':' + (preset.variantId || 'base')
  if (run === next && stage) return false
  loading('Loading ' + regions[key].name.toLowerCase() + ' anatomy…')
  const r = manifest.regions.find((item) => item.id === regions[key].id)
  const data = await files.load(r, preset.variantId)
  phases?.dispose()
  phases = null
  if (run) engine.uninstall(run)
  run = next
  region = r
  assets = data
  try {
    engine.installDetails(run, data.body, data.skins, data.patches, data.details)
    labels = new Map(
      [...data.body.meta.tissues, ...data.details.flatMap((d) => d.meta.tissues)].map((t) => [t.id, t]),
    )
    if (key === 'pregnancy') {
      phases = await valveStates()
      press('eject', true)
      press('fill', false)
    }
    stage ??= createStage(data.three, {
      move,
      steer,
      pause,
      notice,
      scope: () => frame.step.scope,
      scan: () => {
        detach()
        full = true
        draw()
      },
      angles: () => ({ ...angles }),
    })
    stage.install(key, r, data)
    return true
  } catch (error) {
    engine.uninstall(run)
    run = null
    throw error
  }
}
function reference() {
  const { step, preset } = frame
  const id = step.related || preset.id
  const ref = refs[id]
  receipt = ref
  $('source').hidden = !ref
  $('reference').disabled = !ref
  if (!ref) {
    panel(false)
    return
  }
  if ($('ref').dataset.id !== id) {
    $('ref').dataset.id = id
    $('ref').src = ref.image
    $('ref').alt = ref.title
    $('source').href = ref.url
  }
  const related =
    mode === 'explore' ||
    step.plane ||
    (!guide.path && step.related) ||
    (guide.path && position !== guide.path.target && !(position === 0 && guide.title === 'Fetal heart'))
  $('refCaption').textContent =
    (related ? 'Related view' : 'Independent scan') +
    ' · ' +
    ref.credit.split(' · ')[0].split(',')[0].slice(0, 39)
  $('still').title = ref.title + ' · ' + ref.license + ' · Enlarge to compare'
}
function panel(show) {
  $('still').hidden = !show
  $('section').hidden = show
  $('source').hidden = !show || !receipt
  press('reference', show)
  press('anatomy', !show)
}
function echoControls() {
  $('echoPhase').hidden = kind !== 'heart'
  if (kind !== 'heart') return
  const stenosis = frame.preset.variantId?.startsWith('aortic-stenosis')
  const choices = region.variants.filter((v) => v.id.startsWith(stenosis ? 'aortic-stenosis-' : 'normal-'))
  if (!stenosis) choices.push({ id: '', phase: 0.35 })
  $('echoPhase').replaceChildren(
    ...choices.sort((a, b) => a.phase - b.phase).map((v) => new Option('Phase ' + v.phase, v.id)),
  )
  $('echoPhase').value = frame.preset.variantId ?? ''
  echoState = frame.preset.phase
}
async function echoPhase() {
  const id = $('echoPhase').value
  const phaseValue = region.variants.find((v) => v.id === id)?.phase ?? 0.35
  const view = stage.scope(),
    tool = stage.tool(),
    camera = stage.camera()
  pause()
  stage.cancel()
  $('retry').onclick = () => select(kind, guideID, position, 'watch')
  try {
    await load(kind, { variantId: id || undefined })
    echoState = phaseValue
    stage.configure(view)
    stage.setTool(tool)
    stage.restore(camera)
    loading('')
    draw()
  } catch (error) {
    failure(error)
  }
}
async function select(key, id, n, how, autoplay = false) {
  if (!manifest) return location.reload()
  clearTimeout(timer)
  stopCycle()
  stage?.cancel()
  notice('')
  playing = autoplay
  const g = regions[key].guides[id],
    next = target(g, n, presets)
  const changed = key !== kind || guideID !== id
  const reset =
    changed ||
    manual ||
    mode !== how ||
    next.step.scope !== frame?.step.scope ||
    stage?.scope() !== next.step.scope
  $('retry').onclick = () => select(key, id, n, how)
  try {
    const loaded = await load(key, next.preset)
    kind = key
    guideID = id
    guide = g
    position = n
    frame = next
    mode = how
    if (changed) menu()
    echoControls()
    manual = null
    angles = zero()
    full = false
    if (phase) phaseTo(0)
    if (loaded || reset) stage.configure(next.step.scope)
    if (mode === 'practice') {
      const task = guide.steps.indexOf(frame.step) % 3
      angles[['tilt', 'rock', 'rotate'][task]] = [10, -9, 18][task]
    }
    if (loaded || !autoplay || reset)
      stage.setTool(
        mode === 'practice' ? (angles.rotate ? 'roll' : 'tilt') : mode === 'explore' ? 'move' : 'orbit',
      )
    if (mode === 'explore') full = true
    if (changed) panel(true)
    loading('')
    sync()
    reference()
    draw()
    if (autoplay) schedule()
  } catch (e) {
    failure(e)
  }
}
function go(n) {
  return select(kind, guideID, n, mode === 'explore' ? 'watch' : mode)
}
function step(direction) {
  const next =
    direction > 0
      ? guide.steps.find((s) => s.index > position)
      : guide.steps.findLast((s) => s.index < position)
  if (next) go(next.index)
}
function schedule() {
  if (!playing || position === guide.last) {
    pause()
    return
  }
  const hold = guide.path ? (guide.steps.some((s) => s.index === position) ? 1250 : 160) : 3000
  timer = setTimeout(() => {
    if (playing) select(kind, guideID, position + 1, 'watch', true)
  }, hold)
}
function togglePlay() {
  if (playing) {
    pause()
    return
  }
  if (mode !== 'watch') {
    select(kind, guideID, position, 'watch')
    return
  }
  stopCycle()
  if (position === guide.last) {
    select(kind, guideID, 0, 'watch', true)
    return
  }
  playing = true
  sync()
  schedule()
}
function detach() {
  if (playing) pause()
  if (mode === 'watch') {
    mode = 'explore'
    sync()
    reference()
  }
}
function move(hit) {
  if (alternate) stopCycle()
  const beam = scale(hit.normal, -1)
  const width = frame.pose.width,
    remain = sub(width, scale(beam, dot(width, beam)))
  const axis = Math.hypot(...remain) > 0.05 ? remain : cross(beam, frame.pose.beam)
  if (Math.hypot(...axis) < 0.01) return
  detach()
  if (!manual) full = true
  manual = { ...frame.pose, contact: hit.contact, width: unit(axis), beam, free: false, valid: true }
  draw()
}
function steer(tool, base, x, y) {
  detach()
  if (tool === 'roll') angles.rotate = clamp(base.rotate + Math.round(x * 0.46), -180, 180)
  else {
    angles.tilt = clamp(base.tilt + Math.round(y * 0.13), -55, 55)
    angles.rock = clamp(base.rock + Math.round(x * 0.13), -55, 55)
  }
  draw()
}
function practice(pose) {
  if (mode !== 'practice') return
  const angle = (axis) =>
    Math.round((Math.acos(clamp(dot(pose[axis], frame.pose[axis]), -1, 1)) * 180) / Math.PI)
  const offset = Math.hypot(...sub(pose.contact, frame.pose.contact))
  const d = Math.max(angle('beam'), angle('width'))
  const coaching =
    offset > 2
      ? 'Slide back toward the guide contact'
      : manual
        ? 'Match the target orientation'
        : angles.tilt
          ? 'Tilt ' + (angles.tilt > 0 ? 'up' : 'down')
          : angles.rock
            ? 'Rock ' + (angles.rock > 0 ? 'left' : 'right')
            : 'Rotate ' + (angles.rotate > 0 ? 'left' : 'right')
  $('practiceHint').textContent =
    d <= 2 && offset <= 2
      ? 'Target pose reached · Compare the image with the reference'
      : coaching +
        ' · ' +
        d +
        '° from target' +
        (manual ? ' · ' + Math.round(offset) + ' mm from contact' : '')
}
function inspectSlice() {
  const {
    cart: [w, top, h, left],
    grid: [cols, rows],
    depth,
    radius,
    aperture,
    halfAngle,
  } = engine.presentation.uniforms
  const cells = engine.readRegistration(),
    counts = new Map()
  for (let y = 0.5; y < 70; y++)
    for (let x = 0.5; x < 100; x++) {
      const u = left + (w * x) / 100,
        v = top + (h * y) / 70
      const r = radius > 0 ? Math.hypot(u, v + radius) - radius : v
      const a = radius > 0 ? Math.atan2(u, v + radius) / halfAngle : (u * 2) / aperture
      if (Math.abs(a) > 1 || r < 0 || r >= depth) continue
      const id = Math.round(
        cells[
          4 * (Math.min(cols - 1, Math.floor(((a + 1) * cols) / 2)) + cols * Math.floor((r / depth) * rows)) +
            1
        ],
      )
      if (id > 0) counts.set(id, (counts.get(id) || 0) + 1)
    }
  if (!$('section').hidden) {
    engine.present(3)
    $('map').getContext('2d').drawImage($('scan'), 0, 0)
    engine.present(display)
    const list = [...counts]
      .filter(([k, v]) => labels.has(k) && v > 1)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 5)
    $('key').replaceChildren(
      ...list.map(([k]) => {
        const div = document.createElement('div'),
          swatch = document.createElement('b')
        swatch.style.background = labels.get(k).color
        div.append(
          swatch,
          document.createTextNode(
            { 3: 'Muscle', 12: 'Blood space', 14: 'Renal tissue' }[k] || labels.get(k).name,
          ),
        )
        return div
      }),
    )
  }
  if (kind !== 'pregnancy') return []
  const groups = {
    chambers: [65, 67, 69, 73, 74, 75, 100, 101, 102, 103, 104, 105],
    abdomen: [79, 80, 81, 82, 84],
    pelvis: [90, 91, 92, 93, 94, 89],
    thigh: [40, 41, 42, 43],
  }
  return Object.keys(groups)
    .sort((a, b) => score(b) - score(a))
    .filter((k) => score(k) > 1)
  function score(k) {
    return groups[k].reduce((n, id) => n + (counts.get(id) || 0), 0)
  }
}
function draw() {
  const pose = orient(manual || frame.pose, angles)
  if (manual || angles.tilt || angles.rock || angles.rotate) delete pose.seatingMm
  const patch = region.patches.find((p) => p.id === frame.preset.patchId)
  const lesion = patch
    ? { type: 5, patchId: patch.id, center: patch.center || off.center, size: patch.size || off.size }
    : off
  engine.interruptedReceiver = !!frame.preset.interruptedReceiver
  engine.setSeed(frame.preset.seed)
  const windowMm = full ? cartesian(pose) : frame.windowMm
  const seated = engine.draw(run, pose, { ...frame.console, mode: display }, lesion, {
    fine: region.fine,
    gland: region.gland,
    windowMm,
  })
  const groups = kind === 'pregnancy' || !$('section').hidden ? inspectSlice() : []
  stage.update(seated, engine.profile, lesion, windowMm, groups)
  practice(pose)
  $('frequency').textContent = frame.console.frequency + ' MHz'
  const context =
    manual && groups.length
      ? viewsText(groups[0])
      : kind === 'heart'
        ? 'Phase ' + echoState
        : frame.preset.variantId || 'Live'
  $('context').textContent =
    engine.profile.apertureFraction === 0
      ? 'No contact'
      : mode === 'explore' && stage.tool() === 'roll'
        ? 'Rotation ' + angles.rotate + '°'
        : mode === 'explore' && stage.tool() === 'tilt'
          ? 'Tilt ' + angles.tilt + '° · Rock ' + angles.rock + '°'
          : context
  $('zoom').hidden = frame.windowMm === frame.preset.windowMm
  $('zoom').textContent = full ? 'Detail' : 'Full sector'
  if (manual) {
    $('heading').textContent =
      kind === 'pregnancy' && groups.length ? viewsText(groups[0]) : regions[kind].name
    $('cue').textContent =
      'Move across the skin. The reference stays at ' + frame.step.label.toLowerCase() + '.'
  }
  if (manual && !groups.includes('chambers')) $('phase').hidden = true
  if (manual && groups.includes('chambers')) $('phase').hidden = false
}
function viewsText(group) {
  return { chambers: 'Fetal chest', abdomen: 'Fetal abdomen', pelvis: 'Fetal pelvis', thigh: 'Fetal thigh' }[
    group
  ]
}
function dialog(compare) {
  pause()
  stopCycle()
  const area = $('dialogContent')
  $('dialogTitle').textContent = compare ? 'Compare scans' : 'How to scan'
  if (compare && receipt) {
    area.innerHTML =
      '<div class="pair"><div>Simulation<img alt="Simulated view"></div><div>Independent clinical reference<img alt="Clinical reference"></div></div>'
    const images = area.querySelectorAll('img')
    images[0].src = $('scan').toDataURL()
    images[1].src = receipt.image
    for (const line of [receipt.title, receipt.limits, receipt.credit]) {
      const p = document.createElement('p')
      p.textContent = line
      area.append(p)
    }
    const link = $('source').cloneNode(true)
    link.removeAttribute('id')
    const license = document.createElement('a')
    license.href = receipt.licenseUrl
    license.textContent = receipt.license
    license.target = '_blank'
    license.rel = 'noopener'
    area.append(link, ' · ', license)
  } else {
    area.innerHTML = `<p><strong>Watch</strong> plays the selected guide. A sweep follows a continuous path. Other guides pause at separate saved positions. Use the timeline to revisit any stop.</p>
  <p><strong>Practice</strong> starts with the probe tilted away from a target. Drag up or down to tilt and sideways to rock. Follow the pose hints, then compare images. Reaching a pose only checks the controls.</p>
  <p><strong>Explore</strong> opens the body surface. Drag the probe or slide on the visible skin to scan. Right-drag to orbit, shift-drag to pan and scroll to zoom. With the 3D view focused, arrow keys operate the active tool. Resume guide restores your saved stop.</p>
  <p>Choose an anatomy view, click a part and select Isolate. The colored section follows the beam. The clinical reference stays attached to the named stop. Click the reference to see its source and credits.</p>
  <p>Local simulation draft · Synthetic anatomy. The fetal valve controls alternate two positions with fixed walls. Adult heart phases are saved configurations. Independent scans can differ in orientation, phase and scale. No clinical grading, diagnostic use or flow simulation.</p>`
  }
  $('dialog').showModal()
}
function bind() {
  $('echoPhase').onchange = echoPhase
  $('collapse').onclick = () => {
    const closed = document.body.classList.toggle('slim')
    $('collapse').setAttribute('aria-expanded', String(!closed))
    $('collapse').title = closed ? 'Expand navigation' : 'Collapse navigation'
    $('collapse').setAttribute('aria-label', $('collapse').title)
  }
  $('expand').onclick = () => {
    const wide = document.body.classList.toggle('wide')
    press('expand', wide)
    $('expand').title = wide ? 'Restore workspace' : 'Expand workspace'
    $('expand').setAttribute('aria-label', $('expand').title)
  }
  $('about').onclick = () => dialog(false)
  $('still').onclick = () => dialog(true)
  $('close').onclick = () => $('dialog').close()
  $('play').onclick = togglePlay
  $('slider').oninput = () => go($('slider').valueAsNumber)
  $('next').onclick = () => step(1)
  $('previous').onclick = () => step(-1)
  $('ref').onerror = () => {
    $('ref').removeAttribute('data-id')
    $('reference').disabled = true
    panel(false)
    if (frame && !busy) draw()
    notice('Clinical image unavailable · Showing this scan plane')
  }
  $('reference').onclick = () => panel(true)
  $('anatomy').onclick = () => {
    panel(false)
    draw()
  }
  $('zoom').onclick = () => {
    full = !full
    draw()
  }
  for (const [n, id] of ['gray', 'overlay'].entries())
    $(id).onclick = () => {
      display = n
      press('gray', !n)
      press('overlay', n)
      engine.present(n)
      stage.refresh()
    }
  for (const how of ['watch', 'practice', 'explore'])
    $(how).onclick = () => {
      if (how === 'explore') {
        pause()
        mode = how
        reference()
        stage.setTool('move')
        full = true
        draw()
        sync()
      } else select(kind, guideID, position, how)
    }
  for (const [i, id] of ['eject', 'fill'].entries())
    $(id).onclick = () => {
      pause()
      stopCycle()
      phaseTo(i)
      draw()
    }
  $('cycle').onclick = () => {
    if (alternate) return stopCycle()
    pause()
    press('cycle', true)
    const change = () => {
      phaseTo(1 - phase)
      draw()
    }
    change()
    alternate = setInterval(change, 950)
  }
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) {
      pause()
      stopCycle()
    }
  })
  window.addEventListener('keydown', (e) => {
    if (
      e.defaultPrevented ||
      busy ||
      $('dialog').open ||
      e.target.matches('input,select') ||
      e.metaKey ||
      e.ctrlKey ||
      e.altKey
    )
      return
    if (e.code === 'Space' && !e.target.matches('button,a')) {
      e.preventDefault()
      togglePlay()
    }
    if (e.key === 'Escape' && document.body.classList.contains('wide')) $('expand').click()
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
      e.preventDefault()
      step(e.key === 'ArrowLeft' ? -1 : 1)
    }
  })
}
async function boot() {
  loading('Opening the study…')
  $('retry').onclick = () => location.reload()
  const session = await loadSession()
  if (
    session.writable ||
    session.volumetric !== registration.bundle ||
    session.player !== import.meta.env.VITE_FIDELITY_RENDERER
  )
    throw Error('A matching read-only cardiac study is required.')
  refs = await json('/api/references')
  manifest = await regionalManifest()
  presets = new Map(manifest.presets.map((p) => [p.id, p]))
  engine = new FidelityEngine($('scan'))
  bind()
  window.addEventListener('hashchange', () => {
    // replaceState handles local scrubbing. A new external link can arrive
    // during a volume transition, in which case abandon the pending mount.
    if (busy) return location.reload()
    if ($('dialog').open) $('dialog').close()
    openLocation()
  })
  await openLocation()
}

async function openLocation() {
  const [key, index, n] = location.hash.slice(1).split('/')
  const start = Object.hasOwn(regions, key) ? key : 'pregnancy'
  const id = Number.isInteger(+index) && regions[start].guides[+index] ? +index : 0
  const at = Number.isInteger(+n) ? clamp(+n, 0, regions[start].guides[id].last) : 0
  await select(start, id, at, 'watch')
}
boot().catch(failure)
