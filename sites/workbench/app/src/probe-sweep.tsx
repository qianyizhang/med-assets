import { useEffect, useId, useState } from 'react';
import guided from './guided-studies.json';
import type { ProbeSweep as AssetSweep, VolumetricPreset, VolumetricSettings } from '@med-assets/contracts';
import cardiac from './cardiac.json';
import paths from './probe-paths.json';
import consolidated from './consolidated.json';

type Scan = Pick<VolumetricSettings, 'pose' | 'windowMm' | 'console'>;
type Step = Pick<Scan['pose'], 'contact' | 'width' | 'beam'> & Pick<Scan, 'windowMm'>;
type Sweep = {
  kind?: AssetSweep['kind'];
  target: number;
  console: Partial<Scan['console']>;
  steps: Step[];
  opening: string;
};
const pathsByView: Record<string, Omit<Sweep, 'opening'>> = paths.views;
const openings: Record<string, string> = consolidated.sweepOpenings;
type Landmarks = { label: string; materials: Record<string, number> };
const chest: Landmarks = {
  label: 'Arch channels and airway',
  materials: { 'cardiac-blood-space': 68, 'thorax-trachea': 77 },
};
const articulated: Landmarks = {
  label: 'Fetal heart and airway',
  materials: {
    'left-ventricle': 100,
    'right-ventricle': 101,
    'left-atrium': 102,
    'right-atrium': 103,
    'aortic-outflow': 73,
    'pulmonary-outflow': 74,
    'superior-vena-cava': 75,
    'ductus-arteriosus': 105,
    'left-pulmonary-branch': 106,
    'right-pulmonary-branch': 107,
    'moderator-band': 104,
    'ventricular-septum': 69,
    'thorax-trachea': 77,
  },
};
const returnStudy: Landmarks = {
  label: articulated.label,
  materials: {
    ...articulated.materials,
    'left-superior-pulmonary-vein': 108,
    'left-inferior-pulmonary-vein': 109,
    'right-superior-pulmonary-vein': 110,
    'right-inferior-pulmonary-vein': 111,
    'mitral-valve-closed': 70,
    'tricuspid-valve-closed': 71,
    'aortic-valve-open': 115,
    'pulmonary-valve-open': 116,
    'left-papillary-relief': 113,
    'right-papillary-relief': 114,
  },
};
export function isGuidedStudy(bundle: string | undefined) {
  return (
    bundle === guided.cardiac ||
    bundle === guided.combined ||
    bundle === consolidated.bundle ||
    bundle === cardiac.bundle ||
    bundle === cardiac.previousBundle
  );
}
const pelvis: Landmarks = {
  label: 'Bladder, vessels and ilia',
  materials: { 'wall-fetal-bladder': 90, 'wall-umbilical-arteries': 91, 'iliac-wings': 93 },
};

export function landmarkGroup(bundle: string | undefined, id: string) {
  if (!registeredPath(bundle, id)) return undefined;
  if (!id.endsWith('--3vt')) return pelvis;
  if (bundle === cardiac.previousBundle) return articulated;
  return bundle === cardiac.bundle || bundle === guided.cardiac ? returnStudy : chest;
}

export function registeredPath(
  bundle: string | undefined,
  id: string,
  asset?: AssetSweep,
): Sweep | undefined {
  if (asset) return { ...asset, opening: asset.kind === 'registered' ? (openings[id] ?? 'saved') : 'saved' };
  const path = pathsByView[id];
  const opening = openings[id];
  if (!isGuidedStudy(bundle) || !path || !opening) return;
  return { ...path, opening };
}

function station(preset: VolumetricPreset, path: Sweep, { windowMm, ...pose }: Step): Scan {
  return { pose: { ...preset.pose, ...pose }, windowMm, console: { ...preset.console, ...path.console } };
}

function fullSector(preset: VolumetricPreset, path: Sweep) {
  const step = path.steps[path.target];
  if (step) return station(preset, path, { ...step, windowMm: preset.windowMm });
}

export function sweepOpening(bundle: string | undefined, preset: VolumetricPreset, sweep?: AssetSweep) {
  const path = registeredPath(bundle, preset.id, sweep);
  if (path?.opening === 'full-sector') return fullSector(preset, path);
  if (path?.opening === 'guided' && path.steps[0]) return station(preset, path, path.steps[0]);
}

// Pose and settings remain owned by Scanner. A manual move or console change
// leaves this path, including while a timed traversal is in flight.
export function ProbeSweep({
  path,
  preset,
  settings,
  disabled,
  drawn,
  moved,
  apply,
}: {
  path: Sweep;
  preset: VolumetricPreset;
  settings: VolumetricSettings;
  disabled: boolean;
  drawn: boolean;
  moved: boolean;
  apply: (next: Scan) => void;
}) {
  const id = useId();
  const { steps, target } = path;
  const interpolated = path.opening === 'saved';
  const end = interpolated ? steps.length - 1 : target;
  const matches = (scan: Scan) =>
    !moved &&
    settings.pose.contact === scan.pose.contact &&
    settings.pose.beam === scan.pose.beam &&
    settings.pose.width === scan.pose.width &&
    settings.windowMm.join() === scan.windowMm.join() &&
    Object.entries(scan.console).every(
      ([k, v]) => k === 'mode' || settings.console[k as keyof Scan['console']] === v,
    );
  const overview = path.opening === 'full-sector' ? fullSector(preset, path) : undefined;
  const wide = !!overview && matches(overview);
  const saved = matches(preset);
  const at =
    wide || (saved && interpolated)
      ? target
      : steps.findIndex((step) => matches(station(preset, path, step)));
  const [playing, setPlaying] = useState(
    () => path.opening === 'guided' && at === 0 && !matchMedia('(prefers-reduced-motion: reduce)').matches,
  );
  const position = at === -1 ? (saved ? 'Saved preset' : 'Adjusted') : at + 1 + ' / ' + steps.length;

  function select(index: number, run = false) {
    const step = steps[index];
    if (!step) return;
    setPlaying(run && index < end);
    apply(station(preset, path, step));
  }

  useEffect(() => {
    // The first station is selected before the regional textures finish loading.
    if (!playing || (at === 0 && !drawn)) return;
    if (disabled || at < 0 || at >= end) {
      setPlaying(false);
      return;
    }
    if (!drawn) return;
    const timer = window.setTimeout(() => select(at + 1, true), 135);
    return () => window.clearTimeout(timer);
  });

  return (
    <fieldset className="study-strip probe-sweep" disabled={disabled}>
      <legend className="sr-only">Guided probe sweep</legend>
      <button
        type="button"
        aria-pressed={saved || (interpolated && at === target)}
        onClick={() => {
          setPlaying(false);
          apply({ pose: preset.pose, windowMm: preset.windowMm, console: preset.console });
        }}
      >
        Saved preset
      </button>
      {overview && (
        <button
          type="button"
          aria-pressed={wide}
          onClick={() => {
            setPlaying(false);
            apply(overview);
          }}
        >
          Full sector
        </button>
      )}
      {!interpolated && (
        <button type="button" aria-pressed={!wide && at === target} onClick={() => select(target)}>
          {overview ? 'Closer inspection' : 'Review plane'}
        </button>
      )}
      <button
        type="button"
        onClick={() => {
          if (playing) setPlaying(false);
          else select(at < 0 || at >= end || (interpolated && at === target) ? 0 : at, true);
        }}
      >
        {playing ? 'Pause sweep' : 'Play sweep'}
      </button>
      <label htmlFor={id}>Probe position</label>
      <input
        id={id}
        type="range"
        min={at < 0 ? 0 : 1}
        max={steps.length}
        step={1}
        value={at + 1}
        aria-valuetext={at === target ? position + (wide ? ' · Full sector' : ' · Review plane') : position}
        onChange={(event) => select(event.currentTarget.valueAsNumber - 1)}
      />
      <span className="sweep-position">{position}</span>
      <span>
        {interpolated
          ? (path.kind === 'fan' ? 'Interpolated fan' : 'Interpolated slide') +
            ' · saved plane ' +
            (target + 1)
          : preset.id.endsWith('--3vt')
            ? 'Trace from four chambers · orientation only'
            : 'Follow the paired profiles · no flow or count'}
      </span>
    </fieldset>
  );
}
