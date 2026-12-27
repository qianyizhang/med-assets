import { serve } from '../loopback.mjs'
import { observeScene } from '../guide-scene.mjs'
import { regions } from '../../guides/guides.js'
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync, appendFileSync } from 'node:fs'
import { resolve, join } from 'node:path'
import assert from 'node:assert/strict'

const {chromium} = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || 'playwright')
const out = resolve(process.argv[2]), smoke = process.argv.includes('--smoke')
const tracking = process.argv.includes('--tracking')
const contact = tracking || process.argv.includes('--contact')
const file = join(out, smoke ? 'pilot.jsonl' : 'runs.jsonl')
const ids = smoke ? ['breast'] : ['breast', 'carotid', ...Object.keys(regions).filter(id=>!['breast','carotid'].includes(id))]
const line = (x,y) => Array.from({length:6}, (_,i)=>[x*(i+1)/6,y*(i+1)/6])
const corner = [[6,0],[12,0],[12,-6],[12,-12]]
const views = [
  ['home',0,0,0,36], ['oblique',-56,-24,-36,0], ['silhouette',-112,0,-36,0],
  ['side',-160,10,36,0], ['high',0,94,0,36], ['behind',370,0,24,18],
  ['edge',0,0], ['partial',0,0],
]
const extra = [
  ['left',-12,36], ['right',12,36], ['offset',15,36], ['up',0,-36],
  ['across',36,0], ['reverse',-36,0], ['shallow',24,18], ['mirror',-24,18],
]
const inputs = JSON.parse(readFileSync(join(out,'inputs.json')))
const hash = b=>createHash('sha256').update(b).digest('hex')
writeFileSync(file,'',{flag:'wx'})
await serve('workbench',['guides','--port','0','--build',join(out,'build')],async url=>{
  const session = await (await fetch(url+'api/session')).json()
  assert.equal(session.writable,false)
  assert.equal(hash(new Uint8Array(await (await fetch(url)).arrayBuffer())),inputs.entry)
  const browser=await chromium.launch({executablePath:process.env.MODEL_SURVEY_BROWSER,chromiumSandbox:true,args:['--use-angle=metal']})
  try {
    const page=await browser.newPage({reducedMotion:'reduce'})
    const errors=[]
    page.on('pageerror',e=>{errors.push(e.message);console.error(e.message)})
    page.setDefaultTimeout(18000)
    appendFileSync(file,JSON.stringify({inputs,contact,tracking,browser:browser.version(),study:session.volumetric,renderer:session.player})+'\n')
    const mouse=page.mouse, click=id=>page.locator('#'+id).click()
    const ready=()=>page.locator('#loading').waitFor({state:'hidden'})
    let index=0
    for(const [width,height] of [[1101,746],[1440,900]]) {
      await page.setViewportSize({width,height})
      for(const region of ids) {
        await page.goto(url+'?lang=en&set='+region+width+'#'+region+'/0/0')
        await ready()
        await page.evaluate(observeScene)
        const box=await page.locator('#twin').boundingBox()
        const x=box.x+box.width*.23, y=box.y+box.height*.45
        const cases = [...views]
        if(region==='breast') for(const [id,dx,dy] of extra) cases.push([id,0,0,dx,dy])
        if(region==='carotid') cases.push(['transverse',0,0,-36,0],['internal',0,0,36,0],['internal-up',0,0,0,-36])
        for (const [id,ax,ay,dx,dy] of cases) {
          if(smoke && !['left','partial'].includes(id)) continue
          if (id==='internal') {
            await page.locator('#stops button').nth(3).click()
            await ready()
          }
          await click('explore')
          await click('home')
          const edge = id==='partial'||id==='edge'
          if(edge) {
            for(const [k,u,v] of id==='partial'?[['t',337,125],['r',85,0]]:[['t',24,32],['r',22,0]]){
              await page.keyboard.press(k)
              await mouse.move(x,y);await mouse.down();await mouse.move(x+u,y+v);await mouse.up()
            }
            await page.keyboard.press('m')
          }
          if(ax||ay){
            await mouse.move(x,y);await mouse.down({button:'right'});await mouse.move(x+ax,y+ay);await mouse.up({button:'right'})
          }
          const {inside,inner}=await page.evaluate(()=>window.motion.targets(true))
          const pick=edge?inner:inside
          const initial=await page.evaluate(p=>window.prepareGripStudy(p),pick)
          const path=edge?corner:line(dx,dy)
          for(const mode of ['skin','world']){
            const trace={region,width,height,id,mode,pick,inside,orbit:[ax,ay],path,initial}
            const rows=await page.evaluate(({mode,path,index,edge,id,contact,tracking})=>{
              const results=[]
              const models=tracking?['base','contact','guarded']:contact?['base','contact']:['base','A','B']
              const run=options=>window.runGripStudy({mode,path,...options})
              if(id==='home' && mode==='skin')for(const model of models)run({model})
              for(let round=0;round<3;round++){
                for(let i=0;i<models.length;i++){
                  const model=models[(index+round+i+(contact?Math.floor(index/2):0))%models.length]
                  const batch=round===1?(edge?[path[1],path[3]]:[path.at(-1)]):undefined
                  results.push({model,round,...run({model,batch,render:true})})
                }
              }
              if (!contact && ['home','left','right','offset','silhouette','partial','high','internal'].includes(id)){
                for(const omit of ['trail','short','edge'])for(const model of models){
                  if(omit==='edge'&&(mode==='world'||id==='partial'))continue
                  results.push({model,omit,...run({model,omit})})
                }
              }
              return results
            },{mode,path,index,edge,id,contact,tracking})
            assert.deepEqual(errors,[])
            appendFileSync(file,JSON.stringify({...trace,rows})+'\n')
            index++
            console.log(index,width,region,id,mode,rows.slice(0,contact&&!tracking?2:3).map(r=>[r.model,r.held.toFixed(2),r.safe,r.scan.ok].join('/')).join(' '))
          }
          await click('watch')
        }
      }
      if(smoke)break
    }
  }finally{await browser.close()}
})
