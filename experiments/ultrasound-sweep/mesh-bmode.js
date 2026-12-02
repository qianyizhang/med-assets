import {linearRaster, rasterizeSection, scanPixel, sectionCaliper, sliceMeshParts} from './mesh-slicer.js';

// Quantized background intensity is indexed in the same native coordinates
// as the mesh. It supplies diffuse tissue and air/bone along each beam.
export function createBModeVolume(voxels, {shape, origin, offsetHu, stepHu}) {
  if (!(voxels instanceof Uint8Array) || shape.length !== 3 || origin.length !== 3
    || !shape.every(value => Number.isInteger(value) && value > 1)
    || origin.some(value => !Number.isFinite(value))
    || !Number.isFinite(offsetHu) || !Number.isFinite(stepHu) || stepHu <= 0
    || voxels.length !== shape[0] * shape[1] * shape[2]) throw new RangeError('Invalid B-mode volume.');
  const [nx, ny, nz] = shape;
  const [ox, oy, oz] = origin;
  return (sourceX, sourceY, sourceZ) => {
    const x = sourceX - ox, y = sourceY - oy, z = sourceZ - oz;
    const ix = Math.floor(x), iy = Math.floor(y), iz = Math.floor(z);
    if (ix < 0 || ix >= nx - 1 || iy < 0 || iy >= ny - 1 || iz < 0 || iz >= nz - 1) return NaN;
    const i = (iz * ny + iy) * nx + ix;
    const stride = nx * ny;
    const dx = x - ix, dy = y - iy, dz = z - iz;
    const a = voxels[i] + (voxels[i + 1] - voxels[i]) * dx;
    const b = voxels[i + nx] + (voxels[i + nx + 1] - voxels[i + nx]) * dx;
    const c = voxels[i + stride] + (voxels[i + stride + 1] - voxels[i + stride]) * dx;
    const d = voxels[i + stride + nx] + (voxels[i + stride + nx + 1] - voxels[i + stride + nx]) * dx;
    const near = a + (b - a) * dy, far = c + (d - c) * dy;
    return offsetHu + (near + (far - near) * dz) * stepHu;
  };
}

const TEXTURE_SIZE = 64;
const texture = new Float32Array(TEXTURE_SIZE ** 3);
for (let i = 0, state = 0x4ac3ba6e; i < texture.length; i += 1) {
  state = Math.imul(state, 1664525) + 1013904223 | 0;
  texture[i] = (state >>> 0) / 2147483648 - 1;
}
function scatter(x, y, z) {
  // The same material point has the same scatter as the view changes.
  x *= 3.7;
  y *= 5.1;
  z *= 4.0;
  const ix = Math.floor(x), iy = Math.floor(y), iz = Math.floor(z);
  const nx = (ix + 1) & 63, nx0 = ix & 63;
  const strideY = (iy & 63) << 6, nextY = ((iy + 1) & 63) << 6;
  const strideZ = (iz & 63) << 12, nextZ = ((iz + 1) & 63) << 12;
  const dx = x - ix, dy = y - iy, dz = z - iz;
  const a = texture[strideZ + strideY + nx0] * (1 - dx) + texture[strideZ + strideY + nx] * dx;
  const b = texture[strideZ + nextY + nx0] * (1 - dx) + texture[strideZ + nextY + nx] * dx;
  const c = texture[nextZ + strideY + nx0] * (1 - dx) + texture[nextZ + strideY + nx] * dx;
  const d = texture[nextZ + nextY + nx0] * (1 - dx) + texture[nextZ + nextY + nx] * dx;
  return (a * (1 - dy) + b * dy) * (1 - dz) + (c * (1 - dy) + d * dy) * dz;
}

const profiles = {
  thyroid: {tint: [222, 134, 115], shift: 27, scatter: .69, reflection: 11},
  lumen: {tint: [105, 158, 219], shift: -57, scatter: .13, reflection: 9},
  airway: {tint: [183, 156, 121], shift: -26, scatter: .34, reflection: 44, opacity: .72},
  bone: {tint: [225, 207, 164], shift: 0, scatter: .55, reflection: 50, opacity: .85},
  cortex: {tint: [141, 175, 148], shift: -22, scatter: .52, reflection: 4},
  hilum: {tint: [239, 208, 153], shift: 39, scatter: .80, reflection: 10},
};
const background = {shift: 0, scatter: 1, reflection: 0, opacity: 0, tint: [0, 0, 0]};
const clamp = (value, low, high) => Math.max(low, Math.min(high, value));

function getProfile(part) {
  const base = profiles[part.tissue];
  if (!base) throw new Error('Unknown B-mode tissue: ' + part.tissue);
  return {...base, tint: part.tint ?? base.tint, partitions: part.overlayPartitions};
}

// Build one renderer per scan viewport. Its backing raster can be drawn to a
// differently sized display canvas. Frame buffers are reused on the next call.
export function createMeshBModeRenderer({sampleMaterial, columns = 500, rows = 350} = {}) {
  if (!Number.isInteger(columns) || columns <= 0 || !Number.isInteger(rows) || rows <= 14) {
    throw new RangeError('Invalid B-mode raster dimensions.');
  }
  const labels = new Uint8Array(columns * rows);
  const status = new Map();
  const buffers = new Map();
  const shadow = new Float32Array(columns);
  const previousHu = new Float32Array(columns);
  const gray = new Uint8ClampedArray(columns * rows);
  const pixels = new Uint8ClampedArray(columns * rows * 4);

  return function render(plane, parts, marks = [], overlay = false) {
    const raster = linearRaster(plane, columns, rows);
    const sections = sliceMeshParts(parts, plane);
    const materials = [background];
    labels.fill(0);
    status.clear();
    for (const part of parts) {
      const section = sections.get(part.id);
      if (!section) continue;
      if (!buffers.has(part.id)) buffers.set(part.id, new Uint8Array(labels.length));
      const mask = rasterizeSection(section, raster, buffers.get(part.id));
      const material = materials.length;
      materials.push(getProfile(part));
      for (let i = 0; i < mask.length; i += 1) {
        if (mask[i]) labels[i] = material;
      }
      status.set(part.id, section.status);
    }

    const {origin, pitchMm} = raster;
    const halfWidth = plane.fieldWidthMm / 2;
    const firstCol = Math.max(0, Math.ceil(origin[0] - halfWidth / pitchMm));
    const lastCol = Math.min(columns - 1, Math.floor(origin[0] + halfWidth / pitchMm));
    const firstRow = Math.ceil(origin[1]);
    const lastRow = Math.min(rows - 1, Math.floor(origin[1] + plane.fieldDepthMm / pitchMm));
    const [cx, cy, cz] = plane.contact;
    const [wx, wy, wz] = plane.width.map(value => value / plane.mmPerUnit);
    const [bx, by, bz] = plane.beam.map(value => value / plane.mmPerUnit);
    shadow.fill(1);
    previousHu.fill(-980);
    gray.fill(0);
    pixels.fill(0);
    // Opaque black margins in both modes, with exactly the same image bounds.
    for (let i = 3; i < pixels.length; i += 4) pixels[i] = 255;
    for (let row = firstRow; row <= lastRow; row += 1) {
      const depth = (row - origin[1]) * pitchMm;
      const attenuation = Math.exp(-depth / 215);
      const rowAt = row * columns;
      for (let col = firstCol; col <= lastCol; col += 1) {
        const i = rowAt + col;
        const lateral = (col - origin[0]) * pitchMm;
        const x = cx + wx * lateral + bx * depth;
        const y = cy + wy * lateral + by * depth;
        const z = cz + wz * lateral + bz * depth;
        const captured = sampleMaterial?.(x, y, z);
        // A supplied native volume bounds the acquired signal. Keep its unobserved
        // margins opaque black in both modes, including at the superior CT limit.
        if (sampleMaterial && !Number.isFinite(captured)) continue;
        const hu = captured ?? -25 + 30 * Math.sin(depth * .4 + lateral * .2);
        const noise = scatter(x, y, z);
        const id = labels[i], anteriorId = labels[i - columns];
        const material = materials[id], anterior = materials[anteriorId];
        const tissueReturn = id === anteriorId ? 0 : Math.max(material.reflection, anterior?.reflection ?? 0);
        const interfaceReturn = clamp(Math.abs(previousHu[col] - hu) * .58, 0, 110);
        const surfaceReturn = depth < 2 ? 23 * Math.exp(-((depth - 1) ** 2) * 4) : 0;
        const base = 42 + clamp((hu + 67) * .21, -24, 28) + material.shift;
        const backscatter = (base + surfaceReturn + interfaceReturn + tissueReturn + 60 * noise * material.scatter)
          * shadow[col] * attenuation;
        const signal = clamp(backscatter, 1, 245);
        gray[i] = signal;
        const alpha = overlay && id ? .30 : 0;
        // First matching partition wins. Artificial label boundaries never
        // change the physical interface or introduce a new acoustic return.
        const partition = alpha && material.partitions?.find(({sourceX}) => sourceX[0] <= x && x < sourceX[1]);
        const color = partition ? partition.tint : material.tint;
        for (let channel = 0; channel < 3; channel += 1) {
          pixels[4 * i + channel] = signal * (1 - alpha) + color[channel] * alpha;
        }
        const opacity = Math.max(material.opacity ?? 0, clamp((hu - 205) / 390, 0, 1),
          clamp((-hu - 360) / 500, 0, 1));
        if (depth > 4) shadow[col] *= 1 - Math.min(.7, opacity * pitchMm * .29);
        previousHu[col] = hu;
      }
    }
    const calipers = new Map(marks.map(mark => [mark.id, sectionCaliper(sections.get(mark.part), mark)]));
    return {raster, gray, pixels, sections, status, calipers};
  };
}

export function drawSectionCalipers(context, raster, calipers) {
  context.save();
  context.strokeStyle = '#ffdf87';
  context.lineWidth = 1;
  for (const caliper of calipers.values()) {
    if (caliper.status !== 'measured') continue;
    const [a, b] = caliper.endpointsMm.map(point => scanPixel(raster, point));
    context.beginPath();
    context.moveTo(a[0], a[1]);
    context.lineTo(b[0], b[1]);
    for (const [x, y] of [a, b]) {
      context.moveTo(x - 3, y);
      context.lineTo(x + 3, y);
      context.moveTo(x, y - 3);
      context.lineTo(x, y + 3);
    }
    context.stroke();
  }
  context.restore();
}
