import { scanPixel, sectionSpans } from '../../mesh-slicer.js';

const unavailable = reason => ({status: 'unavailable', reason});

function measureLine(mark) {
  if (mark.lineMm) return mark.lineMm;
  return mark.axis === 'depth'
    ? {point: [mark.atMm, 0], direction: [0, 1]}
    : {point: [0, mark.atMm], direction: [1, 0]};
}

function enclosed(loop, [x, y]) {
  let inside = false;
  for (let i = 0, a = loop.at(-1); i < loop.length; a = loop[i++]) {
    const b = loop[i];
    if ((a[1] > y) !== (b[1] > y) && x < a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])) {
      inside = !inside;
    }
  }
  return inside;
}

function perimeter(loop) {
  return loop.reduce((sum, point, index) => {
    const before = loop[index ? index - 1 : loop.length - 1];
    return sum + Math.hypot(point[0] - before[0], point[1] - before[1]);
  }, 0);
}

function visiblePerimeter(loop, raster, showsTissue, lengthMm) {
  const area = loop.reduce((sum, point, index) => {
    const before = loop[index ? index - 1 : loop.length - 1];
    return sum + before[0] * point[1] - before[1] * point[0];
  }, 0);
  const winding = Math.sign(area);
  let gap = 0, initialGap = 0, worstGap = 0, hidden = 0, seen = false;
  for (let i = 0, a = loop.at(-1); i < loop.length; a = loop[i++]) {
    const b = loop[i];
    const dx = b[0] - a[0], dy = b[1] - a[1];
    const length = Math.hypot(dx, dy);
    if (length <= 1e-8) continue;
    const samples = Math.ceil(length / raster.pitchMm);
    const step = length / samples;
    for (let j = 0; j < samples; j++) {
      const t = (j + .5) / samples;
      const visible = [.8, 1.8].some(scale => {
        const inset = winding * scale * raster.pitchMm / length;
        return showsTissue([a[0] + dx * t - dy * inset, a[1] + dy * t + dx * inset]);
      });
      if (visible) {
        seen = true;
        gap = 0;
      } else {
        gap += step;
        hidden += step;
        if (!seen) initialGap += step;
        worstGap = Math.max(worstGap, gap);
      }
    }
  }
  const limit = Math.max(.5, 2 * raster.pitchMm);
  return seen && Math.max(worstGap, gap + initialGap) <= limit && hidden <= Math.max(1, lengthMm * .01);
}

export function measureBiometry(section, mark, raster, within, partAt, sections) {
  if (section?.status !== 'section') return unavailable(section?.reason ?? 'no-measurable-section');
  const {point, direction} = measureLine(mark);
  const at = t => point.map((coordinate, index) => coordinate + t * direction[index]);
  const along = ([x, y]) => {
    const dx = x - point[0], dy = y - point[1];
    return [dx * direction[0] + dy * direction[1], -dx * direction[1] + dy * direction[0]];
  };
  const {fieldWidthMm, fieldDepthMm} = section.plane;
  const inField = ([x, y]) => Math.abs(x) <= fieldWidthMm / 2 && y >= 0 && y <= fieldDepthMm && within(x, y);
  const tissueAt = point => {
    if (!inField(point)) return undefined;
    const [x, y] = scanPixel(raster, point).map(Math.round);
    return x >= 0 && x < raster.columns && y >= 0 && y < raster.rows && partAt(y * raster.columns + x);
  };
  const spans = loops => sectionSpans({...section, loops: loops.map(loop => loop.map(along))}, 'width', 0);
  let interval, contourMm, perimeterMm;
  if (mark.perimeter) {
    const enclosing = section.loops.filter(loop => enclosed(loop, point));
    if (!enclosing.length) return unavailable('circumference-not-enclosed');
    const outer = enclosing.reduce((best, loop) => {
      const length = perimeter(loop);
      return !best || length > best.length ? {loop, length} : best;
    }, null);
    contourMm = outer.loop;
    perimeterMm = outer.length;
    if (!contourMm.every(inField)) return unavailable('circumference-outside-window');
    if (!visiblePerimeter(contourMm, raster, point => tissueAt(point) === mark.part, perimeterMm)) {
      return unavailable('circumference-boundary-obscured');
    }
    interval = spans([contourMm]).find(([a, b]) => a < 0 && b > 0);
  } else if (mark.clearOf) {
    const obstacles = mark.clearOf.flatMap(id => {
      const other = sections.get(id);
      return other?.status === 'section' ? spans(other.loops) : [];
    });
    let available = spans(section.loops);
    for (const [near, far] of obstacles) {
      available = available.flatMap(([a, b]) => {
        if (far <= a || near >= b) return [[a, b]];
        return [[a, Math.min(near, b)], [Math.max(far, a), b]].filter(([start, end]) => end - start > 1e-6);
      });
    }
    interval = available.find(([a, b]) => a < 0 && b > 0);
    if (!interval) return unavailable('no-uninterrupted-fluid-span');
    const [start, end] = interval;
    const pitch = raster.pitchMm;
    const touchesTissue = (edge, outward) => [.8, 1.8].some(scale =>
      mark.clearOf.includes(tissueAt(at(edge + outward * scale * pitch))));
    for (let t = start + pitch; t < end - pitch; t += pitch) {
      if (tissueAt(at(t)) !== mark.part) return unavailable('fluid-span-interrupted');
    }
    if (!touchesTissue(start, -1) || !touchesTissue(end, 1)) return unavailable('fluid-interface-obscured');
  } else {
    const segments = spans(section.loops);
    const rightIndex = segments.findIndex(([a]) => a > 0);
    if (rightIndex < 1 || segments[rightIndex - 1][1] >= 0) return unavailable('opening-not-bracketed');
    const leftEnd = segments[rightIndex - 1][1], rightStart = segments[rightIndex][0];
    const visibleRim = (edge, outward) => [.8, 1.8].some(scale =>
      tissueAt(at(edge + outward * scale * raster.pitchMm)) === mark.part);
    if (!visibleRim(leftEnd, -1) || !visibleRim(rightStart, 1)) return unavailable('opening-rims-obscured');
    for (let t = leftEnd + 1.8 * raster.pitchMm; t < rightStart - 1.8 * raster.pitchMm; t += raster.pitchMm) {
      if (!mark.gapTissues.includes(tissueAt(at(t)))) return unavailable('opening-interior-obscured');
    }
    interval = [leftEnd, rightStart];
  }
  if (!interval) return unavailable('caliper-line-misses-contour');
  const endpointsMm = interval.map(at);
  if (!endpointsMm.every(inField)) return unavailable('caliper-outside-window');
  return {status: 'measured', endpointsMm, lengthMm: interval[1] - interval[0],
    ...(mark.perimeter && {contourMm, perimeterMm})};
}

export function drawCircumferences(context, raster, calipers) {
  context.save();
  context.strokeStyle = '#f7cf81';
  for (const measurement of calipers.values()) {
    if (!measurement.contourMm) continue;
    context.beginPath();
    context.moveTo(...scanPixel(raster, measurement.contourMm[0]));
    for (const point of measurement.contourMm.slice(1)) context.lineTo(...scanPixel(raster, point));
    context.closePath();
    context.stroke();
  }
  context.restore();
}
