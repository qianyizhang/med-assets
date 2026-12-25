import issues from './known-issues.json'
import { icon } from './icons.js'
import { createStage } from './stage.js'
import { regions, target, bindGuides, referenceId } from './guides.js'
import { initI18n, isZh, localizeRegionName, localizeRegionSubtitle } from './i18n.js'
import { loadSession, fetchContract } from '../../../packages/ultrasound-runtime/regional/runtime.ts'
import { regionalManifest } from '../../../packages/ultrasound-runtime/regional/volumetric-data.ts'
import { openPortable, resource } from '../../../packages/ultrasound-runtime/regional/resources.ts'
import { releaseBuffers } from '../../../packages/ultrasound-runtime/regional/upload.ts'
import { regionalAssets, detailField } from '../../../packages/ultrasound-runtime/regional/volumetric-assets.ts'
import registration from '../../../packages/ultrasound-runtime/regional/guided-studies.json'
import { drawScan, installRegion } from '../../../packages/ultrasound-runtime/regional/regional-scan.ts'
import { cartesian, parsePackedMesh } from '../../../packages/ultrasound-runtime/volumetric/index.js'
import { clamp, dot, sub } from '../../../packages/ultrasound-runtime/volumetric/geometry.js'
import { FidelityEngine } from '../../../packages/ultrasound-runtime/volumetric/fidelity/engine.js'

const $ = (id) => document.getElementById(id)
const press = (id, on) => $(id).setAttribute('aria-pressed', String(on))
const zero = () => ({ tilt: 0, rock: 0, rotate: 0 })
let files, companion
const locations = new Map()
let manifest, presets, refs, engine, stage, region, run, labels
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
  const r = await resource(path)
  if (!r.ok) throw Error('Cannot load ' + path)
  return r.json()
}
function notice(text) {
  clearTimeout(noticeTimer)
  $('notice').hidden = !text
  $('notice').textContent = text
  if (text) noticeTimer = setTimeout(() => notice(''), 2300)
}
let watchPacks, progressFrame
function scanProgress(received, cached, total) {
  cancelAnimationFrame(progressFrame)
  progressFrame = requestAnimationFrame(() => {
    const zh = isZh()
    const amount = n => n < 1000000 ? Math.ceil(n / 1000) + ' kB' : (n / 1000000).toFixed(2) + ' MB'
    const ready = received + cached
    const left = total - ready
    const parts = []
    if (cached) parts.push(zh ? '已缓存 ' + amount(cached) : amount(cached) + ' cached')
    if (received || !cached) parts.push(zh ? '已接收 ' + amount(received) : amount(received) + ' received')
    if (left) parts.push(zh ? '剩余 ' + amount(left) : amount(left) + ' left')
    else parts.push(zh ? '正在准备图像…' : 'Preparing scan…')
    const label = parts.join(' · ')
    $('scanBytes').max = total
    $('scanBytes').value = ready
    $('scanBytes').setAttribute('aria-valuetext', label)
    $('scanAmount').textContent = label
    $('scanPercent').textContent = Math.floor(100 * ready / total) + '%'
    $('scanTransfer').hidden = false
  })
}
function loading(message, scan = false) {
  watchPacks?.(scan ? scanProgress : undefined)
  cancelAnimationFrame(progressFrame)
  $('scanTransfer').hidden = true
  busy = !!message
  if (!busy) document.body.classList.remove('opening')
  $('scanBytes').removeAttribute('value')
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
  loading((isZh() ? '无法载入学习资料。' : 'Could not open the study. ') + error.message)
  $('retry').hidden = false
  // Keep the region picker available after a failed first acquisition.
  if ($('regions').childElementCount) document.body.classList.remove('opening')
  $('rail').inert = false
}
function mobileNavigation(open) {
  if (!open && !document.body.classList.contains('nav-open')) return
  document.body.classList.toggle('nav-open', open)
  $('mobileMenu').setAttribute('aria-expanded', String(open))
  if (open) $('regionButton').focus()
  else $('mobileMenu').focus({ preventScroll: true })
}
function regionMenu(current) {
  $('regions').replaceChildren()
  for (const [key, r] of Object.entries(regions)) {
    const button = document.createElement('button')
    const rName = localizeRegionName(r.name)
    const rSub = localizeRegionSubtitle(r.subtitle)
    button.innerHTML =
      icon(['early', 'first', 'late'].includes(key) ? 'pregnancy' : key) +
      '<span>' +
      rName +
      '<small>' +
      rSub +
      '</small></span>'
    button.title = rName + ' · ' + rSub
    button.setAttribute('aria-label', button.title)
    button.setAttribute('aria-current', String(key === current))
    if (key === current) {
      $('regionButton').innerHTML = button.innerHTML + icon('next')
      $('regionButton').title = button.title
    }
    button.dataset.region = key
    button.onclick = () => {
      $('regionMenu').hidePopover()
      mobileNavigation(false)
      if (key === kind && !busy) return
      const [id, n] = locations.get(key) || [0, r.guides[0].opening]
      select(key, id, n, 'watch')
    }
    $('regions').append(button)
  }
}
function menu() {
  regionMenu(kind)
  $('guides').replaceChildren()
  regions[kind].guides.forEach((g, i) => {
    const b = document.createElement('button')
    b.title = g.title
    b.setAttribute('aria-label', g.title)
    b.innerHTML = '<b>' + String(i + 1).padStart(2, '0') + '</b><span>' + g.title + '</span>'
    b.setAttribute('aria-current', String(i === guideID))
    b.onclick = () => {
      mobileNavigation(false)
      select(kind, i, g.opening, mode)
    }
    $('guides').append(b)
  })
  $('area').textContent =
    localizeRegionName(regions[kind].name) + ' · ' + localizeRegionSubtitle(regions[kind].subtitle)
  $('guide').textContent = guide.title
  $('slider').max = guide.last
  const cuts = guide.path ? [] : guide.steps.slice(1).map((s) => ((s.start - 0.5) * 100) / guide.last)
  $('slider').style.setProperty(
    '--cuts',
    cuts.length
      ? 'linear-gradient(to right,' +
          cuts
            .map(
              (n) =>
                'transparent calc(' +
                n +
                '% - 2px),#10121a calc(' +
                n +
                '% - 2px) calc(' +
                n +
                '% + 2px),transparent calc(' +
                n +
                '% + 2px)',
            )
            .join(',') +
          ')'
      : 'none',
  )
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
  const label = (en, zh) => isZh() ? zh : en
  const index = guide.steps.indexOf(frame.step)
  const special = mode === 'explore'
  $('angleButton').hidden = !special
  $('target').hidden = mode !== 'practice'
  if (mode !== 'practice' && !$('goal').hidden) panel(!!comparison)

  const path = guide.path ?? frame.step.path
  $('position').textContent = path
    ? position - (frame.step.start ?? 0) + 1 + ' / ' + path.steps.length
    : label('Still', '静帧')
  $('position').title = path ? 'Frame within this sweep' : 'Separate saved plane'
  $('step').textContent = special
    ? label('Free scan · Start view', '自由扫查 · 起始切面')
    : mode === 'practice'
      ? label('Match angle', '角度练习')
      : (guide.path
          ? label('Guided sweep', '引导扫查')
          : frame.step.plane
            ? label('Saved plane', '已保存切面')
            : frame.step.path.kind === 'fan'
              ? label('Fan sweep', '扇形扫查')
              : label('Slide sweep', '滑动扫查')) +
        '  ·  ' +
        (index + 1) +
        ' / ' +
        guide.steps.length
  $('heading').textContent = frame.step.label
  $('cue').textContent =
    mode === 'practice'
      ? 'Recreate the saved scan by adjusting the probe angle.'
      : special
        ? 'Free scan from the saved pose.'
        : frame.step.cue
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
    ? label('Resume guide', '恢复引导')
    : mode === 'practice'
      ? label('Show target', '显示目标')
      : playing
        ? label('Pause', '暂停')
        : position === guide.last
          ? label('Replay', '重播')
          : label('Play guide', '播放引导')
  $('play').innerHTML = icon(playing ? 'pause' : special ? 'reset' : 'play') + playText
  $('phase').hidden = !phases || !['chambers', 'arches', 'veins', 'valves', 'cut'].includes(frame.step.scope)
  locations.set(kind, [guideID, position])
  const address = guide.path
    ? position
    : index + (position === frame.step.index ? '' : '/' + (position - frame.step.start))
  const hash = '#' + kind + '/' + guideID + '/' + address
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
// A companion belongs to the matching detail field. Keep the original
// surfaces ready for the stage, but load the alternate only on first use.
function valveStates(control, assets) {
  const index = assets.details.findIndex((d) => d.meta.id === control.chest.id)
  if (index < 0) return null
  const slot = 'd' + index + 'Field'
  const textures = engine.assets.get(run).detailTextures
  const normalize = (role) => role.replace(/-(open|closed)$/, '')
  const first = new Map()
  for (const m of assets.displays)
    if (m.role.includes('-valve-')) {
      m.role = normalize(m.role)
      first.set(m.role, m)
    }
  const original = { texture: textures[slot], meshes: first, tissues: assets.details[index].meta.tissues }
  let other
  return {
    get ready() { return !!other },
    async prepare() {
      const [field, ...meshes] = await Promise.all([
        detailField(control.chest, '/filling/' + control.chest.path),
        ...control.valves.map(async (v) => {
          const role = normalize(v.role)
          if (!first.has(role)) throw Error('Unknown valve')
          const res = await resource('/filling/' + v.path)
          if (!res.ok) throw Error('Missing valve surface')
          return [role, { ...v, ...parsePackedMesh(await res.arrayBuffer()), role }]
        }),
      ])
      const texture = engine.volumeTexture(field, engine.gl.LINEAR)
      releaseBuffers([field])
      if (engine.gl.getError() !== engine.gl.NO_ERROR) {
        engine.gl.deleteTexture(texture.tex)
        throw Error('Could not upload the alternate field')
      }
      other = { texture, meshes: new Map(meshes), tissues: field.meta.tissues }
    },
    apply(value) {
      const selected = value ? other : original
      textures[slot] = selected.texture
      stage.valveMeshes(selected.meshes)
      for (const t of selected.tissues) labels.set(t.id, t)
    },
    dispose() {
      textures[slot] = original.texture
      if (other) engine.gl.deleteTexture(other.texture.tex)
    },
  }
}
async function choosePhase(value, cycle = false) {
  if (busy || !phases) return
  pause()
  stopCycle()
  if ((value || cycle) && !phases.ready) {
    loading(isZh() ? '正在载入另一时相…' : 'Loading the alternate phase…', true)
    try {
      await phases.prepare()
    } catch (error) {
      console.error(error)
      notice('Alternate phase unavailable. Select it again to retry.')
      return
    } finally {
      loading('')
    }
  }
  phaseTo(value)
  draw()
  if (cycle && !document.hidden) {
    press('cycle', true)
    alternate = setInterval(() => {
      phaseTo(1 - phase)
      draw()
    }, 950)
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
  const { name, subtitle } = regions[key]
  loading((isZh() ? '正在载入' : 'Loading ') + localizeRegionName(name) + ' · ' + localizeRegionSubtitle(subtitle) + '…', true)
  const r = manifest.regions.find((item) => item.id === regions[key].id)
  const gl = engine.gl
  const limit = gl.getParameter(gl.MAX_3D_TEXTURE_SIZE)
  const required = Math.max(...r.dims, ...(r.details ?? []).flatMap(detail => detail.dims))
  if (required > limit || (r.details?.length ?? 0) + 5 > gl.getParameter(gl.MAX_TEXTURE_IMAGE_UNITS)) {
    if (!stage) regionMenu(key)
    throw Error('This device cannot load this region. Choose another region or use a computer with more WebGL texture capacity.')
  }
  const data = await files.load(r, preset.variantId)
  phases?.dispose()
  phases = null
  if (run) engine.uninstall(run)
  run = next
  region = r
  try {
    installRegion(engine, run, data)
    files.releaseUploaded(data)
    labels = new Map(
      [...data.body.meta.tissues, ...data.details.flatMap((d) => d.meta.tissues)].map((t) => [t.id, t]),
    )
    phases = valveStates(companion, data)
    phase = 0
    if (phases) {
      press('eject', true)
      press('fill', false)
    }
    stage ??= createStage(data.three, {
      move,
      steer,
      pause,
      notice,
      scope: () => frame.step.scope,
      base: () => manual || frame.pose,
      angles: () => ({ ...angles }),
    })
    stage.install(key, r, data)
    return true
  } catch (error) {
    phases?.dispose()
    phases = null
    engine.uninstall(run)
    run = null
    throw error
  }
}
const candidate = import.meta.env.GUIDES_STUDY
let clinical, comparison
const failedImages = new Set()
function reference(reset = false) {
  // Associate neighboring cuts with the stop being practiced, never a different use of its preset.
  const step = frame.step
  const route = '#' + [kind, guideID, guide.registered ? step.index : guide.steps.indexOf(step)].join('/')
  const id = candidate ? route : referenceId(step)
  const row = id && refs[id]
  const changed = comparison !== row
  comparison = row
  clinical = row?.image ? row : null
  $('reference').disabled = !clinical || failedImages.has(clinical.image)
  $('illustration').hidden = !row?.illustration || failedImages.has(row.illustration)
  if (!reset && (!$('goal').hidden || (!$('section').hidden && (!changed || mode === 'practice')))) return
  panel(true, false, !reset && !changed && receipt?.generated)
}
function panel(show, target = false, generated = false) {
  const step = frame.step
  const ai = (generated || !clinical) && !$('illustration').hidden && comparison?.illustration
  const related =
    mode === 'explore' || step.plane ||
    (!guide.path && (step.related || step.index !== position)) ||
    (guide.path && position !== guide.path.target && !(position === 0 && guide.title === 'Fetal heart'))
  const breast = kind === 'breast'
  const warning = breast ? 'Left model · Side and plane may differ' : 'Plane and subject may differ'
  receipt = ai ? {
    generated: true, image: ai, title: 'AI illustration · ' + step.label, credit: 'Generated by OpenAI',
    limits: 'Anatomy illustration only. The probe plane, scale and side may differ from the simulation. This image cannot demonstrate motion or flow.',
    conditioning: comparison.conditioning,
  } : clinical
  show = !!(show && receipt?.image && !failedImages.has(receipt.image))
  $('goal').hidden = !target
  $('still').hidden = !show
  $('section').hidden = show || target
  $('source').hidden = !show || !!ai
  press('target', target)
  press('reference', show && !ai)
  press('illustration', show && !!ai)
  press('anatomy', !show && !target)
  if (!show) return
  if ($('ref').getAttribute('src') !== receipt.image) $('ref').src = receipt.image
  $('ref').alt = receipt.title
  if (ai) $('source').removeAttribute('href')
  else $('source').href = receipt.url
  $('refCaption').textContent = ai
    ? 'AI illustration · OpenAI · Not a patient scan'
    : (related ? 'Related view' : 'Clinical') + ' · ' + warning
  $('still').title = receipt.title + ' · Enlarge to compare'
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
function practiceGesture() {
  return guide.steps.indexOf(frame.step) % 3 === 2 ? 'roll' : 'tilt'
}
async function select(key, id, n, how, autoplay = false) {
  if (!manifest) return location.reload()
  clearTimeout(timer)
  closeSheets()
  stopCycle()
  stage?.cancel()
  notice('')
  playing = autoplay
  const g = regions[key].guides[id],
    next = target(g, n, presets)
  const sameSweep = frame?.step === next.step || (g === guide && g.path)
  const regionChanged = key !== kind || !stage
  const camera = regionChanged ? null : stage.camera()
  const switching = mode !== how
  const changed = regionChanged || guideID !== id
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
    if (!sameSweep || switching) full = false
    if (phase) phaseTo(0)
    if (loaded || changed || next.step.scope !== stage.scope())
      stage.configure(next.step.scope, regionChanged)
    if (loaded && camera) stage.restore(camera)
    stage.explore(mode === 'explore', switching)
    if (mode === 'practice') {
      const task = guide.steps.indexOf(frame.step) % 3
      angles[['tilt', 'rock', 'rotate'][task]] = [10, -9, 18][task]
    }
    if (mode === 'practice' || regionChanged || switching)
      stage.setTool(mode === 'practice' ? practiceGesture() : mode === 'explore' ? 'move' : 'orbit')
    loading('')
    sync()
    reference(changed)
    if (mode === 'practice') panel(false, true)
    draw()
    if (autoplay) schedule()
  } catch (e) {
    failure(e)
  }
}
function go(n) {
  return select(kind, guideID, n, mode)
}
function step(direction) {
  const next =
    direction > 0
      ? guide.steps.find((s) => s.index > position)
      : guide.steps.findLast((s) => s.index < position)
  go(next?.index ?? (direction > 0 ? guide.last : 0))
}
function schedule() {
  if (!playing || position === guide.last) {
    pause()
    return
  }
  const boundary = !guide.path && guide.steps.some((s) => s.start === position + 1)
  const hold = position === frame.step.index ? 1250 : boundary ? 540 : guide.path ? 160 : 95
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
  if (position === guide.last || (!guide.path && position === guide.opening)) {
    select(kind, guideID, 0, 'watch', true)
    return
  }
  playing = true
  sync()
  schedule()
}
function detach(openBody = false) {
  if (playing) pause()
  if (mode !== 'explore') {
    mode = 'explore'
    stage.explore(true, openBody)
    sync()
    reference()
  }
}
function move(pose) {
  if (alternate) stopCycle()
  detach()
  manual = pose
  draw()
}
function steer(tool, base, x, y) {
  if (mode !== 'practice') detach()
  if (tool === 'roll')
    angles.rotate = ((((base.rotate + Math.round(x * 0.46) + 180) % 360) + 360) % 360) - 180
  else {
    angles.tilt = clamp(base.tilt + Math.round(y * 0.13), -55, 55)
    angles.rock = clamp(base.rock + Math.round(x * 0.13), -55, 55)
  }
  draw()
}
function practice(pose) {
  if (mode !== 'practice') return
  const angle = (axis) => (Math.acos(clamp(dot(pose[axis], frame.pose[axis]), -1, 1)) * 180) / Math.PI
  const d = Math.max(angle('beam'), angle('width'))
  const turn = angles.tilt
    ? ['T', angles.tilt > 0 ? 'up' : 'down', 'tilt']
    : angles.rock
      ? ['T', angles.rock > 0 ? 'left' : 'right', 'rock']
      : ['R', angles.rotate > 0 ? 'left' : 'right', 'rotate']
  $('practiceHint').textContent =
    d <= 2.000001
      ? 'Angle matched within 2° · Compare the two scans'
      : 'Press ' + turn[0] + ', then drag ' + turn[1] + ' to ' + turn[2] + ' · ' + Math.round(d) + '° to go'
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
let goalKey
function draw() {
  const { preset } = frame
  const windowMm = full ? (manual ? cartesian(manual) : preset.windowMm) : frame.windowMm
  const settings = {
    seed: preset.seed, patchId: preset.patchId, interruptedReceiver: preset.interruptedReceiver,
    console: { ...frame.console, mode: display }, windowMm, pose: frame.pose,
  }
  if (mode === 'practice') {
    const key = [run, guideID, position, display, phase, full].join('/')
    if (goalKey !== key) {
      drawScan(engine, run, region, settings)
      $('targetScan').getContext('2d').drawImage($('scan'), 0, 0)
      goalKey = key
    }
  }
  if (manual) settings.pose = manual
  const { pose, seated, lesion } = drawScan(engine, run, region, settings, angles, !!manual)
  const groups = kind === 'pregnancy' || !$('section').hidden ? inspectSlice() : []
  stage.update(seated, engine.profile, lesion, windowMm, groups)
  practice(pose)
  $('frequency').textContent = frame.console.frequency + ' MHz'
  const context =
    manual && groups.length
      ? viewsText(groups[0])
      : kind === 'heart'
        ? 'Phase ' + echoState + ' · No flow'
        : kind === 'carotid'
          ? 'Anatomy only · No flow'
          : 'Anatomy only · No measurements'
  $('context').textContent = engine.profile.apertureFraction === 0 ? 'No contact' : context
  for (const key of ['tilt', 'rock', 'rotate']) {
    $(key).value = angles[key]
    $(key).previousElementSibling.value = angles[key] + '°'
    $(key).setAttribute('aria-valuetext', angles[key] + ' degrees')
  }
  $('zoom').hidden = frame.windowMm.every((value, i) => value === frame.preset.windowMm[i])
  $('zoom').textContent = isZh() ? (full ? '局部' : '完整扇区') : (full ? 'Detail' : 'Full sector')
  if (mode === 'explore') {
    const mm = Math.round(Math.hypot(...sub(pose.contact, frame.pose.contact)))
    $('cue').textContent =
      mm +
      ' mm from guide\nTilt ' +
      angles.tilt +
      '° · Rock ' +
      angles.rock +
      '° · Turn ' +
      angles.rotate +
      '°'
    orientationLabel()
  }
  if (manual && !groups.includes('chambers')) $('phase').hidden = true
  if (phases && manual && groups.includes('chambers')) $('phase').hidden = false
}
function viewsText(group) {
  return { chambers: 'Fetal chest', abdomen: 'Fetal abdomen', pelvis: 'Fetal pelvis', thigh: 'Fetal thigh' }[
    group
  ]
}
function showLimitations(area) {
  const intro = document.createElement('p')
  intro.textContent = 'All views remain available for anatomy and probe practice. Choose a stop to see where the simulation has limits.'
  area.replaceChildren(intro)
  if (import.meta.env.MODE === 'portable') {
    const license = document.createElement('a')
    license.href = './assets/three-LICENSE.txt'
    license.textContent = 'Viewer notices · Three.js license'
    license.target = '_blank'
    license.rel = 'noopener'
    area.append(license)
  }
  for (const [key, region] of Object.entries(regions)) {
    const heading = document.createElement('h4')
    heading.textContent = region.name + ' · ' + region.subtitle
    region.guides.forEach((guide, index) => {
      guide.steps.forEach((step, stop) => {
        const issue = issues[step.id]
        if (!issue) return
        if (!heading.parentNode) area.append(heading)
        const link = document.createElement('a')
        link.href = '#' + [key, index, guide.registered ? step.index : stop].join('/')
        link.onclick = () => {
          $('dialog').close()
          if (link.hash === location.hash) openLocation()
        }
        const label = document.createElement('strong')
        label.textContent = guide.title + ' · ' + step.label
        const summary = document.createElement('span')
        summary.textContent = issue.summary
        link.append(label, summary)
        area.append(link)
      })
    })
  }
  if (!Object.keys(issues).length) intro.textContent = 'No known visibility issues are currently listed.'
}

function dialog(kind) {
  pause()
  stopCycle()
  const area = $('dialogContent')
  const compare = kind === 'compare'
  const limitations = kind === 'limitations'
  $('dialogTitle').textContent = limitations ? 'Known limitations' : compare ? 'Compare with simulation' : 'Shortcuts'
  $('dialog').classList.toggle('shortcuts', kind === 'shortcuts')
  $('dialog').classList.toggle('limitations', limitations)
  if (limitations) {
    showLimitations(area)
  } else if (compare && receipt) {
    area.innerHTML =
      '<div class="pair"><div>Simulation<img alt="Simulated view"></div><div>Independent clinical reference<img alt="Clinical reference"></div></div>'
    const images = area.querySelectorAll('img')
    images[0].src = $('scan').toDataURL()
    if (receipt.generated) {
      images[1].parentElement.firstChild.textContent = 'AI illustration · Not a patient scan'
      images[1].alt = receipt.title
    }
    images[1].src = receipt.image
    for (const line of [receipt.title, receipt.limits, receipt.credit]) {
      const p = document.createElement('p')
      p.textContent = line
      area.append(p)
    }
    if (receipt.changes) {
      const note = document.createElement('p')
      note.textContent = receipt.changes
      area.append(note)
    }
    if (receipt.conditioning) {
      const heading = document.createElement('h3')
      heading.textContent = 'Sources used to generate this illustration'
      area.append(heading)
      for (const source of receipt.conditioning) {
        const item = document.createElement('p')
        for (const [text, href] of [[source.credit, source.url], [source.license, source.licenseUrl]]) {
          const link = document.createElement('a')
          link.textContent = text
          link.href = href
          link.target = '_blank'
          link.rel = 'noopener'
          item.append(link, ' · ')
        }
        item.append(source.changes)
        area.append(item)
      }
    }
    if (!receipt.generated) {
      const link = $('source').cloneNode(true)
      link.removeAttribute('id')
      const license = document.createElement('a')
      license.href = receipt.licenseUrl
      license.textContent = receipt.license
      license.target = '_blank'
      license.rel = 'noopener'
      area.append(link, ' · ', license)
    }
  } else {
    area.innerHTML = `<div class="keyHelp">
    <strong>Press once, then drag</strong>
    <kbd>C</kbd> Orbit camera
    <kbd>P</kbd> Pan camera
    <kbd>M</kbd> Slide probe
    <kbd>T</kbd> Tilt ↕ · Rock ↔
    <kbd>R</kbd> Rotate probe
    <strong>Other controls</strong>
    <kbd>F</kbd> Follow skin / Fixed in space
    <kbd>Click inset</kbd> Swap views
    <kbd>Scroll</kbd> Zoom
    <kbd>Arrows</kbd> Nudge focused tool
    <kbd>Esc</kbd> Close
    </div><small>Simulation only · No clinical grading</small>`
  }
  $('dialog').showModal()
  area.scrollTop = 0
}
function closeSheets() {
  for (const sheet of document.querySelectorAll('.sheet:popover-open')) sheet.hidePopover()
}
function orientationLabel() {
  const menu = $('orientation')
  $('orientationName').textContent = menu.selectedOptions[0].text
  $('orientationHint').textContent =
    menu.value === 'skin'
      ? 'Keep the angle relative to the skin.'
      : 'Keep the same direction as the surface curves.'
}
function bindSheets() {
  $('orientation').onchange = orientationLabel
  $('shortcuts').onclick = () => {
    closeSheets()
    dialog('shortcuts')
  }
  $('target').onclick = () => panel(false, true)

  const triggers = [...document.querySelectorAll('[popovertarget]')]
  function positionOpenSheet() {
    const button = triggers.find((item) => item.popoverTargetElement.matches(':popover-open'))
    if (!button) return
    const sheet = button.popoverTargetElement
    const rect = button.getBoundingClientRect()
    if (sheet === $('regionMenu')) {
      sheet.style.left = clamp(rect.left, 8, innerWidth - sheet.offsetWidth - 8) + 'px'
      sheet.style.top = clamp(rect.top, 8, innerHeight - sheet.offsetHeight - 8) + 'px'
      return
    }
    const world = $('world').getBoundingClientRect()
    const center = rect.left + (rect.width - sheet.offsetWidth) / 2
    sheet.style.left = clamp(center, world.left + 8, world.right - sheet.offsetWidth - 8) + 'px'
    sheet.style.maxHeight = Math.max(160, rect.top - 24) + 'px'
    sheet.style.bottom = innerHeight - rect.top + 10 + 'px'
  }
  const observer = new ResizeObserver(positionOpenSheet)
  observer.observe($('world'))
  for (const button of triggers) {
    const sheet = button.popoverTargetElement
    sheet.addEventListener('beforetoggle', (e) => {
      if (e.newState === 'open') pause()
    })
    sheet.addEventListener('toggle', positionOpenSheet)
    observer.observe(sheet)
  }
  window.addEventListener('scroll', positionOpenSheet, true)
  window.addEventListener('resize', positionOpenSheet)
  for (const key of ['tilt', 'rock', 'rotate'])
    $(key).oninput = () => {
      angles[key] = $(key).valueAsNumber
      draw()
    }
  $('neutral').onclick = () => {
    angles = zero()
    draw()
  }
}
function bind() {
  bindSheets()
  $('echoPhase').onchange = echoPhase
  $('collapse').onclick = () => {
    if (narrow.matches) {
      mobileNavigation(false)
      return
    }
    const closed = document.body.classList.toggle('slim')
    $('collapse').setAttribute('aria-expanded', String(!closed))
    $('collapse').title = closed ? 'Expand navigation' : 'Collapse navigation'
    $('collapse').setAttribute('aria-label', $('collapse').title)
  }
  $('mobileMenu').onclick = () => mobileNavigation(true)
  const narrow = matchMedia('(max-width: 820px)')
  narrow.addEventListener('change', () => {
    mobileNavigation(false)
    if (narrow.matches) {
      document.body.classList.remove('slim', 'wide')
      $('collapse').setAttribute('aria-expanded', 'true')
      $('collapse').title = 'Collapse navigation'
      $('expand').title = 'Expand workspace'
      for (const id of ['collapse', 'expand']) $(id).setAttribute('aria-label', $(id).title)
      press('expand', false)
    }
  })
  document.addEventListener('click', e => {
    if (!e.target.closest('#rail, #mobileMenu')) mobileNavigation(false)
  })
  $('expand').onclick = () => {
    const wide = document.body.classList.toggle('wide')
    press('expand', wide)
    $('expand').title = wide ? 'Restore workspace' : 'Expand workspace'
    $('expand').setAttribute('aria-label', $('expand').title)
  }
  $('prototype').onclick = () => dialog('limitations')
  $('about').onclick = () => dialog('shortcuts')
  $('still').onclick = () => dialog('compare')
  $('close').onclick = () => $('dialog').close()
  $('play').onclick = togglePlay
  $('slider').oninput = () => go($('slider').valueAsNumber)
  $('next').onclick = () => step(1)
  $('previous').onclick = () => step(-1)
  $('ref').onerror = () => {
    const src = $('ref').getAttribute('src')
    if (!src || receipt?.image !== src) return
    failedImages.add(src)
    if (receipt.generated) $('illustration').hidden = true
    else $('reference').disabled = true
    if ($('still').hidden) return
    panel(false)
    if (frame && !busy) draw()
    notice('Image unavailable · Showing the tissue slice')
  }
  $('reference').onclick = () => panel(true)
  $('illustration').onclick = () => panel(true, false, true)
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
      if (mode === 'practice') draw()
      else {
        engine.present(n)
        stage.refresh()
      }
    }
  for (const how of ['watch', 'practice', 'explore'])
    $(how).onclick = () => {
      if (how === 'explore') {
        if (mode === 'explore') return
        closeSheets()
        detach(true)
        stage.setTool('move')
        draw()
      } else select(kind, guideID, position, how)
    }
  for (const [i, id] of ['eject', 'fill'].entries())
    $(id).onclick = () => choosePhase(i)
  $('cycle').onclick = () => alternate ? stopCycle() : choosePhase(1 - phase, true)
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
      e.isComposing ||
      e.target.isContentEditable ||
      e.target.matches('input,select,textarea') ||
      e.metaKey ||
      e.ctrlKey ||
      e.altKey
    )
      return
    const sheet = document.querySelector(':popover-open')
    if (sheet && sheet !== $('tools')) return
    if (!e.repeat && stage?.shortcut(e.key)) {
      e.preventDefault()
      return
    }
    if (sheet) return
    if (e.key === '?' && !e.repeat) return dialog('shortcuts')
    if (e.key.toLowerCase() === 'f') {
      if (e.repeat) return
      const select = $('orientation')
      select.value = select.value === 'skin' ? 'world' : 'skin'
      orientationLabel()
      if (mode !== 'explore') notice(select.selectedOptions[0].text)
      return
    }
    if (e.code === 'Space' && !e.target.matches('button,a')) {
      e.preventDefault()
      togglePlay()
    }
    if (e.key === 'Escape' && document.body.classList.contains('nav-open')) {
      mobileNavigation(false)
      return
    }
    if (e.key === 'Escape' && document.body.classList.contains('wide')) $('expand').click()
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
      e.preventDefault()
      step(e.key === 'ArrowLeft' ? -1 : 1)
    }
  })
}
async function loadCatalog() {
  if (import.meta.env.MODE === 'portable') watchPacks = await openPortable(candidate)
  const session = await loadSession()
  if (
    session.writable ||
    session.volumetric !== (candidate || registration.cardiac) ||
    session.player !== import.meta.env.VITE_FIDELITY_RENDERER
  )
    throw Error('A matching read-only cardiac study is required.')
  const [references, filling, study] = await Promise.all([
    json('/api/references'), json('/api/filling'),
    candidate ? fetchContract('GuideStudy', '/api/volumetric') : regionalManifest(),
  ])
  refs = references
  companion = filling
  manifest = study
  bindGuides(manifest)
  presets = new Map(manifest.presets.map((p) => [p.id, p]))
}

async function boot() {
  initI18n(() => {
    if (kind && guide) menu()
    if (frame) {
      sync()
      draw()
    }
  })
  loading(isZh() ? '正在打开学习资料…' : 'Opening the study…')
  if (candidate && new URLSearchParams(location.search).get('from') === 'gallery') $('galleryReturn').hidden = false
  $('retry').onclick = () => location.reload()
  if (!('showPopover' in HTMLElement.prototype) || !('popoverTargetElement' in HTMLButtonElement.prototype))
    throw Error('The controls require popover support. Update your browser and reload.')
  if (import.meta.env.MODE === 'portable') {
    const [, viewer] = await Promise.all([loadCatalog(), import('@guides/viewer')])
    files = regionalAssets(() => viewer)
  } else {
    await loadCatalog()
    files = regionalAssets()
  }
  try {
    engine = new FidelityEngine($('scan'))
  } catch (error) {
    throw Error('Enable hardware acceleration or use a device with WebGL 2 and floating-point support. ' + error.message)
  }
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
  const [key, index, n, subframe] = location.hash.slice(1).split('/')
  const start = Object.hasOwn(regions, key) ? key : 'pregnancy'
  const id = Number.isInteger(+index) && regions[start].guides[+index] ? +index : 0
  const selected = regions[start].guides[id]
  const saved = Number.isInteger(+n) ? +n : 0
  const step = selected.steps[clamp(saved, 0, selected.steps.length - 1)]
  const at = selected.path
    ? clamp(saved, 0, selected.last)
    : Number.isInteger(+subframe) && step.path
      ? step.start + clamp(+subframe, 0, step.path.steps.length - 1)
      : step.index
  await select(start, id, at, 'watch')
}
boot().catch(failure)
