import {useEffect, useId, useRef, useState} from 'react';
import {parseContract} from '@med-assets/contracts';
import type {
  PreviewSelection, VolumetricPreset, VolumetricRegion, VolumetricSettings,
} from '@med-assets/contracts';
import {
  AcousticEngine, AnatomyScene, ContactSurface, cartesian, gelThickness,
  orient, scale, unit,
} from '../../../../packages/ultrasound-runtime/volumetric/index.js';
import type {
  Benchmark, ConsoleSettings, ImageWindow, Lesion, Pose, SkinHit, Vec3,
} from '../../../../packages/ultrasound-runtime/volumetric/index.js';
import {fetchContract, reviewSession} from './runtime';
import {workspaceUrl} from './routes';
import {alignScene,overview} from './regional-camera';
import {type MountedStudy,contactLimit, regionalManifest, regionalURL} from './volumetric-data';
import {FidelityControls, openingConsole, previewName} from './fidelity-controls';
import consolidated from './consolidated.json';
import {isGuidedStudy, landmarkGroup, scannerSweep, sweepOpening} from './probe-sweep';
import {FidelityEngine} from '../../../../packages/ultrasound-runtime/volumetric/fidelity/engine.js';
import {regionalAssets} from './volumetric-assets';
import './volumetric.css';

const OFF = {type: 0, center: [0, 0, 0], size: [1, 1, 1]} satisfies Lesion;
const LABELS = ['Standard B-mode', 'Semantic overlay', 'Transmission map', 'Clean Spatial Twin'];
const vec = (numbers: number[]): Vec3 => [numbers[0]!, numbers[1]!, numbers[2]!];
const imageWindow = (numbers: number[]): ImageWindow => [numbers[0]!, numbers[1]!, numbers[2]!, numbers[3]!];
const toPose = (wire: VolumetricSettings['pose']): Pose => ({
  ...wire, contact: vec(wire.contact), width: vec(wire.width), beam: vec(wire.beam),
});

function Setup() {
  return <section className="section-block volumetric-setup">
    <h1>Volumetric</h1>
    <p>Regional volumes are unavailable in this session.</p>
    <p>Start the Workbench with an adopted baseline or a regional study to open the scanner.</p>
  </section>;
}

function Range({label, value, suffix, min, max, step, change}: {
  label: string; value: number; suffix?: string; min: number; max: number; step: number;
  change: (value: number) => void;
}) {
  const id = useId();
  const formatted = value.toFixed(step === 1 ? 0 : step === .01 ? 2 : 1) + (suffix ?? '');
  return <div className="volume-range">
    <label htmlFor={id}>{label}</label><span>{formatted}</span>
    <input id={id} type="range" min={min} max={max} step={step} value={value}
      aria-valuetext={formatted} onChange={event => change(event.currentTarget.valueAsNumber)}/>
  </div>;
}

function defaultSettings(preset: VolumetricPreset): VolumetricSettings {
  return {pose: preset.pose, console: preset.console, windowMm: preset.windowMm,
    seed: preset.seed, patchId: preset.patchId, variantId: preset.variantId};
}

function lesionFor(region: VolumetricRegion, settings: VolumetricSettings): Lesion {
  const patch = region.patches.find(row => row.id === settings.patchId);
  if (patch) return {type: 5, patchId: patch.id, center: vec(patch.center ?? OFF.center),
    size: vec(patch.size ?? OFF.size)};
  if (settings.analytic) {
    const anchorId = settings.analytic === 'cyst' ? 'breast-cyst' : 'calculus-decubitus';
    const target = region.patches.find(row => row.id === anchorId);
    return {type: settings.analytic === 'cyst' ? 6 : 4, center: vec(target?.center ?? region.cameraCenter),
      size: settings.analytic === 'cyst' ? [5, 4.5, 5.6] : [4, 4, 4]};
  }
  return OFF;
}

type Surfaces = Awaited<ReturnType<ReturnType<typeof regionalAssets>['load']>>['displays'];

function inspectSurfaces(displays: Surfaces, role: string, region: VolumetricRegion,
  group: ReturnType<typeof landmarkGroup>) {
  const focus = group?.label === role ? group : undefined;
  const matches = focus ? displays.filter(item => Object.hasOwn(focus.materials, item.role)).map(item => {
    const material = region.details?.flatMap(field => field.tissues)
      .find(t => t.id === focus.materials[item.role]);
    return {...item, color: material?.color ?? item.color};
  }) : role ? displays.filter(item => item.role === role) : [];
  if (!matches.length) {
    const [center,distance]=overview(region);
    return {meshes:displays,center:vec(center),distance};
  }
  const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
  for (const mesh of matches) mesh.positions.forEach((x, i) => {
    min[i%3] = Math.min(min[i%3]!, x);
    max[i%3] = Math.max(max[i%3]!, x);
  });
  const center = vec(min.map((x, i) => (x + max[i]!)/2));
  const span = Math.hypot(...min.map((x, i) => max[i]! - x));
  return {meshes: matches, center, distance: Math.max(24, span * (focus ? 1.42 : 1.85))};
}

type Viewer = {engine: AcousticEngine | FidelityEngine; scene: AnatomyScene; id: string};

function Scanner({region, preset, saved, selection, files, fidelity}: {
  selection?: PreviewSelection;
  fidelity: boolean;
  files: ReturnType<typeof regionalAssets>;
  region: VolumetricRegion; preset: VolumetricPreset; saved?: VolumetricSettings;
}) {
  const displayId = useId();
  const patchId = useId();
  const scanCanvas = useRef<HTMLCanvasElement>(null);
  const twinCanvas = useRef<HTMLCanvasElement>(null);
  const live = useRef<Viewer | undefined>(undefined);
  const lastDraw = useRef<(() => void) | undefined>(undefined);
  const limit = contactLimit(preset.registration);
  const path = region.sweeps.find(item => item.id === preset.id);
  const sweep = path && scannerSweep(path);
  const [settings, setSettings] = useState(() => {
    if (saved) return saved;
    const initial = defaultSettings(preset);
    if (!fidelity || !sweep) return initial;
    const bundle = reviewSession?.volumetric;
    const opening = sweepOpening(preset, sweep) ?? {console: openingConsole(bundle, preset)};
    return {...initial, ...opening};
  });
  const [angles, setAngles] = useState({tilt: 0, rock: 0, rotate: 0});
  const [status, setStatus] = useState('');
  const [timing, setTiming] = useState<Benchmark>();
  const [saving, setSaving] = useState(false);
  const [saveStatus, setSaveStatus] = useState('');
  const saveRequest = useRef<AbortController | undefined>(undefined);
  useEffect(() => () => saveRequest.current?.abort(), []);
  const [benchmarking, setBenchmarking] = useState(false);
  const [ready, setReady] = useState(false);
  const [retry, setRetry] = useState(0);
  const [drawn, setDrawn] = useState(false);
  const [aperture, setAperture] = useState(0);
  const [receiver, setReceiver] = useState(Boolean(preset.interruptedReceiver));
  const [original, setOriginal] = useState(false);
  const [reference, setReference] = useState<'twin' | 'issued' | 'opening'>('twin');
  const hasOriginal = fidelity && sweep && !preset.variantId && region.variants.some(v => v.id === 'issued-control');
  const variant = original && hasOriginal ? 'issued-control' : preset.variantId;
  const group = fidelity && sweep ? landmarkGroup(reviewSession?.volumetric, preset.id) : undefined;
  const landmarks = variant ? undefined : group;
  const [part, setPart] = useState('');
  const parts = (region.variants.find(item => item.id === variant)?.displayMeshes ?? region.displayMeshes)
    .filter(item => !item.patchId);
  const runId = region.id + ':' + (variant ?? 'base');
  const mounted = useRef(false);
  function drag(hit: SkinHit) {
    setSettings(previous => {
      const wallNormal = scale(hit.normal, -1);
      const original = vec(previous.pose.width);
      const remainder = original.map((value, i) => value - wallNormal[i]! *
        original.reduce((sum, x, j) => sum + x * wallNormal[j]!, 0));
      const fallback = Math.abs(wallNormal[0]) < .8
        ? [0, wallNormal[2], -wallNormal[1]] : [-wallNormal[2], 0, wallNormal[0]];
      const plane = unit(vec(Math.hypot(...remainder) > .05 ? remainder : fallback));
      return {...previous, pose: {...previous.pose, contact: hit.contact, width: plane, beam: wallNormal,
        valid: true, free: false, seatingMm: undefined}};
    });
  }

  useEffect(() => {
    mounted.current = true;
    let active = true;
    const scan = scanCanvas.current!;
    const twin = twinCanvas.current!;
    void files.load(region, variant).then(assets => {
      if (!active) return;
      const engine = fidelity ? new FidelityEngine(scan) : new AcousticEngine(scan);
      try {
        const scene = new AnatomyScene(assets.three, twin, drag);
        live.current = {engine, scene, id: runId};
        if (engine instanceof FidelityEngine) engine.installDetails(runId, assets.body, assets.skins, assets.patches, assets.details);
        else engine.install(runId, assets.body, null, assets.skins, assets.patches);
        const show = inspectSurfaces(assets.displays, part, region, landmarks);
        scene.install(runId, show.meshes, new ContactSurface(assets.skins), show.center, show.distance);
        scene.select(runId);
        alignScene(scene,region);
        setStatus('');
        setReady(true);
      } catch (error) {
        live.current?.scene.dispose();
        live.current = undefined;
        engine.dispose();
        throw error;
      }
    }).catch((error: unknown) => {
      if (!active) return;
      setStatus(error instanceof Error ? error.message : 'Regional anatomy could not be loaded.');
    });
    return () => {
      mounted.current = false;
      active = false;
      live.current?.engine.dispose();
      live.current?.scene.dispose();
      live.current = undefined;
      lastDraw.current = undefined;
    };
  }, [region, variant, runId, files, retry, fidelity, part, landmarks]);

  useEffect(() => {
    const viewer = live.current;
    if (!viewer || !ready || benchmarking) return;
    const render = () => {
      try {
        const pose = orient(toPose(settings.pose), angles);
        if (angles.tilt || angles.rock || angles.rotate) delete pose.seatingMm;
        const lesion = lesionFor(region, settings);
        const {engine, scene, id} = viewer;
        if (engine instanceof FidelityEngine) engine.interruptedReceiver = receiver;
        engine.setSeed(settings.seed);
        const draw = () => engine.draw(id, pose, settings.console, lesion, {
          fine: region.fine, gland: region.gland, windowMm: imageWindow(settings.windowMm),
        });
        const seated = draw();
        scene.update(seated, engine.profile, lesion);
        lastDraw.current = draw;
        setAperture(engine.profile.apertureFraction);
        setDrawn(true);
      } catch (error) {
        setStatus(error instanceof Error ? error.message : 'The scan could not be drawn.');
      }
    };
    const frame = requestAnimationFrame(render);
    return () => cancelAnimationFrame(frame);
  }, [region, ready, settings, angles, benchmarking, receiver]);

  function reset() {
    const initial = saved ?? defaultSettings(preset);
    setAngles({tilt: 0, rock: 0, rotate: 0});
    setSettings(previous => ({...previous, pose: initial.pose, windowMm: initial.windowMm}));
  }

  function adjustPose(values: Partial<Pose>, field = false) {
    setSettings(previous => {
      const pose = {...toPose(previous.pose), ...values};
      return {...previous, pose, windowMm: field ? cartesian(pose) : previous.windowMm};
    });
  }

  function adjustConsole<K extends keyof VolumetricSettings['console']>(
    key: K, value: VolumetricSettings['console'][K],
  ) {
    setSettings(previous => ({...previous, console: {...previous.console, [key]: value}}));
  }

  async function benchmark() {
    if (!live.current || !lastDraw.current || benchmarking) return;
    const {engine} = live.current;
    const draw = lastDraw.current;
    setBenchmarking(true);
    setTiming(undefined);
    try {
      const result = await engine.benchmark(draw);
      if (mounted.current) setTiming(result);
    } catch (error) {
      if (mounted.current) setStatus(error instanceof Error ? error.message : 'GPU timing unavailable.');
    } finally {
      if (mounted.current) setBenchmarking(false);
    }
  }

  async function saveCandidate() {
    if (!live.current || !scanCanvas.current || !reviewSession?.volumetric || !canSave || saveRequest.current || !selection || !reviewSession.writable) return;
    const {engine, id} = live.current;
    const request = new AbortController();
    saveRequest.current = request;
    setSaving(true);
    setSaveStatus('');
    try {
      const pose = orient(toPose(settings.pose), angles);
      if (angles.tilt || angles.rock || angles.rotate) delete pose.seatingMm;
      const console = {...settings.console, mode: 0} as const;
      const lesion = lesionFor(region, settings);
      // Encode immediately from the engineering render before restoring the active display.
      engine.setSeed(settings.seed);
      const seated = engine.draw(id, pose, console, lesion, {
        fine: region.fine, gland: region.gland, windowMm: imageWindow(settings.windowMm),
      });
      const image = scanCanvas.current.toDataURL('image/png').split(',')[1];
      engine.present(settings.console.mode);
      const result = await fetch('/api/volumetric/candidate', {
        method: 'POST', headers: {'Content-Type': 'application/json'}, signal: request.signal,
        body: JSON.stringify({viewId: preset.id, bundle: reviewSession.volumetric,
          renderer: reviewSession.player, settings: {...settings, pose: seated, console}, image,
          binding: selection.binding, previous: selection.identity}),
      });
      if (result.status === 409) {
        if (!request.signal.aborted) setSaveStatus('Selection changed or scan invalid. Reload before saving.');
        return;
      }
      if (!result.ok) throw new Error();
      const savedResult = parseContract('VolumetricSaved', await result.json());
      if (request.signal.aborted) return;
      location.hash = '/qualification?' + new URLSearchParams({view: preset.id, capture: savedResult.identity});
    } catch {
      if (!request.signal.aborted) setSaveStatus('Could not confirm the save. Reload to check the preview.');
    } finally {
      saveRequest.current = undefined;
      if (!request.signal.aborted) setSaving(false);
    }
  }

  const canSave = !fidelity && reviewSession?.writable && selection && preset.disposition !== 'exploratory';
  const questions: Record<string, string> = consolidated.questions;
  const question = fidelity && sweep && isGuidedStudy(reviewSession?.volumetric)
    ? questions[preset.id] : undefined;
  const scanLabel = fidelity && settings.console.mode === 0 && settings.console.elevation !== preset.console.elevation
    ? 'Comparison B-mode' : LABELS[settings.console.mode];
  const fine = region.fine ? '320 × 448' : '320 × 384';
  const dimensions = <span>{fine} beams × samples · {aperture.toLocaleString(undefined, {style: 'percent', maximumFractionDigits: 0})} coupled</span>;
  return <section className="volume-scanner" data-preset={preset.id} data-phase={preset.phase}
    data-reference={preset.id}
    data-patch={settings.patchId ?? settings.analytic ?? 'off'} data-drawn={drawn ? 'true' : 'false'}>
    <p className="volume-cue"><strong>{preset.title}</strong> · {question ?? preset.openCue}</p>
    {fidelity && sweep && <div className="study-strip fidelity-options">
      <label>Compare with <select value={reference} onChange={e => setReference(e.currentTarget.value as typeof reference)}>
        <option value="twin">Spatial Twin</option>
        {preset.prior && <option value="issued">Issued v0.2 preset</option>}
        {preset.reviewOpening && <option value="opening">Slice 3 opening</option>}
      </select></label>
      {reference === 'twin' && <label>3D anatomy <select value={part} disabled={benchmarking}
        onChange={e => { setReady(false); setDrawn(false); setPart(e.target.value); }}>
        <option value="">Whole region</option>
        {landmarks && <option value={landmarks.label}>{landmarks.label}</option>}
        {[...new Set(parts.map(item => item.role))].sort().map(role =>
          <option key={role} value={role}>{role.replaceAll('-', ' ')}</option>)}
      </select></label>}
      {hasOriginal && <label><input type="checkbox" checked={original} disabled={!ready || benchmarking}
        onChange={e => { setReady(false); setDrawn(false); setPart(''); setOriginal(e.target.checked); }}/> {group ? 'Issued v0.2 anatomy' : 'Original anatomy'}</label>}
      <label><input type="checkbox" checked={receiver} disabled={!ready || benchmarking}
        onChange={e => { setDrawn(false); setReceiver(e.target.checked); }}/> Air interruption correction</label>
      <span>Local preview · measurements withheld</span>
    </div>}
    {sweep && <FidelityControls sweep={sweep} bundle={reviewSession?.volumetric} preset={preset} drawn={drawn}
      settings={settings} moved={Boolean(angles.tilt || angles.rock || angles.rotate)}
      disabled={benchmarking || !ready} apply={next => {
        setDrawn(false);
        setAngles({tilt: 0, rock: 0, rotate: 0});
        setTiming(undefined);
        setSettings(previous => ({...previous, ...next, console: {...next.console, mode: previous.console.mode}}));
      }}/>}
    {limit && <p className="volume-cue">{limit}</p>}
    <div className="volume-canvas-grid">
      <figure><figcaption>{scanLabel} {drawn && dimensions}</figcaption>
        <canvas ref={scanCanvas} width={500} height={350} aria-label={scanLabel}/>
      </figure>
      {fidelity && reference !== 'twin' && <figure>
        <figcaption>{reference === 'issued' ? 'Issued v0.2 preset' : 'Slice 3 opening'} <span>Fixed image · settings may differ</span></figcaption>
        <img className="volume-reference" alt="Archived grayscale comparison" src={regionalURL((reference === 'issued' ? preset.prior : preset.reviewOpening)!.path)}/>
      </figure>}
      <figure hidden={reference !== 'twin'}><figcaption>Spatial Twin{part && <span>{part.replaceAll('-', ' ')} · display only</span>}</figcaption>
        <canvas ref={twinCanvas} aria-label="Spatial Twin with probe and scan field" aria-describedby="volume-twin-controls"/>
        <p id="volume-twin-controls" className="volume-twin-controls">Drag probe · Right-drag orbit · Shift-drag pan · Scroll zoom</p>
      </figure>
    </div>
    {(!ready || status) && <p role="status">{status || 'Loading regional anatomy…'}</p>}
    {!ready && !!status && <button onClick={() => {
      setStatus('');
      setRetry(n => n + 1);
    }}>Retry loading anatomy</button>}
    <fieldset disabled={!ready || benchmarking || saving} className="volume-actions">
      <legend className="sr-only">Display and settings</legend>
      <div className="volume-field"><label htmlFor={displayId}>Display</label><select id={displayId} value={settings.console.mode} onChange={event =>
        adjustConsole('mode', Number(event.currentTarget.value) as VolumetricSettings['console']['mode'])}>
        {LABELS.map((label, index) => <option value={index} key={label}>{label}</option>)}
      </select></div>
      <div className="volume-field"><label htmlFor={patchId}>Lesion / Patch</label><select id={patchId} value={settings.patchId ?? settings.analytic ?? 'off'} onChange={event => {
        const value = event.currentTarget.value;
        setSettings(previous => ({...previous,
          analytic: value === 'cyst' || value === 'calculus' ? value : undefined,
          patchId: region.patches.some(item => item.id === value) ? value : undefined}));
      }}>
        <option value="off">Off</option>
        {region.id === 'breast-left-hra' && <option value="cyst">Analytic cyst</option>}
        {region.id === 'abdomen-s1233' && <option value="calculus">Analytic calculus</option>}
        {region.patches.map(patch => <option key={patch.id} value={patch.id}>{patch.title}</option>)}
      </select></div>
      {preset.displayZoomWindowMm && <label>
        <input type="checkbox" checked={settings.windowMm.join() === preset.displayZoomWindowMm.join()}
          onChange={event => {
            const focused = event.currentTarget.checked;
            setSettings(previous => ({...previous,
              windowMm: focused ? preset.displayZoomWindowMm! : cartesian(toPose(previous.pose))}));
          }}/>
        Focused view
      </label>}
      <button type="button" onClick={() => void benchmark()}>GPU benchmark</button>
      {canSave && <button type="button" disabled={!drawn || !!saveStatus}
        onClick={() => void saveCandidate()}>{saving ? 'Saving…' : 'Save candidate'}</button>}
    </fieldset>
    {canSave && <p>Private preview · Saves Standard B-mode in every display mode.</p>}
    {saveStatus && <p role="alert">{saveStatus}</p>}
    {(benchmarking || timing) && <p role="status" data-gpu={timing && JSON.stringify(timing)}>
      {benchmarking ? 'Measuring warm GPU time…' : timing?.p95 === undefined ? timing?.reason
        : `GPU p50 ${timing.p50?.toFixed(2)} ms · p95 ${timing.p95.toFixed(2)} ms · ${timing.samples} samples`}</p>}
    <div className="volume-controls">
      <fieldset disabled={!ready || benchmarking || saving}><legend>Probe</legend>
        {(['tilt', 'rock', 'rotate'] as const).map(key => <Range key={key}
          label={key[0]!.toUpperCase() + key.slice(1)} value={angles[key]} suffix="°"
          min={key === 'rotate' ? -180 : -70} max={key === 'rotate' ? 180 : 70} step={1}
          change={value => setAngles(previous => ({...previous, [key]: value}))}/>)}
        <Range label="Compression" value={settings.pose.compression ?? 0} suffix=" mm" min={0} max={9} step={.1}
          change={value => adjustPose({compression: value, gelFilmMm: gelThickness(value)})}/>
        <Range label="Depth" value={settings.pose.fieldDepthMm} suffix=" mm" min={15} max={Math.max(260, preset.pose.fieldDepthMm)} step={1}
          change={value => adjustPose({fieldDepthMm: value}, true)}/>
        <button type="button" onClick={reset}>Reset pose</button>
        <label className="volume-free"><input type="checkbox" checked={!!settings.pose.free}
          onChange={event => adjustPose({free: event.currentTarget.checked, facesBody: true, seatingMm: undefined})}/> Free 6-DOF</label>
        {settings.pose.free && (['X', 'Y', 'Z'] as const).map((axis, i) => <Range key={axis} label={axis + ' position'}
          value={settings.pose.contact[i]! - preset.pose.contact[i]!} min={-100} max={100} step={1} suffix=" mm"
          change={value => adjustPose({contact: vec(settings.pose.contact.map((x, index) =>
            index === i ? preset.pose.contact[i]! + value : x))})}/>)}
      </fieldset>
      <fieldset disabled={!ready || benchmarking || saving}><legend>Console</legend>
        {([
          ['gain', 'Gain', ' dB', -30, 25, .5], ['dynamicRange', 'Dynamic range', ' dB', 25, 85, 1],
          ['frequency', 'Frequency', ' MHz', 2, 18, .1], ['tgc', 'TGC', ' dB/cm', 0, 25, .1],
          ['speckleMix', 'Speckle mix', '', 0, 1, .01],
        ] as const).map(([key, label, suffix, min, max, step]) => <Range key={key} label={label}
          value={(settings.console as ConsoleSettings)[key]} suffix={suffix} min={min} max={max} step={step}
          change={value => adjustConsole(key, value)}/>)}
      </fieldset>
    </div>
  </section>;
}

function Mounted({manifest, params, navigate}: {
  manifest: MountedStudy; params: URLSearchParams; navigate: (url: URL) => void;
}) {
  const [files] = useState(regionalAssets);
  useEffect(() => () => files.clear(), [files]);
  const regionId = useId();
  const presetId = useId();
  const all = [...manifest.presets, ...manifest.exploratory ?? []];
  const id = params.get('view') ?? params.get('fromView');
  const requested = all.find(item => item.id === id);
  const region = manifest.regions.find(item => item.id === params.get('region')) ??
    manifest.regions.find(item => item.id === requested?.regionId) ?? manifest.regions[0];
  const preset = requested?.regionId === region?.id ? requested : all.find(item => item.regionId === region?.id);
  const [query, setQuery] = useState('');
  const [loaded, setLoaded] = useState<{id: string; selection?: PreviewSelection}>();
  const current = loaded?.id === preset?.id ? loaded?.selection : undefined;
  const savedId = params.get('saved');
  const author = reviewSession?.writable;
  const canLoad = reviewSession?.mode === 'qualification' && preset?.disposition !== 'exploratory';
  useEffect(() => {
    if (!preset || !canLoad || (!savedId && !author)) return;
    const request = new AbortController();
    const id = preset.id;
    setLoaded(undefined);
    void fetchContract('QualificationReport', '/api/qualification', request.signal).then(report => {
      if (author && (report.profile !== 'preview' || report.reviewWritable)) throw new Error();
      const selection = report.views.find(row => row.viewId === id && row.scope === 'active')?.selection;
      if (!request.signal.aborted) setLoaded({id, selection});
    }).catch(() => { if (!request.signal.aborted) setLoaded({id}); });
    return () => request.abort();
  }, [savedId, preset?.id, canLoad, author]);
  const renderer = manifest.fidelity === 3 ? import.meta.env.VITE_FIDELITY_RENDERER : import.meta.env.VITE_VOLUMETRIC_RENDERER;
  if (manifest.renderer !== renderer) {
    return <p role="alert">This bundle requires its matching Workbench renderer.</p>;
  }
  if (!region || !preset) return <Setup/>;
  const explicitView = params.get('view');
  const explicitRegion = params.get('region');
  if ((explicitView && preset.id !== explicitView) || (explicitRegion && region.id !== explicitRegion)) {
    return <section className="section-block"><h1>Volumetric</h1>
      <p role="alert">This regional bundle has no preset matching the requested address.</p>
      <a href={workspaceUrl('volumetric').href}>Browse regional presets</a>
    </section>;
  }
  const change = (regionId: string, view: string) => {
    navigate(workspaceUrl('volumetric', {region: regionId, view}));
  };
  const matches = all.filter(item => item.id === preset.id || !query ||
    `${item.id} ${item.title} ${item.family} ${item.openCue}`.toLowerCase().includes(query.toLowerCase()));
  return <article className="volume-workspace">
    <header>
      <h1>{manifest.schemaVersion === 2 ? previewName(reviewSession?.volumetric) : 'Volumetric'}</h1>
    </header>
    <div className="volume-selectors">
      <div className="volume-field"><label htmlFor={regionId}>Region</label><select id={regionId} value={region.id} onChange={event => {
        const next = event.currentTarget.value;
        change(next, all.find(item => item.regionId === next)!.id);
      }}>{manifest.regions.map(item => <option key={item.id} value={item.id}>{item.title}</option>)}</select></div>
      <label>Find a Protocol View <input type="search" value={query} onChange={event => setQuery(event.currentTarget.value)}/></label>
      <div className="volume-field"><label htmlFor={presetId}>Preset</label><select id={presetId} value={preset.id} onChange={event => {
        const next = all.find(item => item.id === event.currentTarget.value);
        if (next) change(next.regionId, next.id);
      }}>{manifest.regions.map(item => {
        const entries = matches.filter(p => p.regionId === item.id);
        return entries.length ? <optgroup key={item.id} label={item.title}>
          {entries.map(entry => <option value={entry.id} key={entry.id}>{entry.title} · {entry.disposition}</option>)}
        </optgroup> : null;
      })}</select></div>
    </div>
    {author && canLoad && loaded?.id === preset.id && !current &&
      <p role="alert">No active preview selection available. Saving is disabled.</p>}
    {(savedId || author) && canLoad && loaded?.id !== preset.id ? <p role="status">Checking selection…</p>
      : savedId && (current?.identity !== savedId || current.state !== "current") ? <p role="status">The saved settings require their original regional bundle and renderer.</p>
        : <Scanner fidelity={manifest.fidelity === 3} files={files} key={preset.id + (savedId ?? '')} region={region} preset={preset}
          selection={current} saved={savedId ? current?.settings ?? undefined : undefined}/>}
  </article>;
}

export default function Volumetric({params, navigate}: {params: URLSearchParams; navigate: (url: URL) => void}) {
  const [failure, setFailure] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const [manifest, setManifest] = useState<MountedStudy | null>();
  useEffect(() => {
    let current = true;
    void regionalManifest().then(bundle => {
      if (current) setManifest(bundle ?? null);
    }).catch(() => {
      if (current) setFailure(true);
    });
    return () => {current = false;};
  }, [attempt]);
  if (failure) return <section className="section-block"><h1>Volumetric</h1>
    <p role="alert">The mounted regional manifest could not be loaded.</p>
    <button onClick={() => {setFailure(false); setAttempt(attempt + 1);}}>Retry</button>
  </section>;
  if (manifest === undefined) return <p role="status" className="section-block">Loading regional volumes…</p>;
  return manifest ? <Mounted manifest={manifest} params={params} navigate={navigate}/> : <Setup/>;
}
