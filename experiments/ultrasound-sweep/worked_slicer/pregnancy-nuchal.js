import { scanPixel, sectionSpans } from '../../mesh-slicer.js';

function lineFor(mark) {
  if (mark.lineMm) return mark.lineMm;
  return mark.axis === 'depth'
    ? {point: [mark.atMm, 0], direction: [0, 1]}
    : {point: [0, mark.atMm], direction: [1, 0]};
}

export function nuchalMeasurement(chapter, marks, result, within, origin) {
  const gate = chapter.nuchal;
  const mark = gate && marks.find(value => value.id === gate.mark);
  if (!mark) return null;
  const caliper = result.calipers.get(mark.id);
  const unavailable = reason => {
    result.calipers.set(mark.id, {status: 'unavailable', reason});
    return {available: false, evidence: {mode: 'NT', status: 'unavailable', reason}};
  };
  if (caliper?.status !== 'measured') return unavailable(caliper?.reason ?? 'no-visible-fluid');
  const plane = result.sections.get(mark.part).plane;
  if (Math.abs(plane.normal[0]) < 1 - 1e-6 || Math.abs(plane.contact[0] * plane.mmPerUnit + origin[0]) > .5) {
    return unavailable('nuchal-plane-oblique');
  }

  const line = lineFor(mark);
  const {point} = line;
  const direction = line.direction[1] < 0 ? line.direction.map(coordinate => -coordinate) : line.direction;
  const at = t => point.map((coordinate, i) => coordinate + t * direction[i]);
  const project = ([x, y]) => {
    const u = x - point[0], v = y - point[1];
    return [u * direction[0] + v * direction[1], -u * direction[1] + v * direction[0]];
  };
  const spans = id => {
    const section = result.sections.get(id);
    if (section?.status !== 'section') return [];
    const loops = section.loops.map(loop => loop.map(project));
    return sectionSpans({...section, loops}, 'width', 0);
  };
  const [start, end] = caliper.endpointsMm.map(endpoint => project(endpoint)[0]).sort((a, b) => a - b);
  const skin = spans(gate.skin).find(([near, far]) => Math.abs(near - end) <= .1 && far > end);
  if (!skin) return unavailable('posterior-skin-unresolved');
  const amnion = spans(gate.amnion).find(([near]) => near - skin[1] >= gate.minimumGapMm);
  if (!amnion) return unavailable('amnion-separation-unresolved');
  const clearance = amnion[0] - skin[1];
  if (Math.abs(clearance - gate.expectedGapMm) > .5) return unavailable('amnion-registration-mismatch');

  const sampled = (position, id) => {
    if (!within(...position)) return false;
    const [x, y] = scanPixel(result.raster, position).map(Math.round);
    const {columns, rows} = result.raster;
    const index = y * columns + x;
    return x >= 0 && x < columns && y >= 0 && y < rows && result.partAt(index) === id
      && (id === mark.part || result.gray[index] > 8);
  };
  const visible = ([near, far], id) => [.25, .5, .75].some(weight =>
    sampled(at(near + (far - near) * weight), id));
  const nextTo = (endpoint, direction, id) => [.8, 1.8].some(offset =>
    sampled(at(endpoint + direction * offset * result.raster.pitchMm), id));
  if (!visible([start, end], mark.part) || !visible(skin, gate.skin) || !visible(amnion, gate.amnion)) {
    return unavailable('nuchal-boundaries-obscured');
  }
  if (!nextTo(start, -1, 'fetus') || !nextTo(start, 1, mark.part)
    || !nextTo(end, -1, mark.part) || !nextTo(end, 1, gate.skin)) {
    return unavailable('nuchal-caliper-boundary-obscured');
  }
  return {available: true, evidence: {mode: 'NT', status: 'measured', skin: gate.skin, amnion: gate.amnion,
    clearanceMm: clearance, lengthMm: caliper.lengthMm}};
}
