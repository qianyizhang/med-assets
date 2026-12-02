import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const [visitPath, cache, bundle] = process.argv.slice(2);
const load = file => import(pathToFileURL(resolve(cache,file)));
const { createScanPlane, prepareMeshShell } = await load('mesh-slicer.js');
const { fieldFromProbe } = await load('worked/tours/pregnancy/wave5d-pregnancy-scan.js');
const { createMeshBModeRenderer } = await load('worked/tours/pregnancy/wave5d-late-bmode.js');
const { estimateGrowth } = await load('worked/tours/pregnancy/wave5d-late-growth.js');
const { umbilicalSignal } = await load('worked/tours/pregnancy/wave5d-late-ua.js');
const visit = JSON.parse(readFileSync(visitPath));
const config = visit.record.workedSlicer;
const unit = config.coordinates.voxelMm;
const table = new Map();
for (const part of config.parts.filter(p => !p.displayOnly)) {
  const raw = readFileSync(resolve(cache,part.file));
  const n=raw.readUInt32LE(), m=raw.readUInt32LE(4);
  const positions = Float32Array.from({length:3*n},(_,i)=>raw.readFloatLE(8+4*i));
  const indices = Uint32Array.from({length:3*m},(_,i)=>raw.readUInt32LE(8+12*n+4*i));
  const shell = prepareMeshShell(positions,indices);
  assert.equal(shell.status,'ready',part.id);
  table.set(part.id,{...part,shell});
}
const chapter=id=>config.chapters.find(ch=>ch.id===id);
const renderer=createMeshBModeRenderer();
const nop=()=>{};
const context=Object.fromEntries(['save','restore','beginPath','moveTo','lineTo','stroke','fillRect','strokeRect',
  'fillText','setLineDash','closePath','arc','fill'].map(x=>[x,nop]));

function sample(ch,frame,omit=[],mask=()=>true,overlay=true) {
  const realized = (s,t) => ({...s,...Object.fromEntries(t.fields.map((k,i)=>[k,t.rows[frame][i]]))});
  const plane=createScanPlane(realized(ch.pose,ch.poseTimeline),unit);
  const sector=fieldFromProbe(plane,realized(ch.probeTimeline.base,ch.probeTimeline));
  const within=(x,y)=>sector(x,y)&&mask(x,y);
  const parts=[...table.values()].filter(part=>ch.parts.includes(part.id)&&!omit.includes(part.id));
  return {within,plane,result:renderer(plane,parts,frame===ch.evidenceFrame?ch.marks:[],overlay,null,null,{within})};
}
const measured={};
for (const [name,id] of [['hc','biometry-head'],['ac','biometry-abdomen'],['fl','biometry-femur']]) {
  const ch=chapter(id);
  const {result}=sample(ch,ch.evidenceFrame);
  const current=result.calipers.get(name);
  assert.equal(current.status,'measured',id+': '+current.reason);
  measured[name]=current;
}
const readout=estimateGrowth(config.growth,([,id])=>measured[id]?.perimeterMm??measured[id]?.lengthMm);
assert.equal(readout.currentGrams,1294);
const missingGrowth=estimateGrowth(config.growth,([,id])=>id==='ac'?null:measured[id]?.perimeterMm??measured[id]?.lengthMm);
assert.equal(missingGrowth.currentGrams,null);

function median(values) {
  const sorted = values.sort((first, second) => first - second);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2;
}

function grayscaleContrast(result, part) {
  const {gray, pixels, partAt, raster} = result;
  const tissue = [], nearby = new Set();
  const radius = Math.ceil(2 / raster.pitchMm);
  for (let index = 0; index < gray.length; index += 1) {
    if (partAt(index) !== part || gray[index] === 0) continue;
    assert.equal(pixels[4 * index], pixels[4 * index + 1], part + ' grayscale channels');
    assert.equal(pixels[4 * index], pixels[4 * index + 2], part + ' grayscale channels');
    tissue.push(gray[index]);
    const column = index % raster.columns, row = Math.floor(index / raster.columns);
    for (let dy = -radius; dy <= radius; dy += 1) {
      for (let dx = -radius; dx <= radius; dx += 1) {
        if (dx * dx + dy * dy > radius * radius) continue;
        if (column + dx < 0 || column + dx >= raster.columns || row + dy < 0 || row + dy >= raster.rows) continue;
        const neighbor = index + dy * raster.columns + dx;
        const neighborPart = partAt(neighbor);
        const isBackground = part === 'head' ? !['head', 'falx', 'cavum', 'thalami'].includes(neighborPart) : neighborPart === 'head';
        if (gray[neighbor] > 0 && isBackground) nearby.add(neighbor);
      }
    }
  }
  assert(tissue.length > 25 && nearby.size > 25,
    `${part} sampled tissue and diffuse soft background (${tissue.length}, ${nearby.size})`);
  const tissueMedian = median(tissue), backgroundMedian = median([...nearby].map(index => gray[index]));
  return {tissuePixels:tissue.length, backgroundPixels:nearby.size, tissueMedian, backgroundMedian,
    difference:tissueMedian-backgroundMedian};
}

const grayscaleHead = {};
for (const id of ['biometry-head','interval-growth']) {
  const ch = chapter(id);
  const {result} = sample(ch,ch.evidenceFrame,[],()=>true,false);
  const readings = Object.fromEntries(['head','falx','cavum','thalami'].map(part =>
    [part, grayscaleContrast(result, part)]));
  for (const [part, reading] of Object.entries(readings)) {
    const observed = reading.difference * (part === 'cavum' || part === 'thalami' ? -1 : 1);
    assert(observed >= 8, id + '/' + part + ' signed contrast ' + JSON.stringify(reading));
  }
  grayscaleHead[id] = {frame:ch.evidenceFrame, overlay:false, ...readings};
}
const phases={}, negatives={};
const evaluate=(ch,frame,omit=[],mask=()=>true)=>{
  const {result,plane,within}=sample(ch,frame,omit,mask);
  return umbilicalSignal(context,ch,frame,plane,result,within);
};
for (const id of ['ua','ua-repeat']) {
  const ch=chapter(id), saved=ch.evidenceFrame;
  phases[id]=[];
  for (const frame of [12,18,24,30,36,saved]) {
    const evaluated=evaluate(ch,frame);
    assert.equal(evaluated.evidence.status,frame===saved?'measured':'collecting',id+': '+evaluated.evidence.reason);
    if (frame===saved) assert.equal(evaluated.readout,ch.measurement);
    phases[id].push({frame,...evaluated.evidence});
  }
  const negative=(name, change, reason, omit = [], mask = ()=>true)=>{
    const options=structuredClone(ch);
    Object.assign(options.ua,change);
    const state=evaluate(options,saved,omit,mask).evidence;
    assert.equal(state.status,'unavailable',id+' '+name);
    assert.equal(state.reason,reason);
    negatives[id+'/'+name]=state;
  };
  negative('aliased',{prfHz:100},'aliased-peak');
  negative('bad-angle',{centerlineVoxel:[ch.ua.gateVoxel,ch.ua.gateVoxel.map((x,i)=>x+ch.pose.width[i])]},
    'angle-exceeds-60-degrees');
  negative('missing-lumen',{},'artery-unavailable',['artery']);
  negative('hidden-sample',{},'arterial-gate-obscured',[],()=>false);
  negative('off-plane',{gateVoxel:ch.ua.gateVoxel.map((x,i)=>x+(i===0?4:0))},'outside-arterial-lumen');

  negative('whole-cord-only',{gateVoxel:ch.ua.gateVoxel.map((x,i)=>x+1.8*ch.pose.beam[i]/unit)},
    'outside-arterial-lumen');
  negative('interrupted',{interrupted:true},'interrupted-envelope');
  const originalPlacenta = table.get('placenta');
  table.set('placenta',{...originalPlacenta,shell:table.get('artery').shell});
  try { negative('placental-attachment',{},'arterial-gate-crosses-attachment'); }
  finally { table.set('placenta',originalPlacenta); }
  const mold=structuredClone(ch);
  const mock=evaluate(mold,saved,[]);
  assert.equal(mock.evidence.angleDeg<=60,true);
}
const gates=['ua','ua-repeat'].map(id=>chapter(id).ua.gateVoxel);
const separation=unit*Math.hypot(...gates[0].map((x,i)=>x-gates[1][i]));
assert(separation>4);
const placentaLayer=chapter('late-placenta').parts.includes('placenta');
assert(placentaLayer && config.parts.find(p=>p.id==='placenta').ref.revision==='r04');
const placentaFrames=[7,8,9].map(frame=>{
  const snap=sample(chapter('late-placenta'),frame).result;
  const active=snap.gray.reduce((sum,_,index)=>sum+Number(snap.partAt(index)==='placenta'),0);
  assert(active>100);
  return {frame,visibleR04Pixels:active};
});
const os=chapter('presentation'), sampleOs=sample(os,os.evidenceFrame);
assert(sampleOs.result.status.get('cervical-canal')==='section');
const osPixels=sampleOs.result.gray.reduce((sum,_,index)=>sum+Number(sampleOs.result.partAt(index)==='cervical-canal'),0);
assert(osPixels>0);
assert.equal(visit.heldChapters.fluid.evidence,'fluid-audit');
writeFileSync(resolve(bundle,'cpu-playback.json'),JSON.stringify({
  pass:true,biometry:measured,growth:readout,missingGrowth,grayscaleHead,sites:phases,negativeSignals:negatives,gateSeparationMm:separation,
  visibleOsPixels:osPixels,placentaLayer,placentaFrames,fluidHold:true,
},null,2)+'\n');
