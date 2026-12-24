import type { VolumetricPreset, VolumetricRegion, VolumetricSettings } from '@med-assets/contracts';
import {
  AcousticEngine,
  AnatomyScene,
  ContactSurface,
  cartesian,
  gelThickness,
  scale,
  unit,
} from '../../../../packages/ultrasound-runtime/volumetric/index.js';
import type {
  Pose,
  SkinHit,
  Vec3,
} from '../../../../packages/ultrasound-runtime/volumetric/index.js';
import { loadSession, reviewSession } from '../../../../packages/ultrasound-runtime/regional/runtime';
import './workbench.css';
import { alignScene, overview } from '../../../../packages/ultrasound-runtime/regional/regional-camera';
import {
  type MountedStudy,
  contactLimit,
  regionalManifest,
} from '../../../../packages/ultrasound-runtime/regional/volumetric-data';
import consolidated from '../../../../packages/ultrasound-runtime/regional/consolidated.json';
import { mountSweep, isGuidedStudy, landmarkGroup, scannerSweep, sweepOpening } from './probe-sweep';
import { FidelityEngine } from '../../../../packages/ultrasound-runtime/volumetric/fidelity/engine.js';
import {
  drawScan,
  installRegion,
  toPose,
} from '../../../../packages/ultrasound-runtime/regional/regional-scan';
import { regionalAssets } from '../../../../packages/ultrasound-runtime/regional/volumetric-assets';
import './volumetric.css';

const LABELS = ['Standard B-mode', 'Semantic overlay', 'Transmission map', 'Clean Spatial Twin'];
const vec = (numbers: number[]): Vec3 => [numbers[0]!, numbers[1]!, numbers[2]!];
function defaultSettings(preset: VolumetricPreset): VolumetricSettings {
  return {
    pose: preset.pose,
    console: preset.console,
    windowMm: preset.windowMm,
    seed: preset.seed,
    patchId: preset.patchId,
    variantId: preset.variantId,
  };
}

type Surfaces = Awaited<ReturnType<ReturnType<typeof regionalAssets>['load']>>['displays'];

function inspectSurfaces(
  displays: Surfaces,
  role: string,
  region: VolumetricRegion,
  group: ReturnType<typeof landmarkGroup>,
) {
  const focus = group?.label === role ? group : undefined;
  const matches = focus
    ? displays
        .filter((item) => Object.hasOwn(focus.materials, item.role))
        .map((item) => {
          const material = region.details
            ?.flatMap((field) => field.tissues)
            .find((t) => t.id === focus.materials[item.role]);
          return { ...item, color: material?.color ?? item.color };
        })
    : role
      ? displays.filter((item) => item.role === role)
      : [];
  if (!matches.length) {
    const [center, distance] = overview(region);
    return { meshes: displays, center: vec(center), distance };
  }
  const min = [Infinity, Infinity, Infinity],
    max = [-Infinity, -Infinity, -Infinity];
  for (const mesh of matches)
    mesh.positions.forEach((x, i) => {
      min[i % 3] = Math.min(min[i % 3]!, x);
      max[i % 3] = Math.max(max[i % 3]!, x);
    });
  const center = vec(min.map((x, i) => (x + max[i]!) / 2));
  const span = Math.hypot(...min.map((x, i) => max[i]! - x));
  return { meshes: matches, center, distance: Math.max(24, span * (focus ? 1.42 : 1.85)) };
}

type Viewer = { engine: AcousticEngine | FidelityEngine; scene: AnatomyScene; id: string };

function scanner(
  host: HTMLElement,
  region: VolumetricRegion,
  preset: VolumetricPreset,
  files: ReturnType<typeof regionalAssets>,
  fidelity: boolean,
) {
  const limit = contactLimit(preset.registration);
  const path = region.sweeps.find((item) => item.id === preset.id);
  const sweep = path && scannerSweep(path);
  let settings = { ...defaultSettings(preset), ...(fidelity ? sweepOpening(preset, sweep) : {}) };
  const angles = { tilt: 0, rock: 0, rotate: 0 };
  let live: Viewer | undefined;
  let part = '';
  const variant = preset.variantId;
  const landmarks =
    fidelity && sweep && !variant ? landmarkGroup(reviewSession?.volumetric, preset.id) : undefined;
  const parts = (
    region.variants.find((item) => item.id === variant)?.displayMeshes ?? region.displayMeshes
  ).filter((item) => !item.patchId);
  const runId = region.id + ':' + (variant ?? 'base');
  function drag(hit: SkinHit) {
    const previous = settings;
    const wallNormal = scale(hit.normal, -1);
    const original = vec(previous.pose.width);
    const remainder = original.map(
      (value, i) => value - wallNormal[i]! * original.reduce((sum, x, j) => sum + x * wallNormal[j]!, 0),
    );
    const fallback =
      Math.abs(wallNormal[0]) < 0.8 ? [0, wallNormal[2], -wallNormal[1]] : [-wallNormal[2], 0, wallNormal[0]];
    const plane = unit(vec(Math.hypot(...remainder) > 0.05 ? remainder : fallback));
    settings = {
      ...previous,
      pose: {
        ...previous.pose,
        contact: hit.contact,
        width: plane,
        beam: wallNormal,
        valid: true,
        free: false,
        seatingMm: undefined,
      },
    };
    refresh();
  }
  host.innerHTML = `
    <p class="volume-cue"><strong></strong></p>
    <div class="study-strip fidelity-options"><label>3D anatomy <select id="anatomy"></select></label>
      <span>Local preview · measurements withheld</span></div>
    <fieldset class="study-strip probe-sweep"><legend class="sr-only">Guided probe sweep</legend></fieldset>
    <p class="volume-cue" id="limit"></p>
    <div class="volume-canvas-grid">
      <figure><figcaption></figcaption><canvas width="500" height="350"></canvas></figure>
      <figure><figcaption>Spatial Twin<span></span></figcaption>
        <canvas aria-label="Spatial Twin with probe and scan field" aria-describedby="volume-twin-controls"></canvas>
        <p id="volume-twin-controls" class="volume-twin-controls">Drag probe · Right-drag orbit · Shift-drag pan · Scroll zoom</p>
      </figure>
    </div>
    <p role="status"></p><button id="retry" hidden>Retry loading anatomy</button>
    <fieldset class="volume-actions"><legend class="sr-only">Display and settings</legend>
      <div class="volume-field"><label for="mode">Display</label><select id="mode"></select></div>
      <div class="volume-field"><label for="patch">Lesion / Patch</label><select id="patch"></select></div>
      <label><input type="checkbox" id="focus"> Focused view</label>
    </fieldset>
    <div class="volume-controls">
      <fieldset id="probe"><legend>Probe</legend></fieldset>
      <fieldset id="console"><legend>Console</legend></fieldset>
    </div>`;
  const get = <T extends HTMLElement = HTMLElement>(selector: string) => host.querySelector<T>(selector)!;
  const scan = get<HTMLCanvasElement>('canvas'),
    twin = get<HTMLCanvasElement>('figure:last-child canvas');
  host.dataset.preset = preset.id;
  host.dataset.phase = String(preset.phase);
  const questions: Record<string, string> = consolidated.questions;
  const question =
    fidelity && sweep && isGuidedStudy(reviewSession?.volumetric) ? questions[preset.id] : undefined;
  get('strong').textContent = preset.title;
  get('.volume-cue').append(' · ' + (question ?? preset.openCue));
  if (!limit) get('#limit').remove();
  if (limit) get('#limit').textContent = limit;
  const anatomy = get<HTMLSelectElement>('#anatomy');
  get('.fidelity-options').hidden = !fidelity || !sweep;
  anatomy.add(new Option('Whole region', ''));
  if (landmarks) anatomy.add(new Option(landmarks.label, landmarks.label));
  for (const role of [...new Set(parts.map((item) => item.role))].sort())
    anatomy.add(new Option(role.replaceAll('-', ' '), role));
  anatomy.onchange = () => {
    part = anatomy.value;
    load();
  };
  const strip = get('.probe-sweep');
  strip.hidden = !sweep;
  const playback =
    sweep &&
    mountSweep(strip, sweep, preset, (next) => {
      Object.assign(angles, { tilt: 0, rock: 0, rotate: 0 });
      settings = { ...settings, ...next, console: { ...next.console, mode: settings.console.mode } };
      refresh();
    });
  const mode = get<HTMLSelectElement>('#mode');
  LABELS.forEach((text, i) => mode.add(new Option(text, String(i))));
  mode.onchange = () => {
    settings.console = { ...settings.console, mode: Number(mode.value) as VolumetricSettings['console']['mode'] };
    refresh();
  };
  const patch = get<HTMLSelectElement>('#patch');
  patch.add(new Option('Off', 'off'));
  if (region.id === 'breast-left-hra') patch.add(new Option('Analytic cyst', 'cyst'));
  if (region.id === 'abdomen-s1233') patch.add(new Option('Analytic calculus', 'calculus'));
  for (const item of region.patches) patch.add(new Option(item.title, item.id));
  patch.onchange = () => {
    const value = patch.value;
    settings.analytic = value === 'cyst' || value === 'calculus' ? value : undefined;
    settings.patchId = region.patches.some((item) => item.id === value) ? value : undefined;
    refresh();
  };
  const focus = get<HTMLInputElement>('#focus');
  focus.parentElement!.hidden = !preset.displayZoomWindowMm;
  focus.onchange = () => {
    settings.windowMm = focus.checked ? preset.displayZoomWindowMm! : cartesian(toPose(settings.pose));
    refresh();
  };
  const probe = get('#probe');
  const sync: (() => void)[] = [];
  function range(
    parent: HTMLElement,
    name: string,
    suffix: string,
    min: number,
    max: number,
    step: number,
    read: () => number,
    change: (value: number) => void,
  ) {
    const row = document.createElement('div');
    row.className = 'volume-range';
    row.innerHTML = '<label></label><span></span><input type="range">';
    const label = row.querySelector('label')!,
      input = row.querySelector('input')!;
    label.textContent = name;
    label.htmlFor = input.id = 'range-' + sync.length;
    Object.assign(input, { min, max, step });
    input.oninput = () => {
      change(input.valueAsNumber);
      refresh();
    };
    sync.push(() => {
      const value = read(),
        text = value.toFixed(step === 1 ? 0 : step === 0.01 ? 2 : 1) + suffix;
      input.value = String(value);
      input.setAttribute('aria-valuetext', text);
      row.querySelector('span')!.textContent = text;
    });
    parent.append(row);
    return row;
  }
  function adjust(values: Partial<Pose>) {
    settings.pose = { ...toPose(settings.pose), ...values };
    if (values.fieldDepthMm) settings.windowMm = cartesian(toPose(settings.pose));
  }
  for (const key of ['tilt', 'rock', 'rotate'] as const) {
    const max = key === 'rotate' ? 180 : 70;
    range(
      probe,
      key[0]!.toUpperCase() + key.slice(1),
      '°',
      -max,
      max,
      1,
      () => angles[key],
      (n) => (angles[key] = n),
    );
  }
  range(
    probe,
    'Compression',
    ' mm',
    0,
    9,
    0.1,
    () => settings.pose.compression ?? 0,
    (n) => adjust({ compression: n, gelFilmMm: gelThickness(n) }),
  );
  range(
    probe,
    'Depth',
    ' mm',
    15,
    Math.max(260, preset.pose.fieldDepthMm),
    1,
    () => settings.pose.fieldDepthMm,
    (n) => adjust({ fieldDepthMm: n }),
  );
  probe.insertAdjacentHTML(
    'beforeend',
    '<button>Reset pose</button><label class="volume-free"><input type="checkbox"> Free 6-DOF</label>',
  );
  get('#probe button').onclick = () => {
    Object.assign(angles, { tilt: 0, rock: 0, rotate: 0 });
    settings.pose = preset.pose;
    settings.windowMm = preset.windowMm;
    refresh();
  };
  const free = get<HTMLInputElement>('.volume-free input');
  free.onchange = () => {
    adjust({ free: free.checked, facesBody: true, seatingMm: undefined });
    refresh();
  };
  const axes = ['X', 'Y', 'Z'].map((axis, i) =>
    range(
      probe,
      axis + ' position',
      ' mm',
      -100,
      100,
      1,
      () => settings.pose.contact[i]! - preset.pose.contact[i]!,
      (n) =>
        adjust({
          contact: vec(settings.pose.contact.map((x, j) => (i === j ? preset.pose.contact[i]! + n : x))),
        }),
    ),
  );
  for (const [key, label, suffix, min, max, step] of [
    ['gain', 'Gain', ' dB', -30, 25, 0.5],
    ['dynamicRange', 'Dynamic range', ' dB', 25, 85, 1],
    ['frequency', 'Frequency', ' MHz', 2, 18, 0.1],
    ['tgc', 'TGC', ' dB/cm', 0, 25, 0.1],
    ['speckleMix', 'Speckle mix', '', 0, 1, 0.01],
  ] as const)
    range(
      get('#console'),
      label,
      suffix,
      min,
      max,
      step,
      () => settings.console[key],
      (n) => (settings.console = { ...settings.console, [key]: n }),
    );
  const status = get('[role=status]'),
    retry = get('#retry');
  let frame = 0,
    generation = 0;
  const moved = () => Boolean(angles.tilt || angles.rock || angles.rotate);
  function refresh() {
    cancelAnimationFrame(frame);
    host.dataset.drawn = 'false';
    host.dataset.patch = patch.value = settings.patchId ?? settings.analytic ?? 'off';
    mode.value = String(settings.console.mode);
    free.checked = !!settings.pose.free;
    axes.forEach((row) => (row.hidden = !free.checked));
    focus.checked = settings.windowMm.join() === preset.displayZoomWindowMm?.join();
    sync.forEach((fn) => fn());
    playback?.update(settings, moved(), false);
    for (const field of host.querySelectorAll('fieldset')) field.disabled = !live;
    if (!live) return;
    const { engine, scene, id } = live;
    frame = requestAnimationFrame(() => {
      try {
        const { seated, lesion } = drawScan(
          engine,
          id,
          region,
          { ...settings, interruptedReceiver: preset.interruptedReceiver },
          angles,
        );
        scene.update(seated, engine.profile, lesion);
        const label =
          fidelity && settings.console.mode === 0 && settings.console.elevation !== preset.console.elevation
            ? 'Comparison B-mode'
            : LABELS[settings.console.mode]!;
        scan.setAttribute('aria-label', label);
        const caption = get('figcaption'),
          dimensions = document.createElement('span');
        caption.textContent = label + ' ';
        dimensions.textContent =
          (region.fine ? '320 × 448' : '320 × 384') +
          ' beams × samples · ' +
          engine.profile.apertureFraction.toLocaleString(undefined, {
            style: 'percent',
            maximumFractionDigits: 0,
          }) +
          ' coupled';
        caption.append(dimensions);
        host.dataset.drawn = 'true';
        playback?.update(settings, moved(), true);
      } catch (error) {
        fail(error);
      }
    });
  }
  function release() {
    generation++;
    cancelAnimationFrame(frame);
    live?.engine.dispose();
    live?.scene.dispose();
    live = undefined;
  }
  function fail(error: unknown) {
    release();
    playback?.stop();
    status.hidden = retry.hidden = false;
    status.textContent = error instanceof Error ? error.message : 'Regional anatomy could not be loaded.';
    refresh();
  }
  async function load() {
    release();
    const token = generation;
    retry.hidden = true;
    status.hidden = false;
    status.textContent = 'Loading regional anatomy…';
    get('figure:last-child span').textContent = part ? part.replaceAll('-', ' ') + ' · display only' : '';
    refresh();
    try {
      const assets = await files.load(region, variant);
      if (token !== generation) return;
      const engine = fidelity ? new FidelityEngine(scan) : new AcousticEngine(scan);
      try {
        const scene = new AnatomyScene(assets.three, twin, drag);
        live = { engine, scene, id: runId };
        installRegion(engine, runId, assets);
        const show = inspectSurfaces(assets.displays, part, region, landmarks);
        scene.install(runId, show.meshes, new ContactSurface(assets.skins), show.center, show.distance);
        scene.select(runId);
        alignScene(scene, region);
        status.hidden = true;
        refresh();
      } catch (error) {
        if (!live) engine.dispose();
        throw error;
      }
    } catch (error) {
      if (token === generation) fail(error);
    }
  }
  retry.onclick = load;
  void load();
  return () => {
    release();
    playback?.stop();
  };
}

const main = document.querySelector('main')!;
const files = regionalAssets();
let dispose: (() => void) | undefined;
function show(manifest: MountedStudy) {
  dispose?.();
  dispose = undefined;
  const [route, query] = location.hash.split('?');
  const params = new URLSearchParams(query);
  const all = [...manifest.presets, ...(manifest.exploratory ?? [])];
  const requested = all.find((p) => p.id === params.get('view'));
  const opening = all.find((p) => p.id === 'pregnancy-mid-normal--four-chamber') ?? all[0];
  const region = manifest.regions.find(
    (r) => r.id === (params.get('region') ?? (requested ?? opening)?.regionId),
  );
  const preset = requested ?? (params.has('region') ? all.find((p) => p.regionId === region?.id) : opening);
  if (
    (route && route !== '#/volumetric') ||
    params.has('saved') ||
    !region ||
    !preset ||
    preset.regionId !== region.id ||
    (params.has('view') && !requested)
  ) {
    main.innerHTML =
      '<p role="alert">This regional bundle has no preset matching the requested address.</p><a href="#/volumetric">Browse regional presets</a>';
    return;
  }
  const renderer =
    manifest.fidelity === 3
      ? import.meta.env.VITE_FIDELITY_RENDERER
      : import.meta.env.VITE_VOLUMETRIC_RENDERER;
  if (manifest.renderer !== renderer) {
    main.innerHTML = '<p role="alert">This bundle requires its matching Workbench renderer.</p>';
    return;
  }
  main.innerHTML = `<article class="volume-workspace"><header><h1></h1></header>
   <div class="volume-selectors">
    <div class="volume-field"><label for="region">Region</label><select id="region"></select></div>
    <label>Find a Protocol View <input type="search"></label>
    <div class="volume-field"><label for="preset">Preset</label><select id="preset"></select></div>
   </div><section class="volume-scanner"></section></article>`;
  main.querySelector('h1')!.textContent = isGuidedStudy(reviewSession?.volumetric)
    ? 'Guided study · Fetal heart'
    : 'Regional study';
  const regions = main.querySelector<HTMLSelectElement>('#region')!;
  const presets = main.querySelector<HTMLSelectElement>('#preset')!;
  const search = main.querySelector('input')!;
  for (const r of manifest.regions) regions.add(new Option(r.title, r.id));
  regions.value = region.id;
  function filter() {
    presets.replaceChildren();
    for (const r of manifest.regions) {
      const group = document.createElement('optgroup');
      group.label = r.title;
      for (const p of all) {
        if (
          p.regionId === r.id &&
          (p === preset ||
            [p.id, p.title, p.family, p.openCue].join(' ').toLowerCase().includes(search.value.toLowerCase()))
        )
          group.append(new Option(p.title + ' · ' + p.disposition, p.id));
      }
      if (group.children.length) presets.add(group);
    }
    presets.value = preset!.id;
  }
  search.oninput = filter;
  filter();
  function navigate(view: string) {
    location.hash = '#/volumetric?' + new URLSearchParams({ view });
  }
  regions.onchange = () => navigate(all.find((p) => p.regionId === regions.value)!.id);
  presets.onchange = () => navigate(presets.value);
  dispose = scanner(main.querySelector('section')!, region, preset, files, manifest.fidelity === 3);
}

async function start() {
  main.innerHTML = '<p role="status">Loading regional volumes…</p>';
  try {
    await loadSession();
    const manifest = await regionalManifest();
    if (!manifest) throw Error('Study unavailable');
    show(manifest);
    window.onhashchange = () => show(manifest);
  } catch {
    main.innerHTML =
      '<p role="alert">The mounted regional manifest could not be loaded.</p><button>Retry</button>';
    main.querySelector('button')!.onclick = start;
  }
}
void start();
