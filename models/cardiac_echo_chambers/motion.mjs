// Native heartFrame millimetres. Keep analytical cap triangles after the
// lateral boundary so a painter can suppress artificial tube-end interfaces.
const CHAMBERS = ['LV', 'LA', 'RV', 'RA'];
const VESSELS = {
  LVOT: 'lvot',
  RVOT: 'rvot',
  Ao: 'aorta',
  Arch: 'aortic-arch',
  DescAo: 'descending-aorta',
  PA: 'pulmonary-artery',
  RPA: 'right-pulmonary-artery',
  IVC: 'ivc',
  SVC: 'svc',
};
const BRANCHES = ['brachiocephalic', 'left-common-carotid', 'left-subclavian'];
const PAPILLARY = ['left-anterior-papillary', 'left-posterior-papillary', 'right-papillary'];

function mean(ring) {
  return [0, 1, 2].map((axis) => ring.reduce((sum, p) => sum + p[axis], 0) / ring.length);
}

function signedVolume(positions, indices) {
  let volume = 0;
  for (let i = 0; i < indices.length; i += 3) {
    const a = indices[i] * 3;
    const b = indices[i + 1] * 3;
    const c = indices[i + 2] * 3;
    volume += positions[a] * (positions[b + 1] * positions[c + 2] - positions[b + 2] * positions[c + 1]);
    volume += positions[a + 1] * (positions[b + 2] * positions[c] - positions[b] * positions[c + 2]);
    volume += positions[a + 2] * (positions[b] * positions[c + 1] - positions[b + 1] * positions[c]);
  }
  return volume / 6;
}

// Pair equal-z points on opposite tricuspid arcs. A conventional fan from
// one rim vertex cuts through the adjacent wall as the crescent tilts.
function tricuspidCap(row) {
  const size = row.length;
  const bottom = size * 3 / 4;
  const right = (i) => row[(bottom + i) % size];
  const left = (i) => row[(bottom - i + size) % size];
  const cap = [];
  for (let i = 0; i < size / 2; i += 1) {
    if (right(i + 1) !== left(i + 1)) cap.push([right(i), right(i + 1), left(i + 1)]);
    if (right(i) !== left(i)) cap.push([right(i), left(i + 1), left(i)]);
  }
  return cap;
}

function closedLoft(rings, {tipStart = false, tipEnd = false, tricuspid = false} = {}) {
  const width = rings[0].length;
  const xyz = [];
  const indices = [];
  const rows = rings.map((ring, row) => {
    const start = xyz.length / 3;
    const pole = (row === 0 && tipStart) || (row === rings.length - 1 && tipEnd);
    const points = pole ? [mean(ring)] : ring;
    for (const point of points) xyz.push(...point);
    return Array.from({length: width}, (_, index) => (pole ? start : start + index));
  });
  for (let row = 1; row < rows.length; row += 1) {
    const before = rows[row - 1];
    const after = rows[row];
    for (let i = 0; i < width; i += 1) {
      const j = (i + 1) % width;
      if (after[i] !== after[j]) indices.push(before[i], after[i], after[j]);
      if (before[i] !== before[j]) indices.push(before[i], after[j], before[j]);
    }
  }
  const lateralTriangleCount = indices.length / 3;
  for (const end of [false, true]) {
    if (end ? tipEnd : tipStart) continue;
    const row = end ? rows.at(-1) : rows[0];
    const triangles = tricuspid
      ? tricuspidCap(row)
      : Array.from({length: width - 2}, (_, i) => [row[0], row[i + 1], row[i + 2]]);
    for (const [a, b, c] of triangles) {
      if (end) indices.push(a, c, b);
      else indices.push(a, b, c);
    }
  }
  if (signedVolume(xyz, indices) < 0) {
    for (let i = 0; i < indices.length; i += 3) {
      [indices[i + 1], indices[i + 2]] = [indices[i + 2], indices[i + 1]];
    }
  }
  return {positions: new Float32Array(xyz), indices: new Uint32Array(indices),
    lateralTriangleCount, ringIndices: rows};
}

// A reproducible sequence of fractional native row indices. Static tubes
// use their original rows. Outflow tube density changes at native subdivision
// thresholds during contraction, so only those two tubes use a common count.
function correspondingRows(rings, count) {
  return Array.from({length: count}, (_, index) => {
    const row = index * (rings.length - 1) / (count - 1);
    const low = Math.floor(row);
    const high = Math.min(low + 1, rings.length - 1);
    return rings[low].map((point, column) => point.map((v, axis) =>
      v + (rings[high][column][axis] - v) * (row - low)));
  });
}

export function respiratoryIvcDiameter(seconds, profile, minimumMm = 7) {
  if (!Number.isFinite(seconds)) throw new RangeError('A finite independent respiratory clock is required');
  const cycle = seconds / 6;
  if (profile === 'worked') return 12 + 5 * Math.cos(2 * Math.PI * cycle);
  if (profile === 'standalone' && Number.isFinite(minimumMm) && minimumMm >= 3 && minimumMm <= 17) {
    return 18 - (18 - minimumMm) * Math.sin(Math.PI * cycle) ** 4;
  }
  throw new RangeError('Unknown IVC profile or inspiratory diameter outside 3–17 mm');
}

function calibratedRows(lumen, wall, diameterMm) {
  const centers = lumen.map(mean);
  return [lumen, wall].map((rows, side) => rows.map((ring, index) => {
    const center = centers[index];
    const radius = Math.hypot(...ring[0].map((v, axis) => v - center[axis]));
    const target = diameterMm / 2 + 1.4 * side;
    return ring.map((point) => point.map((value, axis) => center[axis] + (value - center[axis]) * target / radius));
  }));
}

export function diameterRing(frame, name, diameterMm) {
  const fraction = name === 'IVC' ? 0.5 : name === 'LVOT' ? 0.78 : undefined;
  if (fraction === undefined) throw new RangeError('No registered diameter station for ' + name);
  const {lumen: [lumen], wall: [wall]} = frame.vessels[name];
  const index = Math.floor(lumen.length * fraction);
  if (diameterMm === undefined) return lumen[index];
  const [[ring]] = calibratedRows([lumen[index]], [wall[index]], diameterMm);
  return ring;
}

export function annularRings(frame) {
  const mitral = frame.chambers.LV.lumen.at(-1);
  const tricuspid = frame.chambers.RV.lumen.at(-1);
  const valve = (name, center, tangent) => ({
    center,
    tangent,
    rings: frame.details.filter((part) => part.name === name).map((part) => part.rings[0]),
  });
  return {
    mitral: {center: mean(mitral), rings: [mitral]},
    tricuspid: {center: mean(tricuspid), rings: [tricuspid]},
    aortic: valve('AV', [10, 117, -22], [-0.11, 0.85, -0.51]),
    pulmonary: valve('PV', [-10, 119, -42], [0.26, 0.95, -0.17]),
  };
}

// The frame may come from normal native playback. The two named profiles
// reproduce the explicit source transforms without mutating that frame.
export function registeredEchoParts(frame, {respiratorySeconds, ivcProfile, ivcMinimumMm, lvotDiameterMm} = {}) {
  const parts = new Map();
  for (const name of CHAMBERS) {
    const chamber = frame.chambers[name];
    const tipStart = name.endsWith('V');
    for (const layer of ['wall', 'lumen']) {
      const tricuspid = name === 'RV' || (name === 'RA' && layer === 'lumen');
      parts.set(`${name.toLowerCase()}-${layer}`, closedLoft(chamber[layer], {tipStart, tipEnd: !tipStart, tricuspid}));
    }
  }
  function tube(port, lumen, wall, diameterMm, count) {
    const [inner, outer] = diameterMm === undefined ? [lumen, wall] : calibratedRows(lumen, wall, diameterMm);
    for (const [layer, rows] of [['wall', outer], ['lumen', inner]]) {
      parts.set(`${port}-${layer}`, closedLoft(count ? correspondingRows(rows, count) : rows));
    }
  }
  for (const [name, port] of Object.entries(VESSELS)) {
    const {lumen: [lumen], wall: [wall]} = frame.vessels[name];
    let diameter;
    if (name === 'IVC' && ivcProfile !== undefined) {
      diameter = respiratoryIvcDiameter(respiratorySeconds, ivcProfile, ivcMinimumMm);
    } else if (name === 'LVOT' && lvotDiameterMm !== undefined) {
      if (!Number.isFinite(lvotDiameterMm) || lvotDiameterMm <= 0) {
        throw new RangeError('LVOT diameter must be positive and finite');
      }
      diameter = lvotDiameterMm;
    }
    const count = name === 'LVOT' ? 44 : name === 'RVOT' ? 52 : undefined;
    tube(port, lumen, wall, diameter, count);
  }
  const branches = frame.vessels['Arch branches'];
  BRANCHES.forEach((name, index) => tube(name, branches.lumen[index], branches.wall[index]));
  const muscles = frame.details.filter((part) => part.material === 'muscle');
  PAPILLARY.forEach((name, index) =>
    parts.set(name, closedLoft(muscles[index].rings, {tipStart: true, tipEnd: true})));
  return parts;
}
