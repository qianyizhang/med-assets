import assert from 'node:assert/strict'
import { tolerance } from '../guide-motion-metrics.mjs'

export const models = ['base', 'A', 'B']
export const quantile = (values, q) => [...values].sort((a,b)=>a-b)[Math.ceil(values.length*q)-1]
const min = a => Math.min(...a)
const max = a => Math.max(...a)
const count = (items, f) => items.filter(f).length

// One vote per case. A bad repetition cannot disappear into an average.
// Timings pool forward solve calls across the three cyclic orders.
function measurement(t, rows) {
  const r = rows[0]
  const range = f => max(rows.map(f)) - min(rows.map(f))
  const line = min(rows.map(o=>o.audit.line))
  const face = min(rows.map(o=>o.audit.face))
  return {
    model:r.model, omit:r.omit, held:max(rows.map(o=>o.held)), release:max(rows.map(o=>o.release)),
    peak:max(rows.map(o=>o.peak)), outward:max(rows.map(o=>o.outward)), back:max(rows.map(o=>o.back)),
    limited:rows.some(o=>o.limited), line, face, lost:line<t.initial.aperture,
    safe:rows.every(o=>o.safe), returned:rows.every(o=>o.returned && o.back<1),
    repeated:!r.omit && rows.every(o=>o.scan.ok) && range(o=>o.held)<.01 && range(o=>o.peak)<.01,
    turn:max(rows.map(o=>o.audit.maxTurn)), abrupt:rows.some(o=>o.audit.turnExcess>tolerance.degrees),
    longest:max(rows.map(o=>o.audit.longest)), seat:max(rows.map(o=>o.audit.maxSeat)),
    drift:max(rows.map(o=>o.audit.offSkin)), fixed:max(rows.map(o=>o.audit.fixed)),
    reverse:max(rows.map(o=>o.reversal)), jump:max(rows.map(o=>o.jump)),
    times:rows.flatMap(o=>o.times), trajectory:r.trajectory,
  }
}

export function perCase(t, arms = models) {
  const {rows,...input} = t
  const key = [t.width,t.region,t.mode,t.id].join('/')
  const results = {}
  for(const model of arms) {
    const runs = rows.filter(r=>r.model===model && !r.omit)
    assert.deepEqual(runs.map(r=>r.round),[0,1,2],key)
    assert.ok(runs.every(r=>r.times.length && r.scan && Number.isFinite(r.peak)),key)
    results[model] = measurement(t,runs)
  }
  const ablations = rows.filter(r=>r.omit).map(r=>measurement(t,[r]))
  return {...input,key,results,ablations}
}

export function summarize(cases, model) {
  const values = cases.map(c=>c.results[model])
  const times = values.flatMap(r=>r.times)
  const q = (key,p) => quantile(values.map(r=>r[key]),p)
  const v = c => c.results[model]
  return {
    model, n:values.length, steps:times.length,
    held50:q('held',.5), held90:q('held',.9), release90:q('release',.9),
    peak50:q('peak',.5), peak90:q('peak',.9), peakMax:q('peak',1),
    within4:count(values,r=>r.peak<=4), limited:count(values,r=>r.limited),
    initialPartial:count(cases,c=>c.initial.aperture<1),
    lineLoss:count(values,r=>r.lost), minLine:q('line',0.001), minFace:q('face',0.001),
    face50:q('face',.5), faceLoss:count(cases,c=>c.results.base.face-v(c).face>.05),
    unsafe:count(values,r=>!r.safe), maxSeat:q('seat',1), maxStep:q('longest',1),
    maxDrift:q('drift',1), maxFixed:q('fixed',1), maxTurn:q('turn',1),
    abrupt:count(values,r=>r.abrupt), reversals:count(values,r=>r.reverse>2), jumps:count(values,r=>r.jump>2),
    newDiscontinuity:count(cases,c=>(v(c).reverse>2&&c.results.base.reverse<=2)||(v(c).jump>2&&c.results.base.jump<=2)),
    repeatFailures:count(values,r=>!r.repeated), returnFailures:count(values,r=>!r.returned), maxReturn:q('back',1),
    peakWorse:count(cases,c=>v(c).peak-c.results.base.peak>2),
    peakBetter:count(cases,c=>c.results.base.peak-v(c).peak>2),
    endWorse:count(cases,c=>v(c).held-c.results.base.held>2),
    endBetter:count(cases,c=>c.results.base.held-v(c).held>2),
    ms50:quantile(times,.5), ms95:quantile(times,.95),
  }
}

export function worse(a,b) {
  return a.held-b.held>2 || a.peak-b.peak>2 || b.face-a.face>.05 ||
    (a.jump>2 && b.jump<=2) || (a.reverse>2 && b.reverse<=2) || !a.safe || !a.returned
}

export function named(c, r) {
  if(c.region==='breast' && c.mode==='skin' && ['left','right','home'].includes(c.id))
    return r.peak<5 && (c.width!==1101 || c.id!=='left' || r.held<2.6)
  if(c.region==='carotid') {
    if(c.id.startsWith('internal') && c.mode==='skin')return r.outward<15 && r.line>=.98 && !r.limited
    if(c.id==='transverse' && c.mode==='world')return r.outward<4 && r.line===1 && !r.limited
    if(c.id==='silhouette')return r.peak<=36 && r.limited
    if(['oblique','side','behind','high'].includes(c.id))return r.peak<(c.id==='oblique'&&c.mode==='world'?12:6)
  }
  return true
}

export function decision(cases, model) {
  const base=summarize(cases,'base'), s=summarize(cases,model)
  const regression=cases.filter(c=>worse(c.results[model],c.results.base)).map(c=>c.key)
  const anchors=cases.filter(c=>!named(c,c.results[model])).map(c=>c.key)
  const gains=['peak50','peak90'].some(k=>base[k]-s[k]>=Math.max(.5,.1*base[k]))
  const stable=['peak50','peak90','held50','held90'].every(k=>s[k]-base[k]<=.5)
  const cost=['ms50','ms95'].every(k=>s[k]<=1.25*base[k])
  return {model,regression,anchors,gains,stable,cost,
    qualifies:gains&&stable&&cost&&!regression.length&&!anchors.length&&!s.repeatFailures}
}

export function removal(cases, model, omit) {
  const pairs = cases.flatMap(c=>c.ablations.filter(a=>a.omit===omit&&a.model===model).map(a=>({a,b:c.results[model],c})))
  const fails = pairs.filter(({a,b,c})=>worse(a,b)||(!named(c,a)&&named(c,b)))
  const worst = pairs.sort((x,y)=>(y.a.peak-y.b.peak)-(x.a.peak-x.b.peak))[0]
  return {model,omit,n:pairs.length,failed:fails.length,unsafe:count(pairs,p=>!p.a.safe),
    returnFailures:count(pairs,p=>!p.a.returned),peakRegressions:count(pairs,p=>p.a.peak-p.b.peak>2),
    peakGains:count(pairs,p=>p.b.peak-p.a.peak>2),maxPeakPenalty:worst?.a.peak-worst?.b.peak,
    worst:worst?.c.key,example:fails[0]?.c.key}
}
