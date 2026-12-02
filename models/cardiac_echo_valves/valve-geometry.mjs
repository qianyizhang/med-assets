// Valve coordinates are native illustrative echo millimetres.
const TAU = 2 * Math.PI;
const AS_AXIS = normalize([-0.11, 0.85, -0.51]);
const AS_CENTER = [10, 117, -22];
const AS_ACROSS = normalize(cross([1, 0, 0], AS_AXIS));
const AS_SPAN = cross(AS_ACROSS, AS_AXIS);
const AS_ECCENTRIC = add(scale(AS_ACROSS, 0.66), scale(AS_SPAN, -0.61));
const AS_RESTRICTION = 0.22;
const ALPHABET = ['a', 'b', 'c'];

function add(a, b) { return a.map((value, axis) => value + b[axis]); }
function sub(a, b) { return a.map((value, axis) => value - b[axis]); }
function scale(a, factor) { return a.map(value => value * factor); }
function mix(a, b, weight) { return add(a, scale(sub(b, a), weight)); }
function dot(a, b) { return a.reduce((sum, value, axis) => sum + value * b[axis], 0); }
function cross([x, y, z], [u, v, w]) { return [y * w - z * v, z * u - x * w, x * v - y * u]; }
function normalize(v) { return scale(v, 1 / Math.hypot(...v)); }

function patchPoint(rows, row, column) {
  const i = Math.min(Math.floor(row), rows.length - 2);
  const j = Math.min(Math.floor(column), rows[0].length - 2);
  return mix(mix(rows[i][j], rows[i][j + 1], column - j),
    mix(rows[i + 1][j], rows[i + 1][j + 1], column - j), row - i);
}

function surface(rows) {
  // The exact source collapses each full commissural column onto a
  // single hinge point. Trim submillimetre fractions before thickening.
  const columns = rows[0].length;
  const last = columns - 1;
  return rows.map((_, i) => Array.from({length: columns}, (_, j) =>
    patchPoint(rows, i, 0.25 + j * (last - 0.5) / last)));
}

function mesh(outer, faces, extras = {}) {
  const points = new Float32Array(outer.flat());
  const winding = faces.reduce((total, [a, b, c]) => total + dot(outer[a], cross(outer[b], outer[c])), 0);
  const indices = Uint32Array.from((winding > 0 ? faces : faces.map(([a, b, c]) => [a, c, b])).flat());
  return {positions: points, indices, ...extras};
}

function thickened(rows, thickness) {
  const count = rows[0].length;
  const size = rows.length * count;
  const layers = rows.flatMap((row, i) => row.map((point, j) => {
    const du = sub(rows[Math.min(i + 1, rows.length - 1)][j], rows[Math.max(i - 1, 0)][j]);
    const dv = sub(row[Math.min(j + 1, count - 1)], row[Math.max(j - 1, 0)]);
    const normal = normalize(cross(du, dv));
    const edge = Math.sin(Math.PI * j / (count - 1));
    const depth = i / (rows.length - 1);
    const space = thickness * (0.12 + 0.88 * edge) * (0.6 + 0.4 * depth);
    return [add(point, scale(normal, space / 2)), add(point, scale(normal, -space / 2))];
  }));
  const faces = [];
  function quad(a, b, c, d) { faces.push([a, b, c], [a, c, d]); }
  for (let i = 0; i < rows.length - 1; i += 1) {
    for (let j = 0; j < count - 1; j += 1) {
      const a = i * count + j, b = a + 1, c = b + count, d = a + count;
      quad(a, b, c, d);
      quad(d + size, c + size, b + size, a + size);
    }
  }
  const edge = [
    ...Array.from({length: count}, (_, j) => j),
    ...Array.from({length: rows.length - 1}, (_, i) => (i + 2) * count - 1),
    ...Array.from({length: count - 1}, (_, j) => size - 2 - j),
    ...Array.from({length: rows.length - 2}, (_, i) => (rows.length - 2 - i) * count),
  ];
  edge.forEach((a, j) => {
    const b = edge[(j + 1) % edge.length];
    quad(b, a, a + size, b + size);
  });
  return mesh([...layers.map(pair => pair[0]), ...layers.map(pair => pair[1])], faces,
    {midpage: rows, hinge: rows[0], tips: rows.at(-1),
      midpagePairs: rows.map((row, i) => row.map((_, j) => [i * count + j, size + i * count + j]))});
}

function ringTube(ring, axis, radius, sides = 10) {
  const points = ring.flatMap((point, i) => {
    const tangent = normalize(sub(ring[(i + 1) % ring.length], ring[(i + ring.length - 1) % ring.length]));
    const radial = normalize(cross(tangent, axis));
    const normal = cross(radial, tangent);
    return Array.from({length: sides}, (_, j) => {
      const angle = TAU * j / sides;
      return add(point, scale(add(scale(radial, Math.cos(angle)), scale(normal, Math.sin(angle))), radius));
    });
  });
  const faces = [];
  for (let i = 0; i < ring.length; i += 1) {
    for (let j = 0; j < sides; j += 1) {
      const top = i * sides, bottom = ((i + 1) % ring.length) * sides, next = (j + 1) % sides;
      faces.push([top + j, bottom + j, bottom + next], [top + j, bottom + next, top + next]);
    }
  }
  const hingeVertexRings = ring.map((_, i) => Array.from({length: sides}, (_, j) => i * sides + j));
  return mesh(points, faces, {hinge: ring, hingeVertexRings});
}

function calcificBody(rows, centerColumn, scaleFactor) {
  const row = rows.length - 1.65;
  const center = patchPoint(rows, row, centerColumn);
  const along = normalize(sub(patchPoint(rows, row, centerColumn + 0.8), patchPoint(rows, row, centerColumn - 0.8)));
  const radial = normalize(sub(patchPoint(rows, row - 0.4, centerColumn), center));
  const normal = normalize(cross(along, radial));
  const transverse = cross(normal, along);
  const points = [add(center, scale(normal, -0.70 * scaleFactor))];
  const faces = [];
  const columns = 18;
  const latitudeCount = 7;
  for (let rowIndex = 1; rowIndex < latitudeCount; rowIndex += 1) {
    const latitude = Math.PI * rowIndex / latitudeCount - Math.PI / 2;
    for (let j = 0; j < columns; j += 1) {
      const angle = TAU * j / columns;
      const horizontal = add(scale(along, 1.85 * Math.cos(angle)), scale(transverse, 0.95 * Math.sin(angle)));
      points.push(add(center, scale(add(scale(horizontal, Math.cos(latitude)),
        scale(normal, 0.70 * Math.sin(latitude))), scaleFactor)));
    }
  }
  const top = points.length;
  points.push(add(center, scale(normal, 0.70 * scaleFactor)));
  for (let j = 0; j < columns; j += 1) {
    const next = (j + 1) % columns;
    faces.push([0, next + 1, j + 1]);
    for (let i = 0; i < latitudeCount - 2; i += 1) {
      const a = 1 + i * columns;
      faces.push([a + j, a + next, a + next + columns], [a + j, a + next + columns, a + j + columns]);
    }
    const final = 1 + (latitudeCount - 2) * columns;
    faces.push([final + j, final + next, top]);
  }
  return mesh(points, faces, {lesionCenter: center});
}

function sheets(frame, name) { return frame.details.filter(detail => detail.name === name).map(detail => detail.rings); }

function semilunarAxis(rows) {
  const points = rows.map(cusp => cusp[0][0]);
  return normalize(cross(sub(points[2], points[0]), sub(points[1], points[0])));
}

function sourceCenter(rows) {
  return scale(rows.map(cusp => cusp[0][0]).reduce(add), 1 / rows.length);
}

export const aorticRoot = Object.freeze({center: AS_CENTER, axis: AS_AXIS, across: AS_ACROSS, span: AS_SPAN});

export function createValveParts(endDiastolicFrame) {
  const closedAortic = sheets(endDiastolicFrame, 'AV');
  return function valveParts(frame, {variant = 'normal'} = {}) {
    const output = {};
    for (const [name, id, ventricle] of [['MV', 'mitral', 'LV'], ['TV', 'tricuspid', 'RV']]) {
      const leafletRows = sheets(frame, name);
      output[id + '-hinge'] = ringTube(frame.chambers[ventricle].lumen.at(-1), [0, 1, 0], 0.26);
      for (let index = 0; index < leafletRows.length; index += 1) {
        const rows = surface(leafletRows[index]);
        // Keep the coapting sheet faces adjacent through closure.
        const side = index ? 1 : -1;
        const separated = rows.map((row, i) => row.map(([x, y, z]) =>
          [x + side * 0.14 * i / (rows.length - 1), y, z]));
        output[id + '-sheet-' + ALPHABET[index]] = thickened(separated, 0.27);
      }
    }
    for (const [name, id] of [['AV', 'aortic'], ['PV', 'pulmonary']]) {
      const original = sheets(frame, name);
      const axis = semilunarAxis(original);
      const center = sourceCenter(original);
      // The root and outflow lofts overlap. A thicker pulmonary cuff
      // reaches their actual lateral boundary without moving the hinge path.
      const cuffRadius = name === 'AV' ? 0.52 : 0.74;
      output[id + '-hinge'] = ringTube(original.flatMap(cusp => cusp[0].slice(0, -1)), axis, cuffRadius);
      const restricted = name === 'AV' && variant === 'aortic-stenosis';
      for (const [index, source] of original.entries()) {
        const bisector = normalize(sub(source[0][Math.floor(source[0].length / 2)], center));
        const phaseOpening = frame.motion[name === 'AV' ? 'aorticOpen' : 'pulmonaryOpen'];
        const apposition = (restricted ? 0.29 : 0.22) * (1 - phaseOpening) ** 3;
        const rows = surface(source.map((row, i) => row.map((point, j) => {
          const t = i / (source.length - 1);
          const separated = scale(bisector, apposition * t);
          if (!restricted) return add(point, separated);
          const blended = mix(closedAortic[index][i][j], point, AS_RESTRICTION);
          const span = Math.sin(Math.PI * j / (row.length - 1));
          return add(add(blended, separated), scale(AS_ECCENTRIC, phaseOpening * span * t * t));
        })));
        const letter = ALPHABET[index];
        output[(restricted ? 'as-aortic' : id) + '-cusp-' + letter] = thickened(rows, restricted ? 0.36 : 0.29);
        if (restricted) output['as-calcific-' + letter] = calcificBody(rows, [7.5, 10, 8][index], [1, 0.91, 1.08][index]);
      }
    }
    return output;
  };
}
