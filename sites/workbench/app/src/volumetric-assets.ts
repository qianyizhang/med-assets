import type {AnatomicalDetail, VolumetricRegion} from '@med-assets/contracts';
import {loadVolume, parsePackedMesh} from '../../../../packages/ultrasound-runtime/volumetric/index.js';
import type {ThreeModule} from '../../../../packages/ultrasound-runtime/volumetric/index.js';
import {loadDetail} from '../../../../packages/ultrasound-runtime/volumetric/fidelity/engine.js';
import {regionalURL} from './volumetric-data';

const THREE = '/viewer/vendor/build/three.module.js';

async function loadMesh(path: string, signal: AbortSignal) {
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

export function regionalAssets() {
  const volumes = activeFiles((stem, signal) => loadVolume(regionalURL(stem), signal));
  const meshes = activeFiles(loadMesh);
  const detailFields = activeFiles(async (detail: AnatomicalDetail, signal) =>
    loadDetail(detail, regionalURL(detail.path), signal));
  return {
    clear() {
      void volumes([]);
      void meshes([]);
      void detailFields([]);
    },
    async load(region: VolumetricRegion, variantId?: string) {
      const variant = region.variants.find(item => item.id === variantId);
      if (variantId && !variant) throw new Error('Regional variant unavailable');
      const displays = variant?.displayMeshes ?? region.displayMeshes;
      const skinPaths = variant?.skinMeshes ?? region.skinMeshes;
      const stem = variant?.volumeStem ?? region.volumeStem;
      const details = variant ? [] : region.details ?? [];
      const [three, fields, parts, detail] = await Promise.all([
        import(/* @vite-ignore */ THREE) as Promise<ThreeModule>,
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
