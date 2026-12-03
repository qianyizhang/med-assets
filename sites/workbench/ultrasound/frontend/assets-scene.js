import * as THREE from '../vendor/build/three.module.js';
import { curvedTransducer, linearTransducer, loadMesh, rectangleGeometry,
  sectorGeometry, transformForFrame, viewport } from '../scene.js';
import { caseModel, dispose, meshParts } from './assets-data.js';

export function acquisitionKey(row) {
  return JSON.stringify([row.source, row.case, row.chapter ?? '', row.frame ?? null, row.sourceSpace ?? null]);
}

async function packagedScene(rows) {
  const object = new THREE.Group();
  const parts = [];
  const issues = [];
  const result = await Promise.allSettled(rows.map(async (row) => {
    const geometry = await loadMesh(row.part, row.mesh, row.meshSha256, row);
    if (row.rasMmFromMesh) geometry.applyMatrix4(new THREE.Matrix4().set(...row.rasMmFromMesh.flat()));
    const opacity = row.opacity ?? 1;
    const material = new THREE.MeshStandardMaterial({
      color: row.color ?? '#bba58e',
      opacity,
      transparent: opacity < 1 || row.surfacePart,
      depthWrite: opacity === 1 && !row.surfacePart,
      roughness: row.skin ? .95 : .85,
      polygonOffset: Boolean(row.surfacePart),
      polygonOffsetFactor: -1,
      polygonOffsetUnits: -1,
    });
    const mesh = new THREE.Mesh(geometry, material);
    mesh.name = row.label;
    if (!row.rasMmFromMesh) mesh.scale.setScalar(row.scale);
    mesh.renderOrder = row.renderOrder ?? 0;
    return { row, object: mesh };
  }));
  for (const [i, entry] of result.entries()) {
    if (entry.status === 'rejected') {
      issues.push(rows[i].label + ' · ' + entry.reason.message);
    } else {
      const part = entry.value;
      object.add(part.object);
      parts.push(part);
    }
  }
  return { object, parts, helpers: [], issues, dispose: () => dispose(object) };
}

async function modeledScene(selected, rows, entry) {
  if (!entry) throw Error('The case is unavailable in the assembled inventory.');
  const { model, sections } = await caseModel(entry, selected.chapter);
  const release = () => {
    if (model.dispose) model.dispose();
    else dispose(model.anatomy);
  };
  try {
    const chapter = sections.find(({ id }) => id === selected.chapter);
    if (!chapter) throw Error('The acquisition chapter is unavailable.');
    const pose = model.update(chapter, selected.frame ?? chapter.evidenceFrame);
    model.anatomy.updateMatrixWorld(true);

    const indexed = new Map(rows.map((row) => [row.path, row]));
    const parts = [];
    const issues = [];
    for (const { node, path, part, occurrence } of meshParts(model)) {
      const row = indexed.get(path);
      if (!row || row.part !== part || row.occurrence !== occurrence) {
        if (selected.referenceKind !== 'retained') issues.push('Unbound acquisition part · ' + part);
        continue;
      }
      parts.push({ row, object: node });
      indexed.delete(path);
    }
    for (const row of indexed.values()) issues.push('Part unavailable at this frame · ' + row.label);
    const bound = new Set(parts.map((part) => part.object));
    const helpers = [];
    model.anatomy.traverseVisible((node) => {
      if ((node.isMesh || node.isLine || node.isPoints) && !bound.has(node)) helpers.push(node);
    });
    // Acquisition annotations remain owned by their source model but are
    // outside the inventory visibility controls used by this inspector.
    for (const helper of helpers) helper.visible = false;
    return { object: model.anatomy, parts, pose, helpers, issues, dispose: release };
  } catch (error) {
    release();
    throw error;
  }
}

// Keep each original node in its parent hierarchy. A scene, an asset and one
// part can therefore share the same camera and acquisition-space coordinates.
export async function acquireScene(selected, inventory, entries) {
  if (selected.source === 'requirement') throw Error(selected.missingReason);
  const key = acquisitionKey(selected);
  const rows = [...(inventory instanceof Map ? inventory.values() : inventory)]
    .filter((row) => acquisitionKey(row) === key);
  if (!rows.length) throw Error('No geometry is available for this acquisition.');
  const result = selected.mesh
    ? await packagedScene(rows)
    : await modeledScene(selected, rows, entries.get(selected.case));
  if (!result.parts.length) {
    result.dispose();
    throw Error(result.issues.join(' · ') || 'The acquisition has no available parts.');
  }
  result.object.updateMatrixWorld(true);
  return { ...result, key, sourceNotice: selected.sourceNotice };
}

export async function comparisonPlacement(placement, playerURL) {
  const { context, dimensions, pose, probe, shape, contactRig } = placement;
  const bindings = Object.entries({ ...probe, ...(context ? { context } : {}) });
  const results = await Promise.allSettled(bindings.map(([name, mesh]) =>
    loadMesh(name, playerURL(mesh.path), mesh.sha256, mesh)));
  const failure = results.find(result => result.status === 'rejected');
  if (failure) {
    for (const result of results) if (result.status === 'fulfilled') result.value.dispose();
    throw failure.reason;
  }
  const meshes = Object.fromEntries(bindings.map(([name], i) => [name, results[i].value]));
  const object = new THREE.Group();
  object.scale.setScalar(dimensions.voxelMm);
  const transducer = probe ? curvedTransducer(meshes, dimensions) : linearTransducer(dimensions, contactRig);
  const field = shape === 'rectangle' ? rectangleGeometry(dimensions) : sectorGeometry(dimensions);
  // Retain the scan outline when its plane passes through the comparison shell.
  field.traverse(child => {
    if (child.isLine) child.material.depthTest = false;
  });
  const { position, orientation } = transformForFrame(pose);
  for (const item of [transducer, field]) {
    item.position.copy(position);
    item.quaternion.copy(orientation);
    object.add(item);
  }
  if (meshes.context) {
    object.add(new THREE.Mesh(meshes.context, new THREE.MeshStandardMaterial({
      color: '#9ed6bf', transparent: true, opacity: .19, depthWrite: false, side: THREE.DoubleSide,
    })));
  }
  return object;
}

// One physical scale and one camera for the complete comparison. The display offsets
// are translations only. The exported meshes and acquisition frames stay unchanged.
export function variantScene(canvas, layers, labels) {
  const pivot = new THREE.Vector3();
  const preset = { direction: new THREE.Vector3(-.58, 1, .28).normalize(), up: new THREE.Vector3(0,0,1),
    target: pivot, halfWidth: 112, halfHeight: 112 };
  const view = viewport(canvas, {pivot, shadowTarget: pivot, presets: {oblique: preset}});
  const group = new THREE.Group();
  view.scene.add(group);
  const meshes = layers.map(({geometry}) => {
    geometry.computeBoundingBox();
    const bounds = geometry.boundingBox;
    const size = bounds.getSize(new THREE.Vector3());
    const center = bounds.getCenter(new THREE.Vector3());
    const material = new THREE.MeshStandardMaterial({side: THREE.DoubleSide, roughness: .8});
    const mesh = new THREE.Mesh(geometry, material);
    group.add(mesh);
    return {mesh, center, size};
  });
  const largest = Math.max(...meshes.map(({size}) => size.length()), 1);
  const scale = 180 / largest;
  const gap = largest * .08;
  group.scale.setScalar(scale);
  let centered = false;
  let activeIndex = -1;
  let context;
  const labelPosition = new THREE.Vector3();
  const right = new THREE.Vector3();
  // Keep the legend's left-to-right order while the reviewer orbits.
  view.scene.onBeforeRender = (_renderer, _scene, camera) => {
    right.setFromMatrixColumn(camera.matrixWorld, 0);
    const widths = meshes.map(({size}) => Math.abs(right.x) * size.x +
      Math.abs(right.y) * size.y + Math.abs(right.z) * size.z);
    let left = -(widths.reduce((sum, n) => sum + n, 0) + gap * (widths.length - 1)) / 2;
    meshes.forEach(({mesh, center}, i) => {
      mesh.position.copy(center).negate();
      if (!centered) mesh.position.addScaledVector(right, left + widths[i] / 2);
      left += widths[i] + gap;
    });
    if (context) context.position.copy(meshes[activeIndex].mesh.position);
    group.updateMatrixWorld(true);
    meshes.forEach(({mesh, center}, i) => {
      const label = labels[i];
      label.hidden = !mesh.visible || (centered && i !== activeIndex);
      labelPosition.copy(center).applyMatrix4(mesh.matrixWorld).project(camera);
      label.style.left = Math.min(90, Math.max(10, (labelPosition.x + 1) * 50)) + '%';
    });
  };
  function arrange(overlay) {
    centered = overlay;
    const width = overlay ? largest : meshes.reduce((sum, {size}) => sum + size.length(), 0) +
      gap * (meshes.length - 1);
    preset.halfWidth = width * scale * .52;
    preset.halfHeight = largest * scale * .52;
    view.reframe(pivot, {oblique: preset});
    view.invalidate();
  }
  function highlight(selected, overlay) {
    activeIndex = selected;
    for (const [i, {mesh}] of meshes.entries()) {
      const active = i === selected;
      mesh.material.color.set(active ? '#f4bd6e' : '#8cc8cf');
      mesh.material.wireframe = overlay && !active;
      mesh.material.transparent = overlay && !active || active && Boolean(context);
      mesh.material.opacity = !active && overlay ? .19 : active && context ? .46 : 1;
      mesh.material.depthWrite = !mesh.material.transparent;
      mesh.material.depthTest = active || !mesh.material.transparent;
      mesh.renderOrder = mesh.material.transparent ? 1 : 0;
      mesh.material.needsUpdate = true;
    }
    view.invalidate();
  }
  function setContext(object) {
    if (context) {
      group.remove(context);
      dispose(context);
    }
    context = object;
    if (context) {
      group.add(context);
      context.visible = meshes[activeIndex].mesh.visible;
    }
    highlight(activeIndex, centered);
  }
  return {arrange, highlight, setContext, sizes: meshes.map(({size}) => size.toArray()),
    visible(i, value) {
      meshes[i].mesh.visible = value;
      if (i === activeIndex && context) context.visible = value;
      view.invalidate();
    },
    reset: () => view.setViewPreset('oblique'), dispose: () => view.dispose()};
}
