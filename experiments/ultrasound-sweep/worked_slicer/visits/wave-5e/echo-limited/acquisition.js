import {createEchoAcquisition} from './wave5e-echo-runtime.js';
import {ordinaryBeatSeconds} from './wave5e-as-clock.mjs';
import {measureAsSignal} from './wave5e-as-signal.js';

// The original omission runs from .13 to .30 of each .98-second beat.
const sourceGap = Object.freeze([.1274, .294]);
const duration = 2 * ordinaryBeatSeconds;

function text(ctx, value, x, y, color = '#e1efec') {
  ctx.fillStyle = color;
  ctx.fillText(value, x, y);
}

function line(ctx, ax, ay, bx, by) {
  ctx.beginPath();
  ctx.moveTo(ax, ay);
  ctx.lineTo(bx, by);
  ctx.stroke();
}

function drawSpectrum(canvas, ctx, result, time, caption) {
  const box = {left: 445, right: 772, top: 113, bottom: 318};
  const x = value => box.left + value * (box.right - box.left) / duration;
  const y = value => (box.top + box.bottom) / 2 - value / 10 * (box.bottom - box.top);
  const through = Math.min(duration, Math.max(0, time));
  ctx.save();
  ctx.scale(canvas.width / 800, canvas.height / 410);
  ctx.font = '15px system-ui';
  text(ctx, caption, 418, 78, '#e8bd77');
  ctx.font = '13px system-ui';
  text(ctx, 'Toward + / away − (m/s)', 418, 98);
  for (const tick of [-5, 0, 5]) {
    ctx.strokeStyle = tick === 0 ? '#90a3a6' : '#374c54';
    ctx.lineWidth = 1;
    line(ctx, box.left, y(tick), box.right, y(tick));
    text(ctx, String(tick), box.left - 23, y(tick) + 4);
  }
  text(ctx, '0', box.left, 342);
  text(ctx, '.98 s', x(ordinaryBeatSeconds) - 14, 342);
  text(ctx, '1.96 s', box.right - 39, 342);
  text(ctx, 'Probe settling', x(.17), 362);
  if (result.reason !== 'source-dropout') {
    text(ctx, 'Spectral sample unavailable', 418, 382, '#edc283');
    ctx.restore();
    return;
  }
  ctx.save();
  ctx.beginPath();
  ctx.rect(box.left, box.top, box.right - box.left, box.bottom - box.top);
  ctx.clip();
  const startGap = ordinaryBeatSeconds + sourceGap[0], endGap = ordinaryBeatSeconds + sourceGap[1];
  if (through > startGap) {
    ctx.fillStyle = 'rgba(235, 167, 91, .13)';
    ctx.fillRect(x(startGap), box.top, x(Math.min(through, endGap)) - x(startGap), box.bottom - box.top);
  }
  ctx.beginPath();
  let continued = false;
  for (const {seconds, velocityMps} of result.samples) {
    const at = seconds + ordinaryBeatSeconds;
    if (at > through) break;
    if (!Number.isFinite(velocityMps) || (at > startGap && at < endGap)) {
      continued = false;
    } else {
      if (continued) ctx.lineTo(x(at), y(velocityMps));
      else ctx.moveTo(x(at), y(velocityMps));
      continued = true;
    }
  }
  ctx.lineWidth = 2.2;
  ctx.strokeStyle = '#ecba71';
  if (through > ordinaryBeatSeconds) ctx.stroke();
  ctx.strokeStyle = '#deedea';
  ctx.lineWidth = .8;
  line(ctx, x(through), box.top, x(through), box.bottom);
  ctx.restore();
  if (through >= endGap) text(ctx, 'Peak envelope lost during ejection', 418, 382, '#edc283');
  ctx.restore();
}

function visibleMaterial(paths, plane, checkTargets) {
  let reason = 'no-visible-target';
  for (const points of paths) {
    const eligible = points.filter(([x, y]) => y > 5 && Math.hypot(x, y) < plane.depth
      && Math.abs(Math.atan2(x, y)) < plane.halfAngle);
    if (!eligible.length) continue;
    const stride = Math.max(1, Math.floor(eligible.length / 12));
    for (let i = 0; i < eligible.length; i += stride) {
      const pt = eligible[i];
      const check = checkTargets([plane.world(...pt)]);
      if (check.available) return {available: true, sampleMm: pt};
      reason = check.reason ?? reason;
    }
  }
  return {available: false, reason};
}

function morphology({chapter, phase, plane, cut, checkTargets}) {
  const leaflet = visibleMaterial(cut.valveCuts.filter(row => row.name === 'AV').map(row => row.points), plane, checkTargets);
  const calcific = visibleMaterial(cut.calcificCuts ?? [], plane, checkTargets);
  const available = leaflet.available && calcific.available;
  return {status: available ? 'measured' : 'unavailable', readout: available ? '' : 'Registered valve section unavailable',
    evidence: {
      scope: chapter.echo.view === 'psax-av' ? 'modeled cusp excursion and calcific tissue' : 'modeled valve apposition and thickening',
      phase, leaflet, calcific, measurements: null,
    },
    calipers: {}};
}

function decorateEcho(input, traces) {
  const {chapter, canvas, ctx, frame, timeSeconds, plane, savedPlane = plane, heart} = input;
  if (chapter.echo.mode !== 'doppler') return morphology(input);
  const revision = heart.geometryRevision;
  const cached = traces.get(savedPlane);
  const result = cached && cached.revision === revision ? cached.result : measureAsSignal({...input, sourceGap});
  traces.set(savedPlane, {revision, result});
  const expectedSign = chapter.echo.view === 'right-parasternal' ? 1 : -1;
  const samples = result.samples ?? [];
  const eligible = sample => Number.isFinite(sample.velocityMps) && Math.sign(sample.velocityMps) === expectedSign;
  const before = samples.filter(sample => sample.seconds <= sourceGap[0] && eligible(sample));
  const after = samples.filter(sample => sample.seconds >= sourceGap[1] && eligible(sample));
  const withheld = samples.filter(sample => sample.seconds > sourceGap[0] && sample.seconds < sourceGap[1]);
  const interrupted = result.reason === 'source-dropout' && before.length > 0 && after.length > 0
    && withheld.length > 0 && withheld.every(sample => sample.velocityMps === null);
  const caption = expectedSign === -1 ? 'CW · Apical aortic beam' : 'CW · Right parasternal aortic beam';
  const time = timeSeconds ?? frame / (chapter.frames - 1) * duration;
  drawSpectrum(canvas, ctx, interrupted ? result : {reason: 'no-qualified-shoulder'}, time, caption);
  const status = interrupted && time >= ordinaryBeatSeconds + sourceGap[1] ? 'interrupted' : interrupted ? 'acquiring' : 'unavailable';
  return {status, readout: status === 'interrupted' ? chapter.measurement : status === 'acquiring' ? '' : 'Spectral sample unavailable',
    evidence: {
      status, reason: interrupted ? 'source-dropout' : result.reason, displayCursorSeconds: time,
      beatSeconds: ordinaryBeatSeconds, cycles: duration / ordinaryBeatSeconds, acquiredCycles: 1,
      settlingSeconds: ordinaryBeatSeconds, gapSeconds: sourceGap,
      plane: {origin: savedPlane.origin, right: savedPlane.right, down: savedPlane.down},
      leftShoulderCount: before.length, rightShoulderCount: after.length, hiddenCount: withheld.length,
      expectedSign, measurements: null,
    },
    calipers: {}};
}

export function createAcquisition(record) {
  const traces = new WeakMap();
  return createEchoAcquisition(record, input => decorateEcho(input, traces));
}
