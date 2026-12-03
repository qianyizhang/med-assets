function requireGeometry(part) {
  if (!(part?.positions instanceof Float32Array) || !(part.indices instanceof Uint32Array)
      || !part.positions.length || !part.indices.length
      || part.positions.length % 3 || part.indices.length % 3) {
    throw new TypeError('Expected packed cardiac positions and triangles');
  }
}

function sameTriangles(a, b) {
  return a.length === b.length && a.every((index, i) => index === b[i]);
}

// Bind motion to the acquired rest mesh. The phase evaluator supplies positions
// in the same order and frame as the frozen reference used to pack that mesh.
export function bindEchoPhase(acquired, reference) {
  requireGeometry(acquired);
  requireGeometry(reference);
  const {indices} = acquired;
  const rest = acquired.positions;
  if (!sameTriangles(indices, reference.indices) || rest.length !== reference.positions.length
      || rest.some((value, i) => !Number.isFinite(value) || value !== reference.positions[i])) {
    throw new RangeError('Cardiac rest mesh differs from its phase reference');
  }

  return function atPhase(target) {
    requireGeometry(target);
    if (target.positions.length !== rest.length || !sameTriangles(indices, target.indices)) {
      throw new RangeError('Cardiac phase changes mesh correspondence');
    }
    const positions = new Float32Array(rest.length);
    for (let i = 0; i < positions.length; i++) {
      if (!Number.isFinite(target.positions[i])) throw new RangeError('Cardiac phase has nonfinite positions');
      positions[i] = rest[i] + (target.positions[i] - reference.positions[i]);
    }
    return {...target, positions, indices};
  };
}

// Clock landmarks are [geometric phase, elapsed seconds] for one complete beat.
export function makeEchoClock(landmarks) {
  if (!Array.isArray(landmarks) || landmarks.length < 2
      || landmarks.some(pair => !Array.isArray(pair) || pair.length !== 2 || !pair.every(Number.isFinite))) {
    throw new RangeError('Expected finite cardiac clock landmarks');
  }
  const points = landmarks.map(pair => [...pair]);
  if (points[0][0] !== 0 || points[0][1] !== 0 || points.at(-1)[0] !== 1
      || points.slice(1).some(([phase, seconds], i) => phase <= points[i][0] || seconds <= points[i][1])) {
    throw new RangeError('Clock landmarks must advance from the start to the end of one beat');
  }

  function interpolate(value, input, output) {
    if (!Number.isFinite(value) || value < 0 || value > points.at(-1)[input]) {
      throw new RangeError('Cardiac clock reading is outside one beat');
    }
    const next = points.findIndex(point => point[input] >= value);
    const end = points[next];
    if (end[input] === value) return end[output];
    const start = points[next - 1];
    const fraction = (value - start[input]) / (end[input] - start[input]);
    return start[output] + fraction * (end[output] - start[output]);
  }

  return {
    beatSeconds: points.at(-1)[1],
    secondsAt: phase => interpolate(phase, 0, 1),
    phaseAt: seconds => interpolate(seconds, 1, 0),
  };
}
