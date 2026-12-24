import guided from '../../../../packages/ultrasound-runtime/regional/guided-studies.json';
import type { ProbeSweep as AssetSweep, VolumetricPreset, VolumetricSettings } from '@med-assets/contracts';
import { station, type Scan } from '../../../../packages/ultrasound-runtime/regional/regional-sweep';
import consolidated from '../../../../packages/ultrasound-runtime/regional/consolidated.json';

export type ScannerSweep = AssetSweep & { opening: string };
const openings: Record<string, string> = consolidated.sweepOpenings;
type Landmarks = { label: string; materials: Record<string, number> };
const returnStudy: Landmarks = {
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
  return bundle === guided.cardiac;
}
const pelvis: Landmarks = {
  label: 'Bladder, vessels and ilia',
  materials: { 'wall-fetal-bladder': 90, 'wall-umbilical-arteries': 91, 'iliac-wings': 93 },
};

export function landmarkGroup(bundle: string | undefined, id: string) {
  if (!isGuidedStudy(bundle)) return undefined;
  if (id === 'pregnancy-mid-normal--bladder') return pelvis;
  if (id === 'pregnancy-mid-normal--3vt') return returnStudy;
}

export function scannerSweep(asset: AssetSweep): ScannerSweep {
  const opening = asset.kind === 'registered' ? openings[asset.id] : undefined;
  return { ...asset, opening: opening ?? 'saved' };
}

function fullSector(preset: VolumetricPreset, path: ScannerSweep) {
  const step = path.steps[path.target];
  if (step) return station(preset, path, { ...step, windowMm: preset.windowMm });
}

export function sweepOpening(preset: VolumetricPreset, path?: ScannerSweep) {
  if (path?.opening === 'full-sector') return fullSector(preset, path);
  if (path?.opening === 'guided' && path.steps[0]) return station(preset, path, path.steps[0]);
}

export function mountSweep(
  root: HTMLElement,
  path: ScannerSweep,
  preset: VolumetricPreset,
  apply: (scan: Scan) => void,
) {
  const { steps, target } = path;
  const interpolated = path.opening === 'saved';
  const end = interpolated ? steps.length - 1 : target;
  const overview = path.opening === 'full-sector' ? fullSector(preset, path) : undefined;
  let playing = path.opening === 'guided' && !matchMedia('(prefers-reduced-motion: reduce)').matches;
  let at = -1,
    timer = 0;
  function select(index: number, run = false) {
    const step = steps[index];
    if (!step) return;
    playing = run && index < end;
    apply(station(preset, path, step));
  }
  function button(text: string, action: () => void) {
    const el = document.createElement('button');
    el.textContent = text;
    el.onclick = () => {
      playing = false;
      action();
    };
    root.append(el);
    return el;
  }
  const savedButton = button('Saved preset', () =>
    apply({ pose: preset.pose, windowMm: preset.windowMm, console: preset.console }),
  );
  const full = overview && button('Full sector', () => apply(overview));
  const detail =
    !interpolated && button(overview ? 'Closer inspection' : 'Review plane', () => select(target));
  const play = button('', () => {});
  play.onclick = () => {
    if (playing) {
      stop();
      play.textContent = 'Play sweep';
    } else select(at < 0 || at >= end || (interpolated && at === target) ? 0 : at, true);
  };
  const label = document.createElement('label');
  label.htmlFor = 'station';
  label.textContent = 'Probe position';
  const slider = document.createElement('input');
  Object.assign(slider, { id: 'station', type: 'range', max: String(steps.length), step: '1' });
  slider.oninput = () => select(slider.valueAsNumber - 1);
  const position = document.createElement('span');
  position.className = 'sweep-position';
  const cue = document.createElement('span');
  cue.textContent = interpolated
    ? (path.kind === 'fan' ? 'Interpolated fan' : 'Interpolated slide') + ' · saved plane ' + (target + 1)
    : preset.id.endsWith('--3vt')
      ? 'Trace from four chambers · orientation only'
      : 'Follow the paired profiles · no flow or count';
  root.append(label, slider, position, cue);
  function stop() {
    window.clearTimeout(timer);
    playing = false;
  }
  function update(settings: VolumetricSettings, moved: boolean, drawn: boolean) {
    window.clearTimeout(timer);
    const matches = (scan: Scan) =>
      !moved &&
      settings.pose.contact === scan.pose.contact &&
      settings.pose.beam === scan.pose.beam &&
      settings.pose.width === scan.pose.width &&
      settings.windowMm.join() === scan.windowMm.join() &&
      Object.entries(scan.console).every(
        ([k, v]) => k === 'mode' || settings.console[k as keyof Scan['console']] === v,
      );
    const wide = !!overview && matches(overview),
      saved = matches(preset);
    at =
      wide || (saved && interpolated)
        ? target
        : steps.findIndex((step) => matches(station(preset, path, step)));
    if (at < 0 || at >= end) playing = false;
    slider.min = at < 0 ? '0' : '1';
    slider.value = String(at + 1);
    position.textContent = at < 0 ? (saved ? 'Saved preset' : 'Adjusted') : at + 1 + ' / ' + steps.length;
    slider.setAttribute(
      'aria-valuetext',
      position.textContent + (at === target ? (wide ? ' · Full sector' : ' · Review plane') : ''),
    );
    savedButton.setAttribute('aria-pressed', String(saved || (interpolated && at === target)));
    full?.setAttribute('aria-pressed', String(wide));
    if (detail) detail.setAttribute('aria-pressed', String(!wide && at === target));
    play.textContent = playing ? 'Pause sweep' : 'Play sweep';
    if (playing && drawn) timer = window.setTimeout(() => select(at + 1, true), 135);
  }
  return { update, stop };
}
