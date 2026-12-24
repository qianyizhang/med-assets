import guided from '../../../packages/ultrasound-runtime/regional/guided-studies.json' with {type:'json'};
// Exercise candidate controls against the mounted Workbench, with the real case loader.
import assert from 'node:assert/strict';
import {mkdir,writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import {build} from 'vite';
import comparisons from './comparisons.json' with {type:'json'};
const heartStudy = process.argv.includes('--cardiac');
const {chromium}=await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || 'playwright');
const [url,out]=process.argv.slice(2);
assert.equal(new URL(url).hostname,'127.0.0.1');
const manifest=await (await fetch(new URL('/api/volumetric',url))).json();
const session=await (await fetch(new URL('/api/session',url))).json();
assert.equal(manifest.fidelity,3);
assert.equal(session.writable,false);
assert.equal(manifest.schemaVersion, 2, 'Comparison controls require a v2 study');
assert.equal(session.volumetric, heartStudy ? guided.cardiac : guided.combined);
assert.equal(session.player,manifest.renderer);
// Serve only to this Playwright page. Production builds have no diagnostic entry or endpoint.
const [bundle] = await build({
  configFile:join(import.meta.dirname,'../app/vite.config.js'),
  logLevel:'error',
  build:{write:false,lib:{entry:join(import.meta.dirname,'scan-comparison.js'),formats:['es'],fileName:'comparison'}},
});
const marker=bundle.output.find(item=>item.fileName==='assets/fidelity-renderer.txt');
assert.equal(marker.source,session.player);
const diagnostic=bundle.output.find(item=>item.isEntry).code;
await mkdir(out,{mode:0o700});
const browser=await chromium.launch({executablePath:process.env.MODEL_SURVEY_BROWSER,chromiumSandbox:true,args:['--use-angle=metal']});
const report={openings:{},movement:{},renderer:manifest.renderer,switches:[],timing:{},errors:[]};
try {
  const page=await browser.newPage({viewport:{width:1440,height:960}});
  page.setDefaultTimeout(15000);
  await page.route(new URL('/scan-comparison.js',url).href, route =>
    route.fulfill({contentType:'text/javascript',body:diagnostic}));
  page.on('pageerror',e=>report.errors.push(e.message));
  const wait=()=>page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
  const read=async()=>{
    const png=await page.locator('.volume-scanner canvas').first().evaluate(c=>c.toDataURL().split(',')[1]);
    return createHash('sha256').update(Buffer.from(png,'base64')).digest('hex');
  };
  for(const [i,id] of ['pregnancy-mid-normal--four-chamber','pregnancy-mid-normal--biometry-femur',
    'pregnancy-first-normal--first-spine','pregnancy-late-normal--presentation','aaa-indeterminate--anterior-distal-attempt'].entries()){
    const preset=manifest.presets.find(p=>p.id===id);
    const start=performance.now();
    await page.goto(new URL('#/volumetric?view='+id,url).href);
    const scanner=page.locator(`.volume-scanner[data-preset="${id}"][data-drawn="true"]`);
    await scanner.waitFor();
    report.switches.push({id,ms:Math.round(performance.now()-start)});
    await wait();
    const active=await read();
    assert.equal(active,preset.capture.sha256,id+' must open on the saved scan');
    for (const label of ['Scan comparison','Compare with','Original anatomy','Air interruption correction']) {
      assert.equal(await page.getByLabel(label,{exact:true}).count(),0,label);
    }
    assert.equal(await page.getByRole('button',{name:'GPU benchmark'}).count(),0);
    if(i<2){
      const entry=comparisons.fullSectorOpenings[id];
      const expected=heartStudy && i===0 ? comparisons.fourChamber : entry.images;
      const region=manifest.regions.find(item=>item.id===preset.regionId);
      const result=await page.evaluate(async args=>{
        const {compare}=await import('/scan-comparison.js');
        return compare(...args);
      },[region,preset,entry.windowMm,comparisons.comparisonConsole]);
      const hashes=Object.fromEntries(Object.entries(result.frames).map(([arm,png])=>
        [arm,createHash('sha256').update(Buffer.from(png,'base64')).digest('hex')]));
      assert.deepEqual(hashes,expected,id+' comparison');
      report.openings[id]=hashes;
      report.timing[id]=result.timing;
      console.log(id, 'matched four images, GPU timing',result.timing.status);
      assert.equal(await read(),active,'Diagnostic changed the mounted scan');
      const role=i===0?'fetal-heart-wall':'bio-normal-femur';
      await page.getByLabel('3D anatomy').selectOption(role);
      await scanner.waitFor();
      await wait();
      assert.equal(await read(),active,'Inspecting a display part moved the acquisition');
      await page.screenshot({path:join(out,role+'.jpg'),quality:70});
      await page.getByLabel('3D anatomy').selectOption('');
      await scanner.waitFor();
      await wait();
      assert.equal(await read(),active);
      await page.setViewportSize({width:i===0?1440:1050,height:900});
      await wait();
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      await page.screenshot({path:join(out,id+'.jpg'),quality:70});
      const tilt=page.getByLabel('Tilt',{exact:true});
      const frames=[];
      for(const angle of [-12,-8,-4,-2,-1,0,1,2,4,8,12,0]){
        await tilt.fill(String(angle));
        await wait();
        frames.push(await read());
      }
      assert.equal(frames.at(-1),active);
      assert.equal(frames[5],active);
      assert.ok(new Set(frames).size>=10);
      report.movement[id]=frames;
    }
  }
  assert.deepEqual(report.errors,[]);
} finally {
  await writeFile(join(out,'journey.json'),JSON.stringify(report,null,2));
  await browser.close();
}
