// Stage the exact browser-decoded meshes for independent saved-contact and cut replay.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, symlinkSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { gunzipSync } from 'node:zlib';
import { reconstructExterior } from '../../../../packages/ultrasound-runtime/exterior-binding.js';

const [player, fields, destination] = process.argv.slice(2).map(path => resolve(path));
const read = path => readFileSync(path);
const buffer = bytes => bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const bindings = JSON.parse(read(new URL('./bindings.json', import.meta.url)));
const tours = JSON.parse(read(join(player, 'abdomen-tours.js')).toString().trim()
  .slice('const abdomenTours = '.length, -1));
mkdirSync(destination);
mkdirSync(join(destination, 'geometry'));
for (const name of ['sweeps', 'abdomen-tours.js']) symlinkSync(join(player, name), join(destination, name));
for (const tour of tours.filter(tour => bindings[tour.id])) {
  for (const [slot, hash] of Object.entries(tour.meshSha256)) {
    const use = bindings[tour.id][slot];
    const base = read(join(player, 'geometry', (use?.base ?? hash) + '.mesh'));
    assert.equal(digest(base), use?.base ?? hash);
    let data = base;
    if (use?.field) {
      const compressed = read(join(fields, use.field + '.raw'));
      assert.equal(digest(compressed), use.field);
      data = Buffer.from(reconstructExterior(buffer(base), buffer(gunzipSync(compressed)), use));
    }
    assert.equal(digest(data), hash, tour.id + '/' + slot);
    writeFileSync(join(destination, 'geometry', hash + '.mesh'), data);
  }
}
