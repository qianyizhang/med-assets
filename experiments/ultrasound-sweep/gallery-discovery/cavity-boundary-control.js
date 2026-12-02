const cavityBoundarySweepIds = new Set([
  'pregnancy-mid-brain',
  'pregnancy-mid-heart',
  'pregnancy-mid-abdomen',
  'pregnancy-mid-spine-limbs',
  'pregnancy-mid-placenta',
]);
const cavityBoundaryColor = '#5fffd0';

function cavityBoundarySegments(geometry, origin, normal) {
  const epsilon = 1e-6;
  const positions = geometry.getAttribute('position');
  const indices = geometry.index.array;
  const distance = new Float64Array(positions.count);
  for (let i = 0; i < distance.length; ++i) {
    distance[i] = (positions.getX(i) - origin.x) * normal.x
      + (positions.getY(i) - origin.y) * normal.y
      + (positions.getZ(i) - origin.z) * normal.z;
  }

  const segments = new Map();
  const coplanarEdges = new Map();
  const pointCache = new Map();
  const edgeKey = (a, b) => a < b ? `${a}:${b}` : `${b}:${a}`;
  function point(a, b = a) {
    const key = edgeKey(a, b);
    if (!pointCache.has(key)) {
      const point = new THREE.Vector3().fromBufferAttribute(positions, a);
      if (a === b) {
        point.addScaledVector(normal, -distance[a]);
      } else {
        const other = new THREE.Vector3().fromBufferAttribute(positions, b);
        point.lerp(other, distance[a] / (distance[a] - distance[b]));
      }
      pointCache.set(key, { key, point });
    }
    return pointCache.get(key);
  }
  function segment(a, b) {
    if (a.point.distanceToSquared(b.point) <= epsilon ** 2) return;
    segments.set(edgeKey(a.key, b.key), [a.point, b.point]);
  }

  for (let i = 0; i < indices.length; i += 3) {
    const face = [indices[i], indices[i + 1], indices[i + 2]];
    const signs = face.map(vertex => Math.abs(distance[vertex]) <= epsilon ? 0 : Math.sign(distance[vertex]));
    if (signs.every(sign => sign === 1) || signs.every(sign => sign === -1)) continue;
    const flat = signs.every(sign => sign === 0);
    const cut = [];
    for (let j = 0; j < 3; ++j) {
      const k = (j + 1) % 3;
      const [a, b] = [face[j], face[k]];
      if (flat) {
        // Shared coplanar edges are interior to the flat patch.
        const key = edgeKey(a, b);
        if (!coplanarEdges.delete(key)) coplanarEdges.set(key, [a, b]);
      } else if (signs[j] === 0) {
        cut.push(point(a));
      } else if (signs[j] * signs[k] < 0) {
        cut.push(point(a, b));
      }
    }
    if (cut.length === 2) segment(...cut);
  }
  for (const [a, b] of coplanarEdges.values()) segment(point(a), point(b));

  const endpoints = new Float32Array(segments.size * 6);
  let offset = 0;
  for (const [a, b] of segments.values()) {
    a.toArray(endpoints, offset);
    b.toArray(endpoints, offset + 3);
    offset += 6;
  }
  return endpoints;
}

function mountCavityBoundaryControl(canvas, config, cavity, sector, internal, invalidate) {
  const embedded = new URLSearchParams(location.search).get('embed') === '1';
  if (embedded || !cavity?.index || !cavityBoundarySweepIds.has(config.id)) return;

  const button = document.createElement('button');
  button.id = 'cavityBoundary';
  button.type = 'button';
  button.className = 'viewButton';
  button.textContent = 'Show cavity boundary';
  button.setAttribute('aria-controls', canvas.id);
  button.setAttribute('aria-pressed', 'false');
  const fetalButton = document.getElementById('fetalExterior');
  if (!fetalButton) button.style.marginInlineEnd = 'auto';
  (fetalButton ?? document.getElementById('cameraPresets')).before(button);

  const legend = document.createElement('span');
  legend.hidden = true;
  legend.setAttribute('role', 'status');
  Object.assign(legend.style, {
    position: 'absolute', insetBlockStart: '10px', insetInlineEnd: '10px',
    padding: '4px 8px', borderRadius: '4px', background: '#152323', color: cavityBoundaryColor,
    fontSize: '12px', pointerEvents: 'none',
  });
  canvas.after(legend);

  let enabled = false;
  let line;
  function update() {
    if (!enabled) return;
    // The sector's local y=0 follows the exact authored plane, including interpolated poses.
    const normal = vec(0, 1, 0).applyQuaternion(sector.quaternion).normalize();
    const endpoints = cavityBoundarySegments(cavity, sector.position, normal);
    if (!line) {
      line = new THREE.LineSegments(new THREE.BufferGeometry(), new THREE.LineBasicMaterial({
        color: cavityBoundaryColor, transparent: true, depthTest: false, depthWrite: false, toneMapped: false,
      }));
      // Draw this teaching annotation over the translucent surfaces without changing them.
      line.renderOrder = 5;
      line.frustumCulled = false;
      internal.add(line);
    }
    line.geometry.dispose();
    line.geometry = new THREE.BufferGeometry();
    line.geometry.setAttribute('position', new THREE.BufferAttribute(endpoints, 3));
    line.visible = endpoints.length > 0;
    const text = line.visible ? 'Modeled cavity boundary' : 'No cavity boundary in this probe plane';
    if (legend.textContent !== text) legend.textContent = text;
  }

  function setEnabled(value) {
    enabled = value;
    button.setAttribute('aria-pressed', String(value));
    legend.hidden = !value;
    if (value) update();
    else if (line) line.visible = false;
    invalidate();
  }
  function restoreOnReturn(event) {
    if (event.persisted) setEnabled(false);
  }

  button.onclick = () => setEnabled(!enabled);
  window.addEventListener('pageshow', restoreOnReturn);
  return {
    update,
    dispose() {
      window.removeEventListener('pageshow', restoreOnReturn);
      if (line) {
        line.removeFromParent();
        line.geometry.dispose();
        line.material.dispose();
      }
      legend.remove();
      button.remove();
    },
  };
}
