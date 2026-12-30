import assert from 'node:assert/strict'
import { mkdir } from 'node:fs/promises'
const { chromium } = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || 'playwright')
const [base, out] = process.argv.slice(2)
assert.equal(new URL(base).hostname, '127.0.0.1')
await mkdir(out, { recursive: true })
const browser = await chromium.launch({
  executablePath: process.env.MODEL_SURVEY_BROWSER,
  chromiumSandbox: true,
  args: ['--enable-unsafe-swiftshader'],
})
try {
  const page = await browser.newPage({ viewport: { width: 1360, height: 864 } })
  // Exercise both clipboard paths without overwriting the user's clipboard.
  await page.addInitScript(() => {
    Object.defineProperty(navigator, 'clipboard', {
      configurable: true,
      value: {
        async writeText(value) {
          window.copied = value
        },
      },
    })
  })
  async function checkCopy(selector, name) {
    const expected = await page.locator(selector).inputValue()
    await page.getByRole('button', { name, exact: true }).press('Enter')
    assert.equal(await page.evaluate(() => window.copied), expected)
    return expected
  }
  page.on('console', (m) => {
    if (m.type() === 'error') console.log(m.text().slice(0, 180))
  })
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  page.setDefaultTimeout(22000)
  await page.goto(base)
  const shot = (name) => page.screenshot({ path: out + '/' + name + '.png' })
  const inventory = await (await page.request.get(new URL('/library.json', base).href)).json()
  const models = inventory.items.filter((a) => a.status)
  const maintained = models.flatMap((a) => a.exports).filter((e) => e.status === 'maintained')
  const active = models.filter((a) => a.exports.some((e) => e.status === 'maintained'))
  const assetCount = active.length
  const revs = (es) => new Set(es.map((e) => e.key.slice(0, e.key.lastIndexOf(':')))).size
  const localFiles = new Set(
    maintained
      .filter((e) => ['verified', 'hydrated'].includes(e.storage))
      .map((e) => e.checkoutPath || e.path),
  )
  const guideInputs = models
    .flatMap((a) => a.exports)
    .filter((e) => e.status === 'draft' && e.uses.some((u) => u.product === 'guides'))
  const direct = guideInputs.filter((e) =>
    e.uses.some(
      (u) => u.product === 'guides' && ['regional-source', 'contact', 'display'].includes(u.stage),
    ),
  )
  const n = async (selector, count) => {
    await page.waitForFunction(
      ([sel, want]) => document.querySelectorAll(sel).length === want,
      [selector, count],
    )
  }
  const fits = async () => {
    assert.deepEqual(
      await page.evaluate(() =>
        [...document.querySelectorAll('body,header,.library,.page,.totals,.browse,.tabular')]
          .filter((el) => el.scrollWidth > el.clientWidth + 1)
          .map((el) => el.className),
      ),
      [],
    )
  }
  const nav = async (id) => page.locator('header a[data-page=' + id + ']').press('Enter')
  const choices = page.locator('.totals a')
  await choices.first().waitFor()
  assert.deepEqual(
    (await page.locator('.totals strong').allTextContents()).slice(0, 3).map(Number),
    [assetCount, revs(maintained), maintained.length],
  )
  const breakdown = await choices.first().locator('small').textContent()
  for (const [kind, items] of Object.entries(Object.groupBy(active, (a) => a.kind))) {
    const plural = kind === 'assembly' ? 'assemblies' : kind + 's'
    assert.ok(
      breakdown.split(', ').includes(items.length + ' ' + (items.length === 1 ? kind : plural)),
    )
  }
  const sourceSummary = page
    .locator('.notebook section')
    .filter({ hasText: 'Shared sources' })
    .locator('p')
  const sourceCount = new Set(
    inventory.plan.sources
      .flatMap((g) => g.pairs.flatMap((p) => [p.left, p.right]))
      .map((k) => k.split('@')[0]),
  ).size
  assert.match(await sourceSummary.textContent(), new RegExp('across ' + sourceCount + ' assets'))
  assert.match(
    await page.locator('.quality-line small').innerText(),
    new RegExp(localFiles.size + ' distinct local files'),
  )
  const guide = page.locator('.products tbody tr').filter({ hasText: 'Ultrasound Guides' })
  assert.equal(Number(await guide.locator('.col-draft').innerText()), guideInputs.length)
  // The kind breakdown can wrap and put the last lazy preview below the fold.
  await page.locator('.products img').last().scrollIntoViewIfNeeded()
  await page.waitForFunction(() =>
    [...document.querySelectorAll('.products img')].every((i) => i.naturalWidth || i.hidden),
  )
  await page.locator('.page').evaluate((el) => (el.scrollTop = 0))
  await fits()
  await shot('overview')
  await page.setViewportSize({ width: 1050, height: 760 })
  await fits()
  await shot('laptop')
  await page.setViewportSize({ width: 1360, height: 864 })
  const tasks = models.flatMap((a) => a.exports.flatMap((e) => e.reviews))
  await page.getByRole('link', { name: /Ultrasound workbench reviews/ }).press('Enter')
  await n('.assessments tbody tr', tasks.filter((r) => r.kind === 'ultrasound').length)
  const evidence = page.locator('.assessments tbody tr').nth(2)
  const task = await evidence.locator('td').nth(1).innerText()
  await evidence.getByRole('link', { name: 'Evidence' }).press('Enter')
  await page.waitForSelector('.info details[open] .chosen-evidence')
  assert.equal(await page.locator('.chosen-evidence > strong').innerText(), task)
  await shot('workbench-review')
  await page.goBack()
  await page.locator('#review').selectOption('teaching')
  await n('.assessments tbody tr', tasks.filter((r) => r.kind === 'teaching').length)
  await page.locator('#review').selectOption('selected')
  await n('.assessments tbody tr', tasks.filter((r) => r.selected).length)
  await page.goBack()
  await choices.nth(1).press('Enter')
  await n('.revisions tbody tr', revs(maintained))
  await page.locator('.revisions summary').first().press('Enter')
  await page.locator('.revisions details[open] a').first().waitFor()
  await shot('revision-list')
  await page.goBack()
  await choices.nth(2).click()
  await n('.exports tbody tr', maintained.length)
  const firstRow = page.locator('.exports tbody tr').first()
  await firstRow.getByRole('button').press('Enter')
  assert.equal(
    await page.evaluate(() => window.copied),
    await firstRow.locator('small[data-copy]').textContent(),
  )
  await page.locator('#more').click()
  await page.locator('#scope').selectOption('extra')
  const extra = models.flatMap((a) =>
    a.exports.filter((e) => e.status === 'maintained' && e.revision !== a.default),
  )
  await n('.exports tbody tr', extra.length)
  await page.locator('#more').click()
  await page.locator('[data-remove=scope]').waitFor()
  await page.goBack()
  await guide.locator('.col-draft a').press('Enter')
  await n('.exports tbody tr', guideInputs.length)
  assert.equal(await page.locator('#product').inputValue(), 'guides')
  assert.equal(await page.locator('#state').inputValue(), 'draft')
  await page.locator('#search').fill(guideInputs[0].key)
  await n('.exports tbody tr', 1)
  const filtered = page.url()
  await firstRow.getByRole('link', { name: 'Inspect' }).press('Enter')
  await page.locator('.provisional').waitFor()
  assert.equal(await page.locator('#primary').inputValue(), guideInputs[0].key)
  await page.locator('.bar a').first().click()
  await n('.exports tbody tr', 1)
  assert.equal(page.url(), filtered)
  await nav('products')
  await page.locator('.four .tile').first().waitFor()
  await n('.products-view .tabular tbody tr', inventory.regions.length)
  await shot('guides')
  await page.locator('.products-view .tabular tbody th a').first().click()
  assert.equal(await page.locator('#region').inputValue(), inventory.regions[0].id)
  assert.equal(await page.locator('#state').inputValue(), 'all')
  await page.locator('#product').selectOption('gallery')
  assert.equal(await page.locator('#region').inputValue(), '')
  await page.goto(base + '#products/bio-os')
  await page.getByText(/Prepared copies travel with the offline films/).waitFor()
  const gallery = page.locator('.four .tile img')
  await n('.four .tile img', 4)
  for (const img of await gallery.all()) {
    await img.scrollIntoViewIfNeeded()
    await img.evaluate((image) => image.decode())
    assert.equal(await img.evaluate((image) => image.naturalWidth), 1200)
  }
  await fits()
  await shot('bio-os')
  const geometryKey = 'anatomy:pdb:6zpo@r01:traces'
  await page
    .locator('.four .tile')
    .filter({ has: page.locator('img[data-id="anatomy:pdb:6zpo"]') })
    .click()
  await page.waitForSelector('#views img')
  await page.locator('#views img').evaluate((image) => image.decode())
  assert.equal(await page.locator('#primary').inputValue(), geometryKey)
  assert.match(await page.locator('#views .controls').innerText(), /Bovine reference with IF1/)
  assert.equal(await page.locator('#views canvas').count(), 0)
  await fits()
  await shot('bio-os-inspection')
  await page.goto(base + '#products/gallery')
  await page.getByRole('link', { name: /Retained on recommended routes/ }).press('Enter')
  await n('.exports tbody tr', 3)
  assert.equal(await page.locator('#gallery').inputValue(), 'recommended-revision')
  assert.equal(await page.locator('#state').inputValue(), 'retained')
  await nav('relationships')
  await page.locator('#sourceList .on').waitFor()
  assert.match(
    await page.locator('#sourceTotal').innerText(),
    new RegExp(inventory.plan.registered + ' pairs'),
  )
  await page.locator('#sourceFilter').fill('parotid')
  await page.locator('#sourceList a').first().press('Enter')
  await page
    .locator('.source-list h1')
    .filter({ hasText: /salivary/i })
    .waitFor()
  await shot('sources')
  await nav('assets')
  await n('#cards .tile', assetCount)
  await page.waitForFunction(() =>
    [...document.querySelectorAll('#cards img')].slice(0, 12).every((i) => i.naturalWidth),
  )
  assert.match(
    await page.locator('#results').innerText(),
    new RegExp(maintained.length + ' exports'),
  )
  for (const kind of ['assembly', 'model', 'generator', 'rig']) {
    await page.locator('#kind').selectOption(kind)
    const expected = active
      .filter((a) => a.kind === kind)
      .map((a) => a.id)
      .sort()
    assert.ok(expected.length)
    assert.deepEqual(
      await page
        .locator('#cards .tile img')
        .evaluateAll((imgs) => imgs.map((i) => i.dataset.id).sort()),
      expected,
    )
    await page.reload()
    assert.equal(await page.locator('#kind').inputValue(), kind)
    await n('#cards .tile', expected.length)
  }
  await page.locator('#kind').selectOption('')
  await page.locator('#search').fill('anatomy:authored:pregnancy-mid')
  const mid = models.find((a) => a.id === 'anatomy:authored:pregnancy-mid')
  assert.equal(await page.locator('#state').inputValue(), 'maintained')
  assert.match(
    await page.locator('#cards .caption').innerText(),
    new RegExp(mid.exports.filter((e) => e.status === 'draft').length + ' draft exports'),
  )
  const draft = mid.exports.findLast((e) => e.status === 'draft')
  await page.goto(
    base + '#inspect/' + encodeURIComponent(mid.id) + '/' + encodeURIComponent(draft.key),
  )
  await page.waitForSelector('#rail [aria-current]')
  const peers = models.filter(
    (a) => a.kind === mid.kind && a.anatomy.some((t) => mid.anatomy.includes(t)),
  )
  const expectedRail = peers
    .map((a) => (a === mid ? draft : a.exports.find((e) => e.status === 'draft'))?.key)
    .filter(Boolean)
  assert.ok(
    peers.some(
      (a) => a !== mid && a.status === 'maintained' && a.exports.some((e) => e.status === 'draft'),
    ),
  )
  const rail = await page
    .locator('#rail img')
    .evaluateAll((imgs) => imgs.map((img) => img.dataset.key))
  assert.deepEqual(rail.sort(), expectedRail.sort())
  await page.goBack()
  await page.locator('#search').fill('')
  await page.locator('#state').selectOption('all')
  const total = await page.locator('#results').innerText()
  assert.ok(
    total.includes(
      inventory.counts.assets +
        ' 3D assets · ' +
        inventory.counts.revisions +
        ' revisions · ' +
        inventory.counts.exports +
        ' exports',
    ),
  )
  for (const kind of ['lesson', 'diagram'])
    assert.ok(
      total.includes(inventory.items.filter((x) => x.kind === kind).length + ' ' + kind + 's'),
    )
  await shot('library')
  await page.locator('#search').fill('liver')
  assert.ok(await page.locator('#cards .tile').count())
  const source = page.locator('.file-result').filter({ hasText: 'hra-female-v1.10-r02/liver.glb' })
  assert.match(await source.innerText(), /Undeclared file/)
  // Keyboard focus can scroll the first row out of view before the observer
  // runs. Exercise each lazy preview before moving to the file card.
  for (const tile of await page.locator('#cards .tile').all()) {
    await tile.scrollIntoViewIfNeeded()
    await tile.locator('img[src]').waitFor()
  }
  await page.waitForFunction(() =>
    [...document.querySelectorAll('#cards img')].every((i) => i.naturalWidth > 0),
  )
  await source.getByRole('button').press('Enter')
  assert.equal(
    await page.evaluate(() => window.copied),
    'models/liver/exports/hra-female-v1.10-r02/liver.glb',
  )
  await shot('mixed-search')
  await page.locator('#search').fill('metadata-cleanup-r01/liver.glb')
  assert.match(await page.locator('#cards').innerText(), /Delivery only/)
  await page.locator('#state').selectOption('maintained')
  assert.equal(await page.locator('.file-result').count(), 0)
  await page.locator('#state').selectOption('all')
  await page.locator('#search').fill('assembly:workshop:breathing')
  const clips = inventory.items.find((a) => a.id === 'assembly:workshop:breathing').exports.length
  assert.match(
    await page.locator('#results').innerText(),
    new RegExp('1 3D asset · .* · ' + clips + ' exports'),
  )
  assert.match(await page.locator('.tile .caption').innerText(), new RegExp(clips + ' exports'))
  await shot('breathing')
  const reference = 'anatomy:kuczynski:trabecular-reference@comparison-2026-10-23:reference'
  await page.locator('#search').fill(reference)
  await page.locator('#cards a').press('Enter')
  await page.waitForSelector('canvas')
  assert.equal(await checkCopy('#primary', 'Copy ID'), reference)
  await page.getByText(/crop cuts through the struts/).waitFor()
  await shot('trabecular')
  await page.goBack()
  await page.locator('#search').fill('Female HRA liver')
  await page.locator('#cards a').first().press('Enter')
  await page.waitForSelector('canvas')
  await page.locator('canvas').press('ArrowRight')
  await page.locator('#compare').click()
  await page.waitForSelector('#views .pane:nth-child(2) canvas')
  await page.getByLabel('Link cameras').check()
  await page.locator('canvas').first().press('ArrowLeft')
  await page.getByLabel('Wire').first().check()
  await page.getByLabel('Isolate part').first().selectOption({ index: 1 })
  await shot('compare')
  await page.getByText('Close comparison').click()
  await page.reload()
  await page.waitForSelector('canvas')
  await shot('inspect')
  await page.locator('.bar a').last().click()
  await page.waitForSelector('.flow')
  await checkCopy('#primary', 'Copy ID')
  await shot('relationships')
  await nav('maintenance')
  await page.getByRole('heading', { name: 'Inventory checks' }).waitFor()
  await shot('maintenance')
  await page.getByRole('link', { name: /Maintained exports without a product/ }).press('Enter')
  await n('.exports tbody tr', maintained.filter((e) => !e.uses.some((u) => u.product)).length)
  await page.getByText('Input to screening-r01').waitFor()
  await page.goBack()
  await page.locator('aside a[href="#maintenance/consolidations"]').click()
  await n('.case-row', inventory.plan.consolidations.length)
  await page.locator('.case-row').first().getByText('Preferred').waitFor()
  await page.locator('aside a[href="#maintenance/drafts"]').click()
  await n('.case-row', revs(guideInputs))
  await page.locator('.switch a').filter({ hasText: 'Direct' }).press('Enter')
  await n('.case-row', revs(direct))
  await shot('provisional')
  await page.locator('.switch a').filter({ hasText: 'Supporting' }).click()
  await page.getByRole('link', { name: 'View export list' }).click()
  await n('.exports tbody tr', guideInputs.length - direct.length)
  await page.goBack()
  await page.locator('aside a[href="#maintenance/promotion"]').click()
  await n('.case-row', inventory.promotion.filter((p) => p.state === 'On promotion').length)
  await page.locator('aside a[href="#maintenance/exemptions"]').click()
  const exemptions = maintained.filter((e) =>
    e.reviews.some((r) => r.selected && r.outcome === 'Exemption'),
  )
  await n('.case-row', exemptions.length)
  await page.locator('.exemption').first().waitFor()
  await shot('quality')
  // Simulate repository drift in the response only. No user record is touched.
  const changed = structuredClone(inventory)
  const model = changed.items.find((a) => a.status === 'maintained')
  const sample = model.exports[0]
  model.findings.push({
    kind: 'Storage',
    severity: 'Issue',
    message: 'Bad checksum for fixture',
    key: sample.key,
    evidence: sample.path,
  })
  const unpictured = changed.items.find((a) => a.id === 'anatomy:pdb:3j9m')
  const compressed = unpictured.exports.find((e) => e.format === 'json.gz')
  assert(compressed.inspection.url)
  delete compressed.inspection
  const pair = changed.plan.sources[0].pairs[0]
  changed.plan.issues.push({ ...pair, problems: ['Reopened for fixture'] })
  const missing = 'fixture:missing@r01:unknown'
  const stale = { ...pair, left: missing, problems: ['Missing export'] }
  changed.plan.sources[0].pairs.push(stale)
  changed.plan.registered++
  changed.plan.consolidations.push({ ...stale, preferred: missing, reason: 'Stale preference' })
  model.findings.push({ kind: 'Storage', key: missing, message: 'Stale finding' })
  delete changed.regions[0].coverage
  await page.route('**/refresh.json', (r) => r.fulfill({ json: changed }), { times: 1 })
  await page.locator('#refresh').click()
  await page.waitForSelector('#refresh:enabled')
  await page.goto(
    base +
      '#inspect/' +
      encodeURIComponent(unpictured.id) +
      '/' +
      encodeURIComponent(compressed.key),
  )
  await page.getByText('No saved inspection available · verified').waitFor()
  await page.goto(base + '#products/bio-os')
  await n('.four .tile', 4)
  assert.equal(await page.locator('.four img[data-id="anatomy:pdb:3j9m"]').count(), 0)
  await nav('overview')
  assert.match(await sourceSummary.textContent(), new RegExp('across ' + sourceCount + ' assets'))
  await nav('products')
  await page.locator('.products-view tbody tr').first().getByText('—').first().waitFor()
  await nav('relationships')
  const missingPair = page.locator('.evidence-table tr').filter({ hasText: missing })
  await missingPair.locator('td').first().getByText(missing).waitFor()
  assert.equal(await missingPair.getByRole('link').count(), 0)
  await page.goto(base + '#maintenance/consolidations')
  const staleRow = page.locator('.case-row').filter({ hasText: 'Stale preference' })
  await staleRow.locator('p').filter({ hasText: 'Preferred' }).getByText(missing).waitFor()
  assert.equal(await staleRow.getByRole('link').count(), 0)
  await nav('maintenance')
  await page.locator('#kind').selectOption('Storage')
  await page.getByText(/Bad checksum for fixture/).waitFor()
  const finding = page.locator('.case-row').filter({ hasText: 'Stale finding' })
  await finding.getByText(missing).waitFor()
  assert.equal(await finding.getByRole('link').count(), 0)
  await page.locator('#kind').selectOption('Source plan')
  await page.getByText('Reopened for fixture').waitFor()
  await page.route('**/refresh.json', (r) => r.fulfill({ status: 503, body: 'Temporary error' }), {
    times: 1,
  })
  await page.locator('#refresh').press('Enter')
  await page.getByText(/Last snapshot shown/).waitFor()
  await page.getByText('Reopened for fixture').waitFor()
  await page.locator('#refresh').click()
  await page.waitForSelector('#refresh:enabled')
  assert.equal(await page.locator('#notice').innerText(), '')
  assert.equal(await page.getByText('Reopened for fixture').count(), 0)
  await page.setViewportSize({ width: 1050, height: 760 })
  await nav('assets')
  await page.locator('#more').click()
  await page.locator('#format').selectOption('mesh')
  await page.locator('#cards a').first().click()
  await page.waitForSelector('canvas')
  assert.match(await page.locator('#primary option:checked').textContent(), /MESH/)
  await shot('mesh')
  await page.goBack()
  await page.locator('#kind').selectOption('diagram')
  await page.locator('#format').selectOption('svg')
  await page.locator('#cards a').first().click()
  await page.waitForSelector('.viewport img')
  await page.waitForFunction(() => document.querySelector('.viewport img')?.naturalWidth)
  await shot('diagram')
  await page.goto(base + '#inspect/' + encodeURIComponent('anatomy:z-anatomy:muscle'))
  await page.locator('#primary').selectOption({ label: 'z-anatomy-r02 / muscle · GLB' })
  await page
    .getByText(/Recovery declared|Recovery cache/)
    .first()
    .waitFor()
  await shot('recovery')
  const retained = await checkCopy('#primary', 'Copy ID')
  await nav('assets')
  await page.locator('#search').fill(retained)
  assert.equal(await page.locator('#format').inputValue(), '')
  await page.locator('#cards a').click()
  await page.waitForSelector('#primary')
  assert.equal(await page.locator('#primary').inputValue(), retained)
  await page.goto(base + '#inspect/' + encodeURIComponent('anatomy:heart:cardiac-atlas'))
  await page.waitForSelector('canvas')
  await page.locator('#compare').click()
  await page.waitForSelector('#views .pane:nth-child(2) canvas')
  const left = await checkCopy('#primary', 'Copy ID')
  const right = await checkCopy('[aria-label="Comparison export"]', 'Copy comparison ID')
  assert.notEqual(left, right)
  await page.evaluate(() => {
    navigator.clipboard.writeText = async () => {
      throw Error('Denied')
    }
  })
  await page.getByRole('button', { name: 'Copy comparison ID' }).click()
  assert.equal(await page.locator('dialog input').inputValue(), right)
  await page.getByText('Done', { exact: true }).click()
  await page.locator('.play').first().click()
  await page.getByText('Pause').first().waitFor()
  await shot('cardiac')
  await page.locator('#refresh').click()
  await page.waitForSelector('#refresh:enabled')
  await page.waitForSelector('canvas')
  async function inspectKey(key) {
    await page.goto(
      base + '#inspect/' + encodeURIComponent(key.split('@')[0]) + '/' + encodeURIComponent(key),
    )
    await page.locator('.guide button:enabled').first().waitFor()
    assert.equal(await page.locator('#primary').inputValue(), key)
  }
  await inspectKey('anatomy:s1233:spleen@r01:spleen')
  await shot('spleen')
  await page.getByRole('button', { name: 'Pole', exact: true }).press('Enter')
  await shot('spleen-pole')
  await page.getByRole('link', { name: /Open HRA spleen/ }).click()
  await page.getByRole('button', { name: 'Hilum' }).waitFor()
  await page.locator('.guide button:enabled').first().waitFor()
  await shot('spleen-hra')
  await inspectKey('anatomy:authored:esophageal-wall@authored-cutaway-r01:teaching')
  const parts = page.getByLabel('Isolate part')
  assert.equal(await parts.locator('option').count(), 6)
  await shot('wall')
  await page.getByRole('button', { name: 'End view' }).press('Enter')
  await shot('wall-end')
  await parts.selectOption({ label: 'Inner circular muscularis externa' })
  await page.getByRole('button', { name: 'Length' }).click()
  await shot('wall-muscle')
  await inspectKey('anatomy:z-anatomy:parathyroids@z-localization-r01:thyroid-context')
  await shot('parathyroids')
  await parts.selectOption({ label: 'Four glands' })
  await shot('glands')
  await inspectKey('anatomy:hra:lymph-node@tissue-color-pack-r02:reference')
  await parts.selectOption({ label: 'Inside capsule' })
  await shot('lymph-inside')
  await inspectKey('anatomy:nih3d:nasal-airspace@index-pack-r02:cast')
  assert.equal(await parts.locator('option').count(), 2)
  const cast = page.locator('.viewport canvas')
  // Compare the full rendered model directly. A screenshot of its rounded
  // container also samples antialiased border pixels outside the WebGL buffer.
  await page.waitForFunction(() => {
    const c = document.querySelector('.viewport canvas')
    return c && c.width === c.clientWidth && c.height === c.clientHeight
  })
  const pixels = () =>
    cast.evaluate((canvas) => {
      const gl = canvas.getContext('webgl2')
      const rgba = new Uint8Array(canvas.width * canvas.height * 4)
      gl.readPixels(0, 0, canvas.width, canvas.height, gl.RGBA, gl.UNSIGNED_BYTE, rgba)
      if (!rgba.some((value, index) => index % 4 === 3 && value > 0))
        throw Error('The airspace cast did not render')
      return canvas.toDataURL()
    })
  const whole = await pixels()
  await parts.selectOption({ index: 1 })
  assert.ok((await pixels()) === whole, 'Isolating the single nasal cast changed its render')
  await shot('nasal')
  await nav('assets')
  await page.locator('#more').click()
  await page.locator('#lineage').selectOption('maintained')
  await page.locator('#state').selectOption('draft')
  await n(
    '#cards .tile',
    models.filter((a) => a.status === 'maintained' && a.exports.some((e) => e.status === 'draft'))
      .length,
  )
  await page.locator('#lineage').selectOption('draft')
  await n('#cards .tile', models.filter((a) => a.status === 'draft').length)
  await page.locator('#search').fill('no-matching-asset-id')
  await page.locator('#clear').press('Enter')
  await n('#cards .tile', assetCount)
  assert.equal(await page.locator('#state').inputValue(), 'maintained')
  await nav('overview')
  await page.locator('#jumpSearch').fill(reference)
  await page.locator('#jumpSearch').press('Enter')
  assert.equal(await page.locator('#primary').inputValue(), reference)
  // The same filters and routes remain reachable without a wide sidebar.
  await page.setViewportSize({ width: 390, height: 795 })
  await nav('assets')
  await page.locator('#anatomy').selectOption('Cardiovascular')
  await n(
    '#cards .tile',
    models.filter(
      (a) =>
        a.anatomy.includes('Cardiovascular') && a.exports.some((e) => e.status === 'maintained'),
    ).length,
  )
  await fits()
  await nav('products')
  await page.locator('.compact-nav').selectOption('#products/gallery')
  await page.getByRole('heading', { name: 'Gallery Library' }).waitFor()
  await nav('relationships')
  await page.locator('#sourceFilter').fill('parotid')
  await page.locator('#sourceNav').selectOption({ index: 1 })
  await page
    .locator('.source-list h1')
    .filter({ hasText: /salivary/i })
    .waitFor()
  await nav('maintenance')
  await page.locator('.compact-nav').selectOption('#maintenance/drafts')
  await page.getByText(/Supporting only/).waitFor()
  await nav('overview')
  await page.locator('.totals').waitFor()
  await fits()
  await shot('narrow')
  await page.setViewportSize({ width: 1360, height: 864 })
  await page.evaluate(() => (document.documentElement.style.fontSize = '175%'))
  await fits()
  await shot('enlarged')
  assert.deepEqual(errors, [])
  console.log('Browser acceptance passed')
} finally {
  await browser.close()
}
