import {Ajv2020} from 'ajv/dist/2020.js';
import schema from './schemas/ultrasound-review-v1.json' with {type: 'json'};
import sweeps from './schemas/workbench-sweeps-v1.json' with {type: 'json'};
import type {Contracts} from './types.ts';

export type * from './types.ts';

const validator = new Ajv2020({strictRequired: false});
const schemas = [schema, sweeps];
validator.addSchema(schemas);

export function parseContract<Name extends keyof Contracts>(name: Name, value: unknown): Contracts[Name] {
  const owner = schemas.find(candidate => Object.hasOwn(candidate.$defs, name));
  const check = owner && validator.getSchema(owner.$id + '#/$defs/' + name);
  if (!check) throw new Error('Unknown contract ' + name);
  if (!check(value)) throw new Error(name + ' ' + validator.errorsText(check.errors));
  return value as Contracts[Name];
}
