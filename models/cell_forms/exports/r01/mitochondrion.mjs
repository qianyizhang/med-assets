// Schematic section in local units. The same axial profile defines both
// shells, the entire cut band and the two roots of every crista.
const { sin, cos, sqrt, PI } = Math
const midline = (x) => 0.055 * x * x - 0.18 + 0.116 * sin(x * 2)
const halfLength = (layer) => 2.986 + 0.12 * layer
function radius(x, layer) {
  return (
    sqrt(Math.max(0, 1 - (x / halfLength(layer)) ** 4)) *
    (0.96 + 0.17 * layer) *
    (1 + 0.055 * sin(x * 3.1))
  )
}

// The cut is in the XY plane. Sample more densely near the two poles.
export function shell(layer, u, v) {
  const x = halfLength(layer) * sin(PI * (v - 0.5))
  const r = radius(x, layer)
  return [x, midline(x) - r * cos(PI * u), -r * sin(PI * u)]
}

export function cut(layer, turn) {
  const angle = 2 * PI * turn
  const x = halfLength(layer) * cos(angle)
  const side = turn <= 0.5 ? 1 : -1
  return [x, midline(x) + side * radius(x, layer), 0.032 * sin(2 * PI * layer) ** 2]
}

export const foldCount = 13
export function fold(j, u, v) {
  const a = u * PI
  const side = j % 2 ? -1 : 1
  const reach = u === 0 || u === 1 ? 0 : sin(a) ** 0.6
  const bend = 0.054 * sin(4.3 * reach + 1.86 * j + v) * reach
  const width = 0.124 + 0.015 * cos(j * 2.7) + 0.019 * sin(reach * 7 + j)
  const x = -2.59 + j * 0.427 + width * cos(a) + bend - 0.072 * v
  const depth = 1.23 + 0.22 * sin(4.16 * j) + 0.07 * sin(5 * v + j)
  const wall = radius(x, 0)
  const z = wall * (reach * 0.085 * sin(5 * a + j) - v * 0.72)
  const y = midline(x) + side * (1 - (depth / 0.96) * reach) * sqrt(wall ** 2 - z ** 2)
  return [x, y, z]
}
