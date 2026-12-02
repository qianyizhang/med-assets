// Capture saved ordinary playback from the independently verified packed player.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile, writeFile} from 'node:fs/promises';
import {createServer} from 'node:http';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';

const [root, requestPath, output] = process.argv.slice(2);
const readJson = async path => JSON.parse(await readFile(path, 'utf8'));
const request = await readJson(requestPath);
const index = await readFile(join(root, 'routes.json'));
const routes = JSON.parse(index);
const hash = value => createHash('sha256').update(value).digest('hex');
const spec = request.browser;
const {chromium} = await import(pathToFileURL(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || spec.module));

const server = createServer(async (request, response) => {
  try {
    const route = new URL(request.url, 'http://localhost').pathname;
    const claim = Object.hasOwn(routes, route) && routes[route];
    if (!claim) throw Error('Undeclared route');
    const path = decodeURIComponent(route) + (route.endsWith('/') ? 'index.html' : '');
    response.setHeader('Content-Type', claim.mediaType);
    response.end(await readFile(join(root, path)));
  } catch {
    response.writeHead(404).end();
  }
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const origin = 'http://127.0.0.1:' + server.address().port;

let browser;
try {
  browser = await chromium.launch({executablePath: process.env.MODEL_SURVEY_BROWSER || spec.executable, headless: true});
  assert.equal(browser.version(), spec.version);
  const context = await browser.newContext({viewport: {width: spec.viewport[0], height: spec.viewport[1]},
    deviceScaleFactor: spec.dpr});
  const page = await context.newPage();
  const controls = [];
  for (const route of request.tours) {
    await page.goto(origin + route);
    const requested = request.chapters?.[route];
    const links = requested ? requested.map(({id, frame}) => `${origin}${route}?chapter=${id}&frame=${frame}#exam`)
      : await page.locator('#reportEvidence li a').evaluateAll(items => items.map(link => link.href));
    assert.ok(links.length, route);
    const seen = new Set();
    for (const [index, link] of links.entries()) {
      const saved = new URL(link);
      const id = saved.searchParams.get('chapter');
      const frame = Number(saved.searchParams.get('frame'));
      assert.ok(id && saved.searchParams.has('frame') && !seen.has(id), link);
      assert.equal(saved.pathname, route);
      seen.add(id);
      await page.goto(link);
      await page.waitForFunction(() => {
        const timeline = document.querySelector('#tourPosition');
        return timeline.dataset.displayed === timeline.value;
      });
      const pane = page.frameLocator('#player iframe');
      const scan = pane.locator('#scan, #scanCanvas').first();
      await scan.waitFor();
      assert.equal(Number(await pane.locator('#position').inputValue()), frame, link);
      const payload = await scan.evaluate(async node => {
        if (node instanceof HTMLCanvasElement) return node.toDataURL();
        await node.decode();
        return node.getAttribute('src');
      });
      controls.push({route, id, frame, first: index === 0, scanSha256: hash(payload)});
    }
    console.log(`${route}: ${links.length} reference frames`);
  }
  assert.equal(controls.length, request.chapterCount);
  await writeFile(output, JSON.stringify({
    version: 1, baselineManifestSha256: request.baselineManifestSha256, routeIndexSha256: hash(index),
    browser: spec, controls,
  }, null, 2) + '\n');
} finally {
  await browser?.close();
  await new Promise(resolve => server.close(resolve));
}
