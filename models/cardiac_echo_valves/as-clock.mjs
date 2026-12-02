// Proposed AS-only mapping. Each ordered row pairs the native motion phase
// with physical seconds. The ordinary spectral knots retain their seconds.
export const ordinaryBeatSeconds = .98;
export const ordinaryEjection = Object.freeze([.035, .40]);
export const registeredEjection = Object.freeze([.090, .265]);
export const asEjectionSeconds = .3577;
export const asClockAnchors = Object.freeze([
  Object.freeze([0, 0]),
  Object.freeze([registeredEjection[0], .0343]),
  Object.freeze([registeredEjection[1], .3920]),
  Object.freeze([.35, .4312]),
  Object.freeze([.52, .5096]),
  Object.freeze([1, ordinaryBeatSeconds]),
]);
