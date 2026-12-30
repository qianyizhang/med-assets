// Half-thickness against normalized radius. The hero profile preserves the
// authored blood-cell study. The background profile fits the small vessels
// in metabolic scenes. Neither profile is a patient measurement.
export function restingHeight(radius) {
  return 0.15 + 0.62 * radius * radius - 0.28 * radius ** 4
}

export function flowHeight(radius) {
  const squared = radius * radius
  return (0.207 + 2.003 * squared - 1.123 * squared * squared) * 0.56
}
