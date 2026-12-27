import { readFileSync, writeFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import assert from 'node:assert/strict'
import { join, resolve } from 'node:path'
import { regions } from '../../guides/guides.js'
import { models as surfaceModels, quantile, perCase, decision, removal, summarize } from './statistics.mjs'

const folder = resolve(process.argv[2])
const preview = process.argv.includes('--preview')
const hash = data => createHash('sha256').update(data).digest('hex')
const raw = readFileSync(join(folder,'runs.jsonl'))
const [meta,...traces] = raw.toString().trim().split('\n').map(JSON.parse)
const models = meta.tracking ? ['base','contact','guarded'] : meta.contact ? ['base','contact'] : surfaceModels
const cases = traces.map(t=>perCase(t, models))
assert.equal(new Set(cases.map(t=>t.key)).size,cases.length)
if (!preview) {
  for (const region of Object.keys(regions)) for (const width of [1101,1440]) for (const mode of ['skin','world']) {
    const group = cases.filter(t=>t.region===region && t.width===width && t.mode===mode)
    assert.equal(group.length,region==='breast'?16:region==='carotid'?11:8)
    for (const id of ['home','oblique','silhouette','side','high','behind','edge','partial'])
      assert.ok(group.some(t=>t.id===id),region+'/'+id)
  }
  assert.equal(cases.length,332)
  assert.ok(cases.some(t=>t.initial.aperture<1))
  if (meta.tracking) {
    for (const c of cases) {
      assert.equal(c.results.base.times.length,c.results.guarded.times.length,c.key)
      if (c.mode==='world') {
        const {times, model, ...control} = c.results.contact
        const {times:cost, model:name, ...guarded} = c.results.guarded
        assert.deepEqual(guarded,control,c.key)
      }
    }
  }
  const diagonal = cases.find(t=>t.key==='1101/breast/skin/left').results.base
  // Independent pointer replay on the pinned app, with the turn held
  // and the same stroke ending in a pointer-up flush, respectively.
  assert.ok(Math.abs(diagonal.held-2.318)<0.05 && Math.abs(diagonal.release-0.977)<0.05,
    'benchmark drift from the live Radial regression')
  for(const [f,digest] of Object.entries(meta.inputs.sources)) {
    const src=f.startsWith('sites/')?resolve(f):join(import.meta.dirname,f)
    assert.equal(hash(readFileSync(src)),digest,'modified experiment source '+src)
  }
}
function csv(name, rows) {
  const keys=Object.keys(rows[0])
  const lines=rows.map(row=>keys.map(k=>JSON.stringify(row[k])??'').join(','))
  writeFileSync(join(folder,name), [keys.join(','),...lines].join('\n')+'\n')
}
const groups=[]
for (const region of ['all',...Object.keys(regions)]) {
  for (const mode of ['both','skin','world']) {
    const subset=cases.filter(t=>(region==='all'||region===t.region)&&(mode==='both'||mode===t.mode))
    if(subset.length)for(const model of models)groups.push({region,mode,...summarize(subset, model)})
  }
}
const effects = meta.contact ? [] : ['trail','edge','short'].flatMap(omit=>models.map(model=>removal(cases,model,omit)))
const decisions = models.slice(1).map(model=>decision(cases,model))
const rows = cases.flatMap(c=>models.map(model=>{
  const {times,trajectory,...r}=c.results[model]
  return {key:c.key,region:c.region,mode:c.mode,width:c.width,id:c.id,initialLine:c.initial.aperture,
    initialFace:c.initial.startFace,...r,ms50:summarize([c],model).ms50,ms95:summarize([c],model).ms95}
}))
csv('by-region.csv',groups)
csv('cases.csv',rows)
if (effects.length) csv('ablations.csv',effects)
const summary={preview,meta,receipt:{bytes:raw.length,sha256:hash(raw)},groups,decisions,effects,
  primaryRuns:traces.reduce((n,t)=>n+t.rows.filter(r=>!r.omit).length,0),
  ablationRuns:effects.reduce((n,r)=>n+r.n,0)}
writeFileSync(join(folder,'summary.json'),JSON.stringify(summary,null,2))
const display=cases.map(({key,region,width,id,mode,initial,path,results,orbit,pick,inside})=>({
  key,region,width,id,mode,initial,path,orbit,pick,inside,
  results:models.map(model=>{
    const {trajectory,times,...r}=results[model]
    return {...r,trace:trajectory,ms:quantile(times, .5)}
  })
}))
const data=JSON.stringify({...summary,cases:display},(k,v)=>typeof v==='number'?+v.toFixed(5):v)
const template=readFileSync(join(import.meta.dirname,'report.html'),'utf8')
writeFileSync(join(folder,'report.html'),template.replace('/*RESULTS*/null',()=>data.replaceAll('<','\\u003c')))
console.log('Cases',cases.length,'primary',summary.primaryRuns,'ablations',summary.ablationRuns)
for(const r of groups.slice(0,models.length))
  console.log(r.model,'held90 / peak90 / median ms / p95 ms',...[r.held90,r.peak90,r.ms50,r.ms95].map(x=>x.toFixed(2)),
    'unsafe / repeat / return',r.unsafe,r.repeatFailures,r.returnFailures)
