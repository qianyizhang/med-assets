import type { ProbeStation, ProbeSweep, VolumetricPreset, VolumetricSettings } from '@med-assets/contracts';

export type Scan = Pick<VolumetricSettings, 'pose' | 'windowMm' | 'console'>;

// Both viewers sample the same acquisition. Framing choices such as a guide's
// close-up or the scanner's full sector are applied after selecting a station.
export function station(preset: VolumetricPreset, sweep: ProbeSweep, step: ProbeStation): Scan {
  const { windowMm, ...pose } = step;
  return { pose: { ...preset.pose, ...pose }, windowMm, console: sweep.console };
}
