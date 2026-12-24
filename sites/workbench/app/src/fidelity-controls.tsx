import guided from './guided-studies.json';
import type { VolumetricPreset, VolumetricSettings } from '@med-assets/contracts';
import { ProbeSweep, type ScannerSweep, isGuidedStudy } from './probe-sweep';
import consolidated from './consolidated.json';

export function previewName(bundle?: string) {
  if (bundle === guided.cardiac) return 'Guided study · Fetal heart';
  if (bundle === guided.combined) return 'Guided study · Combined';
  return 'Regional study';
}

type Comparison = { windowMm: number[]; limit: string };
const views: Record<string, Comparison> = consolidated.fullSectorOpenings;

function comparison(bundle: string | undefined, id: string) {
  return isGuidedStudy(bundle) && Object.hasOwn(views, id) ? views[id] : undefined;
}

const options = [
  ['saved', 'Saved preset'],
  ['crop', 'Crop only'],
  ['sector', '7 MHz · full sector'],
  ['detail', '7 MHz · detail'],
] as const;

type Arm = (typeof options)[number][0];

export function openingConsole(bundle: string | undefined, preset: VolumetricPreset) {
  return comparison(bundle, preset.id)
    ? { ...preset.console, ...consolidated.comparisonConsole }
    : preset.console;
}

function setting(preset: VolumetricPreset, entry: Comparison, arm: Arm) {
  const focused = arm === 'detail' || arm === 'crop';
  const tuned = arm !== 'saved' && arm !== 'crop';
  return {
    pose: preset.pose,
    windowMm: focused ? entry.windowMm : preset.windowMm,
    console: tuned ? { ...preset.console, ...consolidated.comparisonConsole } : preset.console,
  };
}

// Restore the reference plane so a prior tilt cannot move a matched cut.
export function FidelityControls({
  bundle,
  sweep,
  preset,
  settings,
  moved,
  disabled,
  drawn,
  apply,
}: {
  bundle?: string;
  sweep: ScannerSweep;
  preset: VolumetricPreset;
  settings: VolumetricSettings;
  moved: boolean;
  disabled: boolean;
  drawn: boolean;
  apply: (values: Pick<VolumetricSettings, 'pose' | 'windowMm' | 'console'>) => void;
}) {
  const timeline = <ProbeSweep path={sweep} {...{ preset, settings, moved, disabled, drawn, apply }} />;
  const entry = comparison(bundle, preset.id);
  if (!entry || sweep.opening !== 'saved') return timeline;
  const active = moved
    ? undefined
    : options.find(([arm]) => {
        const target = setting(preset, entry, arm);
        return (
          settings.pose === target.pose &&
          settings.windowMm.join() === target.windowMm.join() &&
          Object.entries(target.console).every(
            ([k, v]) => k === 'mode' || settings.console[k as keyof typeof settings.console] === v,
          )
        );
      });
  const cropped = active?.[0] === 'detail' || active?.[0] === 'crop';
  const tuned = active?.[0] === 'detail' || active?.[0] === 'sector';
  return (
    <>
      {timeline}
      <div className="study-strip fidelity-options">
        <label>
          Scan comparison{' '}
          <select
            disabled={disabled}
            value={active?.[0] ?? 'adjusted'}
            onChange={(event) => {
              const choice = options.find(([arm]) => arm === event.target.value);
              if (choice) apply(setting(preset, entry, choice[0]));
            }}
          >
            {!active && (
              <option disabled value="adjusted">
                Adjusted
              </option>
            )}
            {options.map(([arm, label]) => (
              <option key={arm} value={arm}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <button
          type="button"
          disabled={disabled || !active}
          onClick={() =>
            apply(setting(preset, entry, cropped ? (tuned ? 'crop' : 'detail') : tuned ? 'saved' : 'sector'))
          }
        >
          {cropped
            ? tuned
              ? 'Compare 4 MHz'
              : 'Compare 7 MHz'
            : tuned
              ? 'Show A · original settings'
              : 'Show B · 7 MHz'}
        </button>
        <button
          type="button"
          disabled={disabled}
          onClick={() => apply(setting(preset, entry, cropped || !active ? 'sector' : 'detail'))}
        >
          {cropped || !active ? 'B · Full sector' : 'C · Closer inspection'}
        </button>
        <span>
          {settings.console.frequency} MHz · {settings.console.elevation} mm elevation
        </span>
        <span>{entry.limit}</span>
      </div>
    </>
  );
}
