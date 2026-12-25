import type {AnatomicalDetail, VolumetricRegion} from '@med-assets/contracts';
import {loadVolume, parsePackedMesh} from '../volumetric/index.js';
import type {ThreeModule, Volume} from '../volumetric/index.js';
import {decodeDetail, loadDetail} from '../volumetric/fidelity/engine.js';
import {regionalURL} from './volumetric-data';
import {releaseBuffers} from './upload';
import {packedReader} from './resources';

async function field(stem: string, signal: AbortSignal): Promise<Volume> {
  const read = packedReader();
  if (!read) return loadVolume(regionalURL(stem), signal);
  const path = 'volumetric/' + stem;
  const [json, data] = await Promise.all([read(path + '.json'), read(path + '.bin')]);
  signal.throwIfAborted();
  const meta = JSON.parse(new TextDecoder().decode(json)) as Volume['meta'];
  if (data.length !== 4 * meta.dims.reduce((a, b) => a * b, 1)) throw Error('Invalid volume size');
  return {meta, data};
}

export async function detailField(detail: AnatomicalDetail, url: string, signal = new AbortController().signal) {
  const read = packedReader();
  if (!read) return loadDetail(detail, url, signal);
  const bytes = await read(decodeURIComponent(url.slice(1)));
  signal.throwIfAborted();
  return decodeDetail(detail, bytes);
}

async function loadMesh(path: string, signal: AbortSignal) {
  const read = packedReader();
  if (read) {
    const data = await read('volumetric/' + path);
    signal.throwIfAborted();
    return parsePackedMesh(data);
  }
  const response = await fetch(regionalURL(path), {signal});
  if (!response.ok) throw new Error('Display mesh unavailable');
  return parsePackedMesh(await response.arrayBuffer());
}

// Keep only the resources of the current selection. Fields for other phases can
// be tens of MB each. A path is scoped to one immutable, mounted manifest.
function activeFiles<T,K = string>(load: (path: K, signal: AbortSignal) => Promise<T>) {
  const entries = new Map<K, {request: AbortController; data: Promise<T>}>();
  function select(paths: K[]) {
    const wanted = new Set(paths);
    for (const [key, entry] of entries) {
      if (!wanted.has(key)) {
        entries.delete(key);
        entry.request.abort();
      }
    }
    return Promise.all([...wanted].map(async path => {
      let entry = entries.get(path);
      if (!entry) {
        const request = new AbortController();
        const data = load(path, request.signal).catch((error: unknown) => {
          if (entries.get(path)?.request === request) entries.delete(path);
          request.abort();
          throw error;
        });
        entry = {request, data};
        entries.set(path, entry);
      }
      return [path, await entry.data] as const;
    }));
  }
  return select;
}

const viewerPath = '/viewer/vendor/build/three.module.js';
const localViewer = () => import(/* @vite-ignore */ viewerPath) as Promise<ThreeModule>;

export function regionalAssets(viewer = localViewer) {
  const volumes = activeFiles(field);
  const meshes = activeFiles(loadMesh);
  const detailFields = activeFiles(async (detail: AnatomicalDetail, signal) =>
    detailField(detail, regionalURL(detail.path), signal));
  return {
    clear() {
      void volumes([]);
      void meshes([]);
      void detailFields([]);
    },
    // Guides exclusively owns this upload. Evict the field promises before
    // releasing their backing stores, so a later mount always gets fresh bytes.
    releaseUploaded({body, patches, details}: {
      body: Volume; patches: Record<string, Volume>; details: readonly {data: Uint8Array}[]
    }) {
      void volumes([]);
      void detailFields([]);
      releaseBuffers([body, ...Object.values(patches), ...details]);
    },
    async load(region: VolumetricRegion, variantId?: string) {
      const variant = region.variants.find(item => item.id === variantId);
      if (variantId && !variant) throw new Error('Regional variant unavailable');
      const displays = variant?.displayMeshes ?? region.displayMeshes;
      const skinPaths = variant?.skinMeshes ?? region.skinMeshes;
      const stem = variant?.volumeStem ?? region.volumeStem;
      const details = variant ? [] : region.details ?? [];
      const [three, fields, parts, detail] = await Promise.all([
        viewer(),
        volumes([stem, ...region.patches.map(patch => patch.stem)]),
        meshes([...displays.map(item => item.path), ...skinPaths]),
        detailFields(details),
      ]);
      const byStem = new Map(fields);
      const byPath = new Map(parts);
      const body = byStem.get(stem)!;
      const patches = Object.fromEntries(region.patches.map(patch => [patch.id, byStem.get(patch.stem)!]));
      return {
        three, body,
        patches, details: detail.map(([,field])=>field),
        skins: skinPaths.map(path => byPath.get(path)!),
        displays: displays.map(mesh => ({...mesh, ...byPath.get(mesh.path)!})),
      };
    },
  };
}
