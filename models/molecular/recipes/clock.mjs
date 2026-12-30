// Rebuild only when refreshing the source deposit. See README.md.
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync } from 'node:fs'
import assert from 'node:assert/strict'

const pdb = readFileSync(process.argv[2], 'ascii')
assert.equal(
  createHash('sha256').update(pdb).digest('hex'),
  '3da254840cd4027245ae51154573b828fe31ffe8edc6639920698b4a19f9fc1b',
)
const chains = Array.from('ABCDEF', (id) => {
  const rows = pdb
    .split('\n')
    .filter((l) => l.startsWith('ATOM  ') && l.slice(12, 16).trim() === 'CA' && l[21] === id)
  assert.equal(rows.length, 484)
  return rows.map((line, i) => {
    assert.equal(+line.slice(22, 26), i + 14)
    if (i === 431 - 14) assert.equal(line.slice(17, 20), 'SER')
    if (i === 432 - 14) assert.equal(line.slice(17, 20), 'THR')
    return [30, 38, 46].map((k) => Math.round(10 * Number(line.slice(k, k + 8))))
  })
})
writeFileSync(process.argv[3], JSON.stringify(chains) + '\n', { flag: 'wx' })
