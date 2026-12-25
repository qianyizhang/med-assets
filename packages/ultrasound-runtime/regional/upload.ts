// WebGL has synchronously consumed the voxel bytes. The renderer keeps shallow
// copies of some fields for metadata, so dropping a loader reference alone is
// insufficient. Only transfer private, complete buffers, never shared views.
export function releaseBuffers(fields: readonly { data: Uint8Array }[]) {
  const buffers = new Set<ArrayBuffer>()
  for (const {data} of fields) {
    const b = data.buffer
    if (b instanceof ArrayBuffer && data.byteLength && data.byteLength === b.byteLength)
      buffers.add(b)
  }
  if (buffers.size) structuredClone(null, {transfer: [...buffers]})
}
