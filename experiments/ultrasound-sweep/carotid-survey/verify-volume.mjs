import assert from 'node:assert/strict';
import { sectionMask } from './volume-contours.js';
import { gzipSync } from 'node:zlib';
import { decodeVolume, planes, slicePixels } from './volume.js';

const size = [2, 3, 4];
const data = Int16Array.from({length:24}, (_, i) => i);
data[0] = -1;
const header = Buffer.from('NRRD0005\nsizes: 2 3 4\n\n');
const payload = values => Buffer.concat([header, gzipSync(values)]);
const decoded = await decodeVolume({size}, payload(data));
assert.deepEqual(decoded, data);
await assert.rejects(decodeVolume({size}, payload(data.slice(1))), /Incomplete volume/);
await assert.rejects(decodeVolume({size:[4,3,2]}, payload(data)), /header mismatch/);
for (const [i, first] of [5, 19, 22].entries()) {
  const rgba = slicePixels({size}, decoded, planes[i].axes, 0);
  assert.deepEqual([...rgba.slice(0,4)], [first, first, first, 255]);
  assert.equal(rgba.at(-1), 255);
  assert.notEqual(rgba.at(-4), rgba.at(-3), 'Unsampled voxels must remain hatched');
}

// An asymmetric box distinguishes axis swaps and image flips. The independently
// calculated inside test uses voxel coordinates and never calls the renderer.
const grid = {size:[11,15,19], spacingMm:[.4,.7,1.3], originMm:[-11,5,24]};
const low = [2.3,3.2,4.45], high = [8.6,10.3,12.61];
const vertices = [];
for (let n=0; n<8; n++) {
  for (let axis=0; axis<3; axis++) {
    const index = (n & (1 << axis)) ? high[axis] : low[axis];
    vertices.push(grid.originMm[axis] + grid.spacingMm[axis] * index);
  }
}
const faces = [0,1,3,0,3,2,4,7,5,4,6,7,0,5,1,0,4,5,2,3,7,2,7,6,0,2,6,0,6,4,1,5,7,1,7,3];
for (const axes of [[0,1,2],[0,2,1],[1,2,0]]) {
  const [u,v,d] = axes;
  for (const slice of [0,6]) {
    const mask = sectionMask([{vertices,faces}],grid,axes,slice,1);
    for (let j=0; j<grid.size[v]; j++) {
      for (let i=0; i<grid.size[u]; i++) {
        const pos = []; pos[u]=grid.size[u]-i-1; pos[v]=grid.size[v]-j-1; pos[d]=slice;
        assert.equal(mask[j*grid.size[u]+i], Number(pos.every((c,axis) => low[axis]<c && c<high[axis])));
      }
    }
  }
}
