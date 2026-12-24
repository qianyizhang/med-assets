import guided from '../app/src/guided-studies.json' with {type:'json'};
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import paths from '../app/src/probe-paths.json' with {type:'json'};
import cardiac from '../app/src/cardiac.json' with {type:'json'};
import consolidated from '../app/src/consolidated.json' with {type:'json'};

const heartStudy = process.argv.includes('--cardiac');
const {chromium} = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || 'playwright');
const [origin] = process.argv.slice(2);
assert.equal(new URL(origin).protocol,'http:');
assert.equal(new URL(origin).hostname, '127.0.0.1');
const read = async path => {
  const response = await fetch(new URL(path,origin),{redirect:'error'});
  assert.ok(response.ok,path);
  return Buffer.from(await response.arrayBuffer());
};
const session = JSON.parse(await read('/api/session'));
assert.ok([heartStudy ? cardiac.bundle : consolidated.bundle,heartStudy?guided.cardiac:guided.combined].includes(session.volumetric));
assert.equal(session.writable, false);
const raw = await read('/api/volumetric');
assert.equal(createHash('sha256').update(raw).digest('hex'),session.volumetric);
const volume = JSON.parse(raw);
assert.equal(volume.renderer,session.player);
// Each digest covers the ordered sequence of hex PNG hashes, with no separators.
const sequences = {
  "pregnancy-mid-normal--3vt": heartStudy ? cardiac.chestSequence : "b2e8298359a56d6d05bc69b23c342b7c6fb627c738d03ba36baf1c29dcf066cb",
  "pregnancy-mid-normal--bladder": "b204d439e0cddacba1553fbd161c2fde0f7631c66a12d09f62aeb482f2ed692f"
};
assert.deepEqual(Object.keys(paths.views).sort(),Object.keys(sequences).sort());
const browser = await chromium.launch({
  executablePath:process.env.MODEL_SURVEY_BROWSER, chromiumSandbox:true,
  args:['--disable-background-networking','--use-angle=metal'],
});
const errors = [];
const viewport = {width:1440,height:960};
const page = await browser.newPage({viewport, reducedMotion:'reduce'});
page.setDefaultTimeout(15000);
page.on('pageerror', e => errors.push(e.message));
page.on('console', m => { if (m.type()==='error') errors.push(m.text()); });
const open = async id => {
  await page.goto(new URL('#/volumetric?view='+id,origin).href);
  await page.locator('.volume-scanner[data-preset="'+id+'"][data-drawn=true]').waitFor();
};
const scan = page.locator('.volume-scanner canvas').first();
const button = name => page.getByRole('button', {name, exact:true});
const selector = name => page.getByRole('combobox', {name, exact:true});
const slider = name => page.getByRole('slider', {name, exact:true});
const position = slider('Probe position');
const drawn = async () => {
  await page.locator('.volume-scanner[data-drawn=true]').waitFor();
  await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
};
const hash = async () => {
  await drawn();
  const png = await scan.evaluate(c => c.toDataURL().split(',')[1]);
  return createHash('sha256').update(Buffer.from(png, 'base64')).digest('hex');
};
const fits = async () => {
  await drawn();
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
};
const resources = () => page.evaluate(()=>({...window.scanResources}));
try {
  await page.addInitScript(() => {
    // Count only scanner objects, independently of the Spatial Twin.
    const counts = window.scanResources = {};
    const gl = WebGL2RenderingContext.prototype;
    for (const noun of ['Texture','Framebuffer','Program','VertexArray','Query']) {
      const created = new WeakSet();
      const create = gl['create'+noun], remove = gl['delete'+noun];
      counts[noun] = 0;
      gl['create'+noun] = function (...args) {
        const value = create.apply(this,args);
        if (value && this.canvas.matches('.volume-canvas-grid figure:first-child canvas')) {
          created.add(value);
          counts[noun]++;
        }
        return value;
      };
      gl['delete'+noun] = function (value) {
        if (value && created.delete(value)) counts[noun]--;
        return remove.call(this,value);
      };
    }
  });
  for (const [id, path] of Object.entries(paths.views)) {
    const preset = volume.presets.find(p => p.id === id);
    const chest = id.endsWith('--3vt');
    const detail = button(chest ? 'Review plane' : 'Closer inspection');
    const full = button('Full sector');
    const target = path.target + 1;
    const saved = preset.capture.sha256;
    let opening, first;
    await page.emulateMedia({reducedMotion:chest ? 'reduce' : 'no-preference'});
    await open(id);
    if (volume.schemaVersion === 1) {
      assert.equal(await position.count(), 0);
      assert.equal(await button('Play sweep').count(), 0);
      assert.equal(await selector('3D anatomy').count(), 0);
      assert.equal(await selector('Compare with').count(), 0);
      assert.ok((await page.locator('.volume-cue').innerText()).includes(preset.openCue));
      assert.equal(await hash(), saved);
      console.log('Verified sealed preset without playback', id);
      continue;
    }
    assert.ok((await page.locator('.volume-cue').innerText()).includes(consolidated.questions[id]));
    // Exercise the registered opening and compare its review plane with the manual sweep below.
    if (chest) {
      assert.equal(await full.count(),0);
      first = await hash();
      assert.equal(await position.inputValue(),'1');
      assert.ok(await button('Play sweep').isVisible());
      await page.emulateMedia({reducedMotion:'no-preference'});
      await page.reload();
      await button('Pause sweep').waitFor();
      await detail.and(page.locator('[aria-pressed=true]')).waitFor({timeout:20000});
      opening = await hash();
      assert.notEqual(opening,first);
      await button('Play sweep').click();
      await page.waitForFunction(()=>Number(document.querySelector('.probe-sweep input').value)>1);
      await slider('Tilt').fill('1');
      await button('Play sweep').waitFor();
      const adjusted = await hash();
      await page.waitForTimeout(340);
      assert.equal(await hash(),adjusted);
      assert.equal(await position.inputValue(),'0');
    } else {
      const wide='987ec35909f7ae118333cff3da2dfc26d0a5c303e7973a3e32d4666cff8abf6e';
      assert.equal(await hash(),wide);
      assert.equal(await position.inputValue(),String(target));
      assert.equal(await full.getAttribute('aria-pressed'),'true');
      await detail.press('Space');
      opening=await hash();
      assert.notEqual(opening,wide);
      await button('Play sweep').click();
      await button('Pause sweep').waitFor();
      await full.click();
      assert.ok(await button('Play sweep').isVisible());
      assert.equal(await hash(),wide);
    }
    await button('Saved preset').click();
    assert.equal(await hash(),saved);
    const group = chest ? (heartStudy ? 'Fetal heart and airway' : 'Arch channels and airway') : 'Bladder, vessels and ilia';
    assert.equal(await button('Save candidate').count(),0);
    assert.equal(await position.inputValue(),'0');
    await detail.click();
    assert.equal(await hash(),opening);
    await position.focus();
    await position.press('Home');
    const sequence = createHash('sha256');
    for (let i=0; i<path.steps.length; i++) {
      if (i) await position.press('ArrowRight');
      assert.equal(await position.inputValue(),String(i+1));
      const frame = await hash();
      if (chest && i === 0) assert.equal(frame,first);
      if (i === path.target) assert.equal(frame,opening);
      sequence.update(frame);
    }
    assert.equal(sequence.digest('hex'),sequences[id],id);
    console.log('Verified stations',id,path.steps.length);
    await button('Saved preset').click();
    assert.equal(await hash(), saved);
    await button('Play sweep').click();
    await page.waitForFunction(()=>Number(document.querySelector('.probe-sweep input').value)>2);
    await button('Pause sweep').click();
    const paused = await hash();
    await page.waitForTimeout(340);
    assert.equal(await hash(), paused);
    await button('Play sweep').click();
    await detail.and(page.locator('[aria-pressed=true]')).waitFor({timeout:20000});
    assert.equal(await position.inputValue(),String(target));
    assert.equal(await hash(),opening);
    const released = await resources();
    assert.ok(released.Texture > 0);
    await selector('3D anatomy').selectOption(group);
    assert.equal(await hash(),opening);
    assert.deepEqual(await resources(), released);
    await selector('Display').selectOption('1');
    assert.notEqual(await hash(),opening);
    await selector('Display').selectOption('0');
    assert.equal(await hash(),opening);
    await page.setViewportSize({width:1060,height:800});
    await fits();
    await page.evaluate(()=>{document.documentElement.style.fontSize='150%';});
    await fits();
    await page.evaluate(()=>{document.documentElement.style.fontSize='';});
    await page.setViewportSize(viewport);
    const issued=page.getByRole('checkbox',{name:'Issued v0.2 anatomy'});
    await issued.check();
    const prior = await hash();
    assert.notEqual(prior,opening);
    assert.equal(await selector('3D anatomy').locator('option',{hasText:group}).count(),0);
    await issued.uncheck();
    await drawn();
    assert.equal(await hash(),opening);
    assert.deepEqual(await resources(), released);
    await slider('Tilt').press('ArrowRight');
    assert.equal(await position.getAttribute('aria-valuetext'),'Adjusted');
    assert.notEqual(await hash(),opening);
    await detail.click();
    assert.equal(await hash(),opening);
    await button('Play sweep').click();
    await open('pregnancy-mid-normal--biometry-femur');
    assert.equal(await position.count(),volume.schemaVersion===2 ? 1 : 0);
    const control=await hash();
    await page.waitForTimeout(350);
    assert.equal(await hash(), control);
  }
  if (volume.schemaVersion === 1) {
    for (const id of Object.keys(consolidated.fullSectorOpenings)) {
      await open(id);
      assert.equal(await selector('Scan comparison').count(), 0);
      assert.equal(await hash(), volume.presets.find(p => p.id === id).capture.sha256);
    }
  }
  await open('pregnancy-mid-abnormal--omphalocele-sagittal');
  assert.equal(await position.count(),volume.schemaVersion===2 ? 1 : 0);
  await page.goto(new URL('#/qualification',origin).href);
  await page.locator('.volume-scanner').waitFor({state:'detached'});
  await page.waitForFunction(()=>Object.values(window.scanResources).every(v=>v===0));
  assert.deepEqual(errors,[]);
  console.log('Restored the registered views and released scanner resources');
} finally { await browser.close(); }
