/** Read the little-endian display mesh format into owned typed arrays. */
export function parsePackedMesh(bytes, mmPerUnit = 1, translation = [0, 0, 0]) {
  const input = ArrayBuffer.isView(bytes)
    ? new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength)
    : new DataView(bytes);
  if (input.byteLength < 8) throw new Error('Truncated packed mesh header');
  const vertices = input.getUint32(0, true), faces = input.getUint32(4, true);
  if (!vertices || !faces || input.byteLength !== 8 + 12 * (vertices + faces)) {
    throw new Error('Invalid packed mesh length');
  }
  const positions = new Float32Array(vertices * 3);
  const indices = new Uint32Array(faces * 3);
  for (let i = 0; i < positions.length; i++) {
    positions[i] = input.getFloat32(8 + 4 * i, true) * mmPerUnit + translation[i % 3];
    if (!Number.isFinite(positions[i])) throw new Error('Nonfinite packed mesh position');
  }
  const offset = 8 + positions.byteLength;
  for (let i = 0; i < indices.length; i++) {
    indices[i] = input.getUint32(offset + 4 * i, true);
    if (indices[i] >= vertices) throw new Error('Packed mesh index out of range');
  }
  return {positions, indices};
}
