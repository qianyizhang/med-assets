// The pilot entry point preserves the issued renderer and its ordinary exports.
export * from './scene-native.js';
import { createSweepScene as render } from './scene-native.js';
import { boundExterior } from './exterior-binding.js';
import { exteriorBindings } from './exterior-uses.js';

export async function createSweepScene(options) {
  const { config } = options;
  const bindings = exteriorBindings[config.id];
  if (!bindings) return render(options);
  const changes = [];
  for (const [slot, binding] of Object.entries(bindings)) {
    if (binding.result !== config.meshSha256?.[slot]) throw new Error(`Stale exterior: ${slot}`);
    if (binding.base !== binding.result || binding.transform || binding.field) changes.push([slot, binding]);
  }
  if (!changes.length) return render(options);
  const resolved = await Promise.all(changes.map(async ([slot, binding]) =>
    [slot, new Blob([await boundExterior(binding)])]));
  const urls = [];
  try {
    const meshPaths = { ...config.meshPaths };
    for (const [slot, blob] of resolved) {
      const url = URL.createObjectURL(blob);
      urls.push(url);
      meshPaths[slot] = url;
    }
    // loadMesh checks the reconstructed bytes against the original export digest.
    return await render({ ...options, config: { ...config, meshPaths } });
  } finally {
    urls.forEach(url => URL.revokeObjectURL(url));
  }
}
