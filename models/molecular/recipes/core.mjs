// Center the human nucleosome trace in angstroms, preserving the deposited axes.
import fs from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { createHash } from 'node:crypto'
const input = fs.readFileSync(process.argv[2])
if (
  createHash('sha256').update(input).digest('hex') !==
  'e4bc673585344ba9acfd76cea8e669b9020de5b156a8b754d8b500a892d32f6d'
)
  throw Error('Review changed 2CV5 source')
const chains = {}
for (const line of gunzipSync(input).toString().split('\n')) {
  if (!line.startsWith('ATOM  ')) continue
  const id = line[21],
    atom = line.slice(12, 16).trim()
  if (atom !== ('IJ'.includes(id) ? "C1'" : 'CA')) continue
  const p = [30, 38, 46].map((i) => Number(line.slice(i, i + 8)))
  ;(chains[id] ??= []).push(p)
}
if (chains.I.length !== 146 || chains.J.length !== 146 || Object.keys(chains).length !== 10)
  throw Error('Incomplete core')
const all = Object.values(chains).flat()
const center = [0, 1, 2].map((k) => all.reduce((s, p) => s + p[k], 0) / all.length)
for (const p of all) center.forEach((x, i) => (p[i] = +(p[i] - x).toFixed(2)))
fs.writeFileSync(process.argv[3], JSON.stringify(chains), { flag: 'wx' })
