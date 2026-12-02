import { pointInSource, scanPixel, sectionCaliper, sectionSpans } from '../../mesh-slicer.js';

const dot = (first, second) => first.reduce((sum, value, i) => sum + value * second[i], 0);

export function fieldFromProbe(plane, probe) {
  if (!probe) return () => true;
  const shift = plane.contact.map((value, i) => (value - probe.contact[i]) * plane.mmPerUnit);
  const offsetX = dot(shift, probe.width), offsetY = dot(shift, probe.beam);
  const across = dot(plane.width, probe.width), side = dot(plane.beam, probe.width);
  const slope = dot(plane.width, probe.beam), along = dot(plane.beam, probe.beam);
  const tangent = Math.tan(probe.sectorHalfAngleDeg * Math.PI / 180);
  if (!probe.lensRadiusMm) {
    return (x, y) => {
      const lateral = offsetX + across * x + side * y;
      const depth = offsetY + slope * x + along * y;
      return depth >= 0 && depth <= probe.fieldDepthMm && Math.abs(lateral) <= probe.fieldWidthMm / 2 + depth * tangent;
    };
  }
  const inner = probe.lensRadiusMm, outer = inner + probe.fieldDepthMm;
  return (x, y) => {
    const lateral = offsetX + across * x + side * y;
    const axial = inner + offsetY + slope * x + along * y;
    const radius = lateral * lateral + axial * axial;
    return axial >= 0 && Math.abs(lateral) <= tangent * axial && radius >= inner * inner && radius <= outer * outer;
  };
}

export function isAcquired(plane, shadow, origin) {
  if (!shadow) return () => true;
  const offset = plane.contact.map((value, axis) =>
    value * plane.mmPerUnit + origin[axis] - shadow.targetMm[axis]);
  const start = dot(offset, plane.beam), side = dot(offset, plane.width) - shadow.shiftMm;
  return (x, y) => {
    const along = start + y;
    return along <= shadow.startMm || Math.abs(side + x) >= shadow.halfWidthMm + Math.max(0, along) * shadow.spread;
  };
}

export function pregnancyCaliper(section, mark, inner, within) {
  let value;
  if (!mark.lineMm) {
    value = sectionCaliper(section, mark, inner);
  } else if (section?.status === 'section') {
    const {point, direction} = mark.lineMm;
    const normal = [-direction[1], direction[0]];
    const loops = section.loops.map(loop => loop.map(position => {
      const delta = position.map((coordinate, axis) => coordinate - point[axis]);
      return [dot(delta, direction), dot(delta, normal)];
    }));
    const spans = sectionSpans({...section, loops}, 'width', 0);
    const interval = spans.length && (mark.outer ? [spans[0][0], spans.at(-1)[1]]
      : spans.reduce((best, current) => current[1] - current[0] > best[1] - best[0] ? current : best));
    if (interval) {
      const endpointsMm = interval.map(value => point.map((coordinate, i) => coordinate + value * direction[i]));
      const {fieldWidthMm, fieldDepthMm} = section.plane;
      if (endpointsMm.every(([x, y]) => Math.abs(x) <= fieldWidthMm / 2 && y >= 0 && y <= fieldDepthMm)) {
        value = {status: 'measured', endpointsMm, lengthMm: interval[1] - interval[0]};
      }
    }
  }
  if (value?.status === 'measured' && !value.endpointsMm.every(endpoint => within(...endpoint))) {
    return {status: 'unavailable', reason: 'outside-probe-sector'};
  }
  return value ?? {status: 'unavailable', reason: 'no-measurable-section'};
}

export function datingFromCaliper(dating, calipers) {
  const caliper = calipers.get(dating.mark);
  if (caliper?.status !== 'measured') return 'CRL dating unavailable';
  const scale = dating.formula === 'bmus' ? 1.037 : 1;
  const days = Math.round(8.052 * Math.sqrt(scale * caliper.lengthMm) + 23.73);
  return `CRL ${caliper.lengthMm.toFixed(1)} mm · ${days} days (${Math.floor(days / 7)} wk ${days % 7} d)`;
}

function elapsedFraction(chapter, frame) {
  const first = Math.floor(chapter.frames * .26);
  return Math.max(0, (frame - first) / (chapter.frames - first - 1));
}

function wallOffset(chapter, fraction) {
  const phase = fraction * chapter.mmode.cycles * 2 * Math.PI;
  if (chapter.mmode.motionScaleMm) {
    // Anchor the original harmonic excursion to the registered saved interface.
    return chapter.mmode.motionScaleMm * (.24 * (1 - Math.cos(phase)) + .055 * Math.sin(2 * phase));
  }
  return chapter.mmode.amplitudeMm * (.5 - .5 * Math.cos(phase));
}

function motionBounds(mark) {
  if (!mark.motionScaleMm) return [mark.minMotionMm ?? 0, mark.amplitudeMm];
  // Solve .24 sin(phase) + .11 cos(2 phase) = 0 for the two extrema.
  const sine = (.24 - Math.sqrt(.24 ** 2 + 8 * .11 ** 2)) / .44;
  const offset = Math.sqrt(1 - sine ** 2) * (.24 - .11 * sine);
  return [.24 - offset, .24 + offset].map(value => value * mark.motionScaleMm);
}

export function motionAt(chapter, frame) {
  return chapter.mmode ? wallOffset(chapter, elapsedFraction(chapter, frame)) : 0;
}

export function moveInterface(section, depthMm) {
  return depthMm && section?.status === 'section'
    ? {...section, loops: section.loops.map(loop => loop.map(([x, y]) => [x, y + depthMm]))} : section;
}

export function mMode(context, chapter, frame, result, within) {
  const mark = chapter.mmode;
  if (!mark) return null;
  const section = result.sections.get(mark.part);
  const movement = motionAt(chapter, frame);
  const spans = section?.status === 'section' ? sectionSpans(section, 'depth', mark.lateralMm) : [];
  const interfaces = spans.flat();
  const closest = interfaces.reduce((best, depth) =>
    Math.abs(depth - mark.depthMm - movement) < Math.abs(best - mark.depthMm - movement) ? depth : best, Infinity);
  const [x, y] = scanPixel(result.raster, [mark.lateralMm, closest]).map(Math.round);
  const {columns, rows} = result.raster;
  const hasSignal = x >= 0 && x < columns && y > 0 && y < rows - 1 &&
    [-1, 0, 1].some(offset => {
      const index = (y + offset) * columns + x;
      return result.partAt(index) === mark.part && result.gray[index] > 8;
    });
  const depth = closest - movement;
  const [minimum, maximum] = motionBounds(mark);
  if (!hasSignal || Math.abs(depth - mark.depthMm) > .5 || !within(mark.lateralMm, closest)
    || !within(mark.lateralMm, depth + maximum) || !within(mark.lateralMm, depth + minimum)) {
    return {available: false, readout: 'M-mode unavailable. No visible registered cardiac interface.',
      evidence: {mode: 'M-mode', status: 'unavailable', reason: 'interface-unavailable'}};
  }

  const fraction = elapsedFraction(chapter, frame);
  const bpm = mark.cycles * 60 / mark.seconds;
  const left = Math.round(columns * .61), right = columns - 8, top = 32, bottom = 110;
  context.save();
  context.strokeStyle = '#9fcfca';
  context.beginPath();
  context.moveTo(x, Math.max(y - 24, 0));
  context.lineTo(x, Math.min(y + 24, rows));
  context.stroke();
  context.fillStyle = '#151c22';
  context.fillRect(left - 5, 5, right - left + 11, bottom + 26);
  context.font = '13px system-ui';
  context.fillStyle = '#e1e7ea';
  context.fillText('M-mode', left, 22);
  context.strokeStyle = '#5c7379';
  context.strokeRect(left, top, right - left, bottom - top);
  context.strokeStyle = '#eef3f5';
  context.beginPath();
  const samples = Math.round(120 * fraction);
  for (let i = 0; i <= samples; i++) {
    const time = i / 120;
    const px = left + time * (right - left);
    const py = top + 14 + (bottom - top - 28) * wallOffset(chapter, time) / mark.amplitudeMm;
    if (i === 0) context.moveTo(px, py);
    else context.lineTo(px, py);
  }
  context.stroke();
  context.fillText(`0 – ${mark.seconds.toFixed(2)} s`, left, bottom + 17);
  context.restore();

  const complete = frame === chapter.evidenceFrame;
  return {
    available: complete,
    readout: complete ? `${bpm.toFixed(0)} bpm · ${mark.cycles} cycles in ${mark.seconds.toFixed(2)} s` : 'Acquiring cardiac cycles',
    evidence: {mode: 'M-mode', status: complete ? 'measured' : 'collecting', part: mark.part,
      interfaceDepthMm: closest, position: pointInSource(section.plane, [mark.lateralMm, closest]),
      movementMm: movement, ...(complete && {seconds: mark.seconds, cycles: mark.cycles, bpm})},
  };
}
