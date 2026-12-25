import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {regions} from '../guides/guides.js'

const url = new URL(process.argv[2])
assert.equal(url.hostname, '127.0.0.1')
const {chromium} = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || 'playwright')
const browser = await chromium.launch({executablePath:process.env.MODEL_SURVEY_BROWSER,
  chromiumSandbox:true, args:['--use-angle=metal', '--enable-precise-memory-info']})
const settings = {viewport:{width:1360,height:900},reducedMotion:'reduce'}
const errors = []
async function open(throttled = false, address = url) {
  const page = await browser.newPage(settings)
  page.setDefaultTimeout(throttled ? 60000 : 20000)
  if (throttled) {
    const cdp = await page.context().newCDPSession(page)
    await cdp.send('Network.enable')
    await cdp.send('Network.emulateNetworkConditions', {
      offline: false, latency: 80, downloadThroughput: 1250000, uploadThroughput: 1250000,
    })
  }
  await page.addInitScript(() => performance.setResourceTimingBufferSize(5000))
  page.on('pageerror', e => errors.push(e.message))
  page.on('console', m => {if (m.type() === 'error') console.error(m.text())})
  page.on('request', r => {if (!r.url().startsWith(address.href)) errors.push('Unexpected request: '+r.url())})
  await page.goto(address.href)
  await ready(page)
  return page
}
async function ready(page) {
  await page.waitForFunction(() => document.querySelector('#loading')?.hidden || !document.querySelector('#retry')?.hidden)
  assert.ok(await page.locator('#retry').isHidden(), await page.locator('#loadText').innerText())
}
async function measure(page, start=0) {
  const stats = await page.evaluate(async start => {
    const frame = () => new Promise(done => requestAnimationFrame(done))
    await frame()
    await frame()
    const ms = Math.round(performance.now()-start)
    const ref = document.querySelector('#ref')
    if (ref.src) await ref.decode()
    const requests = [...performance.getEntriesByType('navigation'), ...performance.getEntriesByType('resource')]
      .filter(r => r.startTime >= start && r.name.startsWith(location.origin))
    return {ms, requests:requests.length, bytes:requests.reduce((sum,r)=>sum+r.encodedBodySize,0),
      packs:requests.filter(r=>r.name.endsWith('.bin')).length,
      heap:performance.memory.usedJSHeapSize, image:document.querySelector('#scan').toDataURL()}
  }, start)
  const {image, ...result} = stats
  assert.ok(image.length > 1000)
  return {...result, hash:createHash('sha256').update(image).digest('hex')}
}
async function visit(page, key) {
  const start = await page.evaluate(k => {
    const start = performance.now()
    document.querySelector('#regionButton').click()
    document.querySelector('#regions [data-region="'+k+'"]').click()
    return start
  }, key)
  await ready(page)
  assert.ok(new URL(page.url()).hash.startsWith('#'+key+'/'))
  return measure(page, start)
}

async function retained(cdp) {
  await cdp.send('HeapProfiler.collectGarbage')
  const {usedSize, backingStorageSize} = await cdp.send('Runtime.getHeapUsage')
  return {usedSize, backingStorageSize}
}

// Keep timing, visible output and retained memory separate. Alternate which
// version goes first. Every open uses a fresh browser context.
async function compare() {
  const before = new URL(process.argv[5])
  assert.equal(before.origin, url.origin)
  const targets = {before, after: url}
  const pixels = new Map()
  let hasAlternate
  function check(key, {hash, ...stats}) {
    if (!pixels.has(key)) pixels.set(key, hash)
    assert.equal(hash, pixels.get(key), 'Changed B-mode image at ' + key)
    return stats
  }
  async function filling(page) {
    if (await page.locator('#fill').isHidden()) return null
    const start = await page.evaluate(() => {
      const start = performance.now()
      document.querySelector('#fill').click()
      return start
    })
    await ready(page)
    assert.equal(await page.locator('#fill').getAttribute('aria-pressed'), 'true')
    return check('filling', await measure(page, start))
  }
  console.log(browser.version(), settings.viewport)
  for (const throttled of [false, true]) {
    for (let round = 0; round < (throttled ? 4 : 6); round++) {
      const order = Object.keys(targets)
      if (round % 2) order.reverse()
      for (const version of order) {
        const page = await open(throttled, targets[version])
        const cold = check('opening', await measure(page))
        const alternate = await filling(page)
        hasAlternate ??= !!alternate
        assert.equal(!!alternate, hasAlternate)
        if (alternate) assert.notEqual(pixels.get('opening'), pixels.get('filling'))
        console.log(JSON.stringify({version, throttled, round, cold, alternate}))
        await page.close()
      }
    }
  }
  for (const [version, address] of Object.entries(targets)) {
    const page = await open(false, address)
    const cdp = await page.context().newCDPSession(page)
    const memory = {}
    memory.opening = await retained(cdp)
    if (await filling(page)) memory.filling = await retained(cdp)
    for (const key of Object.keys(regions)) {
      check('region-' + key, await visit(page, key))
      memory[key] = await retained(cdp)
    }
    console.log(JSON.stringify({version, memory}))
    await page.close()
  }
  console.log('Matched images across builds and checked all regions')
}

async function constrained() {
  console.log('Chrome', browser.version(), '10 Mbps, 80 ms latency, cold context')
  let baseline
  for (let i=0;i<3;i++) {
    const page = await open(true)
    const {hash, ...stats} = await measure(page)
    baseline ??= hash
    assert.equal(hash, baseline)
    assert.ok(stats.packs > 0)
    console.log(JSON.stringify(stats))
    await page.close()
  }
}

async function benchmark() {
  console.log(browser.version(), settings.viewport)
  let baseline
  for (let i=0;i<5;i++) {
    const page = await open()
    const cold = await measure(page)
    baseline ??= cold.hash
    assert.equal(cold.hash, baseline)
    const other = await visit(page,'heart')
    const back = await visit(page,'pregnancy')
    assert.equal(back.hash, baseline)
    await page.reload()
    await ready(page)
    const reload = await measure(page)
    assert.equal(reload.hash, baseline)
    assert.ok(cold.packs > 0 && other.packs > 0)
    assert.equal(back.packs + reload.packs, 0)
    const before = await page.evaluate(() => performance.getEntriesByType('resource').length)
    await page.locator('#slider').press('ArrowRight')
    await ready(page)
    const moved = await measure(page)
    assert.notEqual(moved.hash, baseline)
    assert.equal(await page.evaluate(() => performance.getEntriesByType('resource').length), before)
    const compact = ({hash, ...rest}) => rest
    console.log(JSON.stringify({cold:compact(cold), other:compact(other), back:compact(back), reload:compact(reload)}))
    await page.close()
  }
  // Separate retention diagnostic, outside the timing samples.
  const sample = await open()
  const cdp = await sample.context().newCDPSession(sample)
  const samples = []
  for (const region of ['pregnancy','heart','pregnancy','heart','pregnancy']) {
    if (samples.length) await visit(sample, region)
    samples.push({region,...await retained(cdp)})
  }
  console.log('After GC', JSON.stringify(samples))
  // A corrupt cache hit must never reach the renderer or poison later retries.
  await sample.evaluate(async () => {
    const cache = await caches.open('ultrasound-guides-v1')
    const manifest = await (await fetch('./release.json')).json()
    const pin = manifest.members['api/session'].pack
    await cache.put(new URL('./packs/' + pin + '.bin', location.href), new Response('corrupt'))
  })
  await sample.reload()
  await ready(sample)
  const recovered = await measure(sample)
  assert.equal(recovered.hash, baseline)
  assert.equal(recovered.packs, 1)
  await sample.close()
  const page = await browser.newPage(settings)
  await page.route('**/packs/*.bin', async route => {
    const response = await route.fetch()
    const body = await response.body()
    body[0] ^= 1
    await route.fulfill({response,body})
  }, {times:1})
  await page.goto(url.href)
  await page.locator('#retry').waitFor()
  assert.match(await page.locator('#loadText').innerText(), /integrity/)
  await page.locator('#retry').click()
  await ready(page)
  assert.equal((await measure(page)).hash, baseline)
  console.log('Verified cold, cached, motion, corruption and retry')
}

async function sweeps() {
  const page = await open()
  let total = 0
  for (const [key, region] of Object.entries(regions)) {
    await visit(page,key)
    let frames = 0
    const digest = createHash('sha256')
    for (let i=0;i<region.guides.length;i++) {
      await page.locator('#guides button').nth(i).click()
      await ready(page)
      const result = await page.evaluate(async () => {
        const slider = document.querySelector('#slider')
        const canvas = document.querySelector('#scan')
        const output = []
        const frame = () => new Promise(done => requestAnimationFrame(done))
        const limit = Number(slider.max)
        for (let n=0;n<=limit;n++) {
          slider.value = String(n)
          slider.dispatchEvent(new Event('input', {bubbles:true}))
          await frame()
          const deadline = performance.now()+10000
          while (!document.querySelector('#loading').hidden) {
            if (performance.now()>deadline || !document.querySelector('#retry').hidden) throw Error('Failed station '+n)
            await frame()
          }
          if (slider.valueAsNumber !== n) throw Error('Wrong station')
          const pixels = canvas.toDataURL()
          if (pixels.length < 1000) throw Error('Blank scan')
          output.push(Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(pixels)))))
        }
        return output
      })
      for (const frame of result) digest.update(Buffer.from(frame))
      frames += result.length
    }
    total += frames
    console.log(key, frames, digest.digest('hex'))
  }
  console.log('Guide positions', total)
}
try {
  if (process.argv[4] === 'sweeps') await sweeps()
  else if (process.argv[4] === 'compare') await compare()
  else if (process.argv[4] === 'throttled') await constrained()
  else await benchmark()
  assert.deepEqual(errors, [])
} finally {
  await browser.close()
}
