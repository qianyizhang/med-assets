const EPSILON = 1e-8;
const dot = (a, b) => a.reduce((sum, value, index) => sum + value * b[index], 0);

function unitVector(vector) {
  return vector?.length === 3 && vector.every(Number.isFinite)
    && Math.abs(Math.hypot(...vector) - 1) <= 1e-6;
}

// Velocities follow the exam convention of positive values toward the lens.
export function towardLens(beam, flow) {
  if (!unitVector(beam) || !unitVector(flow)) throw new RangeError('Expected unit flow and beam directions');
  return -dot(beam, flow);
}

// The corridor starts at the registered outlet and reaches a finite distal stop.
// Return depths along the forward ray in physical millimetres.
export function intersectFlowCorridor(ray, corridor) {
  const {origin, direction, depthMm} = ray;
  const {start, axis, lengthMm, radiusMm} = corridor;
  if (!unitVector(direction) || !unitVector(axis)
      || [origin, start].some(point => point?.length !== 3 || !point.every(Number.isFinite))
      || [depthMm, lengthMm, radiusMm].some(value => !Number.isFinite(value) || value <= 0)) {
    throw new RangeError('Expected a finite ray and flow corridor');
  }

  const offset = origin.map((coordinate, index) => coordinate - start[index]);
  const axialStart = dot(offset, axis);
  const axialStep = dot(direction, axis);
  let near = 0;
  let far = depthMm;
  if (Math.abs(axialStep) <= EPSILON) {
    if (axialStart <= 0 || axialStart >= lengthMm) return null;
  } else {
    const ends = [-axialStart / axialStep, (lengthMm - axialStart) / axialStep];
    near = Math.max(near, Math.min(...ends));
    far = Math.min(far, Math.max(...ends));
  }

  const radialOffset = offset.map((coordinate, index) => coordinate - axialStart * axis[index]);
  const radialDirection = direction.map((coordinate, index) => coordinate - axialStep * axis[index]);
  const a = dot(radialDirection, radialDirection);
  const b = dot(radialOffset, radialDirection);
  const c = dot(radialOffset, radialOffset) - radiusMm ** 2;
  if (a <= EPSILON) {
    if (c >= 0) return null;
  } else {
    const discriminant = b * b - a * c;
    if (discriminant <= EPSILON) return null;
    const excursion = Math.sqrt(discriminant);
    near = Math.max(near, (-b - excursion) / a);
    far = Math.min(far, (-b + excursion) / a);
  }
  return far - near > EPSILON ? {near, far} : null;
}
