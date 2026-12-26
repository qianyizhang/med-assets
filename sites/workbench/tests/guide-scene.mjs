// Runs only in the Playwright page. Observe the real local viewer through
// Three's render callback, without changing player code or the study.
export async function observeScene() {
  const T = await import('/viewer/vendor/build/three.module.js')
  const canvas = document.getElementById('twin')
  let camera, probe, ring, anatomy, anchor
  const previous = T.Scene.prototype.onAfterRender
  T.Scene.prototype.onAfterRender = function (renderer, scene, view) {
    previous.apply(this, arguments)
    if (renderer.domElement !== canvas || renderer.getScissorTest()) return // ignore the inset
    camera = view
    const groups = scene.children.filter(o => o.isGroup)
    probe = groups.find(g => g.children.some(o => o.geometry?.type === 'CylinderGeometry'))
    ring = scene.children.find(o => o.geometry?.type === 'RingGeometry')
    anatomy = groups.find(g => g !== probe)
  }

  const rect = () => canvas.getBoundingClientRect()
  const project = point => {
    const { x, y, width, height } = rect()
    const v = point.clone().project(camera)
    return [x + (1 + v.x) * width / 2, y + (1 - v.y) * height / 2]
  }
  const ray = new T.Raycaster()
  function hit([x, y], onProbe) {
    const r = rect()
    ray.setFromCamera(new T.Vector2(2 * (x - r.x) / r.width - 1, 1 - 2 * (y - r.y) / r.height), camera)
    if (onProbe) {
      if (!probe.visible) return
      return ray.intersectObjects(probe.children.filter(o => o.material.isMeshStandardMaterial), false)[0]
    }
    // Match the player's pickable anatomy, then confirm through hover and click.
    const parts = anatomy.children.filter(o => o.visible && o.material.opacity > 0.24)
    return ray.intersectObjects(parts, false)[0]
  }
  const clear = p => document.elementFromPoint(...p) === canvas
  function targets(onProbe) {
    if (!camera || !probe || !anatomy || !ring) throw Error('Missing main Guides scene objects')
    const r = rect()
    const center = onProbe ? project(probe.position) : [r.x + r.width / 2, r.y + r.height / 2]
    const candidates = onProbe
      ? probe.children.filter(o => o.material.isMeshStandardMaterial)
          .map(o => project(o.getWorldPosition(new T.Vector3())))
      : [center]
    for (let i = 1; i <= 10; i++) {
      for (let j = 0; j < 12; j++) {
        const angle = Math.PI * j / 6
        const radius = i * (onProbe ? 6 : Math.min(r.width, r.height) / 24)
        candidates.push([center[0] + radius * Math.cos(angle), center[1] + radius * Math.sin(angle)])
      }
    }
    for (const p of candidates) {
      const inside = p.map(Math.round)
      if (!clear(inside)) continue
      const picked = hit(inside, onProbe)
      if (!picked) continue
      // Find the actual silhouette along a horizontal line. Use points on
      // either side, close enough to cross the boundary in a short drag.
      for (const sign of [1, -1]) {
        for (let i = 4; i <= 160; i += 4) {
          const at = d => [inside[0] + sign * d, inside[1]]
          if (!clear(at(i))) break
          if (hit(at(i), onProbe)) continue
          const inner = at(i - 4), outer = at(i + 12)
          if (!clear(outer) || hit(outer, onProbe)) break
          const off = at(i + 38)
          if (!clear(off) || hit(off, onProbe)) break
          const root = onProbe ? probe : anatomy
          anchor = { root, local: root.worldToLocal(picked.point.clone()) }
          return { inside, inner, outer, off, sign }
        }
      }
    }
    throw Error('No unobstructed hit and miss pair for ' + (onProbe ? 'probe' : 'anatomy'))
  }

  // Same central row the renderer uses for apertureFraction. Read the
  // live contact map rather than inferring contact from an overlapping mesh.
  function contactFraction() {
    const film = probe.children.find(o => o.material.uniforms?.contactMap)
    const { data, width, height } = film.material.uniforms.contactMap.value.image
    const offset = Math.floor(height / 2) * width
    let count = 0
    for (let i = 0; i < width; i++) count += data[4 * (offset + i) + 1]
    return count / width
  }

  function sample(pointer) {
    const q = probe.quaternion
    const axis = v => v.applyQuaternion(q).toArray()
    return {
      contact: ring.position.toArray(),
      contactFraction: contactFraction(),
      screen: project(ring.position),
      beam: axis(new T.Vector3(0, 1, 0)),
      width: axis(new T.Vector3(1, 0, 0)),
      eye: camera.position.toArray(),
      look: camera.getWorldDirection(new T.Vector3()).toArray(),
      right: new T.Vector3(1, 0, 0).applyQuaternion(camera.quaternion).toArray(),
      up: new T.Vector3(0, 1, 0).applyQuaternion(camera.quaternion).toArray(),
      grabbed: project(anchor.root.localToWorld(anchor.local.clone())),
      overProbe: pointer && !!hit(pointer, true),
      tool: document.getElementById('dragButton').dataset.tool,
      limit: document.getElementById('notice').textContent.startsWith('Scan limit'),
      selected: !document.getElementById('picked').hidden,
    }
  }
  window.motion = { targets, sample }
}
