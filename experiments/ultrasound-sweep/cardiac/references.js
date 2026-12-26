// Match a model phase to the nearest acquired frame between consecutive saved landmarks.
export function cineFrame({landmarks, frameCount}, phase) {
  if (!Number.isFinite(phase) || phase < 0 || phase > 1) throw new RangeError('Invalid cardiac phase');
  const j = landmarks.findIndex(([p], i) => i && p >= phase);
  const [pa, fa] = landmarks[j - 1], [pb, fb] = landmarks[j];
  return Math.round(fa + (fb - fa) * (phase - pa) / (pb - pa)) % frameCount;
}
