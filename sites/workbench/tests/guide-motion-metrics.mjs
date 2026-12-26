// Engineering tolerances for repeating an input, independent of the much
// larger 2° learner acceptance window. Review cues never change the verdict.
export const tolerance = { mm: 0.05, degrees: 0.25, pixelLevels: 2, meanLevels: 0.02 }
export const review = { slipFraction: 0.5, reversePx: 2, turnPerSixPx: 15 }

export const distance = (a, b) => Math.hypot(...a.map((v, i) => v - b[i]))
export const degrees = (a, b) => 2 * Math.asin(Math.min(1, distance(a, b) / 2)) * 180 / Math.PI

export function samePose(a, b) {
  return distance(a.contact, b.contact) <= tolerance.mm &&
    degrees(a.beam, b.beam) <= tolerance.degrees &&
    degrees(a.width, b.width) <= tolerance.degrees && a.limit === b.limit
}

export function sameScan({ max, mean }) {
  return max <= tolerance.pixelLevels && mean <= tolerance.meanLevels
}

// Track a particular point on the 3D object, not the moving cursor's next
// intersection. A boundary intentionally stops movement. Inspect only the
// unblocked prefix. Orbit has a pivot, so it need not translate one-to-one.
export function tracking(samples, delta, point, { orbit = false, beam = false } = {}) {
  const step = Math.hypot(...delta) / (samples.length - 1)
  const [x, y] = delta.map(d => d / Math.hypot(...delta))
  const start = samples[0][point]
  let slip = 0, reversal = 0, turn = 0, travel = 0
  for (let i = 1; i < samples.length; i++) {
    const current = samples[i], previous = samples[i - 1]
    if (current.limit) break
    const [u, v] = current[point]
    travel += step
    slip = Math.max(slip, Math.hypot(u - start[0] - travel * x, v - start[1] - travel * y))
    reversal = Math.max(reversal, (previous[point][0] - u) * x + (previous[point][1] - v) * y)
    if (beam) turn = Math.max(turn, degrees(previous.beam, current.beam) * 6 / step)
  }
  const flags = []
  if (!orbit && slip > travel * review.slipFraction) flags.push('slip')
  if (reversal > review.reversePx) flags.push('reversal')
  if (turn > review.turnPerSixPx) flags.push('turn')
  return { travel, slip, reversal, turn: beam ? turn : undefined, flags }
}
