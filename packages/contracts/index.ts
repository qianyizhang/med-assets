import {Ajv2020} from 'ajv/dist/2020.js';
import schema from './schemas/ultrasound-review-v1.json' with {type: 'json'};
import type {Contracts} from './types.ts';

export type * from './types.ts';

const validator = new Ajv2020({strictRequired: false});
validator.addSchema(schema);

export function parseContract<Name extends keyof Contracts>(name: Name, value: unknown): Contracts[Name] {
  const check = Object.hasOwn(schema.$defs, name) && validator.getSchema(schema.$id + '#/$defs/' + name);
  if (!check) throw new Error('Unknown contract ' + name);
  if (!check(value)) throw new Error(name + ' ' + validator.errorsText(check.errors));
  return value as Contracts[Name];
}
