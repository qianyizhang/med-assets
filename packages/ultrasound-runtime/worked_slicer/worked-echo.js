import { loadWorkedPart } from '../../anatomy-pose.js';
import * as THREE from '../../vendor/build/three.module.js';
import {loadMesh, readAsset} from '../../scene.js';
import {bodyDirection, bodyPoint} from '../../cardiac/torso/registration.js';
import {BMODE_RASTER, bmodeCalibration} from '../../cardiac/heart-poses.js';
import {
  contourPath, createEchoRenderer, sectorPath,
} from './wave5e-heart-echo.js';
import {createRegisteredEchoFrame} from './wave5e-echo-frame.js';
import {makeEchoClock} from './wave5e-echo-phase.js';
import {asClockAnchors} from './wave5e-as-clock.mjs';
import {
  checkWorldTargets, colorShadow, installChestVisibility,
} from './wave5e-chest-visibility.js';

const CHEST = ['skin', 'bones', 'cartilage'];
const normalClock = makeEchoClock([[0, 0], [1, .98]]);
const abnormalClock = makeEchoClock(asClockAnchors);
const dot = (a, b) => a.reduce((sum, value, i) => sum + value * b[i], 0);
const toRas = ([left, cranial, anterior]) => [-left, anterior, cranial];
const position = (point) => toRas(bodyPoint(point));
const direction = (vector) => toRas(bodyDirection(vector));
const LOCATOR = [
  ['LV', 'lv-', 'Left ventricle'],
  ['RV', 'rv-', 'Right ventricle'],
  ['LA', 'la-', 'Left atrium'],
  ['RA', 'ra-', 'Right atrium'],
  ['LVOT', 'lvot-', 'LV outflow tract'],
  ['RVOT', 'rvot-', 'RV outflow tract'],
  ['Ao', 'aorta-', 'Aortic root'],
  ['Arch', 'aortic-arch-', 'Aortic arch'],
  ['DescAo', 'descending-aorta-', 'Descending aorta'],
  ['PA', 'pulmonary-artery-', 'Pulmonary artery'],
  ['IVC', 'ivc-', 'Inferior vena cava'],
  ['MV', 'mitral-', 'Mitral valve'],
  ['TV', 'tricuspid-', 'Tricuspid valve'],
  ['AV', 'aortic-cusp-', 'Aortic valve'],
  ['PV', 'pulmonary-cusp-', 'Pulmonary valve'],
  ['papillary', 'left-anterior-papillary', 'Papillary muscle'],
  ['calcific', 'as-calcific-', 'Calcific tissue'],
];

function locatorLegend(chapter, parts, missing) {
  const loaded = parts.filter(part => !missing.has(part.id) && part.id !== 'skin');
  const chest = loaded.filter(part => part.id === 'bones' || part.id === 'cartilage');
  const named = chapter.echo.structures
    ? loaded.filter(part => (chapter.parts ?? chapter.requiredParts).includes(part.id))
    : loaded.filter(part => chapter.requiredParts.includes(part.id));
  const entries = LOCATOR.flatMap(([key, prefix, label]) => {
    if (chapter.echo.structures && !chapter.echo.structures.includes(key)) return [];
    const part = named.find(({id}) => id.startsWith(prefix));
    return part ? [{label, color: part.color}] : [];
  });
  return [...chest, ...entries];
}

function probe({view, structures}, pose) {
  const {origin, right, down, depth, halfAngle} = pose;
  const normal = [right[1] * down[2] - right[2] * down[1],
    right[2] * down[0] - right[0] * down[2], right[0] * down[1] - right[1] * down[0]];
  const offset = (p) => p.map((point, i) => point - origin[i]);
  return {
    id: view, structures, origin, right, down, normal, depth, halfAngle,
    distance: (p) => dot(offset(p), normal),
    section: (p) => [dot(offset(p), right), dot(offset(p), down)],
    world: (x, y, n = 0) => origin.map((value, i) => value + x * right[i] + y * down[i] + n * normal[i]),
  };
}

function checkTargets(points, plane) {
  const withinFan = (point) => {
    if (point?.length !== 3 || !point.every(Number.isFinite)) return false;
    const [x, y] = plane.section(point);
    return Math.abs(plane.distance(point)) <= 2 && y > 0 && Math.hypot(x, y) <= plane.depth
      && Math.abs(Math.atan2(x, y)) <= plane.halfAngle;
  };
  if (!points.length || !points.every(withinFan)) {
    return {available: false, status: 'unavailable', reason: 'target-outside-fan', blocked: 0, samples: []};
  }
  const result = checkWorldTargets(plane, points);
  return {blocked: 0, samples: [], ...result, available: result.status === 'clear'};
}

async function loadChest(parts, media) {
  const rows = await Promise.all(parts.filter(({id}) => CHEST.includes(id)).map(async (part) => {
    try {
      const mesh = await loadWorkedPart(part, media, loadMesh, readAsset);
      return [part.id, mesh];
    } catch {
      return [part.id, null];
    }
  }));
  installChestVisibility(Object.fromEntries(rows.filter(([, mesh]) => mesh).map(([id, mesh]) => [
    id, {positions: mesh.attributes.position.array, indices: mesh.index.array},
  ])));
  return new Map(rows);
}

function calcificEcho(ctx, plane, loops, overlay) {
  if (!loops.length) return;
  const {scale, tip, center} = bmodeCalibration(plane);
  ctx.save();
  ctx.translate(center, tip);
  ctx.scale(scale, scale);
  ctx.clip(sectorPath(plane));
  ctx.fillStyle = overlay ? '#f0d489' : '#ebedeb';
  for (const points of loops) ctx.fill(contourPath(points));
  ctx.restore();
}

function cardiacGeometry(part) {
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(part.positions.length), 3));
  geometry.setIndex(new THREE.BufferAttribute(part.indices, 1));
  if (part.lateralTriangleCount) geometry.setDrawRange(0, part.lateralTriangleCount * 3);
  return geometry;
}

function updateGeometry(mesh, native) {
  if (mesh.userData.native === native) return;
  const geometry = mesh.geometry;
  const coordinates = geometry.attributes.position;
  const points = native.positions;
  for (let i = 0; i < points.length; i += 3) {
    coordinates.setXYZ(i / 3, ...position([points[i], points[i + 1], points[i + 2]]));
  }
  coordinates.needsUpdate = true;
  geometry.computeVertexNormals();
  geometry.computeBoundingSphere();
  mesh.userData.native = native;
}

function frameClock(chapter, frame, clock) {
  if (chapter.echo.mode === 'doppler') {
    const beats = 2 * frame / (chapter.frames - 1);
    return {phase: clock.phaseAt((beats % 1) * clock.beatSeconds), timeSeconds: beats * clock.beatSeconds};
  }
  const phase = (frame % 20) / 20;
  const breaths = chapter.echo.view === 'subcostal-ivc';
  return {phase, timeSeconds: breaths ? frame * .3 : Math.floor(frame / 20) * clock.beatSeconds + clock.secondsAt(phase)};
}

function createCaliperMarks() {
  const group = new THREE.Group();
  const material = new THREE.MeshBasicMaterial({color: '#f7cf81', depthTest: false});
  const line = new THREE.Line(new THREE.BufferGeometry().setAttribute('position',
    new THREE.BufferAttribute(new Float32Array(6), 3)),
  new THREE.LineBasicMaterial({color: '#f7cf81', depthTest: false}));
  const tips = [0, 1].map(() => new THREE.Mesh(new THREE.SphereGeometry(1.15, 10, 6), material));
  line.frustumCulled = false;
  group.add(line, ...tips);
  group.traverse(node => { node.renderOrder = 15; });
  return {
    group,
    update(points) {
      group.visible = Boolean(points);
      if (!points) return;
      for (const [index, point] of points.entries()) {
        tips[index].position.fromArray(point);
        line.geometry.attributes.position.setXYZ(index, ...point);
      }
      line.geometry.attributes.position.needsUpdate = true;
    },
    dispose() {
      for (const mesh of [line, ...tips]) mesh.geometry.dispose();
      line.material.dispose();
      material.dispose();
    },
  };
}

export async function createEchoAcquisition(record, decorateEcho, reportIsQualified) {
  const config = record.workedSlicer;
  const {parts, chapters} = config;
  const media = new URL(config.mediaRoot, import.meta.url);
  const clock = record.id === 'echo-normal' ? normalClock : abnormalClock;
  const {loadGeometry, heartFrame, heartSection} = createRegisteredEchoFrame(record);
  const posesRequest = fetch(new URL('poses.json', media), {signal: AbortSignal.timeout(15_000)}).then((response) => {
    if (!response.ok) throw Error('Registered echo poses unavailable');
    return response.json();
  });
  const [failedParts, chest, poseData] = await Promise.all([loadGeometry(), loadChest(parts, media), posesRequest]);
  const missing = new Set([...failedParts, ...CHEST.filter(id => !chest.get(id))]);
  const poses = new Map(chapters.map(chapter => [
    chapter.id, poseData[chapter.id].map(pose => probe(chapter.echo, pose)),
  ]));
  const paintEcho = createEchoRenderer();
  const scratch = document.createElement('canvas');
  scratch.width = BMODE_RASTER.width;
  scratch.height = BMODE_RASTER.height;
  const ink = scratch.getContext('2d');
  const measurements = new Map();
  let current;
  let selectedCalipers;

  function readFrame(chapter, frame) {
    const {phase, timeSeconds} = frameClock(chapter, frame, clock);
    const plane = poses.get(chapter.id)[frame];
    const options = chapter.echo.view === 'subcostal-ivc'
      ? {ivcProfile: 'worked', respiratorySeconds: timeSeconds} : {};
    return {phase, timeSeconds, plane, options};
  }

  function paintScan(target, chapter, frame, overlay, live = false) {
    const {phase, timeSeconds, plane, options} = readFrame(chapter, frame);
    const saved = frame === chapter.evidenceFrame;
    const required = new Set(chapter.requiredParts);
    if (chapter.echo.mode !== 'section' || chapter.echo.requiresChest) CHEST.forEach(id => required.add(id));
    const absent = Array.from(required).filter(id => missing.has(id));
    const calipers = Object.fromEntries((saved ? chapter.marks : []).map(({id}) => [
      id, {status: 'unavailable', reason: 'mesh-missing'},
    ]));
    const status = Object.fromEntries(absent.map(id => [id, 'unavailable']));
    current = {status: 'unavailable', readout: 'Acquisition unavailable. Required anatomy could not load.'};
    let legend = [], motion, measurementsAtFrame = calipers;
    if (!absent.length) {
      const heartAt = (p, extra = {}) => heartFrame(p, {...options, ...extra});
      const sampleHeart = (p, extra = {}, target = plane) => {
        const heart = heartAt(p, extra);
        return {heart, cut: heartSection(heart, target)};
      };
      const {heart, cut} = sampleHeart(phase);
      ink.save();
      if (chapter.echo.mode === 'doppler') {
        ink.fillStyle = '#101c22';
        ink.fillRect(0, 0, scratch.width, scratch.height);
        ink.translate(0, scratch.height / 4);
        ink.scale(.5, .5);
      }
      legend = paintEcho(ink, scratch.width, scratch.height, plane, cut, heart.motion, overlay);
      calcificEcho(ink, plane, cut.calcificCuts, overlay);
      ink.restore();
      if (overlay && cut.calcificCuts.length) legend.push({label: 'Calcific tissue', color: '#f0d489'});
      const gate = chapter.echo.targets?.length && saved ? checkTargets(chapter.echo.targets, plane) : undefined;
      let mask;
      const shadow = (x, y) => (mask ??= colorShadow(plane))(x, y);
      const extension = !gate || gate.available ? decorateEcho?.({
        chapter, frame, phase, timeSeconds, plane, savedPlane: poses.get(chapter.id)[chapter.evidenceFrame],
        heart, cut, ctx: ink, context: ink, canvas: scratch, overlay, heartAt, sampleHeart,
        checkTargets: (points, target = plane) => checkTargets(points, target),
        colorShadow: shadow,
      }) : {status: 'unavailable', readout: 'Acquisition unavailable. Required rays are obstructed.', evidence: gate};
      current = extension ?? {
        status: chapter.echo.mode === 'section' && !chapter.marks.length ? 'measured' : 'unavailable',
        readout: chapter.echo.mode === 'section' && !chapter.marks.length ? chapter.observation
          : 'Acquisition unavailable. The required signal was withheld.',
      };
      if (saved && current.status === 'measured' && !current.readout) {
        current = {...current, readout: chapter.observation};
      }
      measurementsAtFrame = saved ? extension?.calipers ?? calipers : {};
      for (const id of chapter.requiredParts) {
        status[id] = heart.parts.has(id) ? 'section' : 'unavailable';
      }
      motion = {
        phase, timeSeconds,
        chamberLoops: Object.fromEntries(Object.entries(cut.chambers).map(([name, part]) => [
          name, [part.wall.length, part.lumen.length],
        ])),
        valveCuts: cut.valveCuts.map(({name}) => name),
        calcificLoops: cut.calcificCuts.length,
      };
      const scale = Math.min(target.canvas.width / scratch.width, target.canvas.height / scratch.height);
      const width = scratch.width * scale, height = scratch.height * scale;
      target.drawImage(scratch, (target.canvas.width - width) / 2, (target.canvas.height - height) / 2, width, height);
    }
    if (saved) measurements.set(chapter.id, current);
    const sceneCalipers = Object.fromEntries(chapter.marks
      .filter(({id, scene}) => scene && measurementsAtFrame[id]?.status === 'measured')
      .map(({id}) => [id, measurementsAtFrame[id].endpointsMm.map(point => position(plane.world(...point)))]));
    if (live) selectedCalipers = {chapter: chapter.id, frame, sceneCalipers};
    target.canvas.dataset.evidence = JSON.stringify({
      source: config.runtimeSource, frame, contact: plane.origin,
      pose: {right: plane.right, down: plane.down, depth: plane.depth, halfAngle: plane.halfAngle},
      calipers: measurementsAtFrame, sceneCalipers, status, motion,
      extension: {status: current.status, ...current.evidence},
    });
    return legend;
  }

  function createModel() {
    const anatomy = new THREE.Group();
    const skin = new THREE.Group();
    const chestGroup = new THREE.Group();
    chestGroup.matrix.makeBasis(new THREE.Vector3(-1, 0, 0),
      new THREE.Vector3(0, 0, 1), new THREE.Vector3(0, 1, 0));
    chestGroup.matrixAutoUpdate = false;
    chestGroup.add(skin);
    anatomy.add(chestGroup);
    const markers = createCaliperMarks();
    anatomy.add(markers.group);
    const initial = heartFrame(0);
    const meshes = new Map();
    for (const part of parts) {
      const cardiac = initial.parts.get(part.id);
      const geometry = cardiac ? cardiacGeometry(cardiac) : chest.get(part.id)?.clone();
      if (!geometry) continue;
      const model = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({
        color: part.color, transparent: part.opacity < 1, opacity: part.opacity, depthWrite: part.opacity === 1,
        side: THREE.DoubleSide, roughness: .75,
      }));
      model.name = part.label;
      if (part.id === 'skin') skin.add(model);
      else if (part.displayOnly) chestGroup.add(model);
      else anatomy.add(model);
      meshes.set(part.id, model);
    }
    return {
      anatomy, skin, radius: 213, probeTypes: ['phased'],
      notice: missing.size ? 'Unavailable anatomy: ' + parts.filter(part => missing.has(part.id))
        .map(part => part.label).join(', ') + '.' : '',
      legend: (chapter) => locatorLegend(chapter, parts, missing),
      update(chapter, frame) {
        const {phase, plane, options} = readFrame(chapter, frame);
        const heart = heartFrame(phase, options);
        markers.update(selectedCalipers?.chapter === chapter.id && selectedCalipers.frame === frame
          ? Object.values(selectedCalipers.sceneCalipers)[0] : undefined);
        for (const [id, mesh] of meshes) {
          const native = heart.parts.get(id);
          if (!native) continue;
          const selected = chapter.parts ?? chapter.requiredParts;
          mesh.visible = selected.includes(id);
          if (mesh.visible) updateGeometry(mesh, native);
        }
        return {
          contact: position(plane.origin), width: direction(plane.right), beam: direction(plane.down),
          depth: plane.depth, halfAngle: THREE.MathUtils.radToDeg(plane.halfAngle), probe: 'phased',
        };
      },
      dispose() {
        markers.dispose();
        for (const mesh of meshes.values()) {
          mesh.geometry.dispose();
          mesh.material.dispose();
        }
      },
    };
  }

  return {
    chapters: () => chapters,
    hasSkin: () => Boolean(chest.get('skin')),
    render: (ctx, chapter, frame, _record, {overlay}) => paintScan(ctx, chapter, frame, overlay, true),
    measurement: () => current?.readout,
    savedMeasurements() {
      const surface = document.createElement('canvas').getContext('2d');
      for (const chapter of chapters) paintScan(surface, chapter, chapter.evidenceFrame, false);
      const eligible = new Set(['measured', 'interrupted', 'color']);
      const unavailable = new Set(Array.from(measurements)
        .filter(([, sample]) => !eligible.has(sample.status)).map(([id]) => id));
      if (reportIsQualified && reportIsQualified(measurements) !== true) {
        config.reportRequires.chapters.forEach(id => unavailable.add(id));
      }
      return {
        measurements: Object.fromEntries(Array.from(measurements, ([id, sample]) => [id, sample.readout])),
        unavailable: [...unavailable],
      };
    },
    createModel,
  };
}
