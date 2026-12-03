import {createEchoAcquisition} from './wave5e-echo-runtime.js';
import {colorCells, ivcWidth, rvTrace} from './wave5e-normal-physics.js';

const COLUMNS = 396;
const ROWS = 322;
const NYQUIST = 55;
const COLOR_PITCH = 1.5;

function screen(plane, canvas) {
  const scale = Math.min((ROWS - 18) / plane.depth,
    (COLUMNS / 2 - 19) / (Math.sin(plane.halfAngle) * plane.depth));
  const fit = Math.min(canvas.width / COLUMNS, canvas.height / ROWS);
  const tip = (ROWS - plane.depth * scale) / 2;
  const x = (canvas.width - COLUMNS * fit) / 2 + COLUMNS / 2 * fit;
  const y = (canvas.height - ROWS * fit) / 2 + tip * fit;
  return {point: ([u, v]) => [x + u * scale * fit, y + v * scale * fit], pxMm: scale * fit};
}

function chord(ctx, map, tips) {
  ctx.save();
  ctx.strokeStyle = '#ffd185';
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  tips.forEach((tip, i) => i ? ctx.lineTo(...map.point(tip)) : ctx.moveTo(...map.point(tip)));
  ctx.stroke();
  for (const tip of tips) {
    const [x, y] = map.point(tip);
    ctx.strokeRect(x - 2, y - 2, 4, 4);
  }
  ctx.restore();
}

function sampleColor({chapter, phase, plane, heart, cut, checkTargets, colorShadow}) {
  const tiles = [...colorCells(chapter.echo.signal, phase, plane, heart, cut, colorShadow,
    {pitchMm: COLOR_PITCH, limit: NYQUIST}).values()];
  if (!tiles.length) {
    return {visible: [], report: {status: 'measured', readout: 'No forward color sample in this frame',
      evidence: {color: {visibleCells: 0, scaleCmPerSec: NYQUIST}}}};
  }
  const checked = checkTargets(tiles.map((cell) => cell.world));
  const blocked = new Set(checked.samples?.map(({index}) => index));
  if (!checked.available && !blocked.size) {
    return {visible: [], report: {status: 'unavailable', readout: 'Color flow unavailable',
      evidence: {visibility: checked}}};
  }
  const visible = tiles.filter((_, i) => !blocked.has(i));
  if (!visible.length) return {visible, report: {status: 'unavailable', readout: 'Color flow obstructed',
    evidence: {visibility: checked}}};
  return {visible, report: {status: 'measured', readout: 'Color scale ±55 cm/s',
    evidence: {color: {visibleCells: visible.length, scaleCmPerSec: NYQUIST,
      toward: visible.filter(({displayed}) => displayed > 0).length,
      away: visible.filter(({displayed}) => displayed < 0).length,
      wrapped: visible.filter(({displayed, raw}) => displayed * raw < 0).length}}}};
}

function atAcquiredFrame(context, cache, compute) {
  const {chapter, plane, phase, heart} = context;
  const revision = heart.geometryRevision;
  if (!cache || revision === undefined) return compute(context);
  const saved = cache.get(plane);
  if (saved?.chapter === chapter.id && saved.phase === phase && saved.revision === revision) {
    return saved.evidence;
  }
  const evidence = compute(context);
  cache.set(plane, {chapter: chapter.id, phase, revision, evidence});
  return evidence;
}

function depositColor(context, cache) {
  const {plane, ctx, canvas, overlay} = context;
  const {visible, report} = atAcquiredFrame(context, cache, sampleColor);
  if (overlay && visible.length) {
    const map = screen(plane, canvas);
    const size = COLOR_PITCH * map.pxMm;
    ctx.save();
    for (const {point, displayed} of visible) {
      const [x, y] = map.point(point);
      ctx.fillStyle = displayed > 0 ? 'rgba(229,89,51,.78)' : 'rgba(72,148,223,.78)';
      ctx.fillRect(x - size / 2, y - size / 2, size, size);
    }
    ctx.restore();
  }
  return report;
}

function measureRvFac({plane, sampleHeart, checkTargets}) {
  const rows = [0, .35].map((phase) => {
    const basis = sampleHeart(phase);
    return basis && rvTrace(basis.heart, basis.cut, plane);
  });
  if (rows.some((row) => !row) || !checkTargets(rows.flatMap(({footprint}) => footprint)).available) {
    return {status: 'unavailable', readout: 'RV fractional area change unavailable'};
  }
  const [full, empty] = rows.map(({areaMm2}) => areaMm2);
  const fac = Math.round(100 * (full - empty) / full);
  return {status: 'measured', readout: 'RV fractional area change ' + fac + '%',
    evidence: {rvFac: {fac, edAreaCm2: full / 100, esAreaCm2: empty / 100}}};
}

function measureIvc({plane, phase, heart, cut, sampleHeart, checkTargets}) {
  const samples = [0, 3].map((respiratorySeconds) => {
    const value = sampleHeart(phase, {ivcProfile: 'worked', respiratorySeconds});
    return value && ivcWidth(value.heart, value.cut, plane);
  });
  if (samples.some((row) => !row) || !checkTargets(samples.flatMap(({worldTips}) => worldTips)).available) {
    return {report: {status: 'unavailable', readout: 'IVC respiratory caliber unavailable'}};
  }
  const current = ivcWidth(heart, cut, plane);
  if (!current || !checkTargets(current.worldTips).available) {
    return {report: {status: 'unavailable', readout: 'IVC respiratory caliber unavailable'}};
  }
  const [exp, insp] = samples.map(({widthMm}) => widthMm);
  const rounded = Math.round;
  const collapse = rounded(100 * (exp - insp) / exp);
  return {tips: current.tips, report: {status: 'measured',
    readout: 'IVC ' + rounded(exp) + ' → ' + rounded(insp) + ' mm · ' + collapse + '% collapse',
    evidence: {ivc: {expirationMm: exp, inspirationMm: insp, collapse}},
    calipers: {ivc: {status: 'measured', lengthMm: current.widthMm, endpointsMm: current.tips}}}};
}

function decorate(context, cache) {
  const {chapter, frame, plane, canvas, ctx} = context;
  if (chapter.echo.measure && frame !== chapter.evidenceFrame) {
    return {status: 'acquiring', readout: chapter.observation};
  }
  switch (chapter.echo.measure) {
    case 'rv-fac': return atAcquiredFrame(context, cache, measureRvFac);
    case 'ivc-width': {
      const {tips, report} = atAcquiredFrame(context, cache, measureIvc);
      if (tips) chord(ctx, screen(plane, canvas), tips);
      return report;
    }
  }
  if (chapter.echo.mode === 'color') return depositColor(context, cache);
  return undefined;
}

export function decorateEcho(context) {
  return decorate(context);
}

export function createAcquisition(record) {
  // The actual pose objects belong to this acquisition. Keep at most the
  // current revision and phase for each pose, and drop the cache on retry.
  const cache = new WeakMap();
  return createEchoAcquisition(record, (context) => decorate(context, cache));
}
