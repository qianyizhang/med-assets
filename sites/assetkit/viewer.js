import * as T from 'three'
import { guideFor } from './inspection.js'
import { GLTFLoader } from '/vendor/examples/jsm/loaders/GLTFLoader.js'
import { OrbitControls } from '/vendor/examples/jsm/controls/OrbitControls.js'
import { parsePackedMesh } from './mesh.js'

// A local viewer never requests resources referenced outside an embedded GLB.

const readers = {
  glb: async (bytes) => {
    const manager = new T.LoadingManager()
    manager.setURLModifier((url) => {
      if (!/^(blob:|data:)/.test(url)) throw Error('External resource blocked')
      return url
    })
    const gltf = await new GLTFLoader(manager).parseAsync(bytes, '')
    // Keep original node names across Three.js name sanitization and multi-primitive groups.
    const { nodes, scenes, scene = 0 } = gltf.parser.json
    // The loader prunes associations separately for each scene. Recover the
    // default scene's roots by their declared order without mixing eye sides.
    const roots = new Map()
    if (scenes.length > 1 && scenes[scene].nodes?.length === gltf.scene.children.length)
      gltf.scene.children.forEach((obj, i) => roots.set(obj, scenes[scene].nodes[i]))
    const seen = new Set()
    gltf.scene.traverse((obj) => {
      const idx = gltf.parser.associations.get(obj)?.nodes ?? roots.get(obj)
      if (idx == null || nodes[idx]?.mesh == null) return
      let name = nodes[idx].name || 'Node ' + idx
      if (seen.has(name)) name += ' #' + idx
      seen.add(name)
      obj.userData.assetKitNode = name
    })
    return { model: gltf.scene, clips: gltf.animations }
  },
  mesh: async (bytes, e) => {
    const { positions, indices } = parsePackedMesh(bytes)
    const g = new T.BufferGeometry()
    g.setAttribute('position', new T.BufferAttribute(positions, 3))
    g.setIndex(new T.BufferAttribute(indices, 1))
    if (e.affine) g.applyMatrix4(new T.Matrix4().set(...e.affine.flat()))
    if (e.affine || e.frame?.convention === 'authored-sweep') g.rotateX(-Math.PI / 2)
    g.computeVertexNormals()
    return {
      model: new T.Mesh(g, new T.MeshStandardMaterial({ color: 0xc2816c, side: T.DoubleSide })),
      clips: [],
    }
  },
}
function renderer() {
  const r = new T.WebGLRenderer({ alpha: true, antialias: true, preserveDrawingBuffer: true })
  r.setClearColor(0, 0)
  return r
}
function dispose(scene) {
  scene.traverse((m) => {
    if (!m.isMesh && !m.isLine && !m.isPoints) return
    m.geometry.dispose()
    for (const mat of [].concat(m.material)) {
      for (const value of Object.values(mat))
        if (value?.isTexture) {
          value.source?.data?.close?.()
          value.dispose()
        }
      mat.dispose()
    }
  })
}
async function decode(e, signal) {
  const res = await fetch(e.url, { signal })
  if (!res.ok) throw Error('Exact bytes unavailable. Refresh the library.')
  return readers[e.format](await res.arrayBuffer(), e)
}

// A comparison uses one fit for both static poses. It never changes a package or calibration.
function originalName(mesh) {
  let owner = mesh
  while (owner && !owner.userData.assetKitNode) owner = owner.parent
  return owner?.userData.assetKitNode || 'Surface'
}
function comparisonModel(model, options, side) {
  const { fit, mode } = options
  // Preserve the original index order. The verifier names complete connected
  // components by triangle membership, including interleaved cavity faces.
  const faces = fit.faceGroups?.[side]
  if (faces && Object.keys(faces).length) {
    const parts = new T.Group()
    const original = model.geometry
    const indices = original.index.array
    for (const [name, group] of Object.entries(faces)) {
      const geometry = original.clone()
      geometry.setIndex(group.flatMap(i => [indices[3*i], indices[3*i+1], indices[3*i+2]]))
      const part = new T.Mesh(geometry, model.material)
      part.userData.assetKitNode = name
      parts.add(part)
    }
    original.dispose()
    model = parts
  }
  const matched = new Set(fit.shared.map((pair) => pair[side]))
  const wrapper = new T.Group()
  wrapper.add(model)
  if (side === 1) {
    wrapper.scale.setScalar(fit.scale)
    wrapper.position.fromArray(fit.offset)
  }
  const sharedMaterials = new Set()
  model.traverse((m) => {
    if (!m.isMesh) return
    const name = originalName(m)
    const common = matched.has(name)
    if (mode === 'shared') m.visible = common
    if (mode === 'overlay' || mode === 'difference') {
      if (mode === 'difference' && common && side === 1) m.visible = false
      const muted = mode === 'difference' && common
      const opacity = muted ? 0.12 : mode === 'overlay' ? 0.53 : 1
      const color = muted ? 0x85939f : side === 0 ? 0x087c70 : 0xcf4c20
      const style = (mat) => {
        sharedMaterials.add(mat)
        return new T.MeshStandardMaterial({
          color,
          side: T.DoubleSide,
          transparent: opacity < 1,
          opacity,
          depthWrite: opacity === 1,
          roughness: 0.74,
        })
      }
      m.material = Array.isArray(m.material) ? m.material.map(style) : style(m.material)
    }
  })
  for (const m of sharedMaterials) {
    for (const value of Object.values(m))
      if (value?.isTexture) {
        value.source?.data?.close?.()
        value.dispose()
      }
    m.dispose()
  }
  return wrapper
}

async function build(e, signal, options) {
  const primary = await decode(e, signal)
  let model = primary.model
  const clips = options ? [] : primary.clips
  if (options) {
    model = comparisonModel(model, options, options.side)
    if (options.second) {
      try {
        const second = await decode(options.second, signal)
        const both = new T.Group()
        both.add(model, comparisonModel(second.model, options, 1))
        model = both
      } catch (error) {
        dispose(model)
        throw error
      }
    }
  }
  const scene = new T.Scene(),
    pivot = new T.Group()
  scene.add(pivot)
  pivot.add(model)
  if (signal?.aborted) {
    dispose(scene)
    throw Error('Cancelled')
  }
  const bounds = new T.Box3().setFromObject(model, true)
  const center = bounds.getCenter(new T.Vector3()),
    size = bounds.getSize(new T.Vector3())
  const focused = options?.mode === 'shared'
  if (options) center.fromArray(focused ? options.fit.center : options.fit.viewCenter)
  const span = options
    ? focused
      ? options.fit.span
      : options.fit.viewSpan
    : Math.max(size.x, size.y, size.z)
  if (!Number.isFinite(span) || !span) {
    dispose(scene)
    throw Error('Empty geometry')
  }
  pivot.scale.setScalar(2 / span)
  pivot.position.copy(center).multiplyScalar(-2 / span)
  const camera = new T.OrthographicCamera(-1.45, 1.45, 1.45, -1.45, 0.01, 100)
  camera.position.fromArray((!options && guideFor(e)?.views[0][1]) || [1.4, 0.75, 4])
  camera.lookAt(0, 0, 0)
  scene.add(camera, new T.HemisphereLight(0xfff9f5, 0xd0dae9, 1.72))
  for (const [x, y, z, strength] of [
    [3, 5, 4, 2.05],
    [-4, 1, 2, 0.78],
    [1, 3, -4, 1.4],
  ]) {
    const light = new T.DirectionalLight(0xffffff, strength)
    light.position.set(x, y, z)
    camera.add(light)
  }
  return { scene, camera, clips, model }
}
function resize(r, camera, w, h) {
  const half = 1.28
  camera.left = -half * Math.max(1, w / h)
  camera.right = -camera.left
  camera.top = half * Math.max(1, h / w)
  camera.bottom = -camera.top
  camera.updateProjectionMatrix()
  r.setSize(w, h, false)
}
let previewRenderer
let pending = Promise.resolve()
async function portrait(e) {
  const cache = await caches.open('assetkit-portraits-v2')
  const settings = encodeURIComponent(JSON.stringify([e.format, e.frame?.convention, e.affine, guideFor(e)?.views[0][1]]))
  const key = '/portraits/r180-sized-3/' + e.sha256 + '.webp?settings=' + settings
  const cached = await cache.match(key)
  if (cached) return cached.blob()
  const { scene, camera } = await build(e)
  try {
    const r = (previewRenderer ??= renderer())
    resize(r, camera, 480, 360)
    r.render(scene, camera)
    const blob = await new Promise((resolve) => r.domElement.toBlob(resolve, 'image/webp', 0.9))
    if (!blob) throw Error('No preview')
    await cache.put(key, new Response(blob)).catch(() => {})
    return blob
  } finally {
    dispose(scene)
  }
}
export function thumbnail(e, img, onerror) {
  pending = pending
    .then(async () => {
      if (!img.isConnected) return
      const blob = await portrait(e)
      if (!img.isConnected) return
      const url = URL.createObjectURL(blob)
      img.onload = () => URL.revokeObjectURL(url)
      img.src = url
    })
    .catch(onerror)
}
export async function stage(e, host, signal, move, options) {
  const { scene, camera, clips, model } = await build(e, signal, options)
  const r = renderer(),
    canvas = r.domElement
  host.replaceChildren(canvas)
  canvas.tabIndex = 0
  canvas.setAttribute('aria-label', '3D model. Arrow keys rotate, plus and minus zoom. Home resets.')
  const orbit = new OrbitControls(camera, canvas)
  orbit.minZoom = 0.3
  orbit.maxZoom = 12
  orbit.enableDamping = false
  r.setPixelRatio(Math.min(2, devicePixelRatio))
  let syncing = false,
    playing = false,
    frame,
    time
  const mixer = new T.AnimationMixer(model)
  if (clips.length) mixer.clipAction(clips[0]).play()
  // A glTF node may split into several primitives for indexing or materials.
  // Visibility follows the named object, never an arbitrary draw range.
  const draws = [],
    objects = new Set(),
    materials = new Map()
  model.traverse((mesh) => {
    if (!mesh.isMesh) return
    const node = originalName(mesh)
    draws.push({ mesh, node, visible: mesh.visible })
    objects.add(node)
    for (const m of [].concat(mesh.material))
      materials.set(m, { transparent: m.transparent, opacity: m.opacity, wireframe: m.wireframe })
  })
  const parts = [...objects].map((node) => {
    const part = e.parts?.find((p) => p.selectors.length === 1 && p.selectors[0] === node)
    return { name: part?.label || node, nodes: [node] }
  })
  for (const [name, nodes] of guideFor(e)?.groups ?? []) {
    if (nodes.length && nodes.every((node) => objects.has(node))) parts.push({ name, nodes })
  }
  const render = () => r.render(scene, camera)
  const show = (nodes) => {
    if (!nodes.size || ![...nodes].every((name) => objects.has(name))) return false
    for (const draw of draws) draw.mesh.visible = draw.visible && nodes.has(draw.node)
    render()
    return true
  }
  const observer = new ResizeObserver(() => {
    if (!host.clientWidth || !host.clientHeight) return
    resize(r, camera, host.clientWidth, host.clientHeight)
    render()
  })
  observer.observe(host)
  orbit.addEventListener('change', () => {
    render()
    if (!syncing) move(camera, orbit.target)
  })
  function sync(other, target) {
    syncing = true
    camera.position.copy(other.position)
    camera.zoom = other.zoom
    orbit.target.copy(target)
    camera.updateProjectionMatrix()
    orbit.update()
    render()
    syncing = false
  }
  canvas.onkeydown = (ev) => {
    const delta = {
      ArrowUp: [0, -0.13],
      ArrowDown: [0, 0.13],
      ArrowLeft: [-0.13, 0],
      ArrowRight: [0.13, 0],
    }[ev.key]
    if (delta) {
      const v = new T.Spherical().setFromVector3(camera.position.clone().sub(orbit.target))
      v.theta += delta[0]
      v.phi += delta[1]
      v.makeSafe()
      camera.position.setFromSpherical(v).add(orbit.target)
    } else if (ev.key === 'Home') orbit.reset()
    else if (['+', '=', '-'].includes(ev.key))
      camera.zoom = T.MathUtils.clamp(camera.zoom * (ev.key === '-' ? 0.9 : 1.1), 0.3, 12)
    else return
    ev.preventDefault()
    camera.updateProjectionMatrix()
    orbit.update()
    render()
    move(camera, orbit.target)
  }
  function animate(now) {
    if (!playing) return
    mixer.update(Math.min(0.1, (now - time) / 1000))
    time = now
    render()
    frame = requestAnimationFrame(animate)
  }
  signal.addEventListener(
    'abort',
    () => {
      observer.disconnect()
      cancelAnimationFrame(frame)
      mixer.stopAllAction()
      orbit.dispose()
      dispose(scene)
      r.dispose()
      r.forceContextLoss()
    },
    { once: true },
  )
  return {
    sync,
    parts,
    clips,
    reset: () => orbit.reset(),
    orient(direction) {
      orbit.reset()
      camera.position.fromArray(direction)
      orbit.update()
      render()
    },
    play(value) {
      playing = value
      cancelAnimationFrame(frame)
      time = performance.now()
      if (playing) animate(time)
    },
    present(names) {
      return show(new Set(names))
    },
    isolate(i) {
      return show(i < 0 ? objects : new Set(parts[i]?.nodes))
    },
    style(wire, opacity) {
      for (const [m, initial] of materials) {
        m.wireframe = wire || initial.wireframe
        m.opacity = initial.opacity * opacity
        m.transparent = initial.transparent || opacity < 1
        m.needsUpdate = true
      }
      render()
    },
  }
}
