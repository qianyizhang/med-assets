import {parseContract} from '@med-assets/contracts';
import type {Contracts, WorkbenchSession} from '@med-assets/contracts';

export let reviewSession: WorkbenchSession | undefined;

export async function loadSession(expected: WorkbenchSession['mode'] = 'qualification') {
  const session = await fetchContract('WorkbenchSession', '/api/session');
  if (session.mode !== expected || (expected === 'standalone' && session.writable)) throw Error('Unexpected player session');
  if (session.writable && (!session.volumetric || session.player !== import.meta.env.VITE_VOLUMETRIC_RENDERER)) {
    throw Error('Expected a preview of the installed renderer');
  }
  reviewSession = session;
  return reviewSession;
}

export async function fetchContract<Name extends keyof Contracts>(
  name: Name, path: string, signal?: AbortSignal,
): Promise<Contracts[Name]>;
export async function fetchContract<Name extends keyof Contracts>(
  name: Name, path: string, signal: AbortSignal | undefined, optional: true,
): Promise<Contracts[Name] | undefined>;
export async function fetchContract<Name extends keyof Contracts>(
  name: Name, path: string, signal?: AbortSignal, optional = false,
) {
  const response = await fetch(path, {signal});
  if (optional && response.status === 404) return;
  if (!response.ok) throw new Error(path + ' unavailable');
  return parseContract(name, await response.json());
}
