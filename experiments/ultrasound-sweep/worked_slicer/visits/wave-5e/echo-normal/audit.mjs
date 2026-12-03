import assert from 'node:assert/strict';
import {readFile, writeFile} from 'node:fs/promises';
import {join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {chapters, sample} from '../../../../cases/echo/playable.js';
import {average, colorCells, contains, denseContour, dot, ivcWidth, mainLoop, rvTrace, signals,
  speedAt, subtract, unit} from '../../../../../../lessons/ultrasound-anatomy/visits/echo-normal/wave5e-normal-physics.js';

const [candidate, freeze, output] = process.argv.slice(2);
assert.ok(candidate && freeze && output, 'usage: node audit.mjs E2_CANDIDATE FROZEN_ECHO OUTPUT');
const player = join(resolve(candidate), 'ultrasound-player/wave5e/cardiac');
globalThis.fetch = async (url) => new Response(await readFile(url), {status: 200});
const geometry = await import(pathToFileURL(join(player, 'heart-geometry.js')));
const ordinary = JSON.parse(await readFile(new URL('../../../../cases/echo/cases.json', import.meta.url)));
const record = ordinary.find((entry) => entry.id === 'echo-normal');
const frozen = JSON.parse(await readFile(freeze)).cases.find((entry) => entry.id === 'echo-normal');
assert.equal((await geometry.initializeHeartGeometry()).status, 'ready');

const spectrumPorts = {mitral: 'lv-lumen', tricuspid: 'rv-lumen', lvot: 'lvot-lumen',
  aortic: 'aorta-lumen', pulmonary: 'pulmonary-artery-lumen'};
const axes = {aortic: unit([-.11, .85, -.51]), pulmonary: unit([.26, .95, -.17])};
const cross = ([x, y, z], [a, b, c]) => [y * c - z * b, z * a - x * c, x * b - y * a];
const plus = (a, b, factor = 1) => a.map((v, i) => v + b[i] * factor);

function targetSet(plane, points) {
  return {origin: plane.origin, points: points.map((p) => plane.world(...p))};
}

function inFan(plane, [x, y]) {
  return y > 5 && Math.hypot(x, y) < plane.depth && Math.abs(Math.atan2(x, y)) < plane.halfAngle;
}

function regionSamples(plane, loops) {
  const loop = mainLoop(loops);
  if (!loop.length) return [];
  const limits = [0, 1].map((axis) => [
    Math.ceil(Math.min(...loop.map((p) => p[axis])) / 3),
    Math.floor(Math.max(...loop.map((p) => p[axis])) / 3),
  ]);
  const points = [];
  for (let j = limits[1][0]; j <= limits[1][1]; j += 1) {
    for (let i = limits[0][0]; i <= limits[0][1]; i += 1) {
      const p = [3 * i, 3 * j];
      if (inFan(plane, p) && contains(loops, p)) points.push(p);
    }
  }
  return points;
}

function meshRay(mesh, origin, direction) {
  const result = [];
  for (let i = 0; i < mesh.indices.length; i += 3) {
    const [a, b, c] = [0, 1, 2].map((k) => {
      const index = mesh.indices[i + k] * 3;
      return [mesh.positions[index], mesh.positions[index + 1], mesh.positions[index + 2]];
    });
    const ab = subtract(b, a);
    const ac = subtract(c, a);
    const axis = cross(direction, ac);
    const denom = dot(ab, axis);
    if (Math.abs(denom) < 1e-9) continue;
    const ap = subtract(origin, a);
    const u = dot(ap, axis) / denom;
    if (u < 0 || u > 1) continue;
    const across = cross(ap, ab);
    const v = dot(direction, across) / denom;
    if (v < 0 || u + v > 1) continue;
    const t = dot(ac, across) / denom;
    if (t > 1e-5 && result.every((previous) => Math.abs(previous - t) > 1e-5)) result.push(t);
  }
  return result.toSorted((a, b) => a - b);
}

function inMesh(mesh, point) {
  return meshRay(mesh, point, unit([1, .325, .289])).length % 2 === 1;
}

function alongTube(heart, name, point) {
  const vessel = heart.vessels[name]?.lumen[0];
  const rings = vessel ?? heart.chambers[name]?.lumen;
  if (!rings) return null;
  const rail = rings.map(average);
  const index = rail.reduce((best, p, i) =>
    Math.hypot(...subtract(p, point)) < Math.hypot(...subtract(rail[best], point)) ? i : best, 0);
  const direction = unit(subtract(rail[Math.min(index + 1, rail.length - 1)], rail[Math.max(0, index - 1)]));
  return direction && (vessel ? direction : direction.map((v) => -v));
}

function spectralSample(plane, spec, id, phase, heart) {
  const mode = ['aortic', 'pulmonary'].includes(id) ? 'CW' : 'PW';
  const gainAxis = spec.vessels?.at(-1) ?? spec.chamber;
  const {origin, down} = plane;
  const station = dot(subtract(spec.site, origin), down);
  const points = [];
  const core = plus(origin, down, station);
  const gain = -dot(down, alongTube(heart, gainAxis, core));
  if (mode === 'PW') {
    for (const depth of [-.8, 0, .8]) {
      const center = plus(core, down, depth);
      points.push(center);
      for (let i = 0; i < 8; i += 1) {
        const angle = i * Math.PI / 4;
        points.push(plus(plus(center, plane.right, .6 * Math.cos(angle)), plane.normal, .6 * Math.sin(angle)));
      }
    }
  } else {
    const root = dot(subtract(spec.site, origin), axes[id]) / dot(down, axes[id]);
    for (const depth of [0, 1, 2, 4, 6, 8, 10, 12]) points.push(plus(origin, down, root + depth));
  }
  const gatePort = heart.parts.get(spectrumPorts[id]);
  const adjacentPort = mode === 'CW' ? heart.parts.get(id === 'aortic' ? 'lvot-lumen' : 'rvot-lumen') : null;
  const inside = points.map((point) => inMesh(gatePort, point) || (adjacentPort ? inMesh(adjacentPort, point) : false));
  const valvePrefix = spec.leaflet === 'AV' ? 'aortic-cusp-' : spec.leaflet === 'PV' ? 'pulmonary-cusp-'
    : spec.leaflet === 'TV' ? 'tricuspid-sheet-' : 'mitral-sheet-';
  const valveCollision = mode === 'CW' && [...heart.parts].some(([part, mesh]) =>
    part.startsWith(valvePrefix) && meshRay(mesh, origin, down).some((depth) =>
      depth >= Math.hypot(...subtract(points[0], origin)) - 3 &&
      depth <= Math.hypot(...subtract(points.at(-1), origin))));
  return {phase, mode, gain, opening: heart.motion[spec.opening], valveCollision, inside,
    projectedCmPerSec: speedAt(id, phase) * gain, origin, points};
}

const saved = {};
for (const chapter of chapters(record)) {
  const baseline = frozen.acquisitions.find((row) => row.id === chapter.id);
  const {phase, plane, cut: ordinaryCut} = sample(chapter, chapter.evidenceFrame, record);
  for (const key of ['origin', 'right', 'down', 'normal']) assert.deepEqual(plane[key], baseline.plane[key], chapter.id);
  assert.equal(phase, baseline.officialModelPhase);
  const opts = chapter.view === 'subcostal-ivc' ? {ivcProfile: 'worked', respiratorySeconds: .3 * chapter.evidenceFrame} : {};
  const heart = geometry.heartFrame(phase, opts);
  const cut = geometry.heartSection(heart, plane);
  const targets = {};
  const result = saved[chapter.id] = {
    frame: chapter.evidenceFrame, phase, view: chapter.view, mode: chapter.mode,
    targets, registeredCut: cut, ordinaryCut,
    poses: Array.from({length: chapter.frames}, (_, i) => {
      const scan = sample(chapter, i, record).plane;
      return {contact: scan.origin, width: scan.right, beam: scan.down, fieldDepthMm: scan.depth,
        fieldWidthMm: 2 * scan.depth * Math.tan(scan.halfAngle)};
    }),
  };
  if (chapter.mode === 'section') {
    for (const [name, region] of Object.entries(cut.chambers)) {
      const points = regionSamples(plane, region.lumen);
      if (points.length) targets[name] = targetSet(plane, points);
    }
    for (const name of new Set(cut.valveCuts.map((part) => part.name))) {
      const points = cut.valveCuts.filter((part) => part.name === name).flatMap(({points}) => points)
        .filter((point) => inFan(plane, point));
      if (points.length) targets[name] = targetSet(plane, points);
    }
    const muscles = cut.muscleCuts.flat().filter((p) => inFan(plane, p));
    if (muscles.length) targets.papillary = targetSet(plane, muscles);
  }
  if (chapter.id === 'rv-focused-section') {
    result.fac = [0, .35].map((p) => {
      const h = geometry.heartFrame(p);
      return rvTrace(h, geometry.heartSection(h, plane), plane);
    });
    result.facReference = [20, 27].map((f) => {
      const exact = sample(chapter, f, record);
      return rvTrace(exact.frame, exact.cut, plane);
    });
    result.fac.forEach((row, i) => {
      if (row) targets['FAC-' + i] = {origin: plane.origin, points: row.footprint};
    });
  } else if (chapter.id === 'subcostal-ivc-section') {
    result.ivc = [0, 3].map((t) => {
      const h = geometry.heartFrame(phase, {ivcProfile: 'worked', respiratorySeconds: t});
      return ivcWidth(h, geometry.heartSection(h, plane), plane);
    });
    result.ivcReference = [20, 30].map((f) => {
      const exact = sample(chapter, f, record);
      return ivcWidth(exact.frame, exact.cut, plane);
    });
    result.ivc.forEach((row, i) => {
      if (row) targets['IVC-' + i] = {origin: plane.origin, points: row.worldTips};
    });
  } else if (chapter.mode === 'color') {
    result.color = [...colorCells(chapter.signal, phase, plane, heart, cut).values()];
    if (result.color.length) targets.color = {origin: plane.origin, points: result.color.map((tile) => tile.world)};
  } else if (chapter.mode === 'doppler' && signals[chapter.signal]) {
    const spec = signals[chapter.signal];
    const peak = ['mitral', 'tricuspid'].includes(chapter.signal) ? [.51, .91] : [.16];
    result.spectral = peak.map((p) => spectralSample(plane, spec, chapter.signal, p, geometry.heartFrame(p)));
    result.spectral.forEach((measurement, i) => { targets['spectral-' + i] = measurement; });
  }
}
await writeFile(output, JSON.stringify(saved) + '\n');
