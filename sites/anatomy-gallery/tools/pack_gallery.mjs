// Seal the verified route declarations before the framework builds the client.
import { createHash } from 'node:crypto';
import { isDeepStrictEqual } from 'node:util';
import { mkdir, mkdtemp, open, readFile, realpath, rename, rm, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { assetRoute, assetsByRoute, HASH } from '../app/src/content/shared/asset-index.mjs';
import { packKey } from '../app/src/content/shared/packed-release.mjs';
import { createPayloadReader, sha256 } from './gallery_payloads.mjs';
import { buildWorkedDelivery } from './worked_delivery.mjs';
import { checkManifest, clonePack, verifyPack, routeParts, readJson } from '../../../transport/tools/gallery_release_files.mjs';

export const PACK_LIMIT = 32 * 1024 * 1024;
const LARGE_MEMBER = 8 * 1024 * 1024;
const PLAYER = '/ultrasound-player/';
const compare = (left, right) => left < right ? -1 : left > right ? 1 : 0;
const total = entries => entries.reduce((sum, entry) => sum + entry.bytes, 0);
const ordered = map => Object.fromEntries([...map].sort(([left], [right]) => compare(left, right)));

function independentlyVersioned(claim) {
  return claim.packOwner === 'independent' || claim.mediaType.startsWith('model/')
    || (claim.path?.startsWith('models/') && claim.name.endsWith('.mesh'));
}

function classify(url, claim, independent) {
  if (claim.indexed || claim.bytes > PACK_LIMIT || independent.has(claim.sha256)) {
    return { owner: 'member/' + claim.sha256 };
  }
  if (claim.packOwner) return { owner: claim.packOwner };
  const relative = url.slice(PLAYER.length);
  if (url.startsWith(PLAYER)) {
    const standalone = /^(?:(sweeps\/[^/]+)\/)?media\/[^/]+-(\d+)\.webp$/u.exec(relative);
    const worked = /^worked\/(.+)\/([^/]+?)[-_](\d+)\.webp$/u.exec(relative);
    if (standalone) return { owner: 'frames/' + (standalone[1] ?? 'fixed'), frame: Number(standalone[2]) };
    if (worked) return { owner: 'frames/worked/' + worked[1], frame: Number(worked[3]) };
    if (claim.bytes >= LARGE_MEMBER) return { owner: 'member/' + claim.sha256 };
    if (relative.startsWith('worked/')) return { owner: 'player/' + relative.split('/').slice(0, 3).join('/') };
    if (relative.startsWith('sweeps/')) return { owner: 'player/' + relative.split('/').slice(0, 2).join('/') };
    return { owner: 'player/runtime' };
  }
  if (claim.bytes >= LARGE_MEMBER) return { owner: 'member/' + claim.sha256 };
  const source = claim.path ?? claim.paths?.[0] ?? url.slice(1);
  return { owner: source.split('/').slice(0, 2).join('/') };
}

function splitFrames(entries, start, width) {
  if (total(entries) <= PACK_LIMIT) return entries.length ? [entries] : [];
  if (width === 1) return splitFiles(entries);
  const half = width / 2;
  return [
    ...splitFrames(entries.filter(entry => entry.frame < start + half), start, half),
    ...splitFrames(entries.filter(entry => entry.frame >= start + half), start + half, half),
  ];
}

function splitFiles(entries) {
  const groups = [];
  let group = [], bytes = 0;
  for (const entry of entries) {
    if (group.length && bytes + entry.bytes > PACK_LIMIT) {
      groups.push(group);
      group = [];
      bytes = 0;
    }
    group.push(entry);
    bytes += entry.bytes;
  }
  if (group.length) groups.push(group);
  return groups;
}

function groupsFor(entries) {
  if (total(entries) <= PACK_LIMIT || entries.length === 1) return [entries];
  if (entries[0].frame === undefined) return splitFiles(entries);
  // Fixed 32-frame windows keep a change or overflow inside its own window.
  const windows = Map.groupBy(entries, entry => Math.floor(entry.frame / 32) * 32);
  return [...windows].flatMap(([start, members]) => splitFrames(members, start, 32));
}

function routeMetadata(claim) {
  const { sha256, bytes, mediaType, name, immutable, inline, sandbox, indexed, localOnly } = claim;
  return { sha256, bytes, mediaType, name, immutable, inline, sandbox, indexed, localOnly };
}

function packLayout(group) {
  let bytes = 0;
  const slices = group.map(entry => {
    const slice = [entry.sha256, { offset: bytes, bytes: entry.bytes }];
    bytes += entry.bytes;
    return slice;
  });
  const key = sha256(JSON.stringify(slices));
  return { key, bytes, slices };
}

async function cachedPack(cache, { key, bytes, slices }) {
  if (!cache) return;
  try {
    const digest = (await readFile(join(cache, key + '.sha256'), 'utf8')).trim();
    if (!HASH.test(digest)) return;
    const file = join(cache, digest + '.pack');
    await verifyPack(file, digest, { bytes }, slices);
    return { digest, file };
  } catch (error) {
    if (error.code === 'EACCES' || error.code === 'EPERM') throw error;
    // A missing or damaged cache entry is rebuilt from the pinned inputs.
  }
}

async function rememberPack(cache, key, digest, file) {
  const scratch = await mkdtemp(join(cache, '.cache-'));
  try {
    const payload = join(scratch, 'payload');
    const reference = join(scratch, 'digest');
    await clonePack(file, payload);
    await writeFile(reference, digest + '\n', { flag: 'wx' });
    // Install the payload first. Concurrent writers of the same key verified the same bytes.
    await rename(payload, join(cache, digest + '.pack'));
    await rename(reference, join(cache, key + '.sha256'));
  } finally {
    await rm(scratch, { recursive: true, force: true });
  }
}

export async function sealRelease(directory, { publicIndex, release, playerFiles, recovery, cache }, readPayload) {
  const routes = new Map(), inputs = new Map(), optional = new Set();
  const independent = new Set([...publicIndex.assets, ...release.resources, ...Object.values(playerFiles)]
    .filter(independentlyVersioned).map(claim => claim.sha256));
  function add(url, claim, source) {
    routeParts(url);
    if (url === '/assets/index.json' || url === '/api/gallery/v1/studies' || url === '/rubric') {
      throw Error('Resource conflicts with a reserved route: ' + url);
    }
    if (!HASH.test(claim.sha256) || !Number.isSafeInteger(claim.bytes) || claim.bytes < 1) {
      throw Error('Invalid Gallery member identity: ' + url);
    }
    const previous = routes.get(url);
    if (previous && JSON.stringify(previous) !== JSON.stringify(routeMetadata(claim))) {
      throw Error('Conflicting Gallery routes: ' + url);
    }
    routes.set(url, routeMetadata(claim));
    if (claim.localOnly) {
      optional.add(claim.sha256);
      return;
    }
    let entry = inputs.get(claim.sha256);
    if (!entry) {
      entry = { ...classify(url, claim, independent), url, sha256: claim.sha256, bytes: claim.bytes, sources: [] };
      inputs.set(claim.sha256, entry);
    }
    if (entry.bytes !== claim.bytes) throw Error('Conflicting member sizes: ' + claim.sha256);
    entry.sources.push({ claim, source, url });
  }
  // Indexed (write-admitted) bytes win, then standalone owners before worked aliases.
  for (const [url, claim] of [...assetsByRoute(publicIndex)].sort(([a], [b]) => compare(a, b))) {
    add(url, { ...claim, indexed: true }, 'repo');
  }
  for (const [url, file] of Object.entries(playerFiles).sort(([a], [b]) =>
    Number(a.startsWith(PLAYER + 'worked/')) - Number(b.startsWith(PLAYER + 'worked/')) || compare(a, b))) {
    if (!url.startsWith(PLAYER) || url.endsWith('/')) throw Error('Invalid player file route: ' + url);
    add(url, file, 'player');
    if (url.endsWith('/index.html')) {
      const alias = url.slice(0, -'index.html'.length);
      if (routes.has(alias)) throw Error('Conflicting player alias: ' + alias);
      routes.set(alias, routeMetadata(file));
    }
  }
  for (const claim of [...release.resources].sort((a, b) => compare(a.url, b.url))) add(claim.url, claim, 'repo');
  for (const digest of optional) {
    if (inputs.has(digest)) throw Error('Conflicting public and local-only members: ' + digest);
  }

  const packs = new Map(), members = new Map();
  const groups = Map.groupBy(inputs.values(), entry => entry.owner);
  // Resolve every pin before sealing. Aggregate missing sources so they can be restored in one pass.
  const unresolved = [];
  await mkdir(join(directory, 'packs/assets/sha256'), { recursive: true });
  if (cache) {
    await mkdir(cache, { recursive: true });
    if (await realpath(cache) !== cache) throw Error('Linked Gallery pack cache: ' + cache);
  }
  for (const [, entries] of [...groups].sort(([a], [b]) => compare(a, b))) {
    entries.sort((a, b) => (a.frame ?? 0) - (b.frame ?? 0) || compare(a.url, b.url));
    for (const group of groupsFor(entries)) {
      const temporary = join(directory, '.pack-building');
      const layout = packLayout(group);
      const saved = await cachedPack(cache, layout);
      const hash = createHash('sha256');
      let missing = false;
      try {
        const handle = saved ? null : await open(temporary, 'wx');
        try {
          for (const entry of group) {
            const raw = await readPayload(entry);
            if (!raw) {
              unresolved.push(entry.sources.map(({ claim }) => claim.path ?? claim.name).join(' | ')
                + ' (' + entry.sha256 + ', ' + entry.bytes + ' bytes)');
              missing = true;
              continue;
            }
            if (raw.length !== entry.bytes || sha256(raw) !== entry.sha256) {
              throw Error('Gallery member byte identity differs: ' + entry.url);
            }
            if (handle) {
              await handle.writeFile(raw);
              hash.update(raw);
            }
          }
        } finally {
          await handle?.close();
        }
        if (missing) continue;
        const pack = saved?.digest ?? hash.digest('hex');
        if (saved) await clonePack(saved.file, temporary);
        const identity = { bytes: layout.bytes };
        await verifyPack(temporary, pack, identity, layout.slices);
        const file = join(directory, 'packs', packKey(pack));
        await rename(temporary, file);
        if (cache && !saved) await rememberPack(cache, layout.key, pack, file);
        packs.set(pack, identity);
        for (const [digest, member] of layout.slices) members.set(digest, { pack, ...member });
      } finally {
        await rm(temporary, { force: true });
      }
    }
  }
  if (unresolved.length) throw Error('Unresolved public Gallery members:\n' + unresolved.join('\n'));
  const manifest = { version: 1, recovery, studies: release.studies, publicIndex,
    routes: ordered(routes), members: ordered(members), packs: ordered(packs), changelog: release.changelog };
  checkManifest(manifest);
  return manifest;
}

async function installManifest(project, manifest) {
  const raw = JSON.stringify(manifest) + '\n';
  await writeFile(join(project, 'release/manifest.json'), raw);
  const { publicIndex, recovery, ...delivery } = manifest;
  await writeFile(join(project, 'src/content/assets/packed-release.json'), JSON.stringify(delivery) + '\n');
}

async function readWorkedCatalogFile(packageRoot, name, identity) {
  const raw = await readFile(join(packageRoot, name));
  if (raw.length !== identity.bytes || sha256(raw) !== identity.sha256) {
    throw Error('Worked-exam ownership catalog differs from its receipt: ' + name);
  }
  return JSON.parse(raw);
}

async function bindWorkedModelOwnership(repo, playerFiles) {
  const packageRoot = join(repo, 'experiments/ultrasound-sweep/gallery-worked');
  const receipt = await readJson(join(packageRoot, 'receipt.json'));
  const catalog = await readWorkedCatalogFile(packageRoot, 'catalog.json', receipt.catalog);
  const objects = new Map(Object.entries(catalog.objects ?? {}));
  for (const [name, identity] of Object.entries(catalog.catalogShards?.objects ?? {})) {
    if (!/^catalog-objects-[0-9]+\.json$/u.test(name)) throw Error('Invalid Worked catalog shard: ' + name);
    const entries = await readWorkedCatalogFile(packageRoot, name, identity);
    for (const [digest, claim] of Object.entries(entries)) {
      if (objects.has(digest)) throw Error('Duplicate Worked catalog object: ' + digest);
      objects.set(digest, claim);
    }
  }
  for (const file of Object.values(playerFiles)) {
    if (objects.get(file.sha256)?.native) file.packOwner = 'independent';
  }
  return catalog.visits;
}

async function build(project, player, site, cache) {
  const repo = await realpath(resolve(site, '../..'));
  const assets = join(project, 'src/content/assets');
  const release = await readJson(join(assets, 'gallery-release.json'));
  const publicIndex = await readJson(join(assets, 'delivery-index.json'));
  const playerFiles = player ? await readJson(join(assets, 'ultrasound-player.json')) : {};
  async function readPlayer(url) {
    const file = join(player, ...routeParts(url).slice(1));
    if (file !== await realpath(file)) throw Error('Unsafe staged player path: ' + url);
    return readFile(file);
  }
  let delivery;
  if (player) {
    const visits = await bindWorkedModelOwnership(repo, playerFiles);
    delivery = await buildWorkedDelivery(visits, playerFiles, readPlayer);
    const lock = await readJson(join(site, 'worked-delivery.lock.json'));
    if (!isDeepStrictEqual(lock, delivery.pins)) {
      throw Error('Review changed Worked delivery before sealing:\n' + JSON.stringify(delivery.pins, null, 2));
    }
    Object.assign(playerFiles, delivery.claims);
  }
  const bindings = await readJson(join(project, 'src/content/gallery/teaching-inputs/assetkit-exports.json'));
  const read = await createPayloadReader(repo, release.previewSnapshotSha256, bindings.checkoutPaths);
  const recovery = {
    framework: await readJson(join(site, 'framework.lock.json')),
    sourceSeedSha256: release.previewSnapshotSha256,
    snapshotSha256: sha256(await readFile(join(project, 'src/data.json'))),
  };
  const manifest = await sealRelease(join(project, 'release'), { publicIndex, release, playerFiles, recovery, cache }, async entry => {
    const claims = [];
    for (const { claim, source, url } of entry.sources) {
      if (source === 'repo') claims.push(claim);
      else return delivery.bodies.get(url) ?? readPlayer(url);
    }
    return read(claims, { allowLfs: true });
  });
  await installManifest(project, manifest);
  if (player) await rm(join(assets, 'ultrasound-player.json'));
}

async function finish(project) {
  const manifest = await readJson(join(project, 'release/manifest.json'));
  const html = await readFile(join(project, 'dist/index.html'));
  const digest = sha256(html);
  const bytes = html.length;
  // Sites owns the deployed HTML. Keep a copy under its content hash for offline recovery.
  manifest.recovery.html = { sha256: digest, bytes };
  manifest.packs[digest] = { bytes };
  const pack = join(project, 'release/packs', packKey(digest));
  await writeFile(pack, html);
  await verifyPack(pack, digest, { bytes });
  checkManifest(manifest);
  await installManifest(project, manifest);
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  const [project, player, cache] = process.argv.slice(2);
  if (player === '--finish') await finish(resolve(project));
  else await build(resolve(project), player && resolve(player), fileURLToPath(new URL('../', import.meta.url)),
    cache && resolve(cache));
}
