import type {AnatomicalDetail} from '@med-assets/contracts';
import {AcousticEngine, type SkinMesh, type Volume} from '../index.js';

interface DetailField {meta: AnatomicalDetail; data: Uint8Array}
export function decodeDetail(detail: AnatomicalDetail, compressed: Uint8Array): Promise<DetailField>;
export function loadDetail(detail: AnatomicalDetail, url: string, signal: AbortSignal): Promise<DetailField>;
export class FidelityEngine extends AcousticEngine {
  interruptedReceiver: boolean;
  installDetails(id: string, base: Volume, skins: SkinMesh[], pathology: Record<string, Volume>, details: DetailField[]): void;
}
