// Weighted contacts for a unit direction from the cell centre. A limit
// is a plane normal scaled by the reciprocal available radius.
const { sin, cos } = Math
export function envelope({ p, r }, cells, clearance, fullness, front) {
  const stops = []
  if (front !== undefined && front > p.z) stops.push([0, 0, r / (front - p.z)])
  const delta = (q) => [q.x - p.x, q.y - p.y, q.z - p.z]
  const squared = ([x, y, z]) => x * x + y * y + z * z
  for (const other of cells) {
    const offset = delta(other.p)
    const len2 = squared(offset)
    if (len2 < 1e-8 || len2 > ((r + other.r) * fullness) ** 2) continue
    const weight = (r + other.r) / len2
    stops.push(offset.map((x) => x * weight))
  }
  for (const { points, radius } of clearance) {
    let nearest
    let distance = r * fullness + radius
    for (const point of points) {
      const offset = delta(point)
      const len = Math.sqrt(squared(offset))
      if (len < distance) {
        nearest = offset
        distance = len
      }
    }
    if (nearest) {
      if (!distance) throw Error('Cell centred on a vessel')
      const weight = r / (distance * Math.max(distance - radius, 0.42 * r))
      stops.push(nearest.map((x) => x * weight))
    }
  }
  const phase = p.x * 6 + p.y * 2 + p.z * 7
  function radiusAt(d) {
    const skin =
      fullness *
      (1 +
        0.063 * sin(5 * d.y + phase) * cos(3 * d.x + 2 * d.z) +
        0.036 * sin(7 * d.z - 4 * d.x + phase))
    let bias = skin ** -12
    for (const s of stops) {
      const limit = d.x * s[0] + d.y * s[1] + d.z * s[2]
      if (limit > 0.4) {
        const c = limit * limit * limit
        bias += c * c * c * c
      }
    }
    return r * bias ** (-1 / 12)
  }
  return { phase, radiusAt }
}
