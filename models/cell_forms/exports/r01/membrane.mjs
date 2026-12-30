// Local section coordinates. Half-thickness, profile and slot extents
// belong to the geometry. Camera, tint, reveal and clocks stay in the shot.
const { sin, cos, PI } = Math
const mix = (a, b, u) => a + (b - a) * u
function ease(t, a, b) {
  const u = Math.min(1, Math.max(0, (t - a) / (b - a)))
  return u * u * (3 - 2 * u)
}

export function patch(left, right, deep, half, flat, profile) {
  const xAt = ([center, w], sign, d) => center + sign * (typeof w === 'function' ? w(d) : w)
  return (u, v, s) => {
    const d = (v - 0.5) * deep
    const X = xAt(left, 1, d),
      Y = xAt(right, -1, d)
    const x = mix(X, Y, u),
      a = x / half,
      b = d / half
    const across = Math.min(1, Math.min(x - X, Y - x) / half)
    const fade = flat ? ease(across, 0, 0.94) : 1
    const wave = 0.044 * sin(1.12 * a + 0.51 * b) + 0.04 * cos(0.81 * a - 0.7 * b)
    const bevel = flat ? 0 : 1 - ease(Math.min(across, 1.6 * v, 1.6 * (1 - v)), 0, 0.23)
    const thickness =
      1 - 0.093 * bevel + fade * (0.047 * sin(0.68 * b + 1.4 * a) + 0.033 * cos(a * 3 + b))
    const h = profile(x, d) + half * (wave * fade + s * thickness)
    const round = flat ? 0 : 0.13 * half * (1 - s * s)
    return [
      x + round * (ease(u, 0.94, 1) + ease(u, 0, 0.06) - 1),
      h,
      d + round * (ease(v, 0.94, 1) + ease(v, 0, 0.06) - 1),
    ]
  }
}

// dock and open are dimensionless authored poses, not time or rate.
export function vesicle(r) {
  return { radius: 2.06 * r, half: 0.114 * r }
}

export function fusionProfile(r, dock, open) {
  const { radius, half: h } = vesicle(r)
  const approach = -r * (1.24 + 1.16 * (1 - dock))
  const settle = ease(open, 0.37, 1)
  const visible = open > 0.001
  const aperture = r * (0.074 * ease(open, 0, 0.064) + 0.586 * ease(open, 0.026, 0.57))
  // In section, a second arc turns from the sac into the flat sheet.
  // Its circle must be tangent to both, with room for both leaflets at
  // the waist. Solve for the bend radius from the centre separation.
  const neck = h + aperture
  const separation = r - approach
  const bend = separation - neck - Math.sqrt(2 * separation * (r - neck))
  const lip = bend + neck
  const turn = visible ? PI - Math.atan2(lip, -approach - bend) : PI
  const join = visible ? mix(lip, radius, settle) : 0
  const cap = visible ? 46 : 64
  const arc = Array.from({ length: 65 }, (_, i) => {
    const a = (turn * i) / cap
    const b = PI / 2 + (turn * (64 - i)) / 18
    const [x, y] =
      i <= cap ? [r * sin(a), approach - r * cos(a)] : [lip + bend * cos(b), bend * (sin(b) - 1)]
    return [mix(x, (radius * i) / 64, settle), mix(y, 0, settle), 0]
  })
  return { points: arc, approach, settle, aperture, join, visible }
}
