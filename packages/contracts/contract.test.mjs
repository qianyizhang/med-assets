import {test} from 'node:test';
import assert from 'node:assert/strict';
import fixtures from './fixtures.json' with {type: 'json'};
import {parseContract} from './index.ts';
import {Ajv2020} from 'ajv/dist/2020.js';
import runtime from './schemas/ultrasound-review-v1.json' with {type:'json'};
import benchmark from './schemas/protocol-benchmark-v1.json' with {type:'json'};

// Register private benchmark definitions only in this development test.
const local = new Ajv2020({strictRequired:false}).addSchema([runtime, benchmark]);

for (const [index, fixture] of fixtures.entries()) {
  test(`${fixture.contract} shared fixture ${index + 1}`, () => {
    if (Object.hasOwn(benchmark.$defs, fixture.contract)) {
      const check = local.getSchema(benchmark.$id + '#/$defs/' + fixture.contract);
      assert.equal(check(fixture.value), fixture.valid, local.errorsText(check.errors));
      assert.throws(() => parseContract(fixture.contract, fixture.value), /Unknown contract/);
      return;
    }
    if (fixture.valid) assert.equal(parseContract(fixture.contract, fixture.value), fixture.value);
    else assert.throws(() => parseContract(fixture.contract, fixture.value));
  });
}
