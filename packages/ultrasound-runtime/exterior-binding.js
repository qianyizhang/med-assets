// EXT1 reindexes a native surface and adds per-vertex RAS displacements once,
// before the renderer builds normals, locator buffers and contact deformation.
export function reconstructExterior(base, field, binding) {
  const header = new DataView(field);
  const source = new DataView(base);
  const n = binding.vertices;
  const f = binding.faces;
  const count = source.getUint32(0, true);
  if (header.getUint32(0, false) !== 0x45585431 || header.getUint32(4, true) !== count ||
      header.getUint32(8, true) !== n || header.getUint32(12, true) !== f ||
      !n || !f || base.byteLength !== 8 + 12 * (count + source.getUint32(4, true)) ||
      field.byteLength !== 16 + 28 * n + 12 * f) {
    throw new Error('Invalid exterior binding dimensions');
  }
  const result = new ArrayBuffer(8 + 12 * (n + f));
  const sizes = new Uint32Array(result, 0, 2);
  sizes.set([n, f]);
  const positions = new Float32Array(result, 8, 3 * n);
  const native = new Float32Array(base, 8, 3 * count);
  const displacementAt = 16 + 4 * n;
  let anchor = 0;
  for (let vertex = 0; vertex < n; vertex++) {
    anchor = (anchor + header.getUint32(16 + 4 * vertex, true)) >>> 0;
    if (anchor >= count) throw new Error('Exterior anchor outside canonical mesh');
    for (let axis = 0; axis < 3; axis++) {
      const offset = header.getFloat64(displacementAt + 8 * (axis * n + vertex), true);
      positions[3 * vertex + axis] = native[3 * anchor + axis] + offset;
    }
  }
  const triangles = new Uint32Array(result, 8 + 12 * n);
  let index = 0;
  for (let i = 0; i < triangles.length; i++) {
    index = (index + header.getUint32(16 + 28 * n + 4 * i, true)) >>> 0;
    if (index >= n) throw new Error('Exterior triangle outside deformed mesh');
    triangles[i] = index;
  }
  return result;
}

// Row-major 3x4 affine from the native RAS frame into the saved scan frame.
export function placeExterior(base, matrix) {
  if (!Array.isArray(matrix) || matrix.length !== 12 || !matrix.every(Number.isFinite)) {
    throw new Error('Invalid exterior placement');
  }
  const result = base.slice(0);
  const n = new DataView(base).getUint32(0, true);
  const positions = new Float32Array(result, 8, 3 * n);
  for (let i = 0; i < positions.length; i += 3) {
    const x = positions[i], y = positions[i + 1], z = positions[i + 2];
    for (let axis = 0; axis < 3; axis++) {
      const j = 4 * axis;
      positions[i + axis] = matrix[j]*x + matrix[j+1]*y + matrix[j+2]*z + matrix[j+3];
    }
  }
  return result;
}

async function checked(path, digest) {
  const response = await fetch(new URL(path, import.meta.url));
  if (!response.ok) throw new Error(`Missing exterior input: ${path}`);
  const data = await response.arrayBuffer();
  const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', data));
  if (Array.from(hash, byte => byte.toString(16).padStart(2, '0')).join('') !== digest) {
    throw new Error(`Exterior identity mismatch: ${path}`);
  }
  return data;
}

export async function boundExterior(binding) {
  const [native, compressed] = await Promise.all([
    checked(`geometry/${binding.base}.mesh`, binding.base),
    binding.field ? checked(`exteriors/${binding.field}.raw`, binding.field) : null,
  ]);
  const base = binding.transform ? placeExterior(native, binding.transform) : native;
  if (!compressed) return base;
  const field = await new Response(new Blob([compressed]).stream().pipeThrough(
    new DecompressionStream('gzip'),
  )).arrayBuffer();
  return reconstructExterior(base, field, binding);
}
