import { probeGrip } from '../../guides/probe-grip.js'
import { orient, scanOrigin } from '../../../../packages/ultrasound-runtime/volumetric/geometry.js'
import { entryAt, ROWS, HALF_ELEVATION, COLS } from '../../../../packages/ultrasound-runtime/volumetric/contact.js'
import { distance, degrees, samePose, sameScan, tolerance } from '../guide-motion-metrics.mjs'
import { footprint, interactionSurface } from './surface.mjs'

// Include the two physical edges, interpolating the actual renderer map.
// This is a sampled coupling indicator, not a rigid-body contact guarantee.
function faceFraction(profile, half) {
  const heights = [-half, half]
  for (let i = 0; i < ROWS; i++) {
    const y = HALF_ELEVATION * (2 * i / (ROWS - 1) - 1)
    if (Math.abs(y) < half) heights.push(y)
  }
  let contacts = 0
  for (const h of heights) for (let i = 0; i < COLS; i++) {
    if (Number.isFinite(entryAt(profile, 2 * i / (COLS - 1) - 1, h))) contacts++
  }
  return contacts / (COLS * heights.length)
}

function pixels() {
  const src = document.getElementById('scan')
  const canvas = document.createElement('canvas')
  canvas.width = src.width
  canvas.height = src.height
  const ctx = canvas.getContext('2d')
  ctx.drawImage(src, 0, 0)
  return ctx.getImageData(0, 0, src.width, src.height).data
}

function pixelDelta(a, b) {
  if (a.length !== b.length) throw Error('Scan dimensions changed')
  let max = 0, sum = 0
  for (let i = 0; i < a.length; i++) {
    const d = Math.abs(a[i] - b[i])
    max = Math.max(max, d)
    sum += d
  }
  return { max, mean: sum / a.length }
}

const axes = ({ contact, beam, width }) => ({ contact, beam, width })
export function prepare({T, twin: live, canvas, actions, pose, aperture, hit, current, driver}) {
  if (!hit) throw Error('Grip missed the rendered probe')
  const vector = a => new T.Vector3(...a)
  const base = actions.base(), angles = actions.angles()
  // Rendering the released scan mutates live objects. Every solve starts
  // with the very same frozen camera, pick, allowed motion and geometry.
  const twin = Object.create(live)
  twin.camera = live.camera.clone()
  twin.probe = live.probe.clone(false)
  twin.distance = live.distance
  const { skin, camera } = twin
  const local = twin.probe.worldToLocal(hit.point.clone())
  const rect = canvas.getBoundingClientRect()
  function project(v) {
    const p = v.project(camera)
    return [p.x * rect.width / 2, -p.y * rect.height / 2]
  }
  const origin = project(hit.point.clone())
  const lens = footprint(pose)
  const startFace = faceFraction(skin.profile(pose), lens.halfElevation)
  const refs = new Map()
  const initial = {...axes(pose), aperture, startFace, lens, angles, compression: pose.compression ?? 0,
    camera: camera.position.toArray(), q: camera.quaternion.toArray(), local: local.toArray()}

  function run({model, omit, path, mode, batch, render}) {
    const follow = mode === 'skin'
    twin.omit = omit
    const fit = model === 'base' ? null : interactionSurface(model, pose, vector, skin)
    const audit = {line: aperture, face: startFace, longest: 0, alignment: 1, turnExcess: 0,
      maxTurn: 0, fixed: 0, maxSeat: 0, minSeat: Infinity, offSkin: 0, pressure: 0}
    const checked = new Map()
    function observe(state) {
      if (checked.has(state.pose)) return checked.get(state.pose)
      const p = state.pose === base ? pose : skin.seat({...orient(state.pose, angles), seatingMm: undefined})
      const profile = skin.profile(p)
      const q = new T.Quaternion().setFromRotationMatrix(new T.Matrix4().makeBasis(
        vector(p.width), vector(p.beam), vector(p.width).cross(vector(p.beam))))
      const mark = project(vector(scanOrigin(p)).add(local.clone().applyQuaternion(q)))
      const sample = {...axes(p), point: mark.map((x, i) => x - origin[i])}
      audit.line = Math.min(audit.line, profile.apertureFraction)
      audit.face = Math.min(audit.face, faceFraction(profile, lens.halfElevation))
      audit.maxSeat = Math.max(audit.maxSeat, p.seatingMm)
      audit.minSeat = Math.min(audit.minSeat, p.seatingMm)
      audit.pressure = Math.max(audit.pressure, Math.abs((p.compression ?? 0) - initial.compression))
      if (!follow) audit.fixed = Math.max(audit.fixed, degrees(p.beam, pose.beam), degrees(p.width, pose.width))
      if (state.point) {
        const hit = skin.hit(state.point.toArray(), state.normal.toArray(), -0.05, 0.05)
        audit.offSkin = Math.max(audit.offSkin, Math.abs(hit?.distance ?? Infinity))
      }
      checked.set(state.pose, sample)
      return sample
    }

    function stroke(points, release) {
      let state = {pose: base}, limit = false, backward = false
      const steps = [], samples = [], times = []
      const solve = probeGrip(twin, canvas, pose, hit, aperture)
      function grip(input) {
        const start = performance.now()
        const result = solve(input)
        const elapsed = performance.now() - start
        if (!backward && !release) times.push(elapsed)
        steps.push([state, result.state, input.pixels])
        state = result.state
        limit = result.limited
        return result
      }
      let manual = base
      const drag = {grip, follow, x: 0, y: 0}
      const move = driver({twin, fit, initial, drag, actions: {
        base: () => manual, move: p => { manual = p }, notice: message => { limit = !!message },
      }})
      function advance([x,y], final) {
        move(x, y, final)
        samples.push({state, target:[x,y], limit})
      }
      for (const point of points) advance(point, false)
      if (release) move(...points.at(-1), true)
      else {
        backward = true
        for (const point of [[0,0], ...points.slice(0,-1)].reverse()) advance(point, false)
        move(0, 0, true)
      }
      // Validation and projection are outside the step timer.
      for (const [prev, next, px] of steps) {
        const a = observe(prev), b = observe(next)
        audit.longest = Math.max(audit.longest, next.longest ?? 0)
        audit.alignment = Math.min(audit.alignment, next.alignment ?? 1)
        const turn = Math.max(degrees(a.beam,b.beam),degrees(a.width,b.width))
        audit.maxTurn = Math.max(audit.maxTurn, turn)
        audit.turnExcess = Math.max(audit.turnExcess, turn - 2 * px)
      }
      const trace = samples.map(s => {
        const {point} = observe(s.state)
        return {point, limit:s.limit, gap:distance(point, s.target)}
      })
      return {trace, manual, end:observe(state), times}
    }
    const held = stroke(path, false)
    const released = stroke(batch ?? path, true)
    const out = held.trace.slice(0, path.length)
    let reversal = 0, jump = 0
    for (const [i, s] of out.entries()) {
      const v = s.point.map((x,k) => x - (out[i-1]?.point[k] ?? 0))
      const d = path[i].map((x,k) => x - (path[i-1]?.[k] ?? 0))
      const length = Math.hypot(...d)
      reversal = Math.max(reversal, -(v[0]*d[0] + v[1]*d[1])/length)
      jump = Math.max(jump, Math.hypot(...v) - 2*length)
    }
    let scan
    if (render) {
      actions.move(released.manual)
      const actual = current()
      const bytes = pixels()
      const key = model + mode + JSON.stringify(path)
      const ref = refs.get(key)
      if (!ref) refs.set(key, {end:released.end, bytes})
      const diff = ref ? pixelDelta(ref.bytes, bytes) : {max:0, mean:0}
      scan = { ...diff, ok: sameScan(diff) && samePose(actual, released.end) &&
        (!ref || samePose(ref.end, released.end)) && skin.profile(actual).apertureFraction >= aperture }
    }
    const result = {
      trajectory: render && !batch ? held.trace.map(s=>[...s.point, +s.limit]) : undefined,
      audit, times:held.times, held:out.at(-1).gap, release:distance(released.end.point, path.at(-1)),
      peak:Math.max(...held.trace.map(s=>s.gap)), outward:Math.max(...out.map(s=>s.gap)),
      back:Math.hypot(...held.end.point), returned:samePose(held.end, initial),
      limited:out.some(s=>s.limit), reversal, jump, scan,
    }
    result.safe = audit.line >= aperture && audit.fixed <= tolerance.degrees && audit.maxSeat <= 16 &&
      audit.minSeat >= 0 && audit.pressure === 0 && audit.offSkin <= 0.05 &&
      audit.turnExcess <= tolerance.degrees && audit.longest <= Math.sqrt(10)+1e-6 && audit.alignment >= .65
    if (JSON.stringify(result).includes(':null')) throw Error('Nonfinite observation')
    return result
  }
  window.runGripStudy = run
  return initial
}
