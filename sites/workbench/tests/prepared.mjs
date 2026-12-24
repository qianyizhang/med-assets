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
    assert.match(line, /^http:\/\/127\.0\.0\.1:\d+\/(#\/.*)?$/);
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
await serve('workbench', ['scanner','--no-open','--port','0'], async scanner => {
  const session = await (await fetch(scanner + 'api/session')).json();
  assert.equal(session.mode, 'standalone');
  assert.equal(session.writable, false);
  assert.equal((await fetch(scanner + 'api/qualification')).status, 404);
  assert.equal((await fetch(scanner + 'api/volumetric/candidate',{method:'POST'})).status, 403);
  await serve('workbench', ['guides','--port','0'], async guides => {
    const selected = await (await fetch(guides + 'api/session')).json();
    assert.equal(session.volumetric, selected.volumetric);
    for (const args of [['guides.mjs', guides], ['probe-sweep.mjs', scanner, '--cardiac']]) {
      execFileSync(process.execPath, [join(import.meta.dirname, args[0]), ...args.slice(1)],
        {stdio:'inherit',timeout:300000});
    }
  });
});
