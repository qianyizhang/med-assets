import { scanPixel, sectionSpans } from '../../mesh-slicer.js';

const dot = (a, b) => a.reduce((sum, value, i) => sum + value * b[i], 0);

function gateGeometry(spec, plane, result, within) {
  const {artery, gateVoxel, centerlineVoxel, lengthMm, frequencyMHz, prfHz, psv} = spec;
  const section = result.sections.get(artery);
  if (section?.status !== 'section') return {reason: 'artery-unavailable'};
  const delta = gateVoxel.map((value, i) => (value - plane.contact[i]) * plane.mmPerUnit);
  const lateral = dot(delta, plane.width), depth = dot(delta, plane.beam);
  const gate = {lateral, depth, planeErrorMm: Math.abs(dot(delta, plane.normal)), lengthMm};
  const near = depth - lengthMm / 2, far = depth + lengthMm / 2;
  const chord = sectionSpans(section, 'depth', lateral).find(([a, b]) => a < near && b > far);
  if (gate.planeErrorMm > 1e-4 || !chord || Math.abs(lateral) >= plane.fieldWidthMm / 2
    || near < 0 || far > plane.fieldDepthMm) return {reason: 'outside-arterial-lumen', gate};
  for (const id of spec.excludes) {
    const obstacle = result.sections.get(id);
    if (obstacle?.status === 'section' && sectionSpans(obstacle, 'depth', lateral)
      .some(([a, b]) => a <= far && b >= near)) {
      return {reason: 'arterial-gate-crosses-attachment', gate};
    }
  }
  const from = centerlineVoxel[0], to = centerlineVoxel[1];
  const direction = to.map((value, i) => value - from[i]);
  const length = Math.hypot(...direction);
  if (length <= 1e-8) return {reason: 'invalid-flow-direction', gate};
  const cosine = Math.min(1, Math.abs(dot(direction, plane.beam) / length));
  const angleDeg = Math.acos(cosine) * 180 / Math.PI;
  if (angleDeg > 60) return {reason: 'angle-exceeds-60-degrees', gate, angleDeg};
  // Compare the modeled peak Doppler shift with the acquisition's Nyquist frequency.
  if (2 * frequencyMHz * 1e6 * (psv / 100) * cosine / 1540 >= prfHz / 2) {
    return {reason: 'aliased-peak', gate, angleDeg};
  }
  const {columns, rows, pitchMm} = result.raster;
  const samples = Math.max(2, Math.ceil(lengthMm / pitchMm));
  for (let i = 0; i <= samples; i++) {
    const y = near + i * lengthMm / samples;
    const [column, row] = scanPixel(result.raster, [lateral, y]).map(Math.round);
    const pixel = row * columns + column;
    if (!within(lateral, y) || column < 0 || column >= columns || row < 0 || row >= rows
      || result.partAt(pixel) !== artery || result.gray[pixel] === 0) {
      return {reason: 'arterial-gate-obscured', gate, angleDeg};
    }
  }
  return {gate, angleDeg};
}

function envelope(spec, time) {
  const phase = (time * spec.cycles) % 1;
  if (spec.interrupted && (phase > .62 || (time > .30 && time < .41))) return null;
  const upstroke = .14;
  const fraction = phase < upstroke ? Math.sin(phase / upstroke * Math.PI / 2)
    : ((1 - phase) / (1 - upstroke)) ** 2.3;
  return spec.edv + (spec.psv - spec.edv) * fraction;
}

function drawTrace(context, result, spec, gate, fraction) {
  const left = result.raster.columns * .57, right = result.raster.columns - 8;
  const top = 34, bottom = 117;
  const start = scanPixel(result.raster, [gate.lateral, gate.depth - gate.lengthMm / 2]);
  const end = scanPixel(result.raster, [gate.lateral, gate.depth + gate.lengthMm / 2]);
  context.save();
  context.strokeStyle = '#f7cf81';
  context.beginPath();
  context.moveTo(...start);
  context.lineTo(...end);
  context.stroke();
  context.fillStyle = '#151c22';
  context.fillRect(left - 6, 5, right - left + 12, bottom + 25);
  context.fillStyle = '#e1e7ea';
  context.font = '13px system-ui';
  context.fillText('Umbilical artery PW Doppler', left, 22);
  context.fillText(`0 – ${spec.seconds.toFixed(2)} s`, left, bottom + 17);
  context.strokeStyle = '#586980';
  context.strokeRect(left, top, right - left, bottom - top);
  context.strokeStyle = '#afdeeb';
  context.beginPath();
  let previous = false;
  for (let i = 0; i <= Math.round(240 * fraction); i++) {
    const time = i / 240;
    const velocity = envelope(spec, time);
    if (velocity === null) {
      previous = false;
      continue;
    }
    const x = left + time * (right - left), y = bottom - velocity * (bottom - top) / 60;
    if (previous) context.lineTo(x, y);
    else context.moveTo(x, y);
    previous = true;
  }
  context.stroke();
  context.restore();
}

export function umbilicalSignal(context, chapter, frame, plane, result, within) {
  const spec = chapter.ua;
  if (!spec) return null;
  const geometry = gateGeometry(spec, plane, result, within);
  const base = {mode: 'UA PW', site: spec.site, ...geometry};
  if (geometry.reason) return {available: false, readout: 'UA Doppler unavailable · gate not qualified',
    evidence: {...base, status: 'unavailable'}};
  const start = Math.floor(chapter.frames * .26);
  const fraction = Math.max(0, (frame - start) / (chapter.frames - 1 - start));
  drawTrace(context, result, spec, geometry.gate, fraction);
  if (spec.interrupted) return {available: false, readout: 'UA Doppler unavailable · interrupted envelope',
    evidence: {...base, status: 'unavailable', reason: 'interrupted-envelope'}};
  if (frame !== chapter.evidenceFrame) return {available: false, readout: 'Acquiring arterial cycles',
    evidence: {...base, status: 'collecting'}};
  return {available: true, readout: `UA PSV ${spec.psv} cm/s · EDV ${spec.edv} cm/s`,
    evidence: {...base, status: 'measured', psv: spec.psv, edv: spec.edv, cycles: spec.cycles, seconds: spec.seconds}};
}
