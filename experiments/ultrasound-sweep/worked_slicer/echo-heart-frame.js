// Installed as cardiac/heart-geometry.js only in the isolated echo exam.
import {heartFrame as sourceFrame} from './heart-geometry-source.js';
import {probePlane} from './heart-poses.js';
import {heartSection as sliceSheets, largestContour} from './heart-slice.js';
import {registeredEchoParts} from './registered/chamber-motion.mjs';
import {createValveParts} from './registered/valve-geometry.mjs';
import {bindEchoPhase} from './registered/echo-phase.js';
import {createScanPlane, prepareMeshShell, sliceMeshShell} from './registered/mesh-slicer.js';

export {CARDIAC_STAGES, cardiacMotion} from './heart-geometry-source.js';
export {CARDIAC_VIEWS, probePlane} from './heart-poses.js';

const CHAMBERS = {LV: 'lv', RV: 'rv', LA: 'la', RA: 'ra'};
const VESSELS = {
  LVOT: 'lvot', RVOT: 'rvot', Ao: 'aorta', Arch: 'aortic-arch', DescAo: 'descending-aorta',
  PA: 'pulmonary-artery', RPA: 'right-pulmonary-artery', IVC: 'ivc', SVC: 'svc',
};
const BRANCHES = ['brachiocephalic', 'left-common-carotid', 'left-subclavian'];
const MUSCLES = {
  'left-anterior-papillary': 'LV', 'left-posterior-papillary': 'LV', 'right-papillary': 'RV',
};
const VALVES = {
  MV: ['mitral-hinge', 'mitral-sheet-a', 'mitral-sheet-b'],
  TV: ['tricuspid-hinge', 'tricuspid-sheet-a', 'tricuspid-sheet-b'],
  AV: ['aortic-hinge', 'aortic-cusp-a', 'aortic-cusp-b', 'aortic-cusp-c'],
  PV: ['pulmonary-hinge', 'pulmonary-cusp-a', 'pulmonary-cusp-b', 'pulmonary-cusp-c'],
};

// Named structural targets from the standalone dispatch. Optional structures
// can disappear without disabling an unrelated acquisition.
const VIEW_TARGETS = {
  a2c: ['LV', 'LA', 'MV'],
  a3c: ['LV', 'LA', 'Ao', 'LVOT', 'MV', 'AV'],
  a4c: ['LV', 'LA', 'RV', 'RA', 'MV', 'TV'],
  a5c: ['LV', 'LA', 'RV', 'RA', 'LVOT', 'AV', 'MV', 'TV'],
  plax: ['LV', 'LA', 'Ao', 'MV', 'AV'],
  'psax-apical': ['LV'],
  'psax-av': ['Ao', 'RVOT', 'AV'],
  'psax-mv': ['LV', 'RV', 'MV'],
  'psax-papillary': ['LV', 'papillary'],
  'rv-focused': ['LV', 'LA', 'RV', 'RA', 'TV'],
  'rv-inflow': ['RV', 'RA', 'TV'],
  'rv-outflow': ['RVOT', 'PA', 'PV'],
  'subcostal-4c': ['LV', 'LA', 'RV', 'RA', 'TV'],
  'subcostal-aorta': ['DescAo'],
  'subcostal-ivc': ['RA', 'IVC'],
  'subcostal-sax': ['RVOT', 'PA', 'PV'],
  'suprasternal-arch': ['Arch'],
};
const pairIds = (port) => [port + '-wall', port + '-lumen'];
const stationaryParts = new Set([...Object.values(VESSELS).filter((port) =>
  !['lvot', 'rvot', 'ivc'].includes(port)), ...BRANCHES].flatMap(pairIds));
const nativeIvcParts = new Set(pairIds('ivc'));
const anatomyPort = (name) => CHAMBERS[name] ?? VESSELS[name];
const allParts = [
  ...[...Object.values(CHAMBERS), ...Object.values(VESSELS), ...BRANCHES].flatMap(pairIds),
  ...Object.keys(MUSCLES), ...Object.values(VALVES).flat(),
];
const viewParts = Object.fromEntries(Object.entries(VIEW_TARGETS).map(([view, names]) => [view,
  names.flatMap((name) => VALVES[name] ?? (name === 'papillary'
    ? ['left-anterior-papillary', 'left-posterior-papillary'] : pairIds(anatomyPort(name)))),
]));

const rest = new Map();
const pending = new Map();
const failed = new Set();
const frameCache = new Map();
const sectionCache = new WeakMap();
const ringCache = new WeakMap();
const stationaryCuts = new WeakMap();
const evaluateValves = createValveParts(sourceFrame(0));
const references = new Map();
let bindingTable;
let tableRequest;
let tableUnavailable = false;
let revision = 0;

function neededParts(viewId, extra = []) {
  const defaults = viewId === null ? [] : viewId === undefined ? allParts : viewParts[viewId] ?? viewParts.a4c;
  return [...new Set([...defaults, ...extra])];
}

export function heartGeometryAvailability(viewId, extra) {
  const missing = neededParts(viewId, extra).filter((id) => !rest.has(id));
  const loading = missing.some((id) => !failed.has(id) && (!bindingTable || Object.hasOwn(bindingTable, id)));
  return {status: !missing.length ? 'ready' : loading && !tableUnavailable ? 'loading' : 'unavailable', missing};
}

export function heartGeometryRevision() {
  return revision;
}

function evaluate(frame, options) {
  const parts = registeredEchoParts(frame, options);
  for (const [id, mesh] of Object.entries(evaluateValves(frame))) parts.set(id, mesh);
  return parts;
}

function referenceAt(phase) {
  if (!references.has(phase)) references.set(phase, evaluate(sourceFrame(phase)));
  return references.get(phase);
}

async function request(url, reload) {
  const response = await fetch(url, {
    cache: reload ? 'reload' : 'default',
    signal: AbortSignal.timeout(15_000),
  });
  if (!response.ok) throw new Error('Geometry request failed (' + response.status + ')');
  return response;
}

async function loadTable(reload) {
  if (bindingTable || tableRequest) return bindingTable ?? tableRequest;
  tableUnavailable = false;
  tableRequest = (async () => {
    try {
      const response = await request(new URL('./registered/geometry-bindings.json', import.meta.url), reload);
      const data = await response.json();
      if (!data.parts || Array.isArray(data.parts) || typeof data.parts !== 'object') {
        throw new Error('Invalid cardiac geometry binding table');
      }
      bindingTable = data.parts;
      return bindingTable;
    } catch {
      tableUnavailable = true;
      return undefined;
    } finally {
      tableRequest = undefined;
    }
  })();
  return tableRequest;
}

async function acquireGeometry(id, entry, reload) {
  if (!entry || typeof entry.file !== 'string' || !/^meshes\/[a-z0-9-]+\.mesh$/.test(entry.file)
      || !/^[0-9a-f]{64}$/.test(entry.sha256) || !Number.isInteger(entry.bytes)
      || entry.referencePhase !== 0) {
    throw new Error('Invalid geometry binding for ' + id);
  }
  const response = await request(new URL('./registered/' + entry.file, import.meta.url), reload);
  const buffer = await response.arrayBuffer();
  if (buffer.byteLength !== entry.bytes || buffer.byteLength < 8) throw new Error('Geometry byte length mismatch');
  const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', buffer));
  const sha256 = Array.from(digest, (value) => value.toString(16).padStart(2, '0')).join('');
  if (sha256 !== entry.sha256) throw new Error('Geometry checksum mismatch');
  const header = new DataView(buffer);
  const vertices = header.getUint32(0, true) * 3;
  const faces = header.getUint32(4, true) * 3;
  if (!vertices || !faces || 8 + 4 * (vertices + faces) !== buffer.byteLength) {
    throw new Error('Invalid packed cardiac geometry');
  }
  const positions = Float32Array.from({length: vertices}, (_, i) => header.getFloat32(8 + 4 * i, true));
  const indices = Uint32Array.from({length: faces}, (_, i) => header.getUint32(8 + 4 * (vertices + i), true));
  const bind = bindEchoPhase({positions, indices}, referenceAt(entry.referencePhase).get(id));
  const shell = prepareMeshShell(positions, indices);
  if (shell.status !== 'ready') throw new Error('Invalid cardiac mesh topology');
  return {bind, shell, sha256};
}

function loadPart(id, table, reload) {
  if (rest.has(id) || pending.has(id)) return pending.get(id);
  failed.delete(id);
  const work = acquireGeometry(id, table[id], reload)
    .then((part) => {
      rest.set(id, part);
      frameCache.clear();
      revision += 1;
    })
    .catch(() => failed.add(id))
    .finally(() => pending.delete(id));
  pending.set(id, work);
  return work;
}

async function loadGeometry(viewId, extra, reload) {
  const table = await loadTable(reload);
  if (table) await Promise.all(neededParts(viewId, extra).map((id) => loadPart(id, table, reload)));
  return heartGeometryAvailability(viewId, extra);
}

export function initializeHeartGeometry() {
  return loadGeometry(undefined, undefined, false);
}

export function retryHeartGeometry(viewId, extraRequiredParts) {
  return loadGeometry(viewId, extraRequiredParts, true);
}

function point(positions, index) {
  const start = index * 3;
  return [positions[start], positions[start + 1], positions[start + 2]];
}

function ringsOf(mesh) {
  if (mesh.stationary && ringCache.has(mesh)) return ringCache.get(mesh);
  const rings = mesh.ringIndices.map((row) => row.map((index) => point(mesh.positions, index)));
  if (mesh.stationary) ringCache.set(mesh, rings);
  return rings;
}

function sheetsOf(mesh) {
  return mesh.midpagePairs.map((row) => row.map(([a, b]) => {
    const first = a * 3;
    const second = b * 3;
    const xyz = mesh.positions;
    return [(xyz[first] + xyz[second]) / 2,
      (xyz[first + 1] + xyz[second + 1]) / 2,
      (xyz[first + 2] + xyz[second + 2]) / 2];
  }));
}

function completePair(parts, port) {
  const wall = parts.get(port + '-wall');
  const lumen = parts.get(port + '-lumen');
  return wall && lumen ? {wall, lumen} : null;
}

function boundFrame(source, options) {
  const parts = new Map();
  for (const [id, target] of evaluate(source, options)) {
    const acquired = rest.get(id);
    if (!acquired) continue;
    const stationary = stationaryParts.has(id) || (!options.ivcProfile && nativeIvcParts.has(id));
    const phased = stationary && acquired.stationary ||
      {...acquired.bind(target), shell: acquired.shell, sha256: acquired.sha256, stationary};
    if (stationary) acquired.stationary = phased;
    parts.set(id, phased);
  }
  const chambers = {};
  for (const [name, port] of Object.entries(CHAMBERS)) {
    const pair = completePair(parts, port);
    if (pair) chambers[name] = {name, wall: ringsOf(pair.wall), lumen: ringsOf(pair.lumen)};
  }
  const vessels = {};
  for (const [name, port] of Object.entries(VESSELS)) {
    const pair = completePair(parts, port);
    if (pair) vessels[name] = {name, wall: [ringsOf(pair.wall)], lumen: [ringsOf(pair.lumen)]};
  }
  const branches = BRANCHES.map((port) => completePair(parts, port)).filter(Boolean);
  if (branches.length) {
    vessels['Arch branches'] = {name: 'Arch branches',
      wall: branches.map(({wall}) => ringsOf(wall)), lumen: branches.map(({lumen}) => ringsOf(lumen))};
  }
  const details = [];
  for (const [name, group] of Object.entries(VALVES)) {
    if (!group.every((id) => parts.has(id))) continue;
    group.slice(1).forEach((id) => details.push({id, name, material: 'leaflet', rings: sheetsOf(parts.get(id))}));
  }
  for (const [id, name] of Object.entries(MUSCLES)) {
    if (parts.has(id)) details.push({id, name, material: 'muscle', rings: ringsOf(parts.get(id))});
  }
  return {motion: source.motion, parts, chambers, vessels, details, geometryRevision: revision};
}

export function heartFrame(phase, options = {}) {
  const normalized = phase >= 0 && phase < 1 ? phase : ((phase % 1) + 1) % 1;
  const {ivcProfile, respiratorySeconds, ivcMinimumMm} = options;
  const key = [normalized, ivcProfile, ivcProfile && respiratorySeconds, ivcProfile && ivcMinimumMm].join('/');
  const cached = frameCache.get(key);
  if (cached) return cached;
  const frame = boundFrame(sourceFrame(normalized), {ivcProfile, respiratorySeconds, ivcMinimumMm});
  if (frameCache.size >= 6) frameCache.delete(frameCache.keys().next().value);
  frameCache.set(key, frame);
  return frame;
}

function packedSections(frame, plane) {
  // Return complete loops for the canonical sector renderer, which clips
  // at the real acoustic aperture. The enclosing slice crop changes no plane.
  const back = 260;
  const scan = createScanPlane({
    contact: plane.world(0, -back), width: plane.right, beam: plane.down,
    fieldWidthMm: 900, fieldDepthMm: 760,
  }, 1);
  if (!stationaryCuts.has(plane)) stationaryCuts.set(plane, new WeakMap());
  const cached = stationaryCuts.get(plane);
  const cut = (mesh) => {
    if (mesh.stationary && cached.has(mesh)) return cached.get(mesh);
    const section = sliceMeshShell({...mesh.shell, positions: mesh.positions}, scan);
    const loops = section.loops?.map((loop) => {
      const points = loop.map(([x, y]) => [x, y - back]);
      return [...points, points[0]];
    }) ?? [];
    if (mesh.stationary) cached.set(mesh, loops);
    return loops;
  };
  const getPair = (port) => {
    const pair = completePair(frame.parts, port);
    return pair ? {wall: cut(pair.wall), lumen: cut(pair.lumen)} : {wall: [], lumen: []};
  };
  const chambers = Object.fromEntries([...Object.entries(CHAMBERS), ...Object.entries(VESSELS)]
    .map(([name, port]) => [name, getPair(port)]));
  const branches = BRANCHES.map(getPair);
  chambers['Arch branches'] = {wall: branches.flatMap((part) => part.wall), lumen: branches.flatMap((part) => part.lumen)};
  const muscleCuts = Object.keys(MUSCLES).flatMap((id) => frame.parts.has(id) ? cut(frame.parts.get(id)) : []);
  const sheets = frame.details.filter(({material}) => material === 'leaflet');
  const {valveCuts} = sliceSheets({chambers: {}, vessels: {}, details: sheets}, plane);
  // Every regional lumen stays separately measurable. The existing B-mode
  // renderer paints the occupied areas as a union and suppresses adjacent
  // internal closure edges. 3D follows the lateral rows only.
  return {chambers, muscleCuts, valveCuts, geometryRevision: frame.geometryRevision};
}

export function heartSection(frame, plane) {
  let sections = sectionCache.get(frame);
  if (!sections) {
    sections = new WeakMap();
    sectionCache.set(frame, sections);
  }
  if (!sections.has(plane)) sections.set(plane, packedSections(frame, plane));
  return sections.get(plane);
}

export function measurementContour(phase, viewId, chamber, tilt = 0) {
  const port = anatomyPort(chamber);
  if (!port || heartGeometryAvailability(viewId, pairIds(port)).status !== 'ready') return [];
  const section = heartSection(heartFrame(phase), probePlane(tilt, viewId));
  return largestContour(section.chambers[chamber].lumen);
}
