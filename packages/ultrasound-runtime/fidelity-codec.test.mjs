import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {deflateSync} from 'node:zlib';
import test from 'node:test';
import {decodeDetail,detailShader} from './volumetric/fidelity/engine.js';
import {substitute} from './volumetric/fidelity/receiver.js';
import {samples} from './volumetric/shaders.js';

const raw=Buffer.from([0,0,0,0, 49,255,107,42, 49,255,107,42]);
const bytes=Buffer.alloc(1027);
bytes.set(raw.subarray(4,8),4*42);
bytes.set([0,42,42],1024);
const detail={id:'test',encoding:'labels-deflate',dims:[3,1,1],
  sha256:createHash('sha256').update(raw).digest('hex')};

test('indexed cells reproduce exact RGBA and retain transparent cells',async ()=>{
  const volume=await decodeDetail(detail,deflateSync(bytes));
  assert.deepEqual(Buffer.from(volume.data),raw);
});

test('the continuous field preserves distinct scatter for the same tissue',async ()=>{
  const variable=Buffer.from(raw);
  variable[10]=23;
  const volume=await decodeDetail({...detail,encoding:'rgba-deflate',
    sha256:createHash('sha256').update(variable).digest('hex')},deflateSync(variable));
  assert.deepEqual(Buffer.from(volume.data),variable);
});

test('reject incomplete, oversized, substituted and stale fields',async ()=>{
  for(const data of [bytes.subarray(0,-1), Buffer.concat([bytes,bytes]), Buffer.alloc(bytes.length)])
    await assert.rejects(decodeDetail(detail,deflateSync(data)));
  for(const changes of [{encoding:'unknown'},{dims:[4096,4096,4096]},{sha256:'x'}])
    await assert.rejects(decodeDetail({...detail,...changes},deflateSync(bytes)));
});

test('replay has no detail branch and shader hooks are unambiguous',()=>{
  assert.equal(detailShader(0),samples);
  for(const input of ['absent','tag tag'])assert.throws(()=>substitute(input,'tag',''));
});
