import {fetchContract, reviewSession} from './runtime';

export const regionalURL = (path: string) => '/volumetric/' + path.split('/').map(encodeURIComponent).join('/');

let bundle: ReturnType<typeof fetchRegionalManifest> | undefined;

function fetchRegionalManifest() {
  return fetchContract('VolumetricManifest', '/api/volumetric', undefined, true)
    .catch((error: unknown) => {
      bundle = undefined;
      throw error;
    });
}

export function regionalManifest() {
  if (!reviewSession?.volumetric) return Promise.resolve(undefined);
  return bundle ??= fetchRegionalManifest();
}

export function contactLimit(registration: Record<string, unknown>) {
  const {contactWithinTolerance, contactDeltaMm, contactToleranceMm} = registration;
  if (contactWithinTolerance !== false) return;
  if (typeof contactDeltaMm !== 'number' || typeof contactToleranceMm !== 'number') {
    return 'The preset contact could not be verified against the reviewed skin surface.';
  }
  return `Preset contact shifted ${Math.abs(contactDeltaMm).toFixed(1)} mm from the reviewed station (tolerance ${contactToleranceMm.toFixed(1)} mm).`;
}
