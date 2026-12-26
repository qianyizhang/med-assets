// Exercise the actual static output under a project prefix on a fresh loopback origin.
import assert from 'node:assert/strict'
import {spawn} from 'node:child_process'
import {serve} from '../tests/loopback.mjs'
import {once} from 'node:events'
import {readFile, realpath} from 'node:fs/promises'
import {createServer} from 'node:http'
import {extname, join} from 'node:path'
import {fileURLToPath} from 'node:url'

const root = await realpath(process.argv[2])
const mode = process.argv[3] ?? 'benchmark'
assert.ok(['benchmark', 'throttled', 'guides', 'sweeps', 'compare'].includes(mode))
const prefix = '/med-assets/guides/'
const prior = '/med-assets/prior/'
if (mode === 'compare' && !process.argv[4]) throw Error('Supply the previous build directory')
const baseline = mode === 'compare' ? await realpath(process.argv[4]) : null
if (baseline) {
  const manifest = dir => readFile(join(dir, 'release.json'))
  assert.ok((await manifest(baseline)).equals(await manifest(root)), 'Use builds of the same packed study')
}
const mime = {'.js':'text/javascript', '.css':'text/css', '.html':'text/html',
  '.json':'application/json', '.png':'image/png', '.webp':'image/webp', '.jpeg':'image/jpeg', '.gif':'image/gif'}
const server = createServer(async (req, res) => {
  try {
    const [pathOnly] = req.url.split('?', 1)
    if (pathOnly === prefix.slice(0, -1)) {
      res.writeHead(308, {Location: prefix + req.url.slice(pathOnly.length)})
      return res.end()
    }
    const before = baseline && pathOnly.startsWith(prior)
    const mount = before ? prior : prefix
    if (req.headers.host !== '127.0.0.1:' + server.address().port || req.method !== 'GET' ||
        !pathOnly.startsWith(mount)) throw Error('Unexpected request')
    const name = pathOnly.slice(mount.length) || 'index.html'
    if (!/^[\w./-]+$/.test(name) || name.includes('..')) throw Error('Invalid path')
    const path = join(before ? baseline : root, name)
    if (await realpath(path) !== path) throw Error('No linked files')
    const data = await readFile(path)
    res.writeHead(200, {'Content-Type': mime[extname(name)] || 'application/octet-stream',
      'Content-Length':data.length, 'Cache-Control':'no-store'})
    res.end(data)
  } catch {
    res.writeHead(404).end()
  }
})
server.listen(0, '127.0.0.1')
await once(server, 'listening')
const url = 'http://127.0.0.1:' + server.address().port + prefix
async function run(address) {
  const script = mode === 'guides' ? '../tests/guides.mjs' : './benchmark.mjs'
  const child = spawn(process.execPath, [fileURLToPath(new URL(script, import.meta.url)), address, '--portable', mode, new URL(prior, url).href],
    {stdio:['ignore', 'pipe', 'inherit']})
  let output = ''
  child.stdout.on('data', data => {
    output += data
    process.stdout.write(data)
  })
  const [status] = await once(child, 'close')
  assert.equal(status, 0, mode + ' failed')
  return output
}
try {
  const actual = await run(url)
  if (mode === 'sweeps') {
    const expected = await serve('workbench', ['guides','--port','0'], run)
    assert.equal(actual, expected, 'Static scans differ from Workbench')
    console.log('Matched all ordered Guides scans against Workbench')
  }
} finally {
  server.close()
}
