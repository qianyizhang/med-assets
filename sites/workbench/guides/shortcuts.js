// The welcome screen, help dialog and keyboard handler use the same bindings.
export const tools = {
  orbit: ['C', 'orbit', 'orbitHint', 'orbit'],
  pan: ['P', 'pan', 'panHint', 'move'],
  move: ['M', 'move', 'moveHint', 'move'],
  tilt: ['T', 'tiltTool', 'tiltHint', 'tilt'],
  roll: ['R', 'roll', 'rollHint', 'rotate'],
}

export const dragKeys = Object.fromEntries(
  Object.entries(tools).map(([id, [key, label]]) => [id, [key, id === 'tilt' ? 'tiltRock' : label]]),
)
export const zoomKey = ['scroll', 'zoom']
