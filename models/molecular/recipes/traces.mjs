// The ATOM layout below is specific to these pinned mmCIF exports. Preserve
// breaks in residue numbering and verify the columns before reading them.
import { readFileSync, writeFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { gunzipSync } from 'node:zlib'
import { createHash } from 'node:crypto'
import assert from 'node:assert/strict'
const checks = {
  '3J9M': '67b0d336a366625d5cccaaf05472671b2c6779784e62bdbd151a4e9ac978bba9',
  '3JBT': '1de465fa9c87c75987a50593b431436414875d9c37bbd950fc0088104f3eb575',
  '6ZPO': '43dfcc64dcdeeb82aede5356fd1cd0222f1090bf3b561bd1e2d5ee5db3b734e7',
  '6FKF': 'b089bf214306302121a58a1a47b77bb53d961eca613f1e6c62f2a8258ba25c7a',
  '5GUP': 'c7c27ceb8f94a1f408de7854174fd3901e97373f314aa93e4d2d13b95a020655',
  '1HRC': 'ed598e84371eef6fdec767396b53196e5b1505845b821f755bbb53a3c6f37ca9',
}
const [root, output, ...ids] = process.argv.slice(2)
for (const id of ids.length ? ids : Object.keys(checks)) {
  assert(Object.hasOwn(checks, id))
  const bytes = readFileSync(resolve(root, id + '.cif.gz'))
  assert.equal(createHash('sha256').update(bytes).digest('hex'), checks[id])
  const lines = gunzipSync(bytes).toString().split('\n')
  const columns = lines.filter((l) => l.startsWith('_atom_site.')).map((l) => l.trim().slice(11))
  assert.deepEqual(columns.slice(6, 13), [
    'label_asym_id',
    'label_entity_id',
    'label_seq_id',
    'pdbx_PDB_ins_code',
    'Cartn_x',
    'Cartn_y',
    'Cartn_z',
  ])
  const chains = new Map(),
    heme = []
  for (const l of lines) {
    if (!l.startsWith('ATOM ') && !l.startsWith('HETATM ')) continue
    const fields = l.trim().split(/\s+/)
    if (fields.at(-1) !== '1' || !['.', 'A'].includes(fields[4])) continue
    const point = fields.slice(10, 13).map((v) => Math.round(Number(v) * 10))
    assert(point.every(Number.isFinite))
    if (
      id === '1HRC' &&
      fields[5] === 'HEC' &&
      ['FE', 'CHA', 'CHB', 'CHC', 'CHD'].includes(fields[3])
    )
      heme.push([fields[3], ...point])
    const rna = id === '3J9M' && ['1', '2', '55'].includes(fields[7])
    if (rna ? fields[3] !== 'P' || fields[2] !== 'P' : fields[3] !== 'CA' || fields[2] !== 'C')
      continue
    const [chain, entity, seq] = fields.slice(6, 9)
    if (!chains.has(chain)) chains.set(chain, { entity: +entity, runs: [], last: -1 })
    const record = chains.get(chain)
    // Consecutive label IDs can straddle missing author residues (3J9M,
    // entity 85). Apply the protein display limit after quantization.
    const prev = record.runs.at(-1)?.at(-1)
    const gap = prev && !rna && Math.hypot(...point.map((v, i) => v - prev[i])) > 47
    if (+seq !== record.last + 1 || gap) record.runs.push([])
    record.runs.at(-1).push(point)
    record.last = +seq
  }
  const traces = [...chains.values()].map(({ entity, runs }) => [
    entity,
    runs.filter((r) => r.length > 1),
  ])
  if (id === '1HRC') assert.equal(heme.length, 5)
  if (id === '3JBT')
    assert.deepEqual(
      traces.map(([id]) => id),
      Array.from({ length: 14 }, (_, i) => 1 + (i % 2)),
    )
  if (id === '3J9M') {
    assert.equal(chains.size, 84)
    // All 414 displayed C-alpha positions survive. Never bridge the
    // 13 label-adjacent author gaps in GC, including 380 to 386.
    const [, protein] = traces.find(([entity]) => entity === 85)
    assert.equal(protein.length, 26)
    assert.equal(protein.flat().length, 414)
    for (const [entity, n] of [
      [1, 1472],
      [2, 56],
      [55, 923],
    ]) {
      const rna = [...chains.values()].find((c) => c.entity === entity)
      assert.equal(rna.runs.flat().length, n)
    }
  }
  assert(traces.length)
  writeFileSync(resolve(output, id + '.json'), JSON.stringify({ traces, heme }) + '\n', {
    flag: 'wx',
  })
  console.log(id, traces.length, 'chains')
}
