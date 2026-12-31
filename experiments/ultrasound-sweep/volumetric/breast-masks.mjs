/** Independently measure the baked contacts and project cyst/node masks. */
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {
  ContactSurface, entryAt, imageDepth, nativeDepth, parsePackedMesh, point, polar,
} from '../../../packages/ultrasound-runtime/volumetric/index.js';

const root = process.argv[2];
const manifest = JSON.parse(readFileSync(join(root,'manifest.json')));
const tailId = 'breast-axillary-node--axillary-tail-diagnostic';
const output = {cysts:{},nodes:{},contact:{}};
const skins = new Map();
for (const preset of [...manifest.presets, ...manifest.exploratory.filter(row => row.id === tailId)]) {
  const region = manifest.regions.find(row => row.id === preset.regionId);
  const variant = region.variants.find(row => row.id === preset.variantId);
  const paths = variant?.skinMeshes ?? region.skinMeshes;
  const key = paths.join('\n');
  if (!skins.has(key)) skins.set(key,new ContactSurface(paths.map(path =>
    parsePackedMesh(readFileSync(join(root,path))))));
  const skin = skins.get(key);
  const trueHit = skin.hit(preset.pose.contact,preset.pose.beam,-.005,.005) ??
    [skin.hit(preset.pose.contact,preset.pose.beam,0,32)?.distance,
      -skin.hit(preset.pose.contact,preset.pose.beam.map(v=>-v),0,32)?.distance]
      .filter(Number.isFinite).sort((a,b)=>Math.abs(a)-Math.abs(b))[0];
  output.contact[preset.id] = {distanceMm:trueHit?.distance ?? trueHit ?? null};
  if (preset.regionId !== 'breast-left-hra') continue;

  const pose = skin.seat(preset.pose);
  const profile = skin.profile(pose);
  Object.assign(output.contact[preset.id],{coupled:Array.from({length:320},(_,i)=>entryAt(profile,2*(i+.5)/320-1,0)).filter(Number.isFinite).length,totalBeams:320,
    seatingMm:pose.seatingMm});
  const patch = region.patches.find(row => row.id === preset.patchId);
  if (!patch) continue;
  const isCyst = patch.id === 'breast-cyst';
  if (!isCyst && !patch.id.startsWith('axillary-node-')) continue;
  const [w,top,h,left] = preset.windowMm;
  const target = polar(pose,patch.center);
  const materialCenter = target.u*pose.fieldWidthMm/2;
  const masks = isCyst ? {interior:[],posterior:[],flank:[]} : {cortex:[],hilum:[]};
  const metadata = JSON.parse(readFileSync(join(root,patch.stem+'.json')));
  const voxels = readFileSync(join(root,patch.stem+'.bin'));
  for (let y=0;y<350;y++) for (let x=0;x<500;x++) {
    const depth = (y+.5)*h/350+top;
    const lateral = left+(x+.5)*w/500;
    const u = 2*lateral/pose.fieldWidthMm;
    if (Math.abs(u) > 1 || depth >= pose.fieldDepthMm) continue;
    const surface = entryAt(profile,u,0);
    if (!Number.isFinite(surface)) continue;
    const index = y*500+x;
    if (isCyst) {
      const across = lateral-materialCenter;
      const d = depth-imageDepth(target.d,surface,profile.film,profile.loaded);
      if ((across/3.1)**2+(d/2.3)**2<=1) masks.interior.push(index);
      if (d>=7 && d<=11 && Math.abs(across)<2.3) masks.posterior.push(index);
      if (d>=7 && d<=11 && Math.abs(across)>=6 && Math.abs(across)<=8.3) masks.flank.push(index);
    } else {
      const native = nativeDepth(depth,surface,profile.film,profile.loaded);
      const v = point(pose,u,native).map((p,i)=>Math.round((p-metadata.origin[i])/metadata.spacing[i]));
      if (!v.every((j,i)=>j>=0 && j<metadata.dims[i])) continue;
      const [vx,vy,vz] = v, [nx,ny] = metadata.dims;
      const label = voxels[4*((vz*ny+vy)*nx+vx)+3];
      if (label === 22) masks.cortex.push(index);
      if (label === 2) masks.hilum.push(index);
    }
  }
  (isCyst ? output.cysts : output.nodes)[preset.id] = masks;
}
console.log(JSON.stringify(output));
