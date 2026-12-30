// Reproduce the dating rules in the early and first-trimester teaching cases.
export function crlAgeDays(stage, millimeters) {
  if (!['early', 'first'].includes(stage) || !Number.isFinite(millimeters) || millimeters <= 0) {
    throw new RangeError('Expected an early or first-trimester case and positive CRL in mm');
  }
  const corrected = stage === 'first' ? millimeters * 1.037 : millimeters;
  return Math.round(8.052 * Math.sqrt(corrected) + 23.73);
}
