// Apply a reviewed posture in the export's native frame before scene placement.
const own = (object, key) => Object.hasOwn(object, key);
const vector = (value, size) => Array.isArray(value) && value.length === size && value.every(Number.isFinite);

export async function posePositions(points, use, meshDigest, definitions, exports, readChannel) {
  if (!use || !own(use, 'pose')) return;
  const {pose, ref} = use;
  if (typeof pose !== 'string' || !own(definitions, pose)) throw Error('Unknown anatomy pose: ' + pose);
  const key = ref && ref.asset + '@' + ref.revision + ':' + ref.export;
  const binding = exports[key];
  if (!binding || !meshDigest || binding.meshSha256 !== meshDigest || !own(binding.poses, pose)) {
    throw Error('Unqualified anatomy pose: ' + key + ' / ' + pose);
  }
  const profile = definitions[pose];
  if (profile.frame !== 'hra-female-skin-ras' || profile.millimetresPerUnit !== 1.5) {
    throw Error('Invalid anatomy pose frame: ' + pose);
  }
  if (profile.operation === 'supine') {
    const {centerXZ, radiusXZ, exponent, flattening, fascia} = profile;
    if (!vector(centerXZ, 2) || !vector(radiusXZ, 2) || radiusXZ.some(r => r <= 0) ||
        !Number.isSafeInteger(exponent) || exponent <= 0 || exponent % 2 ||
        !Number.isFinite(flattening) || flattening < 0 || flattening >= 1 || !vector(fascia, 4)) {
      throw Error('Invalid supine pose parameters');
    }
    for (let i = 0; i < points.length; i += 3) {
      const x = points[i], y = points[i + 1], z = points[i + 2];
      const regional = Math.exp(-(((x - centerXZ[0]) / radiusXZ[0]) ** exponent) -
        ((z - centerXZ[1]) / radiusXZ[1]) ** exponent);
      const floor = fascia[0] + fascia[1] * x * x + fascia[2] * (z - fascia[3]) ** 2;
      points[i + 1] = y - flattening * regional * Math.max(y - floor, 0);
    }
    return;
  }
  const {pivot, rotationVectorDegrees: rotation, channel} = profile;
  if (profile.operation !== 'weighted-rotation' || !vector(pivot, 3) || !vector(rotation, 3) ||
      !Math.hypot(...rotation) || typeof channel !== 'string') throw Error('Invalid weighted pose parameters');
  const pin = binding.poses[pose][channel];
  if (!pin || pin.meshSha256 !== meshDigest || pin.encoding !== 'uint8-normalized' ||
      pin.bytes !== points.length / 3 || !/^[a-f0-9]{64}$/.test(pin.sha256)) throw Error('Invalid pose channel: ' + channel);
  const weights = new Uint8Array(await readChannel('geometry/' + pin.sha256 + '.u8'));
  const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', weights));
  const digest = Array.from(hash, byte => byte.toString(16).padStart(2, '0')).join('');
  if (weights.length !== pin.bytes || digest !== pin.sha256) throw Error('Unexpected pose channel identity: ' + channel);
  const degrees = Math.hypot(...rotation);
  const [ax, ay, az] = rotation.map(v => v / degrees);
  for (let i = 0; i < weights.length; i++) {
    if (!weights[i]) continue;
    const j = i * 3, angle = degrees * Math.PI / 180 * weights[i] / 255;
    const x = points[j] - pivot[0], y = points[j + 1] - pivot[1], z = points[j + 2] - pivot[2];
    const sin = Math.sin(angle), cos = Math.cos(angle), along = (ax*x + ay*y + az*z) * (1 - cos);
    points[j] = pivot[0] + x*cos + (ay*z - az*y)*sin + ax*along;
    points[j + 1] = pivot[1] + y*cos + (az*x - ax*z)*sin + ay*along;
    points[j + 2] = pivot[2] + z*cos + (ax*y - ay*x)*sin + az*along;
  }
}

let resources;
export async function applyAnatomyPose(positions, use, digest, readAsset) {
  resources ??= Promise.all([readAsset('anatomy-poses.json', 'json'), readAsset('pose-exports.json', 'json')])
    .catch(error => { resources = undefined; throw error; });
  const [definitions, exports] = await resources;
  await posePositions(positions, use, digest, definitions, exports, file => readAsset(file, 'arrayBuffer'));
}

// The frozen Worked renderer also serves historical unposed chapter witnesses.
export async function loadWorkedPart(part, media, loadMesh, readAsset) {
  const geometry = await loadMesh(part.label, new URL(part.file, media), part.sha256);
  try {
    if (Object.hasOwn(part, 'pose')) {
      await applyAnatomyPose(geometry.attributes.position.array, part, part.sha256, readAsset);
      geometry.computeVertexNormals();
      geometry.computeBoundingBox();
    }
    return geometry;
  } catch (error) {
    geometry.dispose();
    throw error;
  }
}
