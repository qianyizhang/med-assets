import type { VolumetricPreset, VolumetricRegion, VolumetricSettings } from '@med-assets/contracts';
import { AcousticEngine, orient } from '../../../../packages/ultrasound-runtime/volumetric/index.js';
import type { ImageWindow, Lesion, Pose, Vec3 } from '../../../../packages/ultrasound-runtime/volumetric/index.js';
import { FidelityEngine } from '../../../../packages/ultrasound-runtime/volumetric/fidelity/engine.js';
import type { regionalAssets } from './volumetric-assets';

type Assets = Awaited<ReturnType<ReturnType<typeof regionalAssets>['load']>>;
type Settings = VolumetricSettings & Pick<VolumetricPreset, 'interruptedReceiver'>;
const off: Lesion = { type: 0, center: [0, 0, 0], size: [1, 1, 1] };
const vec = (v: number[]): Vec3 => [v[0]!, v[1]!, v[2]!];

export function toPose(pose: Settings['pose']): Pose {
  return { ...pose, contact: vec(pose.contact), width: vec(pose.width), beam: vec(pose.beam) };
}

export function installRegion(engine: AcousticEngine, id: string, assets: Assets) {
  const { body, skins, patches, details } = assets;
  if (engine instanceof FidelityEngine) engine.installDetails(id, body, skins, patches, details);
  else engine.install(id, body, null, skins, patches);
}

function lesionFor(region: VolumetricRegion, settings: Settings): Lesion {
  if (settings.patchId) {
    const patch = region.patches.find(row => row.id === settings.patchId);
    if (!patch) throw Error('Unknown regional patch: ' + settings.patchId);
    return { type: 5, patchId: patch.id, center: vec(patch.center ?? off.center), size: vec(patch.size ?? off.size) };
  }
  if (!settings.analytic) return off;
  const cyst = settings.analytic === 'cyst';
  const anchor = region.patches.find(row => row.id === (cyst ? 'breast-cyst' : 'calculus-decubitus'));
  return { type: cyst ? 6 : 4, center: vec(anchor?.center ?? region.cameraCenter),
    size: cyst ? [5, 4.5, 5.6] : [4, 4, 4] };
}

// A saved seating depth belongs only to the original contact and angle.
export function drawScan(
  engine: AcousticEngine, id: string, region: VolumetricRegion, settings: Settings,
  angles = { tilt: 0, rock: 0, rotate: 0 }, moved = false,
) {
  const pose = orient(toPose(settings.pose), angles);
  if (moved || angles.tilt || angles.rock || angles.rotate) delete pose.seatingMm;
  const lesion = lesionFor(region, settings);
  const w = settings.windowMm;
  const windowMm: ImageWindow = [w[0]!, w[1]!, w[2]!, w[3]!];
  if (engine instanceof FidelityEngine) engine.interruptedReceiver = !!settings.interruptedReceiver;
  engine.setSeed(settings.seed);
  const seated = engine.draw(id, pose, settings.console, lesion, { fine: region.fine, gland: region.gland, windowMm });
  return { pose, seated, lesion };
}
