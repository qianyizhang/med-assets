// Exercise only local servers started by this test. Verify identical read-only study identities.
import assert from 'node:assert/strict';
import {execFileSync, spawn} from 'node:child_process';
import {once} from 'node:events';
import {join, resolve} from 'node:path';
import {createInterface} from 'node:readline';

const site = resolve(import.meta.dirname, '..');
async function serve(command, args, check) {
  const proc = spawn(join(site, command), args, {stdio: ['ignore', 'pipe', 'inherit']});
  const lines = createInterface({input: proc.stdout});
  try {
    const [line] = await Promise.race([
      once(lines, 'line', {signal: AbortSignal.timeout(90000)}),
      once(proc, 'exit').then(() => { throw Error(command + ' exited during startup'); }),
    ]);
    assert.match(line, /^http:\/\/127\.0\.0\.1:\d+\/(scanner\/)?(#\/.*)?$/);
    return await check(line.split('#')[0]);
  } finally {
    lines.close();
    if (proc.pid && proc.exitCode === null && !proc.signalCode) {
      const done = once(proc, 'close');
      proc.kill();
      await done;
    }
  }
}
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
