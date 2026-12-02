// Mesh coordinates share an isotropic source grid. Scan coordinates are [lateral, depth] in mm.
const EPSILON = 1e-8;
const dot = (a, b) => a.reduce((sum, x, i) => sum + x * b[i], 0);
const cross = (a, b) => [
  a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0],
];

export function createScanPlane({contact, width, beam, fieldWidthMm, fieldDepthMm, lensRadiusMm, sectorHalfAngleDeg}, mmPerUnit) {
  if ([contact, width, beam].some(v => v?.length !== 3 || !Array.from(v).every(Number.isFinite))
    || [fieldWidthMm, fieldDepthMm, mmPerUnit].some(value => !Number.isFinite(value) || value <= 0)
    || Math.abs(dot(width, width) - 1) > 1e-6 || Math.abs(dot(beam, beam) - 1) > 1e-6
    || Math.abs(dot(width, beam)) > 1e-6) {
    throw new RangeError('The scan needs a finite orthonormal pose and positive physical dimensions.');
  }
  return {contact, width, beam, normal: cross(width, beam), fieldWidthMm, fieldDepthMm, mmPerUnit,
    ...(lensRadiusMm && {lensRadiusMm, sectorHalfAngleDeg})};
}

export function linearRaster(plane, columns = 500, rows = 350) {
  if (plane.lensRadiusMm) {
    return {columns, rows, pitchMm: Math.max(.41, plane.fieldDepthMm / (rows - 21)), origin: [columns / 2, 12]};
  }
  return {columns, rows, pitchMm: plane.fieldDepthMm / (rows - 14), origin: [(columns - 1) / 2, 6.5]};
}

function inField(plane, x, y) {
  if (!plane.lensRadiusMm) return Math.abs(x) <= plane.fieldWidthMm / 2 && y >= 0 && y <= plane.fieldDepthMm;
  const radius = Math.hypot(x, y + plane.lensRadiusMm);
  const angle = Math.atan2(x, y + plane.lensRadiusMm);
  return radius >= plane.lensRadiusMm && radius <= plane.lensRadiusMm + plane.fieldDepthMm
    && Math.abs(angle) <= plane.sectorHalfAngleDeg * Math.PI / 180;
}

export function scanPixel(raster, [x, y]) {
  return [x / raster.pitchMm + raster.origin[0], y / raster.pitchMm + raster.origin[1]];
}

export function pointInSource(plane, [x, y]) {
  return Array.from(plane.contact, (value, i) => value + (x * plane.width[i] + y * plane.beam[i]) / plane.mmPerUnit);
}

function unavailable(reason) { return {status: 'unavailable', reason}; }

// Require two oppositely oriented incident faces per edge and one cyclic
// triangle fan per vertex. Validate once, before any frame uses this shell.
export function prepareMeshShell(positions, indices) {
  if (!positions?.length || !indices?.length || positions.length % 3 || indices.length % 3
    || !positions.every(Number.isFinite)) return unavailable('invalid-mesh');
  const vertexCount = positions.length / 3;
  const fans = Array.from({length: vertexCount}, () => new Map());
  const edges = new Map();
  const edgeIds = new Uint32Array(indices.length);
  for (let face = 0; face < indices.length; face += 3) {
    const a = indices[face], b = indices[face + 1], c = indices[face + 2];
    if (![a, b, c].every(i => Number.isInteger(i) && i >= 0 && i < vertexCount)
      || a === b || b === c || c === a) return unavailable('invalid-triangle');
    const delta = i => [0, 1, 2].map(axis => positions[3 * i + axis] - positions[3 * a + axis]);
    if (!cross(delta(b), delta(c)).some(Boolean)) return unavailable('degenerate-triangle');
    const corners = [a, b, c];
    for (let side = 0; side < 3; side += 1) {
      const from = corners[side], to = corners[(side + 1) % 3], opposite = corners[(side + 2) % 3];
      const lo = Math.min(from, to), hi = Math.max(from, to);
      const key = lo * vertexCount + hi;
      let edge = edges.get(key);
      if (!edge) {
        edge = {id: edges.size, direction: from === lo};
        edges.set(key, edge);
      } else {
        if (edge.paired || edge.direction === (from === lo)) return unavailable('non-manifold-edge');
        edge.paired = true;
      }
      edgeIds[face + side] = edge.id;
      fans[from].set(to, opposite);
    }
  }
  if ([...edges.values()].some(edge => !edge.paired)) return unavailable('open-shell');
  for (const fan of fans) {
    if (!fan.size) return unavailable('unreferenced-vertex');
    const start = fan.keys().next().value;
    let next = start;
    let count = 0;
    do {
      next = fan.get(next);
      count += 1;
    } while (next !== start && next !== undefined && count <= fan.size);
    if (next !== start || count !== fan.size) return unavailable('non-manifold-vertex');
  }
  const components = new Int32Array(vertexCount).fill(-1);
  let componentCount = 0;
  for (let vertex = 0; vertex < vertexCount; vertex += 1) {
    if (components[vertex] !== -1) continue;
    const pending = [vertex];
    components[vertex] = componentCount;
    while (pending.length) {
      for (const neighbor of fans[pending.pop()].keys()) {
        if (components[neighbor] === -1) {
          components[neighbor] = componentCount;
          pending.push(neighbor);
        }
      }
    }
    componentCount += 1;
  }
  return {status: 'ready', positions, indices, edgeIds, components, componentCount};
}

// The half-open sign rule resolves exact vertices and coplanar triangles
// without moving the plane. Edge IDs keep coincident crossings distinct.
export function sliceMeshShell(shell, plane) {
  if (shell?.status !== 'ready') return unavailable(shell?.reason ?? 'mesh-missing');
  const {positions, indices, edgeIds, components, componentCount} = shell;
  const {contact, width, beam, normal, mmPerUnit} = plane;
  const distances = new Float64Array(positions.length / 3);
  const sides = new Uint8Array(componentCount);
  for (let i = 0; i < distances.length; i += 1) {
    const x = positions[3 * i] - contact[0], y = positions[3 * i + 1] - contact[1];
    const z = positions[3 * i + 2] - contact[2];
    const distance = x * normal[0] + y * normal[1] + z * normal[2];
    distances[i] = Math.abs(distance) <= EPSILON ? 0 : distance;
    if (distances[i] > 0) sides[components[i]] |= 1;
    if (distances[i] < 0) sides[components[i]] |= 2;
  }
  // A component touching from one side contributes no interior area, even
  // if a separate component touches from the opposite side.
  if (!sides.includes(3)) return {status: 'empty', loops: [], plane};

  const crossings = new Map();
  const connect = (id, a, b, neighbor) => {
    if (!crossings.has(id)) {
      const t = distances[a] / (distances[a] - distances[b]);
      const source = Array.from(contact, (origin, axis) => positions[3 * a + axis]
        + (positions[3 * b + axis] - positions[3 * a + axis]) * t - origin);
      crossings.set(id, {point: [dot(source, width) * mmPerUnit, dot(source, beam) * mmPerUnit], near: []});
    }
    crossings.get(id).near.push(neighbor);
  };
  for (let i = 0; i < indices.length; i += 3) {
    const a = indices[i], b = indices[i + 1], c = indices[i + 2];
    if (sides[components[a]] !== 3) continue;
    const aBelow = distances[a] < 0, bBelow = distances[b] < 0, cBelow = distances[c] < 0;
    if (aBelow === bBelow && aBelow === cBelow) continue;
    const ab = edgeIds[i], bc = edgeIds[i + 1], ca = edgeIds[i + 2];
    if (aBelow === bBelow) {
      connect(bc, b, c, ca);
      connect(ca, c, a, bc);
    } else if (bBelow === cBelow) {
      connect(ab, a, b, ca);
      connect(ca, c, a, ab);
    } else {
      connect(ab, a, b, bc);
      connect(bc, b, c, ab);
    }
  }

  const loops = [];
  while (crossings.size) {
    const start = crossings.keys().next().value;
    let previous = -1, current = start;
    const points = [];
    do {
      const crossing = crossings.get(current);
      if (crossing?.near.length !== 2) return unavailable('open-section');
      crossings.delete(current);
      const last = points.at(-1);
      const [x, y] = crossing.point;
      if (!last || x !== last[0] || y !== last[1]) points.push(crossing.point);
      const next = crossing.near[0] === previous ? crossing.near[1] : crossing.near[0];
      previous = current;
      current = next;
    } while (current !== start);
    let area = 0;
    for (let i = 0, last = points.at(-1); i < points.length; last = points[i++]) {
      area += last[0] * points[i][1] - points[i][0] * last[1];
    }
    if (points.length >= 3 && Math.abs(area) > EPSILON) loops.push(points);
  }
  const section = {status: 'section', loops, plane};
  if (intersectsField(section)) return section;
  return {status: 'empty', loops: [], plane};
}

// A slice can cross the aperture between sampling centers. Determine its
// physical extent before rasterizing, including a shell that encloses the field.
function intersectsField(section) {
  const {fieldWidthMm, fieldDepthMm} = section.plane;
  const halfWidth = fieldWidthMm / 2;
  for (const loop of section.loops) {
    for (let i = 0, a = loop.at(-1); i < loop.length; a = loop[i++]) {
      const b = loop[i];
      if (-halfWidth < b[0] && b[0] < halfWidth && 0 < b[1] && b[1] < fieldDepthMm) return true;
      // Intersect the open x and depth intervals along this segment.
      let start = 0, end = 1;
      for (let axis = 0; axis < 2; axis += 1) {
        const lo = axis === 0 ? -halfWidth : 0, hi = axis === 0 ? halfWidth : fieldDepthMm;
        const step = b[axis] - a[axis];
        if (step === 0) {
          if (a[axis] <= lo || a[axis] >= hi) end = start;
        } else {
          const near = (lo - a[axis]) / step, far = (hi - a[axis]) / step;
          start = Math.max(start, Math.min(near, far));
          end = Math.min(end, Math.max(near, far));
        }
      }
      if (start < end) return true;
    }
  }
  return sectionSpans(section, 'width', fieldDepthMm / 2)
    .some(([left, right]) => left < 0 && right > 0);
}

// Keep one result per input part so a missing part cannot stand in for a
// negative section, and unaffected parts remain available.
export function sliceMeshParts(parts, plane) {
  return new Map(parts.filter(part => part.role !== 'pose-only')
    .map(({id, shell}) => [id, sliceMeshShell(shell, plane)]));
}

export function sectionSpans(section, axis, atMm) {
  const coordinate = axis === 'width' ? 0 : 1;
  const other = 1 - coordinate;
  const hits = [];
  for (const loop of section.loops) {
    for (let i = 0, a = loop.at(-1); i < loop.length; a = loop[i++]) {
      const b = loop[i];
      if ((a[other] < atMm) === (b[other] < atMm)) continue;
      const t = (atMm - a[other]) / (b[other] - a[other]);
      hits.push(a[coordinate] + t * (b[coordinate] - a[coordinate]));
    }
  }
  hits.sort((a, b) => a - b);
  const spans = [];
  for (let i = 0; i + 1 < hits.length; i += 2) {
    if (hits[i + 1] - hits[i] > EPSILON) spans.push([hits[i], hits[i + 1]]);
  }
  return spans;
}

// A mark retains its authored line when a frame changes. A crop edge is
// never a measured endpoint.
export function sectionCaliper(section, {axis, atMm, sourceX, span, innerPart}, inner) {
  if (section?.status !== 'section') return unavailable(section?.reason ?? 'no-measurable-section');
  if (!['width', 'depth'].includes(axis) || !Number.isFinite(atMm)) {
    throw new RangeError('A caliper needs a width or depth axis and a finite line location.');
  }
  const bounds = [sourceX?.[0] ?? -Infinity, sourceX?.[1] ?? Infinity];
  const {plane} = section;
  const width = axis === 'width';
  const variable = (width ? plane.width : plane.beam)[0] / plane.mmPerUnit;
  const base = (width ? plane.beam : plane.width)[0] * atMm / plane.mmPerUnit + plane.contact[0];
  let lower = -Infinity, upper = Infinity;
  if (Math.abs(variable) <= EPSILON) {
    if (base < bounds[0] || base > bounds[1]) return unavailable('outside-partition');
  } else {
    const range = bounds.map(boundary => (boundary - base) / variable);
    lower = Math.min(...range);
    upper = Math.max(...range);
  }
  const spans = sectionSpans(section, axis, atMm).map(([start, end]) =>
    [Math.max(start, lower), Math.min(end, upper)]).filter(([start, end]) => end - start > EPSILON);
  const best = span === 'anterior' ? spans.find(([, end]) => end > 0) : spans.reduce((longest, interval) =>
    !longest || interval[1] - interval[0] > longest[1] - longest[0] ? interval : longest, null);
  if (!best) return unavailable('no-measurable-section');
  let interval = best;
  if (innerPart) {
    if (inner?.status !== 'section') return unavailable(inner?.reason ?? 'no-measurable-inner-section');
    const inside = sectionSpans(inner, axis, atMm).find(([start, end]) => start > best[0] && end < best[1]);
    if (!inside) return unavailable('inner-shell-not-enclosed-on-caliper');
    interval = [best[0], inside[0]];
  }
  const endpointsMm = interval.map(value => width ? [value, atMm] : [atMm, value]);
  if (endpointsMm.some(([x, y]) => !inField(plane, x, y))) {
    return {...unavailable('outside-field'), outsideFieldEndpointsMm: endpointsMm};
  }
  return {status: 'measured', endpointsMm, lengthMm: interval[1] - interval[0]};
}

// Separate masks preserve overlapping anatomy and allow a nested hilum
// to take display precedence over its cortex.
export function rasterizeSection(section, raster, mask = new Uint8Array(raster.columns * raster.rows)) {
  mask.fill(0);
  if (section.status !== 'section') return mask;
  const {columns, rows, origin, pitchMm} = raster;
  const {fieldWidthMm, fieldDepthMm} = section.plane;
  const minRow = Math.max(0, Math.ceil(origin[1]));
  const maxRow = Math.min(rows - 1, Math.floor(origin[1] + fieldDepthMm / pitchMm));
  const minCol = Math.max(0, Math.ceil(origin[0] - fieldWidthMm / (2 * pitchMm)));
  const maxCol = Math.min(columns - 1, Math.floor(origin[0] + fieldWidthMm / (2 * pitchMm)));
  const hitsByRow = Array.from({length: rows}, () => []);
  for (const loop of section.loops) {
    for (let i = 0, a = loop.at(-1); i < loop.length; a = loop[i++]) {
      const b = loop[i];
      if (a[1] === b[1]) continue;
      const [lo, hi] = a[1] < b[1] ? [a, b] : [b, a];
      const first = Math.max(minRow, Math.floor(lo[1] / pitchMm + origin[1]) + 1);
      const end = Math.min(maxRow, Math.floor(hi[1] / pitchMm + origin[1]));
      const slope = (hi[0] - lo[0]) / (hi[1] - lo[1]);
      for (let row = first; row <= end; row += 1) {
        const depth = (row - origin[1]) * pitchMm;
        hitsByRow[row].push(lo[0] + (depth - lo[1]) * slope);
      }
    }
  }
  for (let row = minRow; row <= maxRow; row += 1) {
    const hits = hitsByRow[row].sort((a, b) => a - b);
    for (let i = 0; i + 1 < hits.length; i += 2) {
      const start = Math.max(minCol, Math.ceil(hits[i] / pitchMm + origin[0]));
      const end = Math.min(maxCol + 1, Math.ceil(hits[i + 1] / pitchMm + origin[0]));
      if (start < end) mask.fill(1, row * columns + start, row * columns + end);
    }
  }
  return mask;
}
