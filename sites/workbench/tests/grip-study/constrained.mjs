import { entryAt, ROWS, HALF_ELEVATION, COLS } from '../../../../packages/ultrasound-runtime/volumetric/contact.js'

// Include the two physical edges, interpolating the actual renderer map.
// This is a sampled coupling indicator, not a rigid-body contact guarantee.
export function faceFraction(profile, half) {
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

// Search the stage's feasible rigid poses. The projected residual includes
// rotation about the picked point and seat travel. Use its local inverse
// once more when the first linearization left visible error.
export function constrainedChoice({
  options, skin, support, halfElevation, startFace, compression,
  target, error, state, refine, guard,
}) {
  let score = error.lengthSq()
  let best
  function consider(candidate) {
    if (!candidate) return
    const { point, seated, step } = candidate
    const gap = point.distanceToSquared(target)
    if (!(gap < score && seated.seatingMm >= 0 && seated.seatingMm <= 16 &&
      (seated.compression ?? 0) === compression && step.alignment >= .65 &&
      step.longest <= Math.sqrt(10) + 1e-6)) return
    const profile = skin.profile(seated)
    if (!(profile.apertureFraction >= support)) return
    const face = faceFraction(profile, halfElevation)
    // Five percentage points of lost coupling cost as much as 1 px.
    // Prefer shorter translations at near-equal error (0.1 px/mm).
    const loss = Math.max(0, startFace - face)
    const cost = gap + (20 * loss) ** 2 + .01 * state.point.distanceToSquared(step.point)
    if (cost < score) {
      best = candidate
      score = cost
    }
  }
  const gap = s => s.point.distanceToSquared(target)
  for (const s of options.filter(Boolean).sort((a,b) => gap(a) - gap(b))) consider(s)
  if (best && gap(best) > .25) {
    const original = best
    consider(refine(original))
    if (guard && best !== original && !guard(original, best)) return original
  }
  return best
}

// Both forecasts start at their own candidate pose. A blocked reference
// stays where it is. A blocked correction cannot establish continued motion.
export function tracksNext({ original, corrected, forecast, direction, pixels, goal }) {
  const predicted = forecast(corrected)
  if (!predicted) return false
  const motion = predicted.clone().sub(corrected.point)
  if (motion.length() > 2 * pixels + 2 || motion.dot(direction) < -2) return false
  const reference = forecast(original) ?? original.point
  return predicted.distanceToSquared(goal) <= reference.distanceToSquared(goal)
}
