// Read the actual scene models from a verified portable Gallery player.
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { runInThisContext } from 'node:vm';
import { CARDIAC_VIEWS, heartFrame } from '../../experiments/ultrasound-sweep/cardiac/heart-geometry.js';

const [player, catalog] = process.argv.slice(2);
const root = pathToFileURL(resolve(player, 'worked') + '/');
const read = (path) => readFileSync(new URL(path, root), 'utf8');
const json = (path) => JSON.parse(read(path));
const visits = JSON.parse(readFileSync(catalog, 'utf8')).visits;
const missing = new Set();
globalThis.fetch = async (path) => {
  const url = new URL(path, root);
  if (url.protocol !== 'file:' || !url.href.startsWith(root.href)) {
    throw Error('Survey media must be in the portable worked player: ' + url);
  }
  try {
    return new Response(readFileSync(url));
  } catch (error) {
    missing.add(url.href);
    throw error;
  }
};
const tours = runInThisContext(read('abdomen-tours.js') + '\nabdomenTours');
const modules = new Map();

function sceneParts(model) {
  const parts = new Map();
  function visit(node) {
    if (!node.visible) return;
    if (node.isMesh && node.geometry?.attributes?.position?.count && !node.material?.isMeshBasicMaterial) {
      const name = node.name || (node === model.skin ? 'Patient exterior' : '');
      if (!name) throw Error('An anatomical mesh has no inventory identity.');
      parts.set(name, (parts.get(name) ?? 0) + 1);
    }
    node.children.forEach(visit);
  }
  visit(model.anatomy);
  return Object.fromEntries(parts);
}

function tourChapters(route) {
  return [...read(route).matchAll(/<section class="chapter" id="([^"]+)"[^>]*>\s*<div>(?:<p class="phase-name">[^<]*<\/p>)?<h2(?: [^>]*)?>([^<]+)<\/h2><p>([^<]*)<\/p>/g)]
    .map(([, id, title, description]) => ({ id, title, description }));
}

async function workedVisit(visit) {
  const chapterCopy = tourChapters(visit.route);
  if (chapterCopy.length !== visit.chapters) throw Error('Unexpected chapter count: ' + visit.id);
  if (visit.route.startsWith('tours/aaa/')) {
    const scenes = json(visit.route.replace(/\.html$/, '.scene.json'));
    if (Object.keys(scenes).length !== chapterCopy.length) throw Error('Unexpected AAA scene count: ' + visit.id);
    return { ...visit, owner: 'aaa', chapters: chapterCopy.map(chapter => {
      const { config, hasColor, frames } = scenes[chapter.id];
      const parts = ['torso', ...config.parts.map(({id}) => id)];
      return { ...chapter, parts: Object.fromEntries(parts.map(id => [id, 1])),
        scanParts: (config.overlayParts ?? []).map(({id}) => id).filter(id => !parts.includes(id)),
        signals: [hasColor && 'Color Doppler', frames.some(frame => frame.calipers?.length) && 'Calipers'].filter(Boolean) };
    }) };
  }
  const html = read(visit.route.replace(/\.html$/, '-sweep.html'));
  const owner = html.match(/data-owner="([^"]+)"/)[1];
  const record = JSON.parse(html.match(/<script[^>]*id="record"[^>]*>([\s\S]*?)<\/script>/)[1]);
  if (!modules.has(owner)) {
    const base = new URL('cases/' + owner + '/', root);
    modules.set(owner, await Promise.all([import(new URL('playable.js', base)), import(new URL('playable-scene.js', base))]));
  }
  const [{ chapters }, { createCaseModel }] = modules.get(owner);
  const sections = chapters(record);
  if (sections.length !== chapterCopy.length) throw Error('Player and tour disagree: ' + visit.id);
  const model = await createCaseModel(record, sections[0]);
  const audited = [];
  try {
    for (const [index, chapter] of sections.entries()) {
      if (chapter.id !== chapterCopy[index].id) throw Error('Player chapter differs: ' + visit.id + '/' + chapter.id);
      if (owner === 'pregnancy' && chapter.kind !== sections[0].kind) throw Error('Pregnancy scene varies by chapter: ' + visit.id);
      model.update(chapter, chapter.evidenceFrame);
      const features = [chapter.mode, chapter.signal?.mode ?? chapter.signal, chapter.doppler, chapter.measure?.type].filter(Boolean).join(' ');
      const signals = [
        (chapter.color || chapter.colorIds?.length || /color/i.test(features)) && 'Color Doppler',
        (chapter.spectral || /spectral|doppler|\b[pc]w\b/i.test(features)) && 'Doppler trace',
        /m.?mode/i.test(features) && 'M-mode',
        (chapter.measure || chapter.caliper || chapter.marks?.length || chapter.mode === 'diameter') && 'Calipers',
      ].filter(Boolean);
      audited.push({ ...chapterCopy[index], parts: sceneParts(model), signals,
        scanParts: owner === 'pregnancy' ? chapter.labels ?? [] : [] });
    }
  } finally {
    model.dispose?.();
  }
  if (missing.size) throw Error('Incomplete portable player: ' + [...missing].join(', '));
  return { ...visit, owner, chapters: audited };
}

function cardiacParts() {
  const parts = new Map(['Chest exterior', 'Rib cage', 'Costal cartilage'].map(name => [name, 1]));
  for (const phase of [0, .25, .5, .75]) {
    const {chambers, vessels, details} = heartFrame(phase);
    for (const name of Object.keys(chambers)) {
      parts.set(name + ' wall', 1);
      parts.set(name + ' lumen', 1);
    }
    for (const [name, {wall, lumen}] of Object.entries(vessels)) {
      parts.set(name + ' wall', wall.length);
      parts.set(name + ' lumen', lumen.length);
    }
    const occurrence = new Map();
    for (const {name, material} of details) {
      const key = name + ' ' + material;
      occurrence.set(key, (occurrence.get(key) ?? 0) + 1);
    }
    for (const [key, count] of occurrence) parts.set(key, Math.max(parts.get(key) ?? 0, count));
  }
  return Object.fromEntries(parts);
}

const worked = [];
for (const visit of visits) worked.push(await workedVisit(visit));
const sweeps = tours.map(({id, sceneAssets, assetRoot, meshPaths, workedSceneMeshes}) =>
  ({id, sceneAssets, assetRoot, meshPaths, workedSceneMeshes}));
process.stdout.write(JSON.stringify({worked, sweeps, cardiacViews: CARDIAC_VIEWS, cardiacParts: cardiacParts()}));
