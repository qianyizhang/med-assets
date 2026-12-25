import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {join} from 'node:path';
import {serve} from './loopback.mjs';

await serve('workbench', ['guides','--port','0'], async guides => {
  const session = await (await fetch(guides + 'api/session')).json();
  assert.equal(session.mode, 'standalone');
  assert.equal(session.writable, false);
  assert.equal((await fetch(guides + 'api/qualification')).status, 404);
  assert.equal((await fetch(guides + 'api/volumetric/candidate',{method:'POST'})).status, 403);
  for (const [script, url] of [['probe-sweep.mjs', guides + 'scanner/'], ['guides.mjs', guides]]) {
    execFileSync(process.execPath,[join(import.meta.dirname,script),url],{stdio:'inherit',timeout:300000});
  }
});
if (process.argv[2]) {
  await serve('workbench', ['scanner','--no-open','--study',process.argv[2]], async scanner => {
    for (const path of ['/', '/api/references', '/api/filling']) {
      assert.equal((await fetch(new URL(path, scanner))).status,404);
    }
    execFileSync(process.execPath,[join(import.meta.dirname,'probe-sweep.mjs'),scanner,'--sealed'],
      {stdio:'inherit',timeout:300000});
  });
}
