import guided from '../app/src/guided-studies.json' with {type:'json'};
// Exercise candidate controls against the mounted Workbench, with the real case loader.
import assert from 'node:assert/strict';
import {mkdir,writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import cardiac from '../app/src/cardiac.json' with {type:'json'};
import consolidated from '../app/src/consolidated.json' with {type:'json'};
const heartStudy = process.argv.includes('--cardiac');
const {chromium}=await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || 'playwright');
const [url,out]=process.argv.slice(2);
assert.equal(new URL(url).hostname,'127.0.0.1');
const manifest=await (await fetch(new URL('/api/volumetric',url))).json();
const session=await (await fetch(new URL('/api/session',url))).json();
assert.equal(manifest.fidelity,3);
assert.equal(session.writable,false);
assert.ok([heartStudy ? cardiac.bundle : consolidated.bundle,heartStudy?guided.cardiac:guided.combined].includes(session.volumetric),'Mount the registered combined study');
assert.equal(session.player,manifest.renderer);
await mkdir(out);
const browser=await chromium.launch({executablePath:process.env.MODEL_SURVEY_BROWSER,chromiumSandbox:true,args:['--use-angle=metal']});
const report={openings:{},movement:{},renderer:manifest.renderer,switches:[],timing:{},errors:[]};
try {
  const page=await browser.newPage({viewport:{width:1440,height:960}});
  page.setDefaultTimeout(15000);
  page.on('pageerror',e=>report.errors.push(e.message));
  const wait=()=>page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
  const read=async()=>{
    const png=await page.locator('.volume-scanner canvas').first().evaluate(c=>c.toDataURL().split(',')[1]);
    return createHash('sha256').update(Buffer.from(png,'base64')).digest('hex');
  };
  const toggle=async label=>{
    await page.getByLabel(label,{exact:true}).click();
    await page.locator('.volume-scanner[data-drawn="true"]').waitFor();
    await wait();
  };
  for(const [i,id] of ['pregnancy-mid-normal--four-chamber','pregnancy-mid-normal--biometry-femur',
    'pregnancy-first-normal--first-spine','pregnancy-late-normal--presentation','aaa-indeterminate--anterior-distal-attempt'].entries()){
    const preset=manifest.presets.find(p=>p.id===id);
    const start=performance.now();
    await page.goto(new URL('#/volumetric?view='+id,url).href);
    const scanner=page.locator(`.volume-scanner[data-preset="${id}"][data-drawn="true"]`);
    await scanner.waitFor();
    report.switches.push({id,ms:Math.round(performance.now()-start)});
    const select=page.getByRole('combobox',{name:'Scan comparison',exact:true});
    if(i<2){
      assert.ok(Object.hasOwn(consolidated.fullSectorOpenings,id),id);
      const expected=heartStudy && i===0 ? cardiac.fourChamber : consolidated.fullSectorOpenings[id].images;
      assert.deepEqual(await select.locator('option').evaluateAll(items=>items.map(item=>item.value)),
        ['saved','crop','sector','detail']);
      const check=async mode=>{
        await scanner.waitFor();
        await wait();
        assert.equal(await select.inputValue(),mode);
        const hash=await read();
        assert.equal(hash,expected[mode],id+' '+mode);
        return hash;
      };
      const switchTo=async (name,mode)=>{
        await page.getByRole('button',{name,exact:true}).press('Space');
        return check(mode);
      };
      const sector=await check('sector');
      await switchTo('Show A · original settings','saved');
      await switchTo('Show B · 7 MHz','sector');
      const detail=await switchTo('C · Closer inspection','detail');
      await switchTo('Compare 4 MHz','crop');
      await switchTo('Compare 7 MHz','detail');
      report.openings[id]={sector,detail};

      await page.getByLabel('Tilt',{exact:true}).fill('1');
      await wait();
      assert.equal(await select.inputValue(),'adjusted');
      assert.ok(await page.getByRole('button',{name:/^Show [AB] ·/}).isDisabled());
      await switchTo('B · Full sector','sector');
      await select.selectOption('saved');
      await check('saved');
    }else{
      assert.equal(await select.count(),0,'Unregistered comparison: '+id);
    }
    const active=await read();
    if(preset.capture)assert.equal(active,preset.capture.sha256);
    assert.notEqual(active,preset.prior.sha256);
    const control=preset.interruptedReceiver?'Air interruption correction':'Original anatomy';
    await toggle(control);
    assert.equal(await read(),preset.prior.sha256,'Original control: '+id);
    await toggle(control);
    assert.equal(await read(),active);
    const compare=page.getByLabel('Compare with');
    for(const option of ['issued',...(preset.reviewOpening?['opening']:[]),'twin']){
      await compare.selectOption(option);
      if(option!=='twin')await scanner.locator('.volume-reference').evaluate(img=>img.decode());
      assert.equal(await read(),active);
    }
    if(i<2){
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
      await page.getByRole('button',{name:'GPU benchmark'}).click();
      report.timing[id]=JSON.parse(await page.locator('[data-gpu]').getAttribute('data-gpu'));
    }
  }
  assert.deepEqual(report.errors,[]);
} finally {
  await writeFile(join(out,'journey.json'),JSON.stringify(report,null,2));
  await browser.close();
}
