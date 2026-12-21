import {test} from 'node:test';
import assert from 'node:assert/strict';
import fixtures from './fixtures.json' with {type: 'json'};
import {parseContract} from './index.ts';

for (const [index, fixture] of fixtures.entries()) {
  test(`${fixture.contract} shared fixture ${index + 1}`, () => {
    if (fixture.valid) assert.equal(parseContract(fixture.contract, fixture.value), fixture.value);
    else assert.throws(() => parseContract(fixture.contract, fixture.value));
  });
}
