import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import { posePositions } from './anatomy-pose.js';

const definitions = JSON.parse(await readFile(new URL('./anatomy-poses.json', import.meta.url)));
const ref = {asset:'anatomy:example:skin',revision:'r01',export:'torso'};
const digest = 'a'.repeat(64);
const channel = new Uint8Array([0, 255]);
const channelHash = Buffer.from(await crypto.subtle.digest('SHA-256', channel)).toString('hex');
const axilla = 'axilla-arm-abduction-r01';
const survey = 'breast-supine-r01';
const pin = {encoding:'uint8-normalized',bytes:2,meshSha256:digest,sha256:channelHash};
const bindings = {'anatomy:example:skin@r01:torso':{meshSha256:digest,poses:{[survey]:{},[axilla]:{'right-arm':pin}}}};
const apply = (points, use, read = () => channel.buffer, defs = definitions) =>
  posePositions(points, use, digest, defs, bindings, read);

test('omission keeps stored placement, and supine only moves anterior points',async()=>{
  const v = new Float32Array([76,40,290,76,-100,290]), original = v.slice();
  await apply(v,{ref});
  assert.deepEqual(v, original);
  await apply(v,{ref,pose:survey});
  assert.ok(v[1]<original[1]); assert.equal(v[4],original[4]);
});

test('weighted rotation fixes zero-weight points and rotates full weight about the pivot',async()=>{
  const v = new Float32Array([110,0,350,137,-55,369]);
  await apply(v,{ref,pose:axilla});
  assert.deepEqual([...v.slice(0,3)],[110,0,350]);
  assert.ok(Math.abs(Math.hypot(v[3]-137,v[4]+55,v[5]-359)-10)<1e-4);
  assert.ok(v[3]<137 && v[4]<-55);
});

test('invalid uses, parameters and channel inputs fail before deformation',async()=>{
  const v=new Float32Array(6);
  await assert.rejects(apply(v,{ref,pose:'unknown'}),/Unknown anatomy pose/);
  await assert.rejects(apply(v,{ref:{...ref,revision:'r02'},pose:axilla}),/Unqualified/);
  await assert.rejects(apply(v,{ref,pose:survey},undefined,{[survey]:{...definitions[survey],radiusXZ:[0,1]}}),/parameters/);
  await assert.rejects(apply(v,{ref,pose:axilla},()=>{throw Error('Missing weights')}),/Missing weights/);
  await assert.rejects(apply(v,{ref,pose:axilla},()=>new Uint8Array([0,1]).buffer),/identity/);
  await assert.rejects(apply(new Float32Array(3),{ref,pose:axilla}),/Invalid pose channel/);
  assert.deepEqual([...v],[0,0,0,0,0,0]);
});

test('equal vertex counts cannot qualify weights bound to another mesh',async()=>{
  const wrong = structuredClone(bindings);
  wrong['anatomy:example:skin@r01:torso'].poses[axilla]['right-arm'].meshSha256 = 'b'.repeat(64);
  await assert.rejects(posePositions(new Float32Array(6),{ref,pose:axilla},digest,definitions,wrong,
    () => {throw Error('Weights should not be fetched');}),/Invalid pose channel/);
});
