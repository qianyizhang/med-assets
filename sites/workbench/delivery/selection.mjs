// Resolve comparison sources before binding sweeps mutates the authored steps.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {referenceId, regions} from '../guides/guides.js'
import selection from '../../../packages/ultrasound-runtime/regional/guided-studies.json' with {type:'json'}
import plan from '../../../docs/ultrasound/v1-reference-selection.json' with {type:'json'}

assert.deepEqual(plan.pins, selection)
assert.equal(createHash('sha256').update(JSON.stringify(regions)).digest('hex'), selection.guideCatalog)
const result = {}
for (const [key, region] of Object.entries(regions)) {
  for (const [g, guide] of region.guides.entries()) {
    for (const [s, step] of guide.steps.entries()) {
      const route = '#' + [key, g, guide.registered ? step.index : s].join('/')
      const row = plan.stops[route]
      if (!row) continue
      assert.equal(row.preset, step.id, route)
      assert.ok(referenceId(step), route)
      result[route] = referenceId(step)
    }
  }
}
assert.deepEqual(Object.keys(result).sort(), Object.keys(plan.stops).sort())
console.log(JSON.stringify(result))
