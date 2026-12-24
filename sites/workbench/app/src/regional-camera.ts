import type { PatientOrientation, VolumetricRegion } from '@med-assets/contracts';
import type { AnatomyScene, Vec3 } from '../../../../packages/ultrasound-runtime/volumetric/index.js';

// Framing is a viewer choice. All angles are relative to the asset's anatomical axes.
type Frame = [center: number[], distance: number, azimuth: number, elevation: number];
const framing: Record<string, Frame> = {
  'pregnancy-mid': [[5, 57, 100], 425, -0.58, 0.34],
  'abdomen-s1233': [[220, 224, 272], 790, 0.29, 0.23],
  'breast-left-hra': [[-94, 18, 441], 530, -0.44, 0.14],
  'carotid-neck': [[33, 12, 1483], 342, 0.5, 0.15],
  'thyroid-neck': [[210, 218, 578], 295, 0.36, 0.13],
  'pregnancy-late': [[0, 44, 67], 790, 0.28, 0.16],
  'echo-thorax': [[-34, 131, 13], 710, 0.075, 0.1],
};
export function overview(region: VolumetricRegion): Frame {
  const saved = framing[region.id];
  if (saved) return saved;
  const extents = region.dims.map((n, i) => (n - 1) * region.spacing[i]!);
  const center = region.origin.map((x, i) => x + extents[i]! / 2);
  return [center, Math.max(...extents) * 1.86, 0.28, 0.16];
}

export function patientView(axes: PatientOrientation, azimuth: number, elevation: number) {
  const [x, y, z] = axes.up as Vec3,
    [a, b, c] = axes.front as Vec3;
  const lateral = [b * z - c * y, c * x - a * z, a * y - b * x];
  const [i, j, k] = axes.front.map(
    (v, n) =>
      Math.cos(elevation) * (v * Math.cos(azimuth) + lateral[n]! * Math.sin(azimuth)) +
      axes.up[n]! * Math.sin(elevation),
  ) as Vec3;
  return { yaw: Math.atan2(i, j), pitch: Math.atan2(k, Math.hypot(i, j)), up: axes.up };
}

// Adapt the pinned renderer's world-space camera without rotating the probe,
// volume or raycaster. Orbit deltas remain in the patient's frame.
export function alignScene(scene: AnatomyScene, region: VolumetricRegion) {
  const [, , azimuth, elevation] = overview(region);
  scene.yaw = azimuth;
  scene.pitch = elevation;
  scene.camera.up.fromArray(region.orientation.up);
  const render = scene.draw.bind(scene);
  scene.draw = () => {
    const { yaw, pitch } = scene;
    const view = patientView(region.orientation, yaw, pitch);
    scene.yaw = view.yaw;
    scene.pitch = view.pitch;
    try {
      render();
    } finally {
      scene.yaw = yaw;
      scene.pitch = pitch;
    }
  };
  scene.draw();
}
