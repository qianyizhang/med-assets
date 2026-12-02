// The thyroid-normal trial serves one registered s1127 scene and six acquisitions.
import * as THREE from '../../vendor/build/three.module.js';
import { loadMesh, readAsset } from '../../scene.js';
import { createBModeVolume, createMeshBModeRenderer, drawSectionCalipers } from '../../mesh-bmode.js';
import {
  createScanPlane, linearRaster, prepareMeshShell, sectionCaliper, sliceMeshShell,
} from '../../mesh-slicer.js';

const media = new URL('./thyroid-pilot/', import.meta.url);
const measuredText = (marks, calipers) => marks.map(({id, label}) => {
  const result = calipers.get(id);
  return result.status === 'measured'
    ? `${label} ${result.lengthMm.toFixed(1)} mm`
    : `${label} unavailable`;
}).join(' · ');

async function decode(path) {
  const raster = new Image();
  raster.src = new URL(path, media);
  await raster.decode();
  return raster;
}

export async function createAcquisition(record) {
  const config = record.pilot;
  if (record.id !== 'thyroid-normal' || !config) throw Error('Missing thyroid-normal trial data');
  const { voxelMm, rasMmFromVoxel } = config.coordinates;
  const origin = rasMmFromVoxel.map(row => row[3]).slice(0, 3);
  const toRas = point => point.map((value, i) => origin[i] + value * voxelMm);
  const { chapters } = config;
  const geometry = new Map();
  const missing = new Set();
  const assets = Promise.all(config.parts.map(async part => {
    try {
      const mesh = await loadMesh(part.label, new URL(part.file, media), part.sha256);
      const shell = part.displayOnly ? null
        : prepareMeshShell(mesh.attributes.position.array, mesh.index.array);
      if (shell && shell.status !== 'ready') {
        mesh.dispose();
        throw Error(shell.reason);
      }
      geometry.set(part.id, mesh);
      return { ...part, shell };
    } catch {
      missing.add(part.id);
      return { ...part, shell: null };
    }
  }));
  const rasters = new Map();
  for (const chapter of chapters.filter(c => c.ct)) {
    for (const {scan, overlay} of chapter.ct) {
      for (const path of [scan, overlay]) {
        if (!rasters.has(path)) rasters.set(path, decode(path).catch(() => null));
      }
    }
  }
  const images = new Map();
  const ready = Promise.all(Array.from(rasters, async ([path, pending]) => {
    images.set(path, await pending);
  }));
  const material = readAsset(new URL(config.material.file, media), 'arrayBuffer')
    .then(bytes => createBModeVolume(new Uint8Array(bytes), config.material))
    .catch(() => null);
  const [parts, sampleMaterial] = await Promise.all([assets, material, ready]);
  const sliceParts = parts.filter(part => !part.displayOnly);
  const renderMode = createMeshBModeRenderer({ sampleMaterial });
  const scratch = document.createElement('canvas');
  scratch.width = 500;
  scratch.height = 350;
  const ink = scratch.getContext('2d');
  let value;

  function planeAt(chapter, frame) {
    const plane = createScanPlane(chapter.ct?.[frame].pose ?? chapter.pose, voxelMm);
    const shift = (frame - chapter.evidenceFrame) * (chapter.stepMm ?? 0) / voxelMm;
    if (shift) plane.contact = plane.contact.map((v, i) => v + shift * plane.normal[i]);
    return plane;
  }

  function drawScan(ctx, chapter, frame, overlay) {
    const plane = planeAt(chapter, frame);
    const marks = frame === chapter.evidenceFrame ? chapter.marks : [];
    const ct = chapter.ct?.[frame];
    let raster, calipers, status, legends;
    value = 'Saved evidence frame';
    delete ctx.canvas.dataset.evidence;
    ink.clearRect(0, 0, scratch.width, scratch.height);
    if (ct) {
      const source = images.get(overlay ? ct.overlay : ct.scan);
      if (!source) {
        value = 'CT image unavailable for this chapter.';
        return [];
      }
      ink.drawImage(source, 0, 0);
      raster = linearRaster(plane);
      const thyroid = sliceParts.find(part => part.id === 'thyroid');
      const section = marks.length ? sliceMeshShell(thyroid.shell, plane) : null;
      calipers = new Map(marks.map(mark => [mark.id, sectionCaliper(section, mark)]));
      legends = ct.legend;
    } else {
      if (!sampleMaterial) {
        value = 'Native material unavailable for this chapter.';
        return [];
      }
      const result = renderMode(plane, sliceParts, marks, overlay);
      ({ raster, calipers, status } = result);
      legends = sliceParts.filter(part => status.get(part.id) === 'section');
      ink.putImageData(new ImageData(result.pixels, raster.columns, raster.rows), 0, 0);
    }
    if (marks.length) value = measuredText(marks, calipers);
    drawSectionCalipers(ink, raster, calipers);
    const scale = Math.min(ctx.canvas.width / scratch.width, ctx.canvas.height / scratch.height);
    const width = scratch.width * scale, height = scratch.height * scale;
    ctx.drawImage(scratch, (ctx.canvas.width - width) / 2, (ctx.canvas.height - height) / 2, width, height);
    ctx.canvas.dataset.evidence = JSON.stringify({
      source: ct?.source ?? 'runtime-s1127', sourceFrame: ct?.frame,
      frame, contact: plane.contact, calipers: Object.fromEntries(calipers),
      status: status && Object.fromEntries(status),
    });
    return legends;
  }

  function createModel() {
    const anatomy = new THREE.Group();
    const skin = new THREE.Group();
    anatomy.add(skin);
    for (const part of parts) {
      const asset = geometry.get(part.id);
      if (!asset) continue;
      const mesh = new THREE.Mesh(asset.clone(), new THREE.MeshStandardMaterial({
        color: part.color, transparent: part.opacity < 1, opacity: part.opacity,
        depthWrite: part.opacity === 1, roughness: 0.82, side: THREE.DoubleSide,
      }));
      mesh.name = part.label;
      mesh.scale.setScalar(voxelMm);
      mesh.position.fromArray(origin);
      (part.displayOnly ? skin : anatomy).add(mesh);
    }
    return {
      anatomy, skin, radius: 64,
      update(chapter, frame) {
        const plane = planeAt(chapter, frame);
        return { contact: toRas(plane.contact), width: plane.width, beam: plane.beam,
          fieldWidth: plane.fieldWidthMm, depth: plane.fieldDepthMm, probe: 'linear', probeWidth: plane.fieldWidthMm };
      },
      legend() {
        return parts.filter(p => !p.displayOnly && !missing.has(p.id));
      },
      notice: missing.size ? 'Unavailable anatomy: ' + parts.filter(p => missing.has(p.id)).map(p => p.label).join(', ') : '',
      dispose() {
        anatomy.traverse(object => {
          object.geometry?.dispose();
          object.material?.dispose();
        });
      },
    };
  }
  return {
    chapters: () => chapters,
    render: (ctx, chapter, frame, _record, { overlay }) => drawScan(ctx, chapter, frame, overlay),
    measurement: () => value,
    savedMeasurements() {
      const target = document.createElement('canvas').getContext('2d');
      const readings = {};
      for (const chapter of chapters.filter(entry => entry.marks.length)) {
        drawScan(target, chapter, chapter.evidenceFrame, false);
        readings[chapter.id] = value;
      }
      return readings;
    },
    createModel,
  };
}
