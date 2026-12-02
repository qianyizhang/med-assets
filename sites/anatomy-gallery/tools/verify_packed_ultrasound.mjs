// Run the maintained ultrasound browser checks directly against a pinned packed build.
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { resolve } from 'node:path';
import { createInterface } from 'node:readline';
import { fileURLToPath } from 'node:url';

const [project, digest, ...cases] = process.argv.slice(2);
if (!project || !/^[a-f0-9]{64}$/u.test(digest ?? '')) {
  throw Error('Usage: node verify_packed_ultrasound.mjs BUILT_APP MANIFEST_SHA256 [CASE...]');
}
const app = resolve(project);
const tool = name => fileURLToPath(new URL(name, import.meta.url));
const preview = spawn(process.execPath, [tool('./preview_gallery.mjs'), app, '0'], {
  env: { ...process.env, MODEL_SURVEY_MANIFEST_SHA256: digest },
  stdio: ['ignore', 'pipe', 'inherit'],
});
const output = createInterface({ input: preview.stdout });

try {
  const base = await new Promise((resolvePreview, reject) => {
    const timer = setTimeout(() => reject(Error('Packed Gallery preview startup timed out')), 15000);
    const failed = (code, signal) => reject(Error('Packed Gallery preview exited: ' + (signal ?? code)));
    preview.once('exit', failed);
    preview.once('error', reject);
    output.once('line', line => {
      const origin = /^Gallery preview: (http:\/\/127\.0\.0\.1:\d+)\/$/u.exec(line)?.[1];
      if (origin) resolvePreview(origin);
      else reject(Error('Unexpected Gallery preview startup: ' + line));
    });
    preview.once('close', () => clearTimeout(timer));
    output.once('line', () => clearTimeout(timer));
  });
  const requested = cases.length ? cases : ['ultrasound'];
  const verify = spawn(process.execPath,
    [tool('./verify_gallery.mjs'), ...requested.flatMap(name => ['--case', name])], {
      env: { ...process.env, MODEL_SURVEY_PREVIEW_URL: base, MODEL_SURVEY_APP_DIR: app },
      stdio: 'inherit',
    });
  const [code, signal] = await once(verify, 'exit');
  if (signal || code !== 0) throw Error('Gallery browser checks failed: ' + (signal ?? code));
} finally {
  output.close();
  preview.kill();
}
