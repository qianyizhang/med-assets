// Signed reconstructed voxels. Negative samples are outside the measured volume.
export const planes = [
  { name: 'Transverse', axes: [0, 1, 2], labels: ['R', 'L', 'A', 'P'] },
  { name: 'Coronal', axes: [0, 2, 1], labels: ['R', 'L', 'S', 'I'] },
  { name: 'Sagittal', axes: [1, 2, 0], labels: ['A', 'P', 'S', 'I'] },
];

export async function decodeVolume(info, bytes) {
  let start = -1;
  for (let i = 1; i < Math.min(bytes.length, 8192); i++) {
    if (bytes[i - 1] === 10 && bytes[i] === 10) { start = i + 1; break; }
  }
  const header = new TextDecoder().decode(bytes.subarray(0, start));
  if (start < 0 || !header.startsWith('NRRD0005\n') ||
      !header.split('\n').includes('sizes: ' + info.size.join(' '))) throw new Error('Volume header mismatch');
  const stream = new Blob([bytes.subarray(start)]).stream().pipeThrough(new DecompressionStream('gzip'));
  const values = new Int16Array(await new Response(stream).arrayBuffer());
  if (values.length !== info.size.reduce((a, b) => a * b, 1)) throw new Error('Incomplete volume');
  return values;
}

export function slicePixels({size}, values, [u, v, depth], d) {
  const strides = [1, size[0], size[0] * size[1]];
  const width = size[u], height = size[v];
  const pixels = new Uint8ClampedArray(width * height * 4);
  for (let j = 0; j < height; j++) {
    for (let i = 0; i < width; i++) {
      const n = (j * width + i) * 4;
      const val = values[d * strides[depth] + (width - i - 1) * strides[u] + (height - j - 1) * strides[v]];
      const hatch = (i + j) % 9 < 2 ? 32 : 22;
      pixels[n] = val < 0 ? hatch : val;
      pixels[n + 1] = val < 0 ? hatch + 10 : val;
      pixels[n + 2] = val < 0 ? hatch + 9 : val;
      pixels[n + 3] = 255;
    }
  }
  return pixels;
}
