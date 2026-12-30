import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
const source = readFileSync(process.argv[2])
assert.equal(
  createHash('sha256').update(source).digest('hex'),
  'cebd6519f305e2c33203d095eb89b0943329a9ffac5fa47a7e410d3002d2df31',
)
const strands = { A: [], B: [] }
for (const line of gunzipSync(source).toString().split('\n')) {
  if (!line.startsWith('ATOM ')) continue
  const fields = line.trim().split(/\s+/)
  const [type, label, chain, seq] = [
    fields[2],
    fields[3].replaceAll('"', ''),
    fields[6],
    +fields[8],
  ]
  const atom = [type, label, ...fields.slice(10, 13).map((v) => Math.round(100 * v))]
  const nt = (strands[chain][seq - 1] ??= { base: fields[5][1], atoms: [] })
  nt.atoms.push(atom)
}
for (const strand of Object.values(strands))
  assert.equal(strand.map((nt) => nt.base).join(''), 'CGCGAATTCGCG')
writeFileSync(process.argv[3], JSON.stringify(Object.values(strands)) + '\n', { flag: 'wx' })
