// Play a registered scene with CT rasters and runtime mesh sections.
import { loadWorkedPart } from '../../anatomy-pose.js';
import * as THREE from '../../vendor/build/three.module.js';
import { loadMesh, readAsset } from '../../scene.js';
import { createBModeVolume, createMeshBModeRenderer, drawSectionCalipers } from '../../mesh-bmode.js';
import {
  createScanPlane, linearRaster, prepareMeshShell, sectionCaliper, sliceMeshShell,
} from '../../mesh-slicer.js';

const measuredText = (marks, calipers) => marks.map(({id, label}) => {
  const result = calipers.get(id);
  return result.status === 'measured'
    ? `${label} ${result.lengthMm.toFixed(1)} mm`
    : `${label} unavailable`;
}).join(' · ');

async function decode(path, media) {
  const raster = new Image();
  raster.src = new URL(path, media);
  await raster.decode();
  return raster;
}

export async function createAcquisition(record) {
  const config = record.workedSlicer;
  const media = new URL(config.mediaRoot, import.meta.url);
  const { voxelMm, rasMmFromVoxel } = config.coordinates;
  const origin = rasMmFromVoxel.map(row => row[3]).slice(0, 3);
  const toRas = point => point.map((value, i) => origin[i] + value * voxelMm);
  const { chapters } = config;
  const geometry = new Map();
  const missing = new Set();
  const assets = Promise.all(config.parts.map(async part => {
    try {
      const mesh = await loadWorkedPart(part, media, loadMesh, readAsset);
      if (part.meshToVoxel) mesh.applyMatrix4(new THREE.Matrix4().set(...part.meshToVoxel.flat()));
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
        if (!rasters.has(path)) rasters.set(path, decode(path, media).catch(() => null));
      }
    }
  }
  const images = new Map();
  const ready = Promise.all(Array.from(rasters, async ([path, pending]) => {
    images.set(path, await pending);
  }));
  const authoredBackground = config.material.mode === 'authored-background';
  const material = authoredBackground ? null : readAsset(new URL(config.material.file, media), 'arrayBuffer')
    .then(bytes => createBModeVolume(new Uint8Array(bytes), config.material))
    .catch(() => null);
  const shadows = new Map();
  for (const { shadow } of chapters) {
    if (shadow && !shadows.has(shadow.file)) {
      shadows.set(shadow.file, readAsset(new URL(shadow.file, media), 'arrayBuffer')
        .then(bytes => createBModeVolume(new Uint8Array(bytes), {...shadow, offsetHu: 0, stepHu: 1}))
        .catch(() => null));
    }
  }
  const barriers = new Map();
  const shadowReady = Promise.all(Array.from(shadows, async ([file, pending]) => {
    barriers.set(file, await pending);
  }));
  const [parts, sampleMaterial] = await Promise.all([assets, material, ready, shadowReady]);
  const active = new Map(chapters.map(chapter => [chapter.id,
    chapter.parts ? parts.filter(part => chapter.parts.includes(part.id)) : parts]));
  const isSkin = part => part.displayOnly && (part.skin ?? part.id.startsWith('torso'));
  const renderMode = createMeshBModeRenderer({ sampleMaterial });
  const scratch = document.createElement('canvas');
  scratch.width = 500;
  scratch.height = 350;
  const ink = scratch.getContext('2d');
  let value, calipersAvailable;

  function planeAt(chapter, frame) {
    const plane = createScanPlane(chapter.ct?.[frame].pose ?? chapter.poses?.[frame] ?? chapter.pose, voxelMm);
    const shift = chapter.poses ? 0 : (frame - chapter.evidenceFrame) * (chapter.stepMm ?? 0) / voxelMm;
    if (shift) plane.contact = plane.contact.map((v, i) => v + shift * plane.normal[i]);
    return plane;
  }

  function drawScan(ctx, chapter, frame, overlay) {
    const plane = planeAt(chapter, frame);
    const marks = frame === chapter.evidenceFrame ? chapter.marks : [];
    const ct = chapter.ct?.[frame];
    const sliceParts = active.get(chapter.id).filter(part => !part.displayOnly);
    let raster, calipers, status, legends;
    value = chapter.measurement || 'Saved evidence frame';
    calipersAvailable = false;
    delete ctx.canvas.dataset.evidence;
    ink.clearRect(0, 0, scratch.width, scratch.height);
    const required = (chapter.requiredParts ?? []).concat(chapter.shadowPart ?? []);
    const unavailable = required.filter(id => missing.has(id));
    if (unavailable.length) {
      value = 'Acquisition unavailable. Required anatomy could not load.';
      ctx.canvas.dataset.evidence = JSON.stringify({frame, contact: plane.contact,
        status: Object.fromEntries(unavailable.map(id => [id, 'unavailable'])),
        calipers: Object.fromEntries(marks.map(mark => [mark.id, {status: 'unavailable', reason: 'mesh-missing'}])),
      });
      return [];
    }
    if (ct) {
      const source = images.get(overlay ? ct.overlay : ct.scan);
      if (!source) {
        value = 'CT image unavailable for this chapter.';
        return [];
      }
      ink.drawImage(source, 0, 0);
      raster = linearRaster(plane);
      const sections = new Map();
      const cut = id => {
        if (id && !sections.has(id)) {
          const part = sliceParts.find(entry => entry.id === id);
          sections.set(id, sliceMeshShell(part?.shell, plane));
        }
        return sections.get(id);
      };
      calipers = new Map(marks.map(mark => [mark.id, sectionCaliper(cut(mark.part), mark, cut(mark.innerPart))]));
      legends = ct.legend;
    } else {
      if (!authoredBackground && !sampleMaterial) {
        value = 'Native material unavailable for this chapter.';
        return [];
      }
      const barrier = chapter.shadow && barriers.get(chapter.shadow.file);
      if (chapter.shadow && !barrier) {
        value = 'Registered shadow input unavailable for this chapter.';
        return [];
      }
      const result = renderMode(plane, sliceParts, marks, overlay, barrier, chapter.shadowPart);
      ({ raster, calipers, status } = result);
      legends = sliceParts.filter(part => status.get(part.id) === 'section'
        && (!result.visibleParts || result.visibleParts.includes(part.id)));
      ink.putImageData(new ImageData(result.pixels, raster.columns, raster.rows), 0, 0);
    }
    if (marks.length) value = measuredText(marks, calipers);
    calipersAvailable = marks.every(({id}) => calipers.get(id).status === 'measured');
    drawSectionCalipers(ink, raster, calipers);
    const scale = Math.min(ctx.canvas.width / scratch.width, ctx.canvas.height / scratch.height);
    const width = scratch.width * scale, height = scratch.height * scale;
    ctx.drawImage(scratch, (ctx.canvas.width - width) / 2, (ctx.canvas.height - height) / 2, width, height);
    ctx.canvas.dataset.evidence = JSON.stringify({
      source: ct?.source ?? config.runtimeSource, sourceFrame: ct?.frame,
      frame, contact: plane.contact, calipers: Object.fromEntries(calipers),
      status: status && Object.fromEntries(status),
    });
    return legends;
  }

  function createModel() {
    const anatomy = new THREE.Group();
    const skin = new THREE.Group();
    anatomy.add(skin);
    const meshes = new Map();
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
      (isSkin(part) ? skin : anatomy).add(mesh);
      meshes.set(part.id, mesh);
    }
    return {
      anatomy, skin, radius: 64,
      probeTypes: [...new Set(chapters.map(chapter => chapter.pose.lensRadiusMm ? 'curved' : 'linear'))],
      update(chapter, frame) {
        const plane = planeAt(chapter, frame);
        const selected = new Set(active.get(chapter.id).map(part => part.id));
        for (const [id, mesh] of meshes) mesh.visible = selected.has(id);
        return { contact: toRas(plane.contact), width: plane.width, beam: plane.beam,
          fieldWidth: plane.fieldWidthMm, depth: plane.fieldDepthMm,
          ...(plane.lensRadiusMm ? {probe: 'curved', lensRadius: plane.lensRadiusMm, halfAngle: plane.sectorHalfAngleDeg}
            : {probe: 'linear', probeWidth: chapter.pose.probeWidthMm ?? plane.fieldWidthMm}) };
      },
      legend(chapter) {
        return active.get(chapter.id).filter(p => !isSkin(p) && !missing.has(p.id));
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
    hasSkin: chapter => active.get(chapter.id).some(part => isSkin(part) && !missing.has(part.id)),
    render: (ctx, chapter, frame, _record, { overlay }) => drawScan(ctx, chapter, frame, overlay),
    measurement: () => value,
    savedMeasurements() {
      const target = document.createElement('canvas').getContext('2d');
      const measurements = {}, unavailable = [];
      for (const chapter of chapters.filter(entry => entry.marks.length || entry.requiredParts?.length)) {
        drawScan(target, chapter, chapter.evidenceFrame, false);
        measurements[chapter.id] = calipersAvailable && !chapter.marks.length
          ? chapter.measurement || chapter.observation : value;
        if (!calipersAvailable) unavailable.push(chapter.id);
      }
      return {measurements, unavailable};
    },
    createModel,
  };
}
