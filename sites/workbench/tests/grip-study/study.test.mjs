import test from 'node:test'
import assert from 'node:assert/strict'
import { constrainedChoice, faceFraction, tracksNext } from './constrained.mjs'
import { COLS, ROWS } from '../../../../packages/ultrasound-runtime/volumetric/contact.js'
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

function contactFixture() {
  const data = new Float32Array(COLS * ROWS * 4)
  for (let i=1; i<data.length; i+=4) data[i]=1
  const point = x => ({x, distanceToSquared(other) { return (this.x-other.x)**2 }})
  const candidate = (gap, mm=1) => ({
    point: point(gap),
    seated: {seatingMm: 2, profile:{apertureFraction:1, data:data.slice()}},
    step: {point:point(mm), alignment:.9, longest:1},
  })
  const solve = (options, refine=()=>undefined, guard) => constrainedChoice({
    options, skin:{profile:p=>p.profile}, support:.8, compression:0, halfElevation:2.64,
    startFace:1, error:{lengthSq:()=>9}, target:point(0), state:{point:point(0)}, refine, guard,
  })
  return {candidate, solve}
}

test('a fully supported line can hide a lifted edge, changing the preferred rigid pose', () => {
  const {candidate, solve} = contactFixture()
  const edge = candidate(.1), flat = candidate(.6)
  const profile = edge.seated.profile
  assert.equal(faceFraction(profile, 2.64), 1)
  // Missing row at +4 mm affects only the interpolated upper lens edge.
  for (let i=0; i<COLS; i++) profile.data[4*(6*COLS+i)+1]=0
  assert.equal(faceFraction(profile, 2.64), .8)
  assert.equal(solve([edge,flat]), flat)
  assert.equal(solve([edge]), undefined)
})

test('reject invalid refinements and hold when no supported step is available', () => {
  const {candidate, solve} = contactFixture()
  const partial = candidate(1)
  partial.seated.profile.apertureFraction=.8
  const improvement = candidate(.1)
  assert.equal(solve([partial],()=>improvement), improvement)
  for (const invalidate of [
    c=>{c.seated.profile.apertureFraction=.79}, c=>{c.seated.seatingMm=16.1},
    c=>{c.seated.seatingMm=-.1}, c=>{c.seated.compression=1},
    c=>{c.step.alignment=.64}, c=>{c.step.longest=3.17}, c=>{c.point.x=NaN},
  ]) {
    const invalid = candidate(.1)
    invalidate(invalid)
    assert.equal(solve([partial],()=>invalid), partial)
    assert.equal(solve([undefined,invalid]), undefined)
  }
})

test('at equal projected error prefer the shorter translation', () => {
  const {candidate, solve} = contactFixture()
  const near = candidate(.2)
  assert.equal(solve([candidate(.2,2), near]), near)
})

test('forecast only a winning feasible correction and keep the original on veto', () => {
  const {candidate, solve} = contactFixture()
  const first=candidate(1), better=candidate(.1)
  let calls=0
  const veto=(a,b)=>{
    calls++
    assert.equal(a,first)
    assert.equal(b,better)
    return false
  }
  assert.equal(solve([first],()=>better,veto),first)
  assert.equal(solve([first],()=>candidate(2),veto),first)
  const invalid=candidate(.2)
  invalid.seated.profile.apertureFraction=.1
  assert.equal(solve([first],()=>invalid,veto),first)
  assert.equal(calls,1)
  assert.equal(solve([first],()=>better,()=>true),better)
})

test('reject a blocked, worse, jumping or reversing forecast even after a local gain', () => {
  // One-dimensional screen path. The next target lies at x=6.
  const point=x=>({
    x, clone:()=>point(x), sub:p=>point(x-p.x), length:()=>Math.abs(x),
    dot:p=>x*p.x, distanceToSquared:p=>(x-p.x)**2,
  })
  const original={point:point(1)}, corrected={point:point(3)}
  const check=(a,b)=>tracksNext({
    original,corrected,direction:point(1),pixels:3,goal:point(6),
    forecast:c=>c===original?a:b,
  })
  assert.ok(check(point(4),point(5)))
  assert.ok(check(undefined,point(5)))
  assert.ok(!check(point(5),undefined))
  assert.ok(!check(point(6),point(5)))
  assert.ok(!check(point(-2),point(12)))
  assert.ok(!check(point(-2),point(0)))
})

test('paired contact decision requires both arms and all scan repeats', () => {
  const t = fixture()
  t.rows = t.rows.filter(r=>r.model!=='B')
  for (const r of t.rows) if (r.model==='A') r.model='contact'
  const paired = () => perCase(t, ['base','contact'])
  assert.ok(decision([paired()], 'contact').qualifies)
  t.rows.at(-1).scan.ok=false
  assert.ok(!decision([paired()], 'contact').qualifies)
  t.rows.pop()
  assert.throws(paired)
})
