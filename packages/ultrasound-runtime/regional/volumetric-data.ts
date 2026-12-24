import type { VolumetricDocument, VolumetricManifest, PatientOrientation } from '@med-assets/contracts';
import legacyAxes from './regional-orientation.json';
import { fetchContract, reviewSession } from './runtime';

export const regionalURL = (path: string) =>
  '/volumetric/' + path.split('/').map(encodeURIComponent).join('/');

let bundle: ReturnType<typeof fetchRegionalManifest> | undefined;

// Issued v1 files remain byte-identical for qualification and capture replay.
// Only the legacy reader uses the historical authoring table.
export type MountedStudy = Omit<VolumetricManifest, 'schemaVersion'> & { schemaVersion: 1 | 2 };
function normalize(document?: VolumetricDocument): MountedStudy | undefined {
  if (!document) return;
  if (document.schemaVersion === 1) {
    const known: Record<string, PatientOrientation> = legacyAxes;
    return {
      ...document,
      regions: document.regions.map((region) => {
        const orientation = known[region.id];
        if (!orientation) throw Error('Unknown legacy orientation: ' + region.id);
        return { ...region, orientation, sweeps: [] };
      }),
    };
  }
  for (const region of document.regions) {
    const { up, front } = region.orientation;
    if (
      Math.abs(Math.hypot(...up) - 1) > 1e-5 ||
      Math.abs(Math.hypot(...front) - 1) > 1e-5 ||
      Math.abs(up.reduce((n, v, i) => n + v * front[i]!, 0)) > 1e-5
    )
      throw Error('Invalid patient axes');
    const ids = new Set(
      [...document.presets, ...(document.exploratory ?? [])]
        .filter((p) => p.regionId === region.id)
        .map((p) => p.id),
    );
    for (const sweep of region.sweeps) {
      if (!ids.delete(sweep.id) || !sweep.steps[sweep.target]) throw Error('Invalid probe sweep');
    }
    if (ids.size) throw Error('Incomplete probe sweeps');
  }
  return document;
}

function fetchRegionalManifest() {
  return fetchContract('VolumetricDocument', '/api/volumetric', undefined, true)
    .then(normalize)
    .catch((error: unknown) => {
      bundle = undefined;
      throw error;
    });
}

export function regionalManifest() {
  if (!reviewSession?.volumetric) return Promise.resolve(undefined);
  return (bundle ??= fetchRegionalManifest());
}

export function contactLimit(registration: Record<string, unknown>) {
  const { contactWithinTolerance, contactDeltaMm, contactToleranceMm } = registration;
  if (contactWithinTolerance !== false) return;
  if (typeof contactDeltaMm !== 'number' || typeof contactToleranceMm !== 'number') {
    return 'The preset contact could not be verified against the reviewed skin surface.';
  }
  return `Preset contact shifted ${Math.abs(contactDeltaMm).toFixed(1)} mm from the reviewed station (tolerance ${contactToleranceMm.toFixed(1)} mm).`;
}
