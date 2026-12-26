import test from 'node:test'
import assert from 'node:assert/strict'
import { slopes, footprint } from './surface.mjs'
import { models, perCase, decision, removal } from './statistics.mjs'

test('both weighted slopes are invariant to a constant seating offset', () => {
  for (const offset of [-20, 0, 13]) {
    const samples = [[-10, -1], [2,-1], [5,2], [1,1], [-1,0]]
      .map(([x,y],i)=>[x,y,offset + x / 5 - y / 2,i + 1])
    const [dx,dy]=slopes(samples)
    assert.ok(Math.abs(dx-.2)<1e-10 && Math.abs(dy+.5)<1e-10)
  }
})

test('missing or collinear neighbors cannot define a plane', () => {
  assert.equal(slopes([]),undefined)
  assert.equal(slopes([[0,0,0,1],[1,1,1,1],[2,2,2,1]]),undefined)
})

test('lens chord and elevation use the two displayed lens geometries', () => {
  assert.deepEqual(footprint({fieldWidthMm:40}),{halfWidth:20,halfElevation:2.64})
  const f=footprint({lensRadiusMm:30,sectorHalfAngleDeg:30})
  assert.ok(Math.abs(f.halfWidth-15)<1e-10 && f.halfElevation===6.1)
})

function fixture() {
  const rows=models.flatMap(model=>[0,1,2].map(round=>({
    model,round,times:[1,2,3],scan:{ok:true},held:1,peak:model==='base'?3:1,
    outward:1,release:1,back:0,limited:false,safe:true,returned:true,reversal:0,jump:0,
    audit:{line:1,face:.95,turnExcess:0,longest:1,maxSeat:2,fixed:0,offSkin:0,maxTurn:2},
  })))
  return {id:'left',width:1101,region:'breast',mode:'skin',initial:{aperture:1},rows}
}

test('a single failed repeat, named endpoint or loss of sampled face support blocks adoption', () => {
  const acceptable=t=>decision([perCase(t)],'A').qualifies
  assert.ok(acceptable(fixture()))
  for (const fail of [
    r=>{r.scan.ok=false}, r=>{r.safe=false}, r=>{r.audit.face=.88}, r=>{r.returned=false},
    r=>{r.held=2.7}, r=>{r.reversal=2.1}, r=>{r.jump=3}, r=>{r.times=[20,25,30]},
  ]) {
    const t=fixture()
    fail(t.rows[4])
    assert.ok(!acceptable(t))
  }
})

test('missing repeats fail and a failed return counts in the ablation', () => {
  const t=fixture()
  t.rows.push({...t.rows[0],omit:'trail',returned:false})
  const effect=removal([perCase(t)],'base','trail')
  assert.equal(effect.returnFailures,1)
  assert.equal(effect.failed,1)
  t.rows.shift()
  assert.throws(()=>perCase(t))
})
