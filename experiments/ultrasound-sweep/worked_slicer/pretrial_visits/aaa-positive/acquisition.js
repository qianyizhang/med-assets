import {sectionSpans} from '../../mesh-slicer.js';
import {createAcquisition as createRegisteredAcquisition} from './wave5c-slicer-registered.js';
import {dopplerDecorator} from './wave5c-doppler.js';

function outerCaliper(wall, {axis, atMm}) {
  const spans = sectionSpans(wall, axis, atMm);
  if (!spans.length) return {status: 'unavailable', reason: 'wall-chord-unavailable'};
  // An enclosing hollow shell can produce two walls on the same scanline.
  // Its external diameter spans those two outside endpoints, including the channel.
  const limits = [spans[0][0], spans.at(-1)[1]];
  const endpointsMm = limits.map(position => axis === 'width' ? [position, atMm] : [atMm, position]);
  const {fieldWidthMm, fieldDepthMm} = wall.plane;
  if (endpointsMm.some(([x, y]) => Math.abs(x) > fieldWidthMm / 2 || y < 0 || y > fieldDepthMm)) {
    return {status: 'unavailable', reason: 'outside-field'};
  }
  return {status: 'measured', endpointsMm, lengthMm: limits[1] - limits[0]};
}

function decorateScan({result, chapter, frame}) {
  if (frame !== chapter.evidenceFrame) return {};
  const wall = result.sections.get('aaa-outer-wall');
  if (wall?.status !== 'section') return {};
  const calipers = new Map(chapter.marks.map(mark => [mark.id, outerCaliper(wall, mark)]));
  const measured = [...calipers.values()].every(caliper => caliper.status === 'measured');
  const readout = chapter.marks.map(({id, label}) => {
    const caliper = calipers.get(id);
    return caliper.status === 'measured'
      ? `${label} ${caliper.lengthMm.toFixed(1)} mm`
      : `${label} unavailable`;
  }).join(' · ');
  return {calipers, available: measured, readout};
}

export function createAcquisition(record) {
  const paintColor = dopplerDecorator();
  const activeColor = new WeakMap();
  return createRegisteredAcquisition(record, {decorateScan: input => {
    const {chapter, frame} = input;
    if (chapter.colorProbe?.frame === frame) {
      if (!activeColor.has(chapter)) activeColor.set(chapter, {...chapter, doppler: chapter.colorProbe});
      return paintColor({...input, chapter: activeColor.get(chapter)});
    }
    return decorateScan(input);
  }});
}
