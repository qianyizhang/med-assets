"""Patch the isolated standalone echo copy while preserving its frozen originals."""

import json
from pathlib import Path
from shutil import copyfile

HANDLERS = Path(__file__).with_name("standalone_echo")


def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Standalone echo source anchor differs at {old[:105]!r}")
    return source.replace(old, new, 1)


def patch(stage, relative, edits):
    path = stage / relative
    original = path.read_text()
    for old, new in edits:
        original = replace(original, old, new)
    path.write_text(original)


def patch_heart(stage):
    patch(stage, "heart-view.js", (
        ("import {renderScene} from './heart-scene.js';",
         "import {renderScene} from './heart-scene.js';\n"
         "import {bmodeCalibration} from './heart-poses.js';\n"
         "import {inSector, paintWidth, registeredIvc, registeredIvcPlane} from './registered-measurements.js';"),
        ("  let previousPhase;", "  let previousPhase, previousModelKey, recorded;"),
        ("    render({phase = 0, tilt = 0, overlay = false, yaw = 31, pitch = -14, viewId = 'a4c'} = {}) {\n"
         "      const phaseChanged = phase !== previousPhase;",
         """    evidence: () => recorded,
    render({phase = 0, tilt = 0, overlay = false, yaw = 31, pitch = -14, viewId = 'a4c',
      acquisition, geometryEpoch = 0, respiratorySeconds = 0, ivcMinimumMm = 7, ivcActive = false} = {}) {
      if (acquisition?.status !== 'ready') {
        recorded = undefined;
        const clear = (ink, width, height) => {
          ink.fillStyle = '#10191e';
          ink.fillRect(0, 0, width, height);
          ink.fillStyle = '#e0ebe8';
          ink.font = '16px system-ui';
          ink.fillText(acquisition?.status === 'loading' ? 'Loading registered section…' : 'Section unavailable', 20, 32);
        };
        sceneViewport(clear);
        sectionViewport(clear);
        return null;
      }
      const ivc = viewId === 'subcostal-ivc' && ivcActive;
      const modelKey = ivc ? [geometryEpoch, respiratorySeconds, ivcMinimumMm].join('/') : geometryEpoch;
      const phaseChanged = phase !== previousPhase || modelKey !== previousModelKey;"""),
        ("      if (phaseChanged) frame = heartFrame(phase);",
         """      if (phaseChanged) frame = heartFrame(phase, ivc
        ? {respiratorySeconds, ivcMinimumMm, ivcProfile: 'standalone'} : {});
      previousModelKey = modelKey;"""),
        ("      const planeChanged = (tilt !== plane?.tilt || viewId !== plane?.id);",
         "      const planeChanged = (tilt !== plane?.tilt || viewId !== plane?.id || ivc !== recorded?.ivc);"),
        ("      if (planeChanged) plane = probePlane(tilt, viewId);",
         "      if (planeChanged) plane = ivc ? registeredIvcPlane(tilt) : probePlane(tilt, viewId);"),
        ("      sceneViewport((ink, width, height) => renderScene(ink, width, height, frame, plane, cut, overlay, yaw, pitch));\n"
         "      sectionViewport((ink, width, height) => renderEcho(ink, width, height, plane, cut, frame.motion, overlay));",
         """      const renderId = [viewId, tilt, phase, modelKey].join('/');
      const widthMark = ivc && registeredIvc({phase,tilt,respiratorySeconds,ivcMinimumMm},{frame,plane,cut});
      let visibleTargets, overlayTargets = [], bmode, heart;
      sceneViewport((ink, width, height) => {
        renderScene(ink, width, height, frame, plane, cut, overlay, yaw, pitch,
          widthMark?.visibility?.status === 'clear' ? widthMark : undefined);
        heart = renderId;
      });
      sectionViewport((ink, width, height) => {
        overlayTargets = renderEcho(ink, width, height, plane, cut, frame.motion, overlay);
        visibleTargets = Object.entries(cut.chambers).filter(([,part]) =>
          part.lumen.some(loop => loop.some(point => inSector(point,plane)))).map(([name]) => name);
        for (const {name,points} of cut.valveCuts) {
          if (!visibleTargets.includes(name) && points.some(point => inSector(point,plane))) visibleTargets.push(name);
        }
        if (widthMark?.visibility?.status === 'clear') {
          const raster = bmodeCalibration(plane), fit = Math.min(width/raster.width,height/raster.height);
          const point = ([x,y]) => [(width-raster.width*fit)/2+fit*(raster.center+x*raster.scale),
            (height-raster.height*fit)/2+fit*(raster.tip+y*raster.scale)];
          paintWidth(ink,widthMark.tips.map(point));
        }
        bmode = renderId;
      });
      recorded = {plane, cut, frame, visibleTargets, overlayTargets, renderId, bmode, heart, ivc, widthMark};"""),
    ))
    patch(stage, "heart-echo.js", (
        ("    const lumen = slice.chambers[name].lumen;", "    const lumen = slice.chambers[name]?.lumen ?? [];"),
    ))
    patch(stage, "heart-scene.js", (
        ("import {CARDIAC_VIEWS, probePlane} from './heart-poses.js';",
         "import {CARDIAC_VIEWS, probePlane} from './heart-poses.js';\n"
         "import {paintWidth} from './registered-measurements.js';"),
        ("export function renderScene(ink, width, height, frame, plane, cut, overlay, yaw, pitch) {",
         "export function renderScene(ink, width, height, frame, plane, cut, overlay, yaw, pitch, widthMark) {"),
        ("  if (capInFront) cap(ink, plane, project, cut, overlay, width, height);\n  probeBody(ink, plane, project);",
         "  if (capInFront) cap(ink, plane, project, cut, overlay, width, height);\n"
         "  if (widthMark) paintWidth(ink,widthMark.tips.map(point => project.point(plane.world(...point)).slice(0,2)));\n"
         "  probeBody(ink, plane, project);"),
    ))


def patch_torso(stage):
    record = Path(__file__).resolve().parents[3] / "models/cardiac_echo_chest/ports.json"
    digests = {name: port["sha256"] for name, port in json.loads(record.read_text())["assets"].items()}
    patch(stage, "torso/torso-view.js", (
        ("import {bodyPoint, bodyDirection, heartAxes, heartOrigin} from './registration.js';",
         "import {bodyPoint, bodyDirection, heartAxes, heartOrigin} from './registration.js';\n"
         "import {installChestVisibility} from '../chest-visibility.js';"),
        ("export function loadTorsoParts() {", f"const torsoDigests = {json.dumps(digests)};\n\nexport function loadTorsoParts() {{"),
        ("  function update(frame) {\n    for", "  function update(frame) {\n    const seen = new Set();\n    for"),
        ("      drawShell(name, chamber.wall, chamberColors[name]);",
         """      const key = name;
      if (!chamber.wall.length) continue;
      drawShell(key, chamber.wall, chamberColors[name]);
      seen.add(key);"""),
        ("      vessel.wall.forEach((rings, index) => drawShell(name + '/' + index, rings, venous ? '#627c91' : '#aa6760'));",
         """      vessel.wall.forEach((rings, index) => {
        const key = name + '/' + index;
        if (!rings.length) return;
        drawShell(key, rings, venous ? '#627c91' : '#aa6760');
        seen.add(key);
      });"""),
        ("      drawShell(`${valve} valve cusp ${++ordinal[name]}`, rings, valveColors[name], false);\n    }\n  }\n  update(initial);",
         """      const key = `${valve} valve cusp ${++ordinal[name]}`;
      drawShell(key, rings, valveColors[name], false);
      seen.add(key);
    }
    for (const [key, {mesh}] of shells) mesh.visible = seen.has(key);
  }
  update(initial);"""),
        ("export async function createTorsoView(canvas) {\n  const parts = await loadTorsoParts();",
         """export async function createTorsoView(canvas) {
  const names = ['skin', 'bones', 'cartilage'];
  const packed = new WeakMap();
  function publish(attempts) {
    const parts = {};
    attempts.forEach((geometry,i) => {
      if (!geometry) return;
      if (!packed.has(geometry)) packed.set(geometry, {
        positions: geometry.getAttribute('position').array,
        indices: geometry.index.array,
      });
      parts[names[i]] = packed.get(geometry);
    });
    installChestVisibility(parts);
  }
  async function loaded(prior = []) {
    const attempts = await Promise.allSettled(names.map((name,i) => {
      if (prior[i]) return prior[i];
      const url = new URL(name + '.raw', import.meta.url);
      if (prior.length) url.searchParams.set('retry',String(Math.floor(performance.now())));
      return loadMesh('registered-' + name,url,torsoDigests[name]);
    }));
    const missing = names.filter((_, i) => attempts[i].status === 'rejected');
    const ready = attempts.map(result => result.value);
    publish(ready);
    return {missing,ready};
  }
  let acquired = await loaded();
  const parts = acquired.ready;
  const geometryOrEmpty = geometry => geometry ?? new THREE.BufferGeometry();"""),
        ("  const [skinGeometry,boneGeometry,cartilageGeometry] = parts;",
         "  let [skinGeometry,boneGeometry,cartilageGeometry] = parts.map(geometryOrEmpty);"),
        ("  const cardiac = createRegisteredHeart(patient), rig = scanRig(patient);",
         "  const cardiac = createRegisteredHeart(patient, {chambers:{},vessels:{},details:[]}), rig = scanRig(patient);"),
        ("  let width, height, previousId, previousTilt, previousPhase, previousReveal;\n  return {\n"
         "    render({viewId = 'a4c', phase = 0, tilt = 0, yaw = 12, pitch = 2, zoom = 1, close = false, reveal = true, frame} = {}) {",
         """  let width, height, previousId, previousTilt, previousFrame, previousReveal, recorded;
  return {
    evidence: () => recorded,
    availability: () => ({status: acquired.missing.length ? 'unavailable' : 'ready', missing: acquired.missing}),
    async retry() {
      acquired = await loaded(acquired.ready);
      [skinGeometry,boneGeometry,cartilageGeometry] = acquired.ready.map(geometryOrEmpty);
      skin.geometry = skinDepth.geometry = skinGeometry;
      bone.geometry = boneGeometry;
      cartilage.geometry = cartilageGeometry;
      previousId = previousReveal = undefined;
    },
    render({viewId = 'a4c', phase = 0, tilt = 0, yaw = 12, pitch = 2, zoom = 1, close = false,
      reveal = true, frame, renderId, measuredPlane} = {}) {"""),
        ("        surfaceOpacity(skinGeometry,contact,reveal);\n        bone.visible = cartilage.visible = cardiac.group.visible = rig.fan.visible = reveal;",
         """        if (!acquired.missing.includes('skin')) surfaceOpacity(skinGeometry,contact,reveal);
        skin.visible = skinDepth.visible = !acquired.missing.includes('skin');
        bone.visible = reveal && !acquired.missing.includes('bones');
        cartilage.visible = reveal && !acquired.missing.includes('cartilage');"""),
        ("      if (previousId !== viewId || previousTilt !== tilt) {\n        rig.setPlane(probePlane(tilt,viewId));",
         """      const plane = measuredPlane ?? probePlane(tilt, viewId);
      const beamKey = [tilt,...plane.down].join('/');
      if (previousId !== viewId || previousTilt !== beamKey) {
        rig.setPlane(plane);"""),
        ("        previousId=viewId; previousTilt=tilt;", "        previousId=viewId; previousTilt=beamKey;"),
        ("    const target = vector(bodyPoint(CARDIAC_VIEWS[plane.id].target));",
         "    const aim = CARDIAC_VIEWS[plane.id].target;\n"
         "    const aimDistance = Math.hypot(...aim.map((value,i)=>value-plane.origin[i]));\n"
         "    const target = vector(bodyPoint(plane.world(0,aimDistance)));"),
        ("      if (reveal && previousPhase !== phase) {\n        cardiac.update(frame ?? heartFrame(phase));\n        previousPhase = phase;\n      }",
         """      cardiac.group.visible = reveal && Boolean(frame);
      rig.fan.visible = reveal && acquired.missing.length === 0;
      rig.probe.visible = !acquired.missing.includes('skin');
      if (reveal && frame && previousFrame !== frame) {
        cardiac.update(frame);
        previousFrame = frame;
      }
      recorded = {viewId, phase, renderId: frame && renderId, bodyContact: contact,
        bodyDirection: bodyDirection(plane.down), bodyRight: bodyDirection(plane.right),
        marker: rig.markerInBody(), missing: acquired.missing};"""),
        ("  return {fan,setPlane};",
         """  return {fan, probe,setPlane, markerInBody: () => {
    const marker = new THREE.Vector3(10.2, 11.1, 1.1);
    probe.updateMatrix();
    return marker.applyMatrix4(probe.matrix).toArray();
  }};"""),
    ))


def apply_runtime(stage_cardiac: Path):
    """Apply read-only source overlays to the caller's isolated cardiac directory."""
    stage = stage_cardiac.resolve()
    frozen = Path(__file__).resolve().parents[1] / "cardiac"
    if stage == frozen:
        raise ValueError("The standalone runtime must be generated in an isolated copy")
    for path in HANDLERS.glob("*.js"):
        copyfile(path, stage / path.name)
    patch_heart(stage)
    patch_torso(stage)
    patch_shell(stage)
    patch_measurements(stage)


def patch_shell(stage):
    patch(stage, "index.html", (
        ('  <p id="error" role="status" hidden></p>',
         '  <p id="error" role="status"></p><button id="retry-acquisition" type="button" hidden>Retry acquisition</button>'),
    ))
    patch(stage, "echo.js", (
        ("let view, torso, workbench, motionAt;", """let view, torso, workbench, motionAt, geometryAPI;
let torsoState = {status:'loading', missing:[]};
let geometryEpoch = 0, retryPending = false, renderMs = 0;
let acquisition = {status:'loading', missing:[]};
state.respiratorySeconds = 0;
state.ivcMinimumMm = 7;
state.ivcActive = false;
const scopeNotes = {
  a5c: 'Follow the LV outflow. Use aortic short axis to inspect all three cusps during ejection.',
  plax: 'Follow the LV inlet, outflow and proximal aorta. Use aortic short axis for the full cusp arrangement.',
  'subcostal-4c': 'Inspect the four chambers and septum. The modeled section supports chamber relationships.',
};"""),
        ("function draw() {\n  const frame = view?.render(state);\n"
         "  if (mode === 'pose') torso?.render({...state, ...torsoOrbit, ...torsoDisplay, frame});",
         """function syncAcquisition() {
  const heart = geometryAPI?.heartGeometryAvailability(state.viewId) ?? {status:'loading', missing:[]};
  const {status} = heart;
  acquisition = {status, missing:heart.missing};
  const ready = status === 'ready';
  for (const id of ['play','overlay','tilt','reset','flow']) el(id).disabled = !ready;
  if (!ready && playing) playback(false);
  el('section').dataset.acquisitionStatus = status;
  const subject = CARDIAC_VIEWS[state.viewId].label;
  const name = status === 'ready' ? 'Simulated B-mode · ' + subject
    : status === 'loading' ? 'Loading registered section · ' + subject : 'Section unavailable · ' + subject;
  if (el('section').getAttribute('aria-label') !== name) el('section').setAttribute('aria-label', name);
  el('torso').dataset.acquisitionStatus = torsoState.status;
  const unavailable = status === 'unavailable';
  const error = unavailable ? 'Registered section unavailable. Acquired examples remain available.' : '';
  if (el('error').textContent !== error) el('error').textContent = error;
  el('retry-acquisition').hidden = !unavailable && torsoState.status !== 'unavailable';
  el('retry-acquisition').disabled = retryPending;
  return ready;
}

function draw() {
  const start = performance.now();
  syncAcquisition();
  const frame = view?.render({...state, acquisition, geometryEpoch});
  const evidence = view?.evidence();
  if (mode === 'pose') torso?.render({...state, ...torsoOrbit, ...torsoDisplay, frame,
    renderId:evidence?.renderId, measuredPlane:evidence?.plane});"""),
        ("  el('tilt').setAttribute('aria-valuetext', state.tilt + ' degrees');",
         """  el('tilt').setAttribute('aria-valuetext', state.tilt + ' degrees');
  renderMs = performance.now() - start;"""),
        ("  el('read-view').textContent = readings[state.viewId];",
         """  el('read-view').textContent = scopeNotes[state.viewId] ?? readings[state.viewId];
  el('pose-note').title = 'Close-up centers the probe on its registered skin contact.';"""),
        ("  import('./torso/torso-view.js').then(async ({createTorsoView}) => {\n"
         "    torso = await createTorsoView(el('torso'));\n"
         "    el('torso-status').hidden = true;\n"
         "    draw();\n"
         "  }).catch(() => { el('torso-status').textContent = 'Torso unavailable. Heart section and acquired examples remain available.'; });\n"
         "  const [{createHeartView}, {cardiacMotion}] = await Promise.all([",
         """  const torsoModule = import('./torso/torso-view.js');
  async function ensureTorso() {
    try {
      if (torso) await torso.retry();
      else torso = await (await torsoModule).createTorsoView(el('torso'));
      torsoState = torso.availability();
    } catch {
      torsoState = {status:'unavailable', missing:['torso']};
    }
    const note = el('torso-status');
    note.hidden = torsoState.status === 'ready';
    note.textContent = torsoState.status === 'ready' ? '' : 'Torso unavailable. Heart section and acquired examples remain available.';
  }
  const torsoLoad = ensureTorso();
  const [{createHeartView}, api] = await Promise.all(["""),
        ("  motionAt = cardiacMotion;",
         """  geometryAPI = api;
  motionAt = api.cardiacMotion;"""),
        ("    workbench = createMeasureWorkbench({root: el('measureWorkbench'), section: el('section'), getState: () => state, onSeek: p => seek(p*1000)});",
         """    workbench = createMeasureWorkbench({
      root:el('measureWorkbench'), section:el('section'), getState:() => state, onSeek:p => seek(p*1000),
      acquisition: () => acquisition, evidence: () => view.evidence(), geometryEpoch: () => geometryEpoch,
      onRespiration(seconds, minimum, active) {
        if (state.respiratorySeconds === seconds && state.ivcMinimumMm === minimum && state.ivcActive === active) return;
        state.respiratorySeconds = seconds;
        state.ivcMinimumMm = minimum;
        state.ivcActive = active;
        draw();
      },
    });"""),
        ("  draw();\n  el('play').disabled = false;\n  playback(!reduceMotion.matches && !document.hidden);",
         """  window.echoAcquisition = Object.freeze({
    snapshot() {
      const saved = view?.evidence();
      const body = mode === 'pose' ? torso?.evidence() : undefined;
      const plane = saved?.plane;
      return structuredClone({
        viewId:state.viewId, phase:state.phase, tilt:state.tilt, mode, variant:'normal',
        respiratorySeconds:state.respiratorySeconds, ivcMinimumMm:state.ivcMinimumMm,
        acquisition, visibleTargets:saved?.visibleTargets ?? [], overlayTargets:saved?.overlayTargets ?? [],
        ivcExercise:state.ivcActive && state.viewId==='subcostal-ivc',
        cut:saved?.cut,
        plane:plane && Object.fromEntries(Object.entries(plane).filter(([,value]) => typeof value !== 'function')),
        renderIds:{bmode:saved?.bmode, heart:saved?.heart, torso:body?.renderId},
        torso:{...body,...torsoState}, measurement:workbench?.evidence(),
        renderMs:{milliseconds:renderMs,width:el('section').clientWidth,height:el('section').clientHeight},
      });
    },
  });
  el('retry-acquisition').onclick = async () => {
    if (retryPending) return;
    const moveFocus = document.activeElement === el('retry-acquisition');
    retryPending = true;
    playback(false);
    el('retry-acquisition').disabled = true;
    try {
      await Promise.allSettled([
        geometryAPI.retryHeartGeometry(state.viewId),
        torsoState.status === 'unavailable' ? ensureTorso() : undefined,
      ]);
      geometryEpoch++;
    } finally {
      retryPending = false;
      draw();
      if (moveFocus && el('retry-acquisition').hidden) el('window').focus();
    }
  };
  draw();
  await Promise.allSettled([geometryAPI.initializeHeartGeometry(), torsoLoad]);
  geometryEpoch++;
  draw();
  playback(acquisition.status === 'ready' && !reduceMotion.matches && !document.hidden);"""),
        ("  el('error').hidden = false;\n  el('error').textContent = 'Heart model unavailable. You can still inspect the acquired cine and scrub its cycle.';",
         """  el('error').textContent = 'Heart model unavailable. Acquired examples remain available.';
  el('section').dataset.acquisitionStatus = 'unavailable';"""),
    ))


def patch_measurements(stage):
    patch(stage, "measure/workbench.js", (
        ("import { caliperPanel, movementPanel, volumePanel } from './sections.js';",
         "import { caliperPanel, movementPanel, volumePanel } from './sections.js';\n"
         "import { respiratoryPanel } from '../respiratory-panel.js';"),
        ("export function createMeasureWorkbench({ root, section, getState, onSeek }) {",
         "export function createMeasureWorkbench({ root, section, getState, onSeek, acquisition, evidence, geometryEpoch, onRespiration }) {"),
        ("  const context = { section, getState, onSeek, state: getState(), diameter: 2.05, rap: 3, linear: {} };",
         """  let measurement;
  const context = {section, getState, onSeek, acquisition, evidence, geometryEpoch, onRespiration,
    state:getState(), diameter:2.05, registeredDiameter:null, rap:3, linear:{},
    report(value) { measurement = value; },
  };"""),
        ("  let currentView, updatePanel;",
         "  let currentView, updatePanel, mountedStatus, mountedEpoch;"),
        ("    updatePanel = null;\n    if (spectra[id])",
         """    updatePanel = null;
    measurement = undefined;
    mountedStatus = acquisition().status;
    mountedEpoch = geometryEpoch();
    if (id !== 'ivc' && context.state.ivcActive)
      onRespiration(context.state.respiratorySeconds, context.state.ivcMinimumMm, false);
    if (mountedStatus !== 'ready') {
      panel.textContent = mountedStatus === 'loading' ? 'Loading registered anatomy…' : 'This acquisition is unavailable for measurement.';
      return;
    }
    if (spectra[id])"""),
        ("    else if (id === 'tapse' || id === 'ivc') movementPanel(panel, id, context);",
         "    else if (id === 'ivc') updatePanel = respiratoryPanel(panel, context);\n"
         "    else if (id === 'tapse') movementPanel(panel, id, context);"),
        ("  return {\n    update(state)",
         "  return {\n    evidence: () => details.open ? measurement : undefined,\n    update(state)"),
        ("      openView();\n    }\n  };\n  return {",
         "      openView();\n    } else if (context.state.ivcActive) {\n"
         "      onRespiration(context.state.respiratorySeconds, context.state.ivcMinimumMm, false);\n"
         "    }\n  };\n  return {"),
        ("      if (currentView !== state.viewId) openView();\n      else if (updatePanel) updatePanel(state);",
         "      if (currentView !== state.viewId) openView();\n"
         "      else if (mountedStatus !== acquisition().status || mountedEpoch !== geometryEpoch()) mountTask();\n"
         "      else if (updatePanel) updatePanel(state);"),
    ))
    patch(stage, "measure/sections.js", (
        ("import { caliperTargets } from './protocol.js';",
         "import { caliperTargets } from './protocol.js';\n"
         "import { caliperStructure, caliperTarget, inSector, validateCaliper } from '../registered-measurements.js';\n"
         "import {checkAcousticTargets} from '../chest-visibility.js';"),
        ("  const rings = geometry.heartFrame(phase).chambers[name].lumen;",
         "  const rings = geometry.heartFrame(phase).chambers[name]?.lumen;\n"
         "  if (!rings?.length) return [];"),
        ("export function chamberTrace(phase, id, name) {",
         "export function chamberTrace(phase, id, name, field = geometry.probePlane(0,id)) {"),
        ("  if (!poly?.length || annulus.length < 2) return null;",
         """  if (field.id !== id || !poly?.length || annulus.length < 2 || !annulus.every(p => inSector(p,field))
      || !poly.every(p => inSector(p,field))) return null;"""),
        ("  return diskTrace(poly, base);\n}\nfunction drawContour",
         """  const trace = diskTrace(poly, base);
  return trace && {...trace,viewId:id};
}
export function geometricBiplane(phase,name,views=['a4c','a2c'],fieldFor=id=>geometry.probePlane(0,id)) {
  if (views.length !== 2 || !views.includes('a4c') || !views.includes('a2c')) return null;
  const traces = views.map(id => chamberTrace(phase,id,name,fieldFor(id)));
  return traces.every(trace => trace?.widths.length === 20) ? traces : null;
}
function visibilityForTrace(trace,field) {
  return {viewId:trace.viewId, contour:checkAcousticTargets(field,trace.poly),
    disks:checkAcousticTargets(field,trace.segments.flat()),tips:checkAcousticTargets(field,[trace.base,trace.tip])};
}
function acquiredContours(traces,fieldFor) {
  if (!traces?.length) return {status:'unavailable',reason:'missing-or-cropped-contour',views:[]};
  const views = traces.map(trace=>visibilityForTrace(trace,fieldFor(trace.viewId)));
  const rays = views.flatMap(({contour,disks,tips})=>[contour,disks,tips]);
  const failed = rays.find(result=>result.status !== 'clear');
  return {status:failed ? 'unavailable' : 'qualified',reason:failed?.reason,views};
}
export function biplaneAcquisition(phase,name,views=['a4c','a2c'],fieldFor=id=>geometry.probePlane(0,id)) {
  return acquiredContours(geometricBiplane(phase,name,views,fieldFor),fieldFor);
}
export function registeredBiplane(phase,name,views=['a4c','a2c'],fieldFor=id=>geometry.probePlane(0,id)) {
  const traces = geometricBiplane(phase,name,views,fieldFor);
  return acquiredContours(traces,fieldFor).status === 'qualified' ? traces : null;
}
function drawContour"""),
        ("      ? ['a4c', 'a2c'].map((v) => chamberTrace(p, v, name))",
         "      ? geometricBiplane(p,name) ?? []"),
        ("  if (es.some((t) => !t) || ((isLV || isRV) && ed.some((t) => !t))) {",
         "  if (!es.length || es.some(t => !t) || ((isLV || isRV) && (!ed.length || ed.some(t => !t)))) {"),
        ("    host.replaceChildren(\n      document.createTextNode(\n        'The required model contour or annular intersection is unavailable for this measurement.',\n      ),\n    );",
         """    host.querySelector('output').textContent = 'The required model contour or annular intersection is unavailable.';
    context.report({kind:id,status:'unavailable',reason:'missing-or-cropped-contour'});"""),
        ("    printValues(host.querySelector('output'), result);",
         """    const fieldFor = viewId => geometry.probePlane(0,viewId);
    const esEvidence = acquiredContours(es,fieldFor);
    const edEvidence = isLV || isRV ? acquiredContours(ed,fieldFor) : null;
    const held = [esEvidence,edEvidence].find(item=>item?.status === 'unavailable');
    const acquired = {status:held ? 'unavailable' : 'qualified',reason:held?.reason,
      views:[...esEvidence.views,...(edEvidence?.views ?? [])],ed:edEvidence,es:esEvidence};
    const qualifier = held ? ['Geometric practice'] : [];
    printValues(host.querySelector('output'), [...qualifier,...result]);
    context.report({kind:id,status:held ? 'practice' : 'qualified',phase,traces:t,acquired,
      readouts:held ? [] : result,practiceReadouts:held ? result : []});"""),
        ("    host.querySelector('.mw-explain').textContent = note;\n  }\n  draw();\n}",
         """    if (held) note = (held.reason === 'cage-obstructed'
      ? 'Acquired measurement unavailable. Chest anatomy blocks required rays. '
      : 'Acquired measurement unavailable. Chest geometry is unavailable. ') + note;
    host.querySelector('.mw-explain').textContent = note;
  }
  draw();
}"""),
        ("  if (!ivc && (!ed || !es)) {\n    host.textContent = 'The lateral annulus is unavailable in the focused plane.';\n    return;\n  }",
         """  if (!ivc && (!ed || !es)) {
    host.querySelector('output').textContent = 'The lateral annulus is unavailable in the focused plane.';
    context.report({kind:id,status:'unavailable',reason:'missing-lateral-hinge'});
    return;
  }"""),
        ("  let minimum = 7;",
         """  if (!ivc && (samples.some(v => !Number.isFinite(v)) || !(excursion > 0))) {
    host.querySelector('output').textContent = 'No continuous visible annular track.';
    context.report({kind:id,status:'unavailable',reason:'interrupted-annular-track'});
    return;
  }
  const hingeVisibility = ivc ? null : checkAcousticTargets(geometry.probePlane(0,'rv-focused'),
    trackedHinges.filter(Boolean));
  let minimum = 7;"""),
        ("  const samples = ivc\n    ? null\n    : Array.from({ length: 101 }, (_, i) => {\n        const p = yAt(i / 100);",
         "  const trackedHinges = ivc ? [] : Array.from({length:101},(_,i)=>yAt(i/100));\n"
         "  const samples = ivc ? null : trackedHinges.map(p => {"),
        ("        : ['TAPSE ' + excursion.toFixed(1) + ' mm'],",
         "        : [hingeVisibility?.status==='clear' ? 'TAPSE ' + excursion.toFixed(1) + ' mm'\n"
         "          : 'Geometric practice · TAPSE ' + excursion.toFixed(1) + ' mm'],"),
        ("    host.querySelector('.mw-explain').textContent = ivc",
         """    if (!ivc) {
      const qualified = hingeVisibility.status === 'clear';
      context.report({kind:id,status:qualified ? 'qualified' : 'practice',ed,es,samples,
        excursionMm:qualified ? excursion : undefined,practiceExcursionMm:qualified ? undefined : excursion,
        acquired:{status:qualified ? 'qualified' : 'unavailable',reason:hingeVisibility.reason,visibility:hingeVisibility}});
    }
    host.querySelector('.mw-explain').textContent = ivc"""),
        ("    field,\n    tipX,",
         "    field, scanned, qualified, practiceAllowed,\n    tipX,"),
        ("    const task = savedMeasures[select.value];\n    accept.hidden = !task || !result;",
         """    const task = savedMeasures[select.value];
    const tips = scale ? points.map(point => [(point[0]-tipX)/scale,(point[1]-tipY)/scale]) : [];
    const assessed = task && result ? validateCaliper(task[0],scanned,tips) : null;
    qualified = assessed?.status === 'qualified' ? assessed : null;
    const reference = task && scanned ? caliperTarget(task[0],scanned) : null;
    const suggestedTips = reference?.tips?.map(([x,y]) => [tipX + x*scale,tipY + y*scale]);
    const visibility = scanned && checkAcousticTargets(scanned.plane,reference?.tips ?? tips);
    practiceAllowed = Boolean(task && scanned && caliperStructure(task[0],scanned) && visibility?.status === 'clear');
    if (result) {
      context.report({kind:'length',status:qualified ? 'qualified' : 'practice',viewId:saved.viewId,
        phase:saved.phase,selected:select.value,tips,distanceMm:result,registered:qualified,suggestedTips,
        acquired:assessed ?? {status:'unavailable',reason:visibility?.reason ?? 'off-registered-endpoints'}});
    } else context.report({kind:'length',status:saved ? 'waiting-for-tips' : 'unavailable',suggestedTips});
    accept.hidden = !task || !result;"""),
        ("      accept.disabled = !phaseOk || !sizeOk;",
         "      accept.disabled = !phaseOk || !sizeOk || !practiceAllowed;"),
        ("      else if (!sizeOk) out.textContent += ' · The outflow exercise accepts 8–35 mm diameters';",
         """      else if (!sizeOk) out.textContent += ' · The outflow exercise accepts 8–35 mm diameters';
      else if (!practiceAllowed) out.textContent += ' · Required boundary unavailable';
      else if (!qualified) out.textContent += ' · Practice distance. Place tips on both visible boundaries to verify.';
      else out.textContent += ' · Registered endpoints';"""),
        ("    saved = null;\n    scale = 0;",
         "    saved = null;\n    scanned = context.evidence();\n    scale = 0;"),
        ("    if (source.width > 0 && source.height > 0 && source.clientWidth > 0) {",
         "    if (scanned && source.width > 0 && source.height > 0 && source.clientWidth > 0) {"),
        ("      field = geometry.probePlane(state.tilt, state.viewId);",
         "      field = scanned.plane;"),
        ("    if (key === 'lvot') context.diameter = Number((result / 10).toFixed(2));\n"
         "    else context.linear[key] = result;",
         """    if (!practiceAllowed) return;
    if (key === 'lvot') {
      context.diameter = Number((result / 10).toFixed(2));
      context.registeredDiameter = qualified ? context.diameter : null;
    } else if (qualified) context.linear[key] = result;"""),
        ("    host.querySelector('output').textContent += ' · Saved for this session';",
         "    host.querySelector('output').textContent += qualified ? ' · Saved registered result' : ' · Saved practice distance';"),
    ))
    patch_signal(stage)
    patch_color(stage)


def patch_signal(stage):
    patch(stage, "measure/signal-view.js", (
        ("import { BEAT_SECONDS, spectra } from './protocol.js';",
         "import { BEAT_SECONDS, spectra } from './protocol.js';\n"
         "import { physicalSignal } from '../registered-measurements.js';"),
        ("function spectrum(canvas, signal, gain) {",
         "function spectrum(canvas, signal, gain, showWaveform) {"),
        ("  const y = axis(g, lo, hi, 'cm/s');\n  const points = [];",
         "  const y = axis(g, lo, hi, 'cm/s');\n  if (!showWaveform) return;\n  const points = [];"),
        ("  const lo = unipolar && positive ? -signal.range * 0.12 : -signal.range;\n"
         "  const hi = unipolar && !positive ? signal.range * 0.12 : signal.range;",
         """  const positiveDisplay = gain >= 0 ? positive : !positive;
  const lo = unipolar && positiveDisplay ? -signal.range * 0.12 : -signal.range;
  const hi = unipolar && !positiveDisplay ? signal.range * 0.12 : signal.range;"""),
        ("  let angle = 0,\n    offset = 0;",
         "  let angle = 0, offset = 0, nyquist = s.range, shownGain = 0, activeTilt;"),
        ("  control('Beam–flow angle', 0, 90, 1, angle, '°', (v) => (angle = v));",
         "  control('Practice beam–flow angle', 0, 180, 1, angle, '°', (v) => (angle = v));\n"
         "  if (s.mode === 'PW') control('PW Nyquist limit', 15, 190, 1, nyquist, ' cm/s', v => (nyquist = v));"),
        ("    const gain = beamGain(s.mode, angle, offset);\n    if (!gain) {",
         "    const gain = Math.abs(shownGain);\n    if (!gain) {"),
        ("  function paint() {\n    const gain = beamGain(s.mode, angle, offset);\n"
         "    host.querySelector('.mw-source').textContent = s.mode + ' · prescribed velocity envelope';\n"
         "    spectrum(chart, s, gain);\n    const items = spectralResults(id, gain, context.diameter, context.rap);",
         """  function paint() {
    activeTilt = context.state.tilt;
    const acquired = physicalSignal(id,s,context.state,0,offset);
    const practice = angle !== 0 || offset !== 0;
    const practiceProjection = Math.cos(angle*Math.PI/180);
    const finiteGate = beamGain(s.mode,0,offset);
    const nativeGain = acquired.status === 'qualified' ? acquired.projectedGain * acquired.sourcePolarity : 0;
    const potential = nativeGain * practiceProjection * finiteGate;
    const peak = Math.max(...s.knots.map(([,v])=>Math.abs(v)));
    const aliased = s.mode === 'PW' && Math.abs(potential)*peak > nyquist;
    const perpendicular = Math.abs(practiceProjection) < .001;
    const reason = acquired.reason ?? (aliased ? 'aliased-peak' : perpendicular ? 'perpendicular-beam' : undefined);
    const status = acquired.status === 'reference-only' ? 'reference-only' : reason ? 'unavailable' : practice ? 'practice' : 'qualified';
    shownGain = !reason ? potential : 0;
    host.querySelector('.mw-source').textContent = shownGain
      ? s.mode + (practice ? ' · practice projection' : ' · registered sampling exercise')
      : s.mode + (status === 'reference-only' ? ' · prescribed comparison' : ' · sample unavailable');
    spectrum(chart, s, status === 'reference-only' ? practiceProjection * finiteGate : shownGain,
      status !== 'unavailable');
    const items = status === 'reference-only' ? ['Independent teaching example']
      : spectralResults(id, Math.abs(shownGain), context.diameter, context.rap);
    context.report({kind:'signal',id,mode:s.mode,angle,gateOffset:offset,nyquist,...acquired,status,reason,
      acquired,displayGain:shownGain,practiceProjection,readouts:items,practiceDiameter: context.registeredDiameter === null});"""),
        ("    description.textContent = note;\n    measureInterval();",
         """    if (status === 'reference-only') note = 'This prescribed comparison keeps its own waveform. ' + note;
    else if (reason === 'cage-obstructed') note = 'Chest anatomy blocks the selected sample. ' + note;
    else if (reason === 'chest-unavailable') note = 'Load the registered chest to qualify this sample. ' + note;
    else if (!shownGain) note = (reason === 'aliased-peak'
      ? 'Raise the PW scale to capture the peak. '
      : 'Center the gate on acquired tissue or blood and align the beam. ') + note;
    if ((s.type==='aortic' || s.type==='lvot') && context.registeredDiameter===null)
      note += ' Uses a practice diameter.';
    description.textContent = note;
    measureInterval();"""),
        ("  function update({ phase }) {\n    const v = velocity(s, phase) * beamGain(s.mode, angle, offset);\n    atCursor.textContent = Math.round(phase * durationMs) + ' ms · ' + v.toFixed(1) + ' cm/s';",
         """  function update({ phase, tilt }) {
    if (tilt !== activeTilt) return paint();
    const v = velocity(s, phase) * shownGain;
    atCursor.textContent = Math.round(phase * durationMs) + ' ms' + (shownGain ? ' · ' + v.toFixed(1) + ' cm/s' : '');"""),
    ))


def patch_color(stage):
    patch(stage, "measure/color-section.js", (
        ("import { spectra } from './protocol.js';",
         "import { spectra } from './protocol.js';\n"
         "import {chestVisibilityStatus,colorShadow} from '../chest-visibility.js';"),
        ("    const av = frame.chambers[a].lumen,\n      vt = frame.chambers[v].lumen;",
         """    const av = frame.chambers[a]?.lumen,
      vt = frame.chambers[v]?.lumen;
    if (!av?.length || !vt?.length) continue;"""),
        ("    for (const poly of slice.muscleCuts) fillPath(poly);\n    maskInk.globalCompositeOperation = 'source-over';",
         """    for (const poly of slice.muscleCuts) fillPath(poly);
    for (const {points} of slice.valveCuts) {
      if (points.length < 2) continue;
      maskInk.beginPath();
      maskInk.moveTo(...points[0]);
      for (const point of points.slice(1)) maskInk.lineTo(...point);
      maskInk.lineWidth = 1.6;
      maskInk.stroke();
    }
    maskInk.globalCompositeOperation = 'source-over';"""),
        ("    const plane = probePlane(state.tilt, state.viewId),\n      source = context.section;\n    const frame = heartFrame(phase);",
         """    const saved = context.evidence(), source = context.section;
    if (!saved?.frame) return;
    const {plane,frame} = saved;"""),
        ("    clipToBlood(heartSection(frame, plane), plane);",
         """    clipToBlood(saved.cut, plane);
    const pixels = og.getImageData(0,0,WIDTH,HEIGHT).data;
    let coloredPixels = 0;
    for (let i=3; i<pixels.length; i+=4) if (pixels[i]) coloredPixels++;
    const chest = chestVisibilityStatus();
    context.report({kind:'color',status:chest.status==='ready' ? 'qualified' : 'unavailable',viewId:state.viewId,
      phase,velocityLimitCmS:limit,coloredPixels,reason:chest.status==='ready' ? undefined : 'chest-unavailable'});"""),
        ("    image.data.fill(0);\n    for (let i = 0; i < flow.length; i++) {",
         """    image.data.fill(0);
    const hidden = colorShadow(plane);
    const raster = colorCalibration(plane);
    for (let i = 0; i < flow.length; i++) {
      if (Math.abs(flow[i]) < 2) continue;
      const x = (i%WIDTH+.5-raster.center)/raster.scale;
      const y = (Math.floor(i/WIDTH)+.5-raster.tip)/raster.scale;
      if (hidden(x,y)) continue;"""),
    ))
