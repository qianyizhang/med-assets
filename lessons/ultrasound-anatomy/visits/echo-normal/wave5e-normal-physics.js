export const dot = (a, b) => a.reduce((sum, value, i) => sum + value * b[i], 0);
export const subtract = (a, b) => a.map((value, i) => value - b[i]);
export const average = (points) => points[0].map((_, i) =>
  points.reduce((sum, point) => sum + point[i], 0) / points.length);
export function unit(vector) {
  const length = Math.hypot(...vector);
  return length > 1e-8 ? vector.map((value) => value / length) : null;
}

const aperture = (plane, [x, y]) => y > 5 && Math.hypot(x, y) < plane.depth
  && Math.abs(Math.atan2(x, y)) < plane.halfAngle;

export function contains(loops, [x, y]) {
  return loops.some((loop) => {
    let inside = false;
    for (let i = 0, j = loop.length - 1; i < loop.length; j = i++) {
      const [ax, ay] = loop[i];
      const [bx, by] = loop[j];
      if ((ay > y) !== (by > y) && x < ax + (bx - ax) * (y - ay) / (by - ay)) inside = !inside;
    }
    return inside;
  });
}

export function area(points) {
  return Math.abs(points.reduce((sum, [x, y], i) => {
    const b = points[(i + 1) % points.length];
    return sum + x * b[1] - y * b[0];
  }, 0)) / 2;
}

export function mainLoop(loops = []) {
  return loops.reduce((largest, loop) => area(loop) > area(largest) ? loop : largest, []);
}

export function denseContour(loop, step = 0.45) {
  return loop.flatMap((a, i) => {
    const direction = subtract(loop[(i + 1) % loop.length], a);
    const count = Math.ceil(Math.hypot(...direction) / step);
    return Array.from({length: count}, (_, j) => a.map((v, k) => v + direction[k] * j / count));
  });
}

export function ringCut(ring, plane) {
  return ring.flatMap((a, i) => {
    const b = ring[(i + 1) % ring.length];
    const start = plane.distance(a);
    const end = plane.distance(b);
    return start > 0 !== end > 0
      ? [plane.section(a.map((v, k) => v + start * (b[k] - v) / (start - end)))] : [];
  });
}

export function rvTrace(heart, cut, plane) {
  const lumen = heart.chambers.RV?.lumen;
  const loop = mainLoop(cut.chambers.RV?.lumen);
  const annulus = lumen && ringCut(lumen.at(-1), plane);
  if (!annulus || annulus.length !== 2 || !loop.length) return null;
  const base = average(annulus);
  const apex = loop.reduce((a, b) => Math.hypot(...subtract(b, base)) > Math.hypot(...subtract(a, base)) ? b : a);
  const contour = denseContour(loop);
  const footprint = [...contour, ...annulus, base, apex];
  if (!footprint.every((point) => aperture(plane, point))) return null;
  return {areaMm2: area(loop), base, apex, annulus, footprint: footprint.map((p) => plane.world(...p))};
}

export function ivcWidth(heart, cut, plane) {
  const tube = heart.vessels.IVC?.lumen?.[0];
  const loops = cut.chambers.IVC?.lumen;
  if (!tube || !loops?.length) return null;
  const ring = Math.floor(tube.length / 2);
  const center = average(tube[ring]);
  const tangent = unit(subtract(average(tube[ring + 1]), average(tube[ring - 1])));
  if (!tangent || Math.abs(plane.distance(center)) > 0.5) return null;
  const anchor = plane.section(center);
  const line = unit([-dot(tangent, plane.down), dot(tangent, plane.right)]);
  if (!line || !contains(loops, anchor)) return null;
  const perpendicular = [-line[1], line[0]];
  const distances = loops.flatMap((loop) => loop.flatMap((a, i) => {
    const b = loop[(i + 1) % loop.length];
    const start = dot(subtract(a, anchor), perpendicular);
    const end = dot(subtract(b, anchor), perpendicular);
    if ((start > 0) === (end > 0)) return [];
    return [dot(subtract(a.map((v, j) => v + (b[j] - v) * start / (start - end)), anchor), line)];
  }));
  const left = Math.max(-Infinity, ...distances.filter((value) => value < 0));
  const right = Math.min(Infinity, ...distances.filter((value) => value > 0));
  if (!Number.isFinite(left + right)) return null;
  const tips = [left, right].map((distance) => anchor.map((v, i) => v + distance * line[i]));
  if (!tips.every((point) => aperture(plane, point))) return null;
  return {widthMm: right - left, tips, worldTips: tips.map((point) => plane.world(...point))};
}

const filling = (e, a) => [[.43, 0], [.51, e], [.56, e * .76], [.68, 0], [.82, 0], [.91, a], [.988, 0]];
const ejection = (peak) => [[.055, 0], [.095, peak * .57], [.16, peak],
  [.275, peak * .79], [.325, peak * .34], [.35, 0]];
export const signals = {
  mitral: {chamber: 'LV', atrium: 'LA', leaflet: 'MV', opening: 'mitralOpen', knots: filling(79, 54), site: [21, 99, -4]},
  tricuspid: {chamber: 'RV', atrium: 'RA', leaflet: 'TV', opening: 'tricuspidOpen', knots: filling(57, 38), site: [-19, 97, -6]},
  aortic: {vessels: ['LVOT', 'Ao'], leaflet: 'AV', opening: 'aorticOpen', knots: ejection(131), site: [10, 117, -22]},
  pulmonary: {vessels: ['RVOT', 'PA'], leaflet: 'PV', opening: 'pulmonaryOpen', knots: ejection(96), site: [-10, 119, -42]},
  lvot: {vessels: ['LVOT'], leaflet: 'AV', opening: 'aorticOpen', knots: ejection(102), site: [14, 105, -18]},
};

// The frozen envelopes are prescribed forward speeds. The displayed sign
// and aliasing come from the local ray and flow direction in this acquisition.
export function speedAt(signal, phase) {
  const data = signals[signal];
  if (!data || phase <= data.knots[0][0] || phase >= data.knots.at(-1)[0]) return 0;
  const next = data.knots.findIndex(([time]) => phase <= time);
  const [a, x] = data.knots[next - 1];
  const [b, y] = data.knots[next];
  const t = (phase - a) / (b - a);
  return x + (y - x) * t * t * (3 - 2 * t);
}

export function wrapVelocity(value, limit) {
  return Math.abs(value) <= limit ? value : ((value + limit) % (2 * limit) + 2 * limit) % (2 * limit) - limit;
}

export function projectedVelocity(speed, flow, ray) {
  return -dot(ray, flow) * speed;
}

function stream(heart, data) {
  if (data.chamber) {
    const rings = heart.chambers[data.chamber]?.lumen;
    const inlet = heart.chambers[data.atrium]?.lumen;
    return rings && inlet ? [
      [data.atrium, inlet.slice(0, Math.ceil(inlet.length * .48)).toReversed()],
      [data.chamber, rings.slice(Math.floor(rings.length * .52)).toReversed()],
    ] : [];
  }
  return data.vessels.flatMap((name) => (heart.vessels[name]?.lumen ?? []).map((rings) => [name, rings]));
}

function segmentDistance2(point, a, b) {
  const delta = subtract(b, a);
  const length = dot(delta, delta);
  const diff = subtract(point, a);
  const t = length ? Math.min(1, Math.max(0, dot(diff, delta) / length)) : 0;
  return diff.reduce((sum, value, i) => sum + (value - t * delta[i]) ** 2, 0);
}

function safeTile(point, size, plane, loops, cut) {
  const half = size / 2;
  const stencil = [[-half, -half], [half, -half], [-half, half], [half, half]];
  const radius = half * Math.SQRT2;
  if (!contains(loops, point) || contains(cut.muscleCuts, point)
      || !stencil.every(([dx, dy]) => aperture(plane, [point[0] + dx, point[1] + dy]))) return false;
  const near = (poly, guard, closed) => poly.some((a, i) => {
    const b = poly[i + 1] ?? (closed && poly[0]);
    return b && point[0] >= Math.min(a[0], b[0]) - guard && point[0] <= Math.max(a[0], b[0]) + guard
      && point[1] >= Math.min(a[1], b[1]) - guard && point[1] <= Math.max(a[1], b[1]) + guard
      && segmentDistance2(point, a, b) < guard ** 2;
  });
  return ![...loops, ...cut.muscleCuts].some((poly) => near(poly, radius, true))
    && !cut.valveCuts.some(({points}) => near(points, radius + 0.35, false));
}

export function colorCells(signal, phase, plane, heart, cut, shadowed, {pitchMm = 1.5, limit = 55} = {}) {
  const data = signals[signal];
  const speed = speedAt(signal, phase);
  const cells = new Map();
  if (!data || speed < 2 || heart.motion[data.opening] < 0.04) return cells;
  for (const [name, rings] of stream(heart, data)) {
    const loops = cut.chambers[name]?.lumen;
    if (!loops?.length) continue;
    const streamCells = new Map();
    const rows = rings.map((ring) => {
      const center = average(ring);
      const radius = Math.min(...ring.map((point) => Math.hypot(...subtract(point, center)))) * 0.68;
      return {center, radius, plane: plane.section(center), normal: plane.distance(center)};
    });
    for (let i = 1; i < rows.length; i += 1) {
      const a = rows[i - 1];
      const b = rows[i];
      const radius = Math.max(a.radius, b.radius);
      if ((a.normal > radius && b.normal > radius) || (a.normal < -radius && b.normal < -radius)) continue;
      const motion = subtract(b.center, a.center);
      const length2 = dot(motion, motion);
      if (length2 < 1e-8) continue;
      const flow = unit(motion);
      const limits = [0, 1].map((j) => [
        Math.ceil((Math.min(a.plane[j], b.plane[j]) - radius) / pitchMm),
        Math.floor((Math.max(a.plane[j], b.plane[j]) + radius) / pitchMm),
      ]);
      for (let j = limits[1][0]; j <= limits[1][1]; j += 1) {
        for (let k = limits[0][0]; k <= limits[0][1]; k += 1) {
          const point = [k * pitchMm, j * pitchMm];
          if (shadowed?.(...point)) continue;
          const world = plane.world(...point);
          const projection = dot(subtract(world, a.center), motion) / length2;
          if ((projection < 0 && i === 1) || (projection > 1 && i === rows.length - 1)) continue;
          const t = Math.min(1, Math.max(0, projection));
          const r = a.radius + t * (b.radius - a.radius);
          const off = subtract(world, a.center.map((v, coordinate) => v + t * motion[coordinate]));
          const distance2 = dot(off, off);
          if (distance2 >= r * r) continue;
          const ray = unit(subtract(world, plane.origin));
          if (!ray) continue;
          const raw = projectedVelocity(speed, flow, ray) * (1 - distance2 / (r * r));
          const key = j + '/' + k;
          if (Math.abs(raw) < 5 || Math.abs(streamCells.get(key)?.raw ?? 0) >= Math.abs(raw)) continue;
          streamCells.set(key, {point, world, tissue: name, raw, displayed: wrapVelocity(raw, limit)});
        }
      }
    }
    for (const [key, cell] of streamCells) {
      if (Math.abs(cells.get(key)?.raw ?? 0) >= Math.abs(cell.raw)
          || !safeTile(cell.point, pitchMm, plane, loops, cut)) continue;
      const half = pitchMm / 2;
      const [x, y] = cell.point;
      if (shadowed && [[-half,-half],[-half,half],[half,-half],[half,half]]
        .some(([dx,dy]) => shadowed(x + dx, y + dy))) continue;
      cells.set(key, cell);
    }
  }
  return cells;
}
