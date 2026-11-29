import * as THREE from '../vendor/build/three.module.js';
import { loadMesh, readAsset, viewport } from '../scene.js';

const get = (id) => document.getElementById(id);
const vector = (...values) => new THREE.Vector3(...values);

function framing(meshes, margin = 0.56) {
  const bounds = new THREE.Box3();
  for (const mesh of meshes) bounds.expandByObject(mesh);
  const pivot = bounds.getCenter(new THREE.Vector3());
  const halfSize = bounds.getSize(new THREE.Vector3()).multiplyScalar(margin);
  const extent = axis => halfSize.dot(vector(Math.abs(axis.x), Math.abs(axis.y), Math.abs(axis.z)));
  const presets = Object.fromEntries([
    ['oblique', vector(0.8, 1, 0.52), vector(0, 0, 1)],
    ['coronal', vector(0, 1, 0), vector(0, 0, 1)],
    ['axial', vector(0, 0, -1), vector(0, 1, 0)],
    ['superior', vector(0, 0, 1), vector(0, 1, 0)],
    ['sagittal', vector(1, 0, 0), vector(0, 0, 1)],
  ].map(([id, direction, up]) => {
    direction.normalize();
    const right = up.clone().cross(direction).normalize();
    up.copy(direction).cross(right).normalize();
    return [id, { direction, up, target: pivot, halfWidth: extent(right), halfHeight: extent(up) }];
  }));
  return { pivot, presets };
}

async function readScene() {
  const id = new URLSearchParams(location.search).get('scene') ?? '';
  if (!/^[a-f0-9]{64}$/.test(id)) throw new Error('Missing scene identity.');
  const bytes = await readAsset(new URL(`scenes/${id}.json`, import.meta.url), 'arrayBuffer');
  const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
  const actual = Array.from(hash, (byte) => byte.toString(16).padStart(2, '0')).join('');
  if (actual !== id) throw new Error('Unexpected scene identity.');
  return JSON.parse(new TextDecoder().decode(bytes));
}

async function main() {
  const config = await readScene();
  const canvas = document.querySelector('canvas');
  const stateSelect = get('state');
  const viewSelect = get('view');
  const parts = get('parts');
  const meshes = new Map(await Promise.all(Object.entries(config.parts).map(async ([id, part]) => {
    const geometry = await loadMesh(id, part.path, part.meshSha256);
    geometry.applyMatrix4(new THREE.Matrix4().set(...part.rasMmFromMesh.flat()));
    const material = new THREE.MeshStandardMaterial({
      color: part.color,
      opacity: part.opacity,
      transparent: part.opacity < 1,
      depthWrite: part.opacity === 1,
      side: THREE.DoubleSide,
      roughness: 0.82,
    });
    return [id, new THREE.Mesh(geometry, material)];
  })));
  const initial = config.states.find((state) => state.id === config.initialState);
  // Hold the same scale and orientation while positions are compared.
  const frame = config.focusPart ? framing([meshes.get(config.focusPart)], 1.15) : framing(meshes.values());
  const view = viewport(canvas, {
    ...frame, shadowTarget: frame.pivot,
    onViewPresetChange: (id) => { viewSelect.value = id ?? ''; },
  });
  view.scene.add(new THREE.AmbientLight('#dae5e3', 0.35));
  for (const mesh of meshes.values()) view.scene.add(mesh);
  view.setViewPreset(config.initialView);

  function showState(state) {
    for (const [id, mesh] of meshes) mesh.visible = state.parts.includes(id);
    for (const label of parts.querySelectorAll('label')) label.remove();
    for (const id of state.parts) {
      const label = document.createElement('label');
      const checkbox = document.createElement('input');
      checkbox.type = 'checkbox';
      checkbox.checked = true;
      checkbox.addEventListener('change', () => {
        meshes.get(id).visible = checkbox.checked;
        view.invalidate();
      });
      label.append(checkbox, config.parts[id].label);
      parts.append(label);
    }
    view.invalidate();
    canvas.dataset.position = state.id;
  }

  for (const state of config.states) stateSelect.add(new Option(state.label, state.id));
  stateSelect.value = initial.id;
  get('stateLabel').hidden = config.states.length < 2;
  stateSelect.addEventListener('change', () => showState(config.states.find((state) => state.id === stateSelect.value)));
  viewSelect.addEventListener('change', () => view.setViewPreset(viewSelect.value));
  get('reset').addEventListener('click', () => view.setViewPreset(config.initialView));
  canvas.addEventListener('webglcontextlost', () => {
    get('companion').hidden = true;
    get('status').hidden = false;
    get('status').textContent = 'The 3D view lost its WebGL context. Reload this page to try again.';
    view.dispose();
  }, { once: true });
  get('title').textContent = config.title;
  showState(initial);
  get('companion').hidden = false;
  get('status').hidden = true;
  view.invalidate();
}

main().catch((error) => {
  get('status').textContent = `3D anatomy unavailable. ${error.message}`;
});
