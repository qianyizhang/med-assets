// A single modeled free jet. All coordinates are echo-frame mm, all
// velocities m/s. Its direction is shared by both acquisition beams.
const orifice = [10.745424365491727, 117.714051078544, -20.970692673415076];
const outlet = [5.286193540202989, 131.14188237086358, -34.75075601075936];
const peak = 4.820484562623857;
const proximal = -9;
const distal = 20;
const highSpeedStart = -2;
const radiusAt = axial => 1.15 + 1.05 * Math.max(0, axial - 4) / (distal - 4);
const dot = (a,b) => a.reduce((sum,value,i) => sum+value*b[i],0);
const sub = (a,b) => a.map((value,i) => value-b[i]);
const add = (a,b) => a.map((value,i) => value+b[i]);
const scale = (value,factor) => value.map(coordinate => coordinate*factor);
const normalized = vector => scale(vector,1/Math.hypot(...vector));
const axis = normalized(sub(outlet,orifice));

export const aorticCorridor = Object.freeze({orifice, outlet, axis, peak, proximal, distal, highSpeedStart, radiusAt});

export function corridorPoint(point) {
  const delta = sub(point,orifice);
  const axial = dot(delta,axis);
  if (axial < proximal || axial > distal) return undefined;
  const distance = Math.hypot(...sub(delta,scale(axis,axial)));
  const fraction = distance/radiusAt(axial);
  return fraction < 1 ? {axial,fraction} : undefined;
}

// The caller supplies registered blood and leaflet/calcific occupancy in
// the current phase. Exit early on an unavailable or obscured beam.
export function colorVelocity(point, probe, peakMps, visibleBlood) {
  const loc = corridorPoint(point);
  if (!loc || !visibleBlood(point)) return undefined;
  const radial = Math.max(0, Math.min(1, (loc.fraction - .68) / .32));
  const acceleration = Math.max(0, Math.min(1, (loc.axial - proximal) / (highSpeedStart - proximal)));
  const axial = .20 + .80 * acceleration * acceleration * (3 - 2 * acceleration);
  const speed = peakMps * axial * (1 - radial * radial * (3 - 2 * radial));
  return -speed * dot(axis,normalized(sub(point,probe)));
}

export function cwVelocity(probe, down, depth, peakMps, visibleBlood) {
  let highest;
  for (let offset = .05; offset <= depth; offset += .1) {
    const value = colorVelocity(add(probe,scale(down,offset)),probe,peakMps,visibleBlood);
    if (value !== undefined && (highest === undefined || Math.abs(value) > Math.abs(highest))) highest = value;
  }
  return highest;
}
