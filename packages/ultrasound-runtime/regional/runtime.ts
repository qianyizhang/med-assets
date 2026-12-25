import {resource} from './resources';
import {parseContract} from '@med-assets/contracts';
import type {Contracts, WorkbenchSession} from '@med-assets/contracts';

export let reviewSession: WorkbenchSession | undefined;

export async function loadSession() {
  const session = await fetchContract('WorkbenchSession', '/api/session');
  if (session.mode !== 'standalone' || session.writable || !session.volumetric) throw Error('Expected a read-only study');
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
  const response = await resource(path, signal);
  if (optional && response.status === 404) return;
  if (!response.ok) throw new Error(path + ' unavailable');
  return parseContract(name, await response.json());
}
