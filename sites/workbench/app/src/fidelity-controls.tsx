import type {VolumetricPreset, VolumetricSettings} from '@med-assets/contracts';
import {ProbeSweep, registeredPath} from './probe-sweep';
import study from './companions.json';
import consolidated from './consolidated.json';
import paths from './probe-paths.json';

export function previewName(bundle?: string) {
  if (bundle === consolidated.bundle) return 'v0.3 · Candidate 2 · Combined';
  if (bundle === study.bundle) return 'v0.3 · Candidate 1';
  if (bundle === paths.bundle) return 'v0.3 · Fetal study';
  return 'v0.3 · Unregistered preview';
}

type Companion = {
  windowMm: number[];
  limit: string;
  scout?: VolumetricSettings['pose'];
};
const views: Record<string, Companion> = study.views;

const options = [
  ['saved', 'Saved preset'],
  ['crop', 'Crop only'],
  ['sector', '7 MHz · full sector'],
  ['detail', '7 MHz · detail'],
  ['scoutStandard', 'Scout · original console'],
  ['scoutSector', 'Scout · 7 MHz sector'],
  ['turn24move3', 'Scout · 7 MHz detail'],
] as const;

type Arm = typeof options[number][0];

function hasFullSectorOpening(bundle: string | undefined, id: string) {
  return bundle === consolidated.bundle && Object.hasOwn(consolidated.fullSectorOpenings, id);
}

export function openingConsole(bundle: string | undefined, preset: VolumetricPreset) {
  return hasFullSectorOpening(bundle, preset.id) ? {...preset.console, ...study.console} : preset.console;
}

function setting(preset: VolumetricPreset, entry: Companion, arm: Arm) {
  const focused = arm === 'detail' || arm === 'crop' || arm === 'turn24move3';
  const scout = arm === 'scoutStandard' || arm === 'scoutSector' || arm === 'turn24move3';
  const tuned = arm !== 'saved' && arm !== 'crop' && arm !== 'scoutStandard';
  return {
    pose: scout ? entry.scout! : preset.pose,
    windowMm: focused ? entry.windowMm : preset.windowMm,
    console: tuned ? {...preset.console, ...study.console} : preset.console,
  };
}

// Companions are registered against sealed studies. Restore the entire
// reference plane on selection so a prior tilt cannot move a matched cut.
export function FidelityControls({bundle, preset, settings, moved, disabled, drawn, apply}: {
  bundle?: string; preset: VolumetricPreset; settings: VolumetricSettings;
  moved: boolean; disabled: boolean; drawn: boolean;
  apply: (values: Pick<VolumetricSettings, 'pose' | 'windowMm' | 'console'>) => void;
}) {
  const path = registeredPath(bundle, preset.id);
  if (path) return <ProbeSweep {...{path, preset, settings, moved, disabled, drawn, apply}}/>;
  const entry = views[preset.id];
  const paired = hasFullSectorOpening(bundle, preset.id);
  if ((!paired && bundle !== study.bundle) || !entry) return null;
  const choices = options.slice(0, entry.scout ? options.length : 4);
  const active = moved ? undefined : choices.find(([arm]) => {
    const target = setting(preset, entry, arm);
    return settings.pose === target.pose && settings.windowMm.join() === target.windowMm.join() &&
      Object.entries(target.console).every(([k, v]) =>
        k === 'mode' || settings.console[k as keyof typeof settings.console] === v);
  });
  const cropped = active?.[0] === 'detail' || active?.[0] === 'crop';
  const tuned = active?.[0] === 'detail' || active?.[0] === 'sector';
  return <div className="study-strip fidelity-options">
    <label>Scan comparison <select disabled={disabled} value={active?.[0] ?? 'adjusted'}
      onChange={event => {
        const choice = choices.find(([arm]) => arm === event.target.value);
        if (choice) apply(setting(preset, entry, choice[0]));
      }}>
      {!active && <option disabled value="adjusted">Adjusted</option>}
      {choices.map(([arm, label]) => <option key={arm} value={arm}>{label}</option>)}
    </select></label>
    {paired && <button type="button" disabled={disabled || !active}
      onClick={() => apply(setting(preset, entry,
        cropped ? (tuned ? 'crop' : 'detail') : (tuned ? 'saved' : 'sector')))}>
      {cropped ? (tuned ? 'Compare 4 MHz' : 'Compare 7 MHz')
        : tuned ? 'Show A · original settings' : 'Show B · 7 MHz'}
    </button>}
    {paired && <button type="button" disabled={disabled}
      onClick={() => apply(setting(preset, entry, cropped || !active ? 'sector' : 'detail'))}>
      {cropped || !active ? 'B · Full sector' : 'C · Closer inspection'}
    </button>}
    <span>{settings.console.frequency} MHz · {settings.console.elevation} mm elevation</span>
    {entry.scout && <span>Scout · +3 mm, 24°</span>}
    <span>{entry.limit}</span>
  </div>;
}
