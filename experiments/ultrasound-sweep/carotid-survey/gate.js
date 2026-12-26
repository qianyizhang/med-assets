// Registered sampling geometry shared by spectral and color acquisitions.
import {colorVelocityAt, registeredAcquisition} from './duplex.js';

const dot = (a, b) => a.reduce((sum, value, i) => sum + value * b[i], 0);

export function colorStation(station, stations) {
  if (station.waveform) return station;
  if (station.segment !== 'bulb') return null;
  return stations.find(s => s.side === station.side && s.segment === 'cca-dist' && s.waveform);
}

export function sampleGate(gate, {offset = 0, angleDeg, prfHz} = {}) {
  if (angleDeg == null && gate?.beamDirection && gate?.flowDirection) {
    const normal = Math.hypot(...gate.beamDirection) * Math.hypot(...gate.flowDirection);
    const projection = Math.abs(dot(gate.beamDirection, gate.flowDirection) / normal);
    angleDeg = Math.acos(Math.min(1, projection)) * 180 / Math.PI;
  }
  return registeredAcquisition(gate, {radiusFraction: Math.abs(offset), angleDeg, prfHz});
}

// The signed offset is in lumen radii. Positions are in pixels on the saved image.
export function gatePlacement(view, gate, radiusOffset = 0) {
  if (!view || !gate?.centerPx) return null;
  const [gx, gy] = gate.centerPx;
  const [fx, fy] = [dot(gate.flowDirection, view.width), dot(gate.flowDirection, view.beam)];
  const flowScale = Math.hypot(fx, fy) || 1;
  const [bx, by] = [dot(gate.beamDirection, view.width), dot(gate.beamDirection, view.beam)];
  const beamScale = Math.hypot(bx, by) || 1;
  const offset = radiusOffset * gate.diameterMm / (2 * view.mmPerPx);
  const x = gx - fy / flowScale * offset;
  const y = gy + fx / flowScale * offset;
  const originY = gate.steeredOriginPx?.[1] ?? gy - by * 31 / beamScale;
  const originX = x + (originY - y) * bx / by;
  const outside = !Number.isFinite(originX) || originX < 0 || originX >= view.widthPx;
  return { x, y, fx, fy, bx, by, beamScale, originX, originY, outside };
}

// Keep a gated connected component without changing the supplied mask.
export function colorMask({width, height, data}, centerPx) {
  const bytes = new Uint8ClampedArray(data);
  if (centerPx) {
    // Legacy union masks can include neighboring vessels. Start inside the
    // gated lumen and retain only its visible connected component.
    const startX = Math.round(centerPx[0]);
    const startY = Math.round(centerPx[1]);
    let start = -1;
    let closest = Infinity;
    for (let y = Math.max(0, startY - 10); y <= Math.min(height - 1, startY + 10); y += 1) {
      for (let x = Math.max(0, startX - 10); x <= Math.min(width - 1, startX + 10); x += 1) {
        const i = y * width + x;
        const distance = (x - startX) ** 2 + (y - startY) ** 2;
        if (bytes[i * 4] >= 100 && bytes[i * 4 + 3] >= 100 && distance < closest) { start = i; closest = distance; }
      }
    }
    const component = new Uint8Array(width * height);
    const visited = start < 0 ? [] : [start];
    if (start >= 0) component[start] = 1;
    for (let position = 0; position < visited.length; position += 1) {
      const i = visited[position];
      const x = i % width;
      const y = Math.floor(i / width);
      const neighbors = [[x - 1, y], [x + 1, y], [x, y - 1], [x, y + 1]];
      for (const [nx, ny] of neighbors) {
        if (nx < 0 || ny < 0 || nx >= width || ny >= height) continue;
        const k = ny * width + nx;
        if (component[k] || bytes[4 * k] < 100 || bytes[4 * k + 3] < 100) continue;
        component[k] = 1;
        visited.push(k);
      }
    }
    for (let i = 0; i < component.length; i += 1) if (!component[i]) bytes[4 * i] = 0;
  }
  const columns = Array.from({ length: width }, () => [height, -1]);
  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      const i = (y * width + x) * 4;
      if (bytes[i] < 100 || bytes[i + 3] < 100) continue;
      columns[x][0] = Math.min(columns[x][0], y);
      columns[x][1] = y;
    }
  }
  return { width, height, bytes, columns };
}

export function colorPixels({width, height, bytes, columns}, waveform, acquisition, phase) {
  const pixels = new Uint8ClampedArray(width * height * 4);
  const maxVelocity = 100 * 1540 * (acquisition.prfHz ?? 6500) / (4 * (acquisition.frequencyMHz ?? 5) * 1e6);
  const velocities = Array.from({ length: 101 }, (_, radial) =>
    colorVelocityAt(waveform, acquisition, { phase, radiusFraction: radial / 100 }));
  for (const [x, [low, high]] of columns.entries()) {
    if (high < low) continue;
    const mid = (low + high) / 2;
    const half = Math.max(1, (high - low) / 2);
    for (let y = low; y <= high; y += 1) {
      const i = (y * width + x) * 4;
      if (bytes[i] < 100 || bytes[i + 3] < 100) continue;
      const radial = Math.min(100, Math.round(100 * Math.abs(y - mid) / half));
      const velocity = velocities[radial];
      const strength = Math.min(1, Math.abs(velocity) / maxVelocity);
      if (!(strength > .03)) continue;
      pixels.set(velocity > 0
        ? [238, 55 + 145 * strength, 44 - 18 * strength, 125 + 107 * strength]
        : [30 + 79 * strength, 86 + 133 * strength, 235, 125 + 107 * strength], i);
    }
  }
  return pixels;
}
