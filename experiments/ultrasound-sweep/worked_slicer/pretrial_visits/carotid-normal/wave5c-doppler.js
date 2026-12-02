import { colorVelocityAt, duplexSample } from './wave5c-duplex.js';
import { rasterizeSection, scanPixel, sectionSpans } from '../../mesh-slicer.js';

const dot = (a, b) => a.reduce((sum, x, i) => sum + x * b[i], 0);
const direction = (from, to) => {
  const delta = from.map((point, index) => to[index] - point);
  const length = Math.hypot(...delta);
  return length ? delta.map(point => point / length) : null;
};
const whole = ({status}) => status === 'section';
const onSegment = (a, b, p) => {
  const cross = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]);
  return Math.abs(cross) <= 1e-9 && dot(
    p.map((value, index) => value - a[index]),
    p.map((value, index) => value - b[index]),
  ) <= 0;
};

function contained(section, point) {
  let inside = false;
  for (const ring of section.loops) {
    for (let i = 0, a = ring.at(-1); i < ring.length; a = ring[i++]) {
      const b = ring[i];
      if (onSegment(a, b, point)) return false;
      if ((a[1] > point[1]) !== (b[1] > point[1])
          && point[0] < a[0] + (b[0] - a[0]) * (point[1] - a[1]) / (b[1] - a[1])) {
        inside = !inside;
      }
    }
  }
  return inside;
}

function projectedGate(plane, source) {
  const delta = source.map((value, index) => (value - plane.contact[index]) * plane.mmPerUnit);
  return {
    lateral: dot(delta, plane.width),
    depth: dot(delta, plane.beam),
    planeErrorMm: Math.abs(dot(delta, plane.normal)),
  };
}

function gateVisible({raster, gray}, gate, length) {
  return [-length / 2, 0, length / 2].every(offset => {
    const [col, row] = scanPixel(raster, [gate.lateral, gate.depth + offset]).map(Math.round);
    return Boolean(gray[row * raster.columns + col]);
  });
}

function availableGate(chapter, plane, {sections}) {
  const {doppler} = chapter;
  const lumen = sections.get(doppler.lumen);
  const plaque = sections.get(doppler.plaque);
  if (!lumen || !whole(lumen)) return {reason: 'Lumen section unavailable'};
  const gate = projectedGate(plane, doppler.gateVoxel);
  const {lateral, depth, planeErrorMm} = gate;
  const lengthMm = doppler.lengthMm;
  const edges = [depth - lengthMm / 2, depth + lengthMm / 2];
  const chord = sectionSpans(lumen, 'depth', lateral).find(([front, back]) =>
    edges[0] > front && edges[1] < back);
  const crossesPlaque = plaque && whole(plaque) && sectionSpans(plaque, 'depth', lateral)
    .some(([front, back]) => front <= edges[1] && back >= edges[0]);
  if (planeErrorMm > 1e-4 || Math.abs(lateral) > plane.fieldWidthMm / 2
      || edges[0] < 0 || edges[1] > plane.fieldDepthMm || !chord
      || ![...edges, depth].every(position => contained(lumen, [lateral, position]))
      || crossesPlaque) {
    return {reason: 'Gate outside lumen', gate};
  }
  const flowDirection = direction(...doppler.centerlineVoxel);
  if (!flowDirection) return {reason: 'Centerline direction unavailable', gate};
  const acquisition = {
    beamDirection: plane.beam,
    flowDirection,
    prfHz: doppler.prfHz,
    frequencyMHz: doppler.frequencyMHz,
    gate: {lengthMm, radiusFraction: 0, lumenDiameterMm: chord[1] - chord[0]},
  };
  return {acquisition, gate, lumen, plaque, chord};
}

function geometricSample(chapter, plane, result) {
  const scope = availableGate(chapter, plane, result);
  if (!scope.acquisition) return scope;
  const spectral = duplexSample(chapter.doppler.station, scope.acquisition);
  return {...scope, spectral};
}

function visibleSample(scope, result) {
  return scope.acquisition && !gateVisible(result, scope.gate, scope.acquisition.gate.lengthMm)
    ? {reason: 'Gate is obscured', gate: scope.gate} : scope;
}

function drawColor(ctx, {raster, gray}, scope, phase, station, box, layer) {
  const {columns, rows, pitchMm, origin} = raster;
  const mask = rasterizeSection(scope.lumen, raster);
  const plaque = scope.plaque && whole(scope.plaque) ? rasterizeSection(scope.plaque, raster) : null;
  const {lateral, depth} = scope.gate;
  const [left, top] = scanPixel(raster, [lateral - box[0], depth - box[1]]);
  const [right, bottom] = scanPixel(raster, [lateral + box[0], depth + box[1]]);
  const image = layer.createImageData(columns, rows);
  const [anterior, posterior] = scope.chord;
  const nearestWall = Math.min(depth - anterior, posterior - depth);
  const flow = colorVelocityAt(station, scope.acquisition, {phase, radiusFraction: 0});
  let colored = 0;
  if (flow !== null && Math.abs(flow) >= .5) {
    for (let y = Math.max(0, Math.ceil(top)); y <= Math.min(rows - 1, Math.floor(bottom)); y += 1) {
      for (let x = Math.max(0, Math.ceil(left)); x <= Math.min(columns - 1, Math.floor(right)); x += 1) {
        const pixel = y * columns + x;
        if (!mask[pixel] || plaque?.[pixel] || !gray[pixel]) continue;
        const d = (y - origin[1]) * pitchMm;
        const gain = Math.max(.25, 1 - Math.abs(d - depth) / nearestWall);
        const i = pixel * 4;
        if (flow > 0) {
          image.data[i] = 244;
          image.data[i + 1] = 78;
          image.data[i + 2] = 51;
        } else {
          image.data[i] = 39;
          image.data[i + 1] = 122;
          image.data[i + 2] = 249;
        }
        image.data[i + 3] = 70 + Math.min(115, Math.abs(flow) * gain * 2.7);
        colored += 1;
      }
    }
  }
  layer.putImageData(image, 0, 0);
  ctx.drawImage(layer.canvas, 0, 0);
  ctx.strokeStyle = '#c9d5dc';
  ctx.lineWidth = 1;
  ctx.strokeRect(left, top, right - left, bottom - top);
  return colored;
}

function drawSpectrum(context, spectral) {
  const {width, height} = context.canvas;
  const panelWidth = 142;
  const left = width - panelWidth - 5;
  const top = height - 129;
  context.fillStyle = '#101c24';
  context.fillRect(left, top, panelWidth, 117);
  context.font = '12px system-ui';
  context.fillStyle = '#d8e6eb';
  context.fillText('Modeled PW envelope', left + 5, top + 16);
  const bottom = top + 95;
  const center = top + 62;
  context.strokeStyle = '#5d7785';
  context.beginPath();
  context.moveTo(left + 6, center);
  context.lineTo(left + panelWidth - 6, center);
  context.stroke();
  context.strokeStyle = '#f1db8b';
  context.beginPath();
  const {envelopeCmS, rangeCmS} = spectral;
  const points = envelopeCmS.slice(-121);
  for (const [index, velocity] of points.entries()) {
    const x = left + 6 + index * (panelWidth - 12) / (points.length - 1);
    const y = center - velocity / rangeCmS[1] * (bottom - center);
    if (index === 0) context.moveTo(x, y);
    else context.lineTo(x, y);
  }
  context.stroke();
  context.fillText(spectral.status === 'aliased' ? 'Aliased · velocity withheld' : spectral.beamDirection + ' probe',
                   left + 5, bottom + 15);
}

export function dopplerDecorator() {
  let layer;
  const previews = new WeakMap();
  return ({context, plane, result, chapter, frame, overlay}) => {
    if (!chapter.doppler) return undefined;
    const key = JSON.stringify([plane.contact, plane.beam, plane.width]);
    let cached = previews.get(chapter);
    if (!cached || cached.key !== key) {
      cached = {key, scope: geometricSample(chapter, plane, result)};
      previews.set(chapter, cached);
    }
    // Each render supplies current raster visibility, including any acoustic shadow.
    const scope = visibleSample(cached.scope, result);
    const {spectral} = scope;
    const available = spectral?.status === 'measured';
    const colorOnly = chapter.doppler.colorOnly === true;
    let coloredPixels = 0;
    context.save();
    if (spectral && scope.acquisition && spectral.status !== 'unavailable') {
      if (!colorOnly) drawSpectrum(context, spectral);
      const {lateral, depth} = scope.gate;
      const x = scanPixel(result.raster, [lateral, depth])[0];
      const y = scanPixel(result.raster, [lateral, depth])[1];
      const end = chapter.doppler.lengthMm / (2 * result.raster.pitchMm);
      context.strokeStyle = '#e7eae9';
      context.strokeRect(x - 5, y - end, 10, end * 2);
      if (overlay && available) {
        if (!layer) {
          const canvas = document.createElement('canvas');
          canvas.width = result.raster.columns;
          canvas.height = result.raster.rows;
          layer = canvas.getContext('2d');
        }
        coloredPixels = drawColor(context, result, scope, frame / chapter.frames,
                                  chapter.doppler.station, chapter.doppler.colorHalfSizeMm, layer);
      }
    }
    context.restore();
    const reason = scope.reason || spectral?.reason || (spectral?.status === 'aliased' ? 'PRF aliases the spectrum' : null);
    const measurements = available && !colorOnly ? spectral.measurements : null;
    const angle = spectral?.actualAngleDeg;
    const direction = spectral?.beamDirection;
    let readout = colorOnly ? `Modeled color · ${direction} probe`
      : measurements && `Modeled PW · ${direction} probe · ${angle.toFixed(0)}° · PSV ${measurements.psvCmS.toFixed(0)} / EDV ${measurements.edvCmS.toFixed(0)} cm/s`;
    if (!available) readout = `${colorOnly ? 'Color signal' : 'PW velocity'} withheld · ${reason || 'Doppler input unavailable'}`;
    return {
      available,
      readout,
      evidence: {
        status: available && colorOnly ? 'color' : spectral?.status ?? 'unavailable', reason,
        gate: scope.gate, chordMm: scope.chord, flowDirection: scope.acquisition?.flowDirection,
        angleDeg: angle, direction, measurements, coloredPixels,
        spectrum: colorOnly ? undefined : spectral?.envelopeCmS?.filter((_sample, index) => index % 12 === 0),
      },
    };
  };
}
