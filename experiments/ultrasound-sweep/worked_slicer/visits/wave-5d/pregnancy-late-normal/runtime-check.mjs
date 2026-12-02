import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const [visitPath, accuracyPath, runtimePath, output] = process.argv.slice(2);
const { record } = JSON.parse(fs.readFileSync(visitPath));
const oracle = JSON.parse(fs.readFileSync(accuracyPath));
const config = record.workedSlicer;
const root = resolve(runtimePath);
const load = path => import(pathToFileURL(join(root,path)));
const { createScanPlane, prepareMeshShell, pointInSource } = await load('mesh-slicer.js');
const { createMeshBModeRenderer } = await load('cases/pregnancy/wave5d-late-bmode.js');
const { fieldFromProbe } = await load('cases/pregnancy/wave5d-pregnancy-scan.js');
const { umbilicalSignal } = await load('cases/pregnancy/wave5d-late-ua.js');
const { estimateGrowth } = await load('cases/pregnancy/wave5d-late-growth.js');
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const parts = config.parts.filter(part => !part.displayOnly).map(part => {
  const module = JSON.parse(fs.readFileSync(part.ref.record));
  const rev=module.revisions.find(r=>r.revisionId===part.ref.revision);
  const file=rev.exports.find(entry=>entry.id===part.ref.export);
  const raw=fs.readFileSync(file.path);
  assert.equal(digest(raw),part.sha256);
  const vertexCount=raw.readUInt32LE(0), faceCount=raw.readUInt32LE(4);
  const payload=Uint8Array.from(raw).buffer;
  const vertices=new Float32Array(payload,8,vertexCount*3);
  const faces=new Uint32Array(payload,8+vertexCount*12,faceCount*3);
  const shell=prepareMeshShell(vertices,faces);
  assert.equal(shell.status,'ready', part.id);
  return {...part,shell};
});
const ctx = new Proxy({}, {get: (target, key) => target[key] ?? (() => {})});
const render = createMeshBModeRenderer();
const readouts = {};
const evidence = {};
for (const chapter of config.chapters) {
  const frame=chapter.evidenceFrame, table=chapter.probeTimeline;
  const probe={...table.base,...Object.fromEntries(table.fields.map((field,index)=>[field,table.rows[frame][index]]))};
  const plane=createScanPlane(chapter.pose,config.coordinates.voxelMm);
  const within=fieldFromProbe(plane,probe);
  const bodies=parts.filter(part=>chapter.parts.includes(part.id));
  for (const overlay of [false,true]) {
    const raster = render(plane,bodies,chapter.marks,overlay,undefined,undefined,{within});
    assert.ok(raster.gray.some(value=>value>12));
    if (chapter.marks.length) {
      const values=Object.fromEntries(raster.calipers);
      for (const [id, result] of Object.entries(values)) {
        assert.equal(result.status,'measured',`${chapter.id}/${id}/${overlay}: ${result.reason??''}`);
        const expected=oracle.calipers[chapter.id][id];
        const errors=result.endpointsMm.map((point,i)=>Math.hypot(...point.map((coordinate,j)=>coordinate-expected.endpointsMm[i][j])));
        assert.ok(Math.max(...errors) <= .5);
        if ('perimeterMm' in expected) assert.ok(Math.abs(result.perimeterMm-expected.perimeterMm)<=.5);
        if ('sceneEndpointsMm' in expected) {
          const world = result.endpointsMm.map(point=>pointInSource(plane,point).map(v=>v*plane.mmPerUnit));
          assert.ok(world.every((point,i)=>Math.hypot(...point.map((v,j)=>v-expected.sceneEndpointsMm[i][j]))<=.5));
        }
      }
      readouts[chapter.id] = values;
      assert.equal(chapter.marks.map(mark=>`${mark.label} ${(values[mark.id].perimeterMm??values[mark.id].lengthMm).toFixed(1)} mm`).join(' · '),chapter.measurement);
    }
    if (chapter.ua) {
      const signal=umbilicalSignal(ctx,chapter,frame,plane,raster,within);
      assert.equal(signal.available,true,signal.evidence.reason);
      assert.equal(signal.readout,chapter.measurement);
      const changed = ua=>umbilicalSignal(ctx,{...chapter,ua:{...chapter.ua,...ua}},frame,plane,raster,within);
      const nyquist=changed({prfHz:1500}), long=changed({lengthMm:20});
      const rejectedPose=changed({gateVoxel: chapter.ua.gateVoxel.map((n,i)=>n+plane.normal[i]/plane.mmPerUnit)});
      const transverse=changed({centerlineVoxel:[chapter.ua.gateVoxel,chapter.ua.gateVoxel.map((n,i)=>n+plane.width[i])]});
      const attachment=new Map(raster.sections);
      attachment.set('placenta',raster.sections.get(chapter.ua.artery));
      const attached=umbilicalSignal(ctx,chapter,frame,plane,{...raster,sections:attachment},within);
      const dark=umbilicalSignal(ctx,chapter,frame,plane,raster,()=>false);
      const noSignal=umbilicalSignal(ctx,chapter,frame,plane,{...raster,gray:new Uint8Array(raster.gray.length)},within);
      const wrongTissue=umbilicalSignal(ctx,chapter,frame,plane,{...raster,partAt:()=> 'vein'},within);
      assert.equal(nyquist.evidence.reason,'aliased-peak');
      assert.equal(long.evidence.reason,'outside-arterial-lumen');
      assert.equal(rejectedPose.evidence.reason,'outside-arterial-lumen');
      assert.equal(dark.evidence.reason,'arterial-gate-obscured');
      assert.equal(noSignal.evidence.reason,'arterial-gate-obscured');
      assert.equal(wrongTissue.evidence.reason,'arterial-gate-obscured');
      assert.equal(transverse.evidence.reason,'angle-exceeds-60-degrees');
      assert.equal(attached.evidence.reason,'arterial-gate-crosses-attachment');
      evidence.ua={positive:signal.evidence,negatives:[nyquist,long,rejectedPose,dark,noSignal,wrongTissue,transverse,attached].map(x=>x.evidence)};
    }
  }
}
const get=([id,mark])=>readouts[id]?.[mark]?.perimeterMm??readouts[id]?.[mark]?.lengthMm;
const growth=estimateGrowth(config.growth,get);
assert.equal(growth.currentGrams,1970);
assert.equal(growth.priorGrams,1190);
assert.equal(estimateGrowth(config.growth, ref=>ref[1]==='ac'?null:get(ref)).currentGrams,null);
fs.writeFileSync(output,JSON.stringify({readouts,growth,...evidence},null,2)+'\n');
console.log('Verified actual saved raster measurements, growth dependencies, UA gate and eight negative controls');
