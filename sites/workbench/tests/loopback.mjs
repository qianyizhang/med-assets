// Exercise only local servers started by this test. Verify identical read-only study identities.
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {join, resolve} from 'node:path';
import {createInterface} from 'node:readline';

const site = resolve(import.meta.dirname, '..');
export async function serve(command, args, check) {
  const proc = spawn(join(site, command), args, {
    stdio: ['ignore', 'pipe', 'inherit'],
    env: {WORKBENCH_LOG_REQUESTS: 'errors', ...process.env},
  });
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
