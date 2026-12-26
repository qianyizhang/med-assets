import { scanOrigin } from '../../../packages/ultrasound-runtime/volumetric/geometry.js'
import { gelThickness } from '../../../packages/ultrasound-runtime/volumetric/contact.js'

// Columns of the local map from two tangent steps to CSS pixels. Damping
// gives a bounded least-squares step even when the view loses one axis.
export function tangentStep(u, v, error) {
  const dot = (a, b) => a.x * b.x + a.y * b.y
  const damping = 0.1 ** 2
  const a = dot(u, u) + damping, b = dot(u, v), c = dot(v, v) + damping
  const d = dot(u, error), e = dot(v, error)
  const det = a * c - b * b
  return [(c * d - b * e) / det, (a * e - b * d) / det]
}

// A wide linear face can straddle a ridge. Estimate the turn toward a
// lifted end only when the opposite end still has skin under it.
export function edgeTurn(skin, seated) {
  const { width, beam, fieldWidthMm } = seated
  const half = fieldWidthMm / 2
  const face = scanOrigin(seated)
  const depth = side => skin.hit(
    face.map((x, i) => x + side * half * width[i]), beam, -40, half,
  )?.distance
  const left = depth(-1), right = depth(1)
  const film = gelThickness(seated.compression ?? 0)
  if (left > film && right <= film) return Math.atan2(left, half)
  if (right > film && left <= film) return -Math.atan2(right, half)
  return 0
}

// Keep the original point on the rigid housing. Its displacement includes
// both the arm turning with the probe and the face settling into the skin.
export function probeGrip(twin, canvas, pose, hit, support) {
  const { camera, skin } = twin
  let viewport = canvas.getBoundingClientRect()
  let distance = twin.distance
  const project = point => {
    const p = point.project(camera)
    return p.set(p.x * viewport.width / 2, p.y * viewport.height / 2, 0)
  }
  const target = project(hit.point.clone())
  const local = twin.probe.worldToLocal(hit.point.clone())
  const beam = twin.vector([0, 1, 0]), across = twin.vector([1, 0, 0])
  let orientation = twin.probe.quaternion.clone()
  let screen = target.clone()
  let stalled = false
  let edgeAdjusted = false
  const trail = []

  return function solve({ direction, pixels, mmPerPixel, state, trial, follow }) {
    // Zoom and resize move the image without moving the probe. Keep the
    // material point, but never chase or retrace pixels from the old view.
    const rect = canvas.getBoundingClientRect()
    if (distance !== twin.distance || rect.width !== viewport.width || rect.height !== viewport.height) {
      viewport = rect
      distance = twin.distance
      screen = project(twin.probe.localToWorld(local.clone()))
      target.copy(screen)
      trail.length = 0
      stalled = false
    }
    const before = { target: target.clone(), screen, orientation, stalled, edgeAdjusted, state }
    target.addScaledVector(direction, pixels)
    // Two sides of a fold can project to the same pixel. On a retraced
    // stroke, unwind the same local steps rather than switching branches.
    const previous = trail.at(-1)
    if (previous && previous.target.distanceTo(target) < 0.5) {
      trail.pop()
      screen = previous.screen
      orientation = previous.orientation
      stalled = previous.stalled
      edgeAdjusted = previous.edgeAdjusted
      return { state: previous.state, limited: false }
    }
    trail.push(before)
    if (trail.length > 64) trail.shift()
    const error = target.clone().sub(screen)
    // Any orthonormal pair in the skin plane works, including after orbit.
    const { normal } = state
    const u = normal.clone().set(1, 0, 0)
    if (Math.abs(normal.x) > 0.8) u.set(0, 1, 0)
    u.cross(normal).normalize()
    const v = normal.clone().cross(u)
    function predict(step) {
      const q = follow ? orientation.clone().premultiply(step.turn) : orientation
      const rotate = axis => axis.clone().applyQuaternion(q)
      const seated = skin.seat({
        ...pose,
        seatingMm: undefined,
        contact: step.pose.contact,
        beam: rotate(beam).toArray(),
        width: rotate(across).toArray(),
      })
      const point = project(twin.vector(scanOrigin(seated)).add(rotate(local)))
      return { step, seated, point, q }
    }
    let lifting = false
    function evaluate(delta) {
      const step = trial(delta, edgeAdjusted)
      if (!step) return
      const candidate = predict(step)
      if (!follow || pose.lensRadiusMm || support !== 1) return candidate
      const angle = edgeTurn(skin, candidate.seated)
      if (!angle) return candidate
      lifting = true
      // Turn within the scan plane. Bound the combined turn, keep the
      // mesh contact and rotate the base axes so manual offsets still apply.
      const axis = twin.vector(candidate.seated.beam).cross(twin.vector(candidate.seated.width)).normalize()
      const target = step.turn.clone().setFromAxisAngle(axis, angle).multiply(step.turn)
      const turn = step.turn.clone().identity().rotateTowards(target, step.maxTurn)
      const rotate = a => twin.vector(a).applyQuaternion(turn).toArray()
      const adjusted = { ...step.pose, beam: rotate(state.pose.beam), width: rotate(state.pose.width) }
      return { ...predict({ ...step, pose: adjusted, turn }), adjusted: true }
    }
    const h = Math.min(mmPerPixel * pixels, 1)
    const samples = []
    function column(axis) {
      const plus = evaluate(axis.clone().multiplyScalar(h))
      const minus = evaluate(axis.clone().multiplyScalar(-h))
      if (plus) samples.push(plus)
      if (minus) samples.push(minus)
      return (plus?.point ?? screen).clone().sub(minus?.point ?? screen)
        .multiplyScalar(mmPerPixel / ((plus && minus ? 2 : 1) * h))
    }
    const [x, y] = tangentStep(column(u), column(v), error)
    const delta = u.clone().multiplyScalar(x).addScaledVector(v, y)
      .clampLength(0, 3.5 * pixels).multiplyScalar(mmPerPixel)
    samples.push(evaluate(delta))
    // At the transition to edge support the local map is nonlinear.
    // Compare shorter steps before accepting a large change of contact.
    if (lifting) samples.push(evaluate(delta.clone().multiplyScalar(0.75)), evaluate(delta.clone().multiplyScalar(0.5)))
    const cost = sample => sample.point.distanceToSquared(target)
    const supported = sample => sample && cost(sample) < error.lengthSq() &&
      skin.profile(sample.seated).apertureFraction >= support
    const best = options => options.filter(Boolean).sort((a, b) => cost(a) - cost(b)).find(supported)
    let next = best(samples)
    // Near a sharp facet, the full step can overshoot or lose contact.
    // Try a shorter step and intermediate directions before holding.
    if (!next && error.length() > pixels) {
      const smaller = [evaluate(delta.clone().multiplyScalar(0.5))]
      for (const x of [-0.5, 0.5]) {
        for (const y of [-0.5, 0.5]) {
          smaller.push(evaluate(u.clone().multiplyScalar(h * x).addScaledVector(v, h * y)))
        }
      }
      next = best(smaller)
    }
    if (next) {
      // Only an accepted edge turn separates the probe and surface frames.
      if (next.adjusted) edgeAdjusted = true
      orientation = next.q
      screen = next.point
    }
    // The projected grip may creep at a silhouette without ever stopping.
    // Require two poor steps so an isolated overshoot won't flash a warning.
    const gap = screen.distanceTo(target)
    const progress = error.length() - gap
    stalled = gap > pixels && progress < 0.1 * pixels
    return { state: next?.step ?? state, limited: before.stalled && stalled }
  }
}
