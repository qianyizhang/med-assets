// Hand the Gallery packer an already verified, unmodified static Guides release.
import {execFileSync} from 'node:child_process';
import {readFile, realpath} from 'node:fs/promises';
import {extname, basename, join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {sha256} from './gallery_payloads.mjs';
import {routeParts} from '../../../transport/tools/gallery_release_files.mjs';

const types = {'.bin':'application/octet-stream', '.js':'text/javascript', '.css':'text/css',
  '.html':'text/html', '.json':'application/json', '.png':'image/png', '.webp':'image/webp',
  '.jpeg':'image/jpeg', '.txt':'text/plain'};

export async function guidesPackage(root, expected) {
  if (!expected || !/^[0-9a-f]{64}$/u.test(expected) || await realpath(root) !== root)
    throw Error('Expected an absolute Guides directory and its reviewed release digest');
  const index = JSON.parse(await readFile(join(root,'release.json')));
  if (!index.candidate) throw Error('Private rehearsal cannot be mounted in Gallery');
  const verify = fileURLToPath(new URL('../../workbench/delivery/verify.mjs', import.meta.url));
  execFileSync(process.execPath, [verify, root, '--expect', expected], {stdio: 'inherit'});
  const inventory = await readFile(join(root, 'inventory.json'));
  if (sha256(inventory) !== expected) throw Error('Changed Guides inventory');
  const resources = [], files = new Map();
  for (const [path, digest] of Object.entries({...JSON.parse(inventory), 'inventory.json':expected})) {
    const url = '/guides/' + path;
    routeParts(url);
    const mediaType = types[extname(path)];
    if (!mediaType) throw Error('Unexpected Guides member ' + path);
    const raw = await readFile(join(root, path));
    if (sha256(raw) !== digest) throw Error('Changed Guides member ' + path);
    // A one-member pack has exactly the SDK file's digest. R2 serves that object directly.
    files.set(digest, raw);
    resources.push({url, name:basename(path), mediaType, bytes:raw.length, sha256:digest,
      packOwner:'independent', inline:true, immutable:path.startsWith('packs/') || path.startsWith('media/')});
  }
  return {resources, files, recovery:{inventorySha256:expected, files:resources.length}};
}
