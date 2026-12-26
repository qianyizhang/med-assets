import { overview, patientView } from '../../../packages/ultrasound-runtime/regional/regional-camera.ts'
import { belongs, cardiac, category, color, hide, names, opacity, skin, title, viewsFor } from './anatomy.js'
import { groupZh, roleZh } from './anatomy-zh.js'
import { isZh, t } from './i18n.js'
import { tools } from './shortcuts.js'
import { probeGrip } from './probe-grip.js'
import { icon } from './icons.js'
import { AnatomyScene, ContactSurface } from '../../../packages/ultrasound-runtime/volumetric/index.js'
import { scanOrigin, clamp } from '../../../packages/ultrasound-runtime/volumetric/geometry.js'

const $ = (id) => document.getElementById(id)
const partLabel = (role) => (isZh() && roleZh(role)) || title(role)
const groupLabel = (name) => (isZh() && groupZh(name)) || name

// Keep short names on the model. Search and hover also expand abbreviations.
const terms = {
  target: 'Retroareolar cyst',
  'left-capsule': 'Left axillary lymph node capsule',
  'left-hilum': 'Left axillary lymph node fatty hilum',
  'left-abnormal-capsule': 'Left axillary lymph node capsule (variant)',
  'left-abnormal-hilum': 'Left axillary lymph node fatty hilum (variant)',
  'right-cortex': 'Right cervical lymph node cortex',
  'right-fatty-hilum': 'Right cervical lymph node fatty hilum',
  'right-cca': 'Right common carotid artery (CCA)',
  'right-ica': 'Right internal carotid artery (ICA)',
  'right-eca': 'Right external carotid artery (ECA)',
  'right-jugular': 'Right internal jugular vein (IJV)',
  'right-scm': 'Right sternocleidomastoid (SCM)',
  'lvot-lumen': 'Left ventricular outflow tract (LVOT) lumen',
  'lvot-wall': 'Left ventricular outflow tract (LVOT) wall',
  'rvot-lumen': 'Right ventricular outflow tract (RVOT) lumen',
  'rvot-wall': 'Right ventricular outflow tract (RVOT) wall',
  'nt-fluid': 'Nuchal translucency (NT)',
  'bio-normal-cavum': 'Cavum septi pellucidi (CSP)',
  cavum: 'Cavum septi pellucidi (CSP)',
}
const englishName = (role) => terms[role] ?? title(role)

// Look across the neck where a front view would send a lateral slide
// mostly into depth. Elevate the transverse views to reveal the handle.
// These are body camera angles in the patient frame, never probe angles.
const transverseView = [(55 * Math.PI) / 180, (20 * Math.PI) / 180]
const carotidViews = new Map([
  ['carotid-normal--right-transverse', transverseView],
  ['carotid-plaque--right-transverse', transverseView],
  ['carotid-normal--right-ica-gray', [Math.PI / 3, 0.1]],
])

export function createStage(T, actions) {
  const canvas = $('twin'),
    twin = new AnatomyScene(T, canvas, () => {})
  twin.listeners.abort()
  const vector = (a) => twin.vector(a)
  const clip = new T.Vector4()
  const detailWindow = new T.Vector4(0, 0, 0, 0)
  const lower = new T.Vector3(),
    upper = new T.Vector3()
  const section = { value: 0 },
    shade = { value: 1 }
  const ring = new T.Mesh(
    new T.RingGeometry(15, 16, 64),
    new T.MeshBasicMaterial({
      color: 0x9ffff1,
      transparent: true,
      opacity: 0.9,
      depthTest: false,
      depthWrite: false,
      side: T.DoubleSide,
    }),
  )
  ring.frustumCulled = false
  ring.renderOrder = 12
  twin.scene.add(ring)

  // The scene uses an opaque drawing buffer. Shade the backdrop in camera space.
  twin.scene.background = new T.Color(0x101323)
  const bg = new T.Mesh(
    new T.PlaneGeometry(2, 2),
    new T.ShaderMaterial({
      depthWrite: false,
      depthTest: false,
      vertexShader: 'varying vec2 v; void main(){v=uv;gl_Position=vec4(position.xy,0.9999,1.0);}',
      fragmentShader: `varying vec2 v;
 void main(){
 vec2 p=v-vec2(.52,.47);
 float haze=exp(-5.3*dot(p,p));
 float light=exp(-11.*distance(v,vec2(.72,.68)));
 float grain=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453);
 gl_FragColor=vec4(vec3(.022,.029,.054)+vec3(.112,.089,.12)*haze+vec3(.13,.063,.05)*light+.012*(grain-.5),1.);
 }`,
    }),
  )
  bg.frustumCulled = false
  bg.renderOrder = -100
  twin.scene.add(bg)
  twin.scene.children.filter((o) => o.isLight).forEach((o) => (o.intensity *= 0.205))
  const light = (color, power, x, y, z) => {
    const l = new T.DirectionalLight(color, power)
    l.position.set(x, y, z)
    twin.scene.add(l)
  }
  light(0xffdbc7, 1.65, -100, 55, 125)
  light(0xff8865, 3.3, 65, -90, 44)
  light(0x68cbff, 3.4, -50, -70, -30)

  const planeMat = new T.MeshBasicMaterial({
    color: 0x5cdedc,
    transparent: true,
    opacity: 0.092,
    depthWrite: false,
    side: T.DoubleSide,
    blending: T.AdditiveBlending,
  })
  const texture = new T.CanvasTexture($('scan'))
  texture.generateMipmaps = false
  texture.minFilter = T.LinearFilter
  planeMat.map = texture
  const cart = { value: new T.Vector4() },
    fan = { value: new T.Vector3() }
  planeMat.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, { cart, fan })
    shader.fragmentShader =
      'uniform vec4 cart;uniform vec3 fan;\n' +
      shader.fragmentShader.replace(
        '#include <map_fragment>',
        `
    #include <map_fragment>
    {
     vec2 p=vec2(cart.w+cart.x*vMapUv.x,cart.y+cart.z*(1.-vMapUv.y)+fan.x);
     float depth=length(p)-fan.x;
     if(depth<0.||depth>=fan.z||abs(atan(p.x,p.y))>fan.y)discard;
    }
  `,
      )
  }
  planeMat.color.set(0xa4edfb)
  planeMat.opacity = 0.28
  const field = new T.Mesh(new T.BufferGeometry(), planeMat)
  field.geometry.setAttribute('uv', new T.Float32BufferAttribute([0, 1, 1, 1, 1, 0, 0, 0], 2))
  field.geometry.setIndex([0, 1, 2, 2, 3, 0])
  field.frustumCulled = false
  field.renderOrder = 7
  twin.scene.add(field)
  const edges = new T.BufferAttribute(new Float32Array(12), 3)
  field.geometry.setAttribute('position', edges)
  twin.wedge.material.opacity = 0.11
  let kind,
    axes,
    bodyFrame,
    items = [],
    scope,
    tool = 'orbit',
    body = false,
    guideScope,
    selected,
    solo,
    plane = true,
    drag,
    pose,
    aperture,
    patch,
    active = [],
    frame,
    queued
  const grid = { value: 0 }
  let updating = false
  const draw = twin.draw.bind(twin)
  twin.draw = () => {
    if (!updating) {
      draw()
      labels()
    }
  }
  function install(key, r, assets) {
    kind = key
    axes = r.orientation
    bodyFrame = overview(r)
    if (!axes) throw Error('Missing patient orientation for ' + r.id)
    const up = vector(axes.up).normalize(),
      front = vector(axes.front).normalize()
    const patientAxes = new T.Matrix3()
      .setFromMatrix4(new T.Matrix4().makeBasis(front.clone().cross(up).normalize(), front, up))
      .transpose()
    pose = null
    // Playback can replace a variant while the user is moving the camera.
    // Explicit navigation cancels the gesture before installing the region.
    selected = solo = null
    slideState = null
    lower.fromArray(r.origin)
    upper.fromArray(r.origin.map((x, i) => x + r.spacing[i] * (r.dims[i] - 1)))
    const entries = assets.displays.filter((m) => !hide.test(m.role)).map((m) => ({ ...m, color: color(m) }))
    twin.install('scan', entries, new ContactSurface(assets.skins), r.cameraCenter, r.cameraDistance)
    items = twin.groups.get('scan').objects
    $('names').replaceChildren()
    for (const [i, o] of items.entries()) {
      const role = (o.role = entries[i].role)
      const mat = o.mesh.material,
        original = mat.onBeforeCompile
      mat.depthWrite = false
      o.mesh.geometry.computeBoundingBox()
      mat.roughness = 0.42
      mat.onBeforeCompile = (shader) => {
        original(shader)
        Object.assign(shader.uniforms, {
          cut: { value: clip },
          detail: { value: detailWindow },
          section,
          shade,
          grid,
          patientAxes: { value: patientAxes },
          lower: { value: lower },
          upper: { value: upper },
          outer: { value: Number(role === 'torso') },
          wall: { value: Number(role.endsWith('-wall') || role.endsWith('-lumen')) },
        })
        shader.vertexShader =
          'varying vec3 positionMm;\n' +
          shader.vertexShader.replace(
            'vec3 transformed=',
            'positionMm=loadedPosition((modelMatrix*vec4(position,1.)).xyz);vec3 transformed=',
          )
        shader.fragmentShader =
          'varying vec3 positionMm;uniform mat3 patientAxes;uniform vec4 cut,detail; uniform float section,shade,grid,outer,wall; uniform vec3 lower,upper;\n' +
          shader.fragmentShader
        shader.fragmentShader = shader.fragmentShader.replace(
          '#include <opaque_fragment>',
          `
      float sd=dot(cut,vec4(positionMm,1.));
      if (detail.w>0.) {
        float radial=distance(positionMm,detail.xyz)/detail.w;
        float away=abs(sd)/detail.w;
        diffuseColor.a *= (1.-smoothstep(.22,.52,radial))*(1.-smoothstep(.065,.21,away));
        if(diffuseColor.a<.006)discard;
      }
      if(section>.5 && wall>.5 && sd*dot(cut,vec4(cameraPosition,1.))>0.)discard;
      float edge=pow(1.-clamp(abs(dot(normal,normalize(vViewPosition))),0.,1.),2.);
      outgoingLight+=edge*(vec3(.055,.086,.116)+diffuse*.36);
      outgoingLight+=vec3(.26,.62,.66)*shade*(1.-smoothstep(.04,.42,abs(sd)));
      if(outer>.5){
        vec3 dist=min(positionMm-lower,upper-positionMm);
        float coverage=smoothstep(0.,6.,min(dist.x,min(dist.y,dist.z)));
        vec3 coord=(patientAxes*positionMm)/19.;
        vec3 w=fwidth(coord);
        vec3 lines=abs(fract(coord-.5)-.5)/max(w,vec3(.0001));
        float l=1.-min(1.,min(lines.x,min(lines.y,lines.z)));
        outgoingLight=mix(outgoingLight,vec3(.44,.85,.86),.2+l*.65);
        diffuseColor.a=.027+edge*.14+coverage*(.019+edge*.12+grid*l*.19);
      }
      #include <opaque_fragment>`,
        )
      }
    }
    scope = null
    twin.select('scan')
  }
  function valveMeshes(meshes) {
    for (const { role, mesh } of items) {
      const entry = meshes.get(role)
      if (!entry) continue
      const g = new T.BufferGeometry()
      g.setAttribute('position', new T.BufferAttribute(entry.positions, 3))
      g.setIndex(new T.BufferAttribute(entry.indices, 1))
      g.computeVertexNormals()
      g.computeBoundingBox()
      g.computeBoundingSphere()
      mesh.geometry.dispose()
      mesh.geometry = g
    }
  }
  // Keep the renderer's spherical coordinates as an output only. Camera-local
  // increments carry the up vector through either pole without a lookAt flip.
  const radiansPerPixel = 0.008
  const pixelScale = (depth) =>
    (2 * depth * Math.tan(T.MathUtils.degToRad(twin.camera.fov / 2))) / canvas.clientHeight
  function orbit(base, dx, dy, depth) {
    const angles = new T.Euler(-dy * radiansPerPixel, -dx * radiansPerPixel, 0, 'YXZ')
    const q = base.clone().multiply(new T.Quaternion().setFromEuler(angles))
    const eye = new T.Vector3(0, 0, 1).applyQuaternion(q)
    if (depth) {
      // Put the temporary pivot behind the picked surface. Its lever arm
      // gives roughly one pixel of motion per pixel dragged near the center.
      // Shift along the view axis without changing zoom or jumping on press.
      const pivotDepth = depth + pixelScale(depth) / radiansPerPixel
      const previous = new T.Vector3(0, 0, 1).applyQuaternion(base)
      twin.target = vector(twin.target)
        .addScaledVector(previous.sub(eye), twin.distance - pivotDepth)
        .toArray()
    }
    twin.yaw = Math.atan2(eye.x, eye.y)
    twin.pitch = Math.atan2(eye.z, Math.hypot(eye.x, eye.y))
    twin.camera.up.set(0, 1, 0).applyQuaternion(q)
    twin.draw()
  }
  function bounds(list) {
    const box = new T.Box3()
    for (const o of list) box.union(o.mesh.geometry.boundingBox)
    if (box.isEmpty()) return null
    const d = box.getSize(new T.Vector3())
    return [box.getCenter(new T.Vector3()).toArray(), Math.max(15, Math.max(d.x, d.y, d.z) * 2.55)]
  }
  // The active camera lives in the scene. Keep the other camera and
  // the pre-exploration view separate from the saved probe pose.
  let bodyCamera, detailCamera, guideCamera, bodyAngles
  let bodyAdjusted = false
  let focusPoint,
    detailDistance,
    exploring = false
  function camera() {
    return {
      bodyView: body,
      yaw: twin.yaw,
      pitch: twin.pitch,
      distance: twin.distance,
      target: [...twin.target],
      up: twin.camera.up.toArray(),
    }
  }
  function restore({ up, bodyView, ...state }) {
    cancelAnimationFrame(transition)
    body = bodyView
    Object.assign(twin, state)
    twin.camera.up.fromArray(up)
    twin.draw()
  }
  // Express the overview relative to the registered anatomy. The renderer
  // still consumes world-space spherical angles and an up vector.
  function defaultCamera(full) {
    const [target, distance] = framing(full ? 'body' : actions.scope())
    const [, , azimuth, elevation] = bodyFrame
    const angles = full && bodyAngles ? bodyAngles : [azimuth, elevation]
    const state = {
      bodyView: full,
      target,
      distance: distance * Math.max(1, (0.92 * canvas.clientHeight) / canvas.clientWidth),
      ...patientView(axes, ...angles),
    }
    if (!full && kind === 'pregnancy')
      Object.assign(state, { up: [0.61, -0.78, 0.16], yaw: -1.56, pitch: -0.4 })
    if (!full && kind === 'heart') Object.assign(state, { up: [0.1, 1, 0.14], yaw: 2.95, pitch: 1.38 })
    if (!full && exploring && focusPoint)
      Object.assign(state, { target: focusPoint.toArray(), distance: detailDistance })
    return state
  }
  function secondaryCamera() {
    return (body ? detailCamera : bodyCamera) ?? defaultCamera(!body)
  }
  function swap() {
    if (body) bodyCamera = camera()
    else detailCamera = camera()
    restore(secondaryCamera())
    visibility()
  }
  function explore(on, openBody = false) {
    if (kind === 'carotid') {
      const next = carotidViews.get(actions.presetId())
      if (bodyAngles !== next) {
        bodyAngles = next
        if (!bodyAdjusted && !drag) {
          bodyCamera = null
          if (body) home()
        }
      }
    }
    if (on === exploring) return
    exploring = on
    if (on) {
      guideCamera = body ? secondaryCamera() : camera()
      if (openBody) {
        solo = false
        selected = null
        if (!body) restore(bodyCamera ?? defaultCamera(true))
      }
    } else {
      if (body) bodyCamera = camera()
      restore(guideCamera ?? defaultCamera(false))
    }
    focusPoint = null
    detailCamera = null
  }
  // Track the center of the displayed scan window in patient space, even
  // between labeled structures. Preserve the user's orbit, pan and zoom.
  function track(origin, w, y, h, x) {
    if (!exploring) return
    const next = vector(origin)
      .addScaledVector(vector(pose.width), x + w / 2)
      .addScaledVector(vector(pose.beam), y + h / 2)
    const distance = clamp(h * 2.47, 105, 540)
    const detail = body ? detailCamera : camera()
    if (focusPoint && detail) {
      detail.target = vector(detail.target).add(next).sub(focusPoint).toArray()
      detail.distance = clamp((detail.distance * distance) / detailDistance, 6, 1350)
    }
    focusPoint = next
    detailDistance = distance
    const state = detail ?? defaultCamera(false)
    if (body) detailCamera = state
    else if (detail) {
      twin.target = detail.target
      twin.distance = detail.distance
    }
  }
  const isCardiac = (key) =>
    kind === 'pregnancy' && ['chambers', 'arches', 'veins', 'valves', 'cut'].includes(key)
  const area = (key) => (isCardiac(key) ? 'chest' : kind === 'pregnancy' ? key : kind)
  function framing(key) {
    if (key === 'body') return bodyFrame
    if (key === 'survey') {
      if (kind === 'breast') return [bodyFrame[0], bodyFrame[1] * 0.78]
      return [bodyFrame[0], bodyFrame[1] * 0.74]
    }
    if (isCardiac(key)) return [[18, 36, 113], 96]
    if (kind === 'heart') return [[0, 88, -7], 394]
    return (
      bounds(
        items.filter(
          (o) =>
            belongs(o.role, kind === 'abdomen' ? 'liver' : key, kind) && !skin.test(o.role) && !o.patchId,
        ),
      ) || bodyFrame
    )
  }
  let transition
  function frameView([target, distance], animate = true) {
    cancelAnimationFrame(transition)
    distance *= Math.max(1, (0.92 * canvas.clientHeight) / canvas.clientWidth)
    const from = twin.target,
      start = twin.distance,
      t0 = performance.now()
    const tick = (now) => {
      const t = clamp((now - t0) / 350, 0, 1)
      const u = t * t * (3 - 2 * t)
      twin.target = target.map((v, i) => from[i] + (v - from[i]) * u)
      twin.distance = start + (distance - start) * u
      twin.draw()
      if (t < 1) transition = requestAnimationFrame(tick)
    }
    if (animate && !matchMedia('(prefers-reduced-motion: reduce)').matches)
      transition = requestAnimationFrame(tick)
    else tick(t0 + 350)
  }
  function home() {
    if (body) bodyAdjusted = false
    restore(defaultCamera(body))
  }
  // A bounding-box center can fall outside a curved vessel. Anchor the
  // selection ring to a real vertex near the middle of the mesh.
  function anchor(geometry) {
    const { position } = geometry.attributes
    const center = geometry.boundingSphere.center
    const vertex = new T.Vector3(),
      nearest = new T.Vector3()
    let best = Infinity
    for (let i = 0; i < position.count; i++) {
      vertex.fromBufferAttribute(position, i)
      const distance = vertex.distanceToSquared(center)
      if (distance < best) {
        nearest.copy(vertex)
        best = distance
      }
    }
    return nearest
  }
  let pinnedGeometry, pinned
  function labels() {
    if (!scope) return
    const width = canvas.clientWidth,
      height = canvas.clientHeight,
      used = []
    const pin = $('pin')
    pin.hidden = true
    if (selected && !solo && selected.mesh.visible) {
      if (pinnedGeometry !== selected.mesh.geometry) {
        pinnedGeometry = selected.mesh.geometry
        pinned = anchor(pinnedGeometry)
      }
      const position = pinned.clone().project(twin.camera)
      if (Math.abs(position.z) <= 1 && Math.abs(position.x) < 0.96 && Math.abs(position.y) < 0.96) {
        pin.style.left = (1 + position.x) * 50 + '%'
        pin.style.top = (1 - position.y) * 50 + '%'
        pin.hidden = false
      }
    } else pinnedGeometry = null
    for (const node of $('names').children) {
      node.hidden = true
      if (body || exploring || drag || solo || selected || current() !== 'orbit' || width < 415) continue
      const item = items.find((o) => o.role === node.value)
      if (!item?.mesh.visible) continue
      const c = item.mesh.geometry.boundingSphere.center.clone().project(twin.camera)
      if (Math.abs(c.z) > 1 || Math.abs(c.x) > 1) continue
      const x = ((1 + c.x) * width) / 2,
        y = ((1 - c.y) * height) / 2,
        left = x < width * 0.5
      const arm = Math.min(90, (left ? x : width - x) - 114 - (left ? 0 : 42))
      if (
        arm < 22 ||
        y < 128 ||
        y > height - 140 ||
        used.some((p) => p.left === left && Math.abs(p.y - y) < 33)
      )
        continue
      used.push({ left, y })
      node.style.left = x + 'px'
      node.style.top = y + 'px'
      node.style.setProperty('--arm', arm + 'px')
      node.classList.toggle('left', left)
      node.hidden = false
    }
  }
  function paint(full) {
    const isolated = solo && !full
    const following = !full && exploring && focusPoint && !selected
    if (following) detailWindow.set(focusPoint.x, focusPoint.y, focusPoint.z, detailDistance)
    else detailWindow.w = 0
    section.value = Number(scope === 'cut' && !isolated && !full)
    grid.value = Number(full)
    const show = plane && !isolated
    planeMat.opacity = full ? 0.59 : 0.21
    shade.value = show ? 0.63 : 0
    for (const o of items) {
      const { role, mesh, patchId } = o,
        mat = mesh.material,
        lit = o === selected
      const relevant =
        scope === 'arches'
          ? /outflow|ductus|branch|trachea|cava|vessel-wall/.test(role)
          : belongs(role, scope, kind)
      const context = exploring || kind !== 'pregnancy' || !isCardiac(scope) || cardiac.test(role)
      mesh.visible =
        (!isolated || lit) &&
        (!patchId || patchId === patch) &&
        (lit || full || relevant || (context && !skin.test(role)))
      if (!mesh.visible) continue
      let alpha = opacity(role, scope, kind)
      if (full && kind === 'pregnancy' && !skin.test(role) && !active.some((g) => belongs(role, g, kind)))
        alpha *= 0.27
      if (following) {
        const distance = mesh.geometry.boundingBox.distanceToPoint(focusPoint)
        const proximity = clamp(1 - distance / (0.36 * detailDistance), 0, 1)
        if (proximity <= 0) {
          mesh.visible = false
          continue
        }
        if (kind === 'pregnancy' && !cardiac.test(role)) {
          // Attenuate overlying meshes gradually near the fetal chest.
          const d = focusPoint.distanceTo(vector(framing('chambers')[0]))
          alpha *= 0.18 + 0.82 * clamp((d - 18) / 24, 0, 1)
        }
        alpha = Math.min(0.98, alpha * proximity)
      } else if (!full && !relevant)
        alpha *= (isCardiac(scope) && cardiac.test(role)) || kind === 'heart' ? 0.32 : 0.12
      if (selected && !lit) alpha *= 0.42
      if (lit) alpha = 0.98
      mat.emissive.set(lit ? '#ffba72' : color(o)).multiplyScalar(lit ? 0.34 : 0.025)
      mat.opacity = alpha
      if (mat.transparent !== alpha < 0.99) {
        mat.transparent = alpha < 0.99
        mat.depthWrite = !mat.transparent
        mat.needsUpdate = true
      }
      mat.side =
        lit || role === 'torso' || (role.endsWith('wall') && scope !== 'cut') ? T.FrontSide : T.DoubleSide
      mesh.renderOrder = lit
        ? 9
        : role === 'torso'
          ? 4
          : role === 'bio-fetus'
            ? 3
            : role.endsWith('wall')
              ? 2
              : 0
    }
    twin.probe.visible = ring.visible = full
    twin.outline.visible = twin.wedge.visible = full && show
    field.visible = show
  }
  function visibility() {
    $('swapLabel').textContent = t(body ? 'anatomy' : 'bodyAndProbe')
    $('focus').setAttribute('aria-label', t(body ? 'swapAnatomy' : 'swapBody'))
    $('plane').disabled = !!solo && !body
    $('plane').setAttribute('aria-checked', String(plane))
    locator()
    paint(body)
    $('picked').hidden = !selected
    if (selected) {
      $('part').title = englishName(selected.role)
      $('part').textContent = partLabel(selected.role)
    }
    $('isolate').textContent = t(solo ? 'showAll' : 'isolate')
    twin.draw()
  }
  function choose(o) {
    hideHover()
    if (o) {
      const p = o.mesh.geometry.boundingSphere.center.clone().project(twin.camera)
      if (Math.max(Math.abs(p.x), Math.abs(p.y), Math.abs(p.z)) > 1)
        actions.notice(t('outsideView'))
    }
    solo = false
    selected = o
    visibility()
  }
  function listParts() {
    const query = $('search').value.trim().toLowerCase().split(/\s+/)
    const groups = new Map()
    const available = items.filter((o) => !o.patchId || o.patchId === patch)
    for (const o of available) {
      const group = category(o.role, kind)
      const search = [group, groupZh(group), title(o.role), englishName(o.role), roleZh(o.role), o.role]
        .join(' ').toLowerCase()
      if (!query.every((word) => search.includes(word))) continue
      if (!groups.has(group)) groups.set(group, [])
      groups.get(group).push(o)
    }
    const tree = $('inspect')
    tree.replaceChildren()
    if (!groups.size) tree.textContent = t('noParts')
    const rank = (list) => (list.some((o) => belongs(o.role, scope, kind)) ? 0 : 1)
    for (const [name, list] of [...groups].sort(
      ([a, l], [b, r]) => rank(l) - rank(r) || a.localeCompare(b),
    )) {
      const section = document.createElement('details'),
        summary = document.createElement('summary')
      summary.textContent = groupLabel(name) + ' · ' + list.length
      if (isZh()) summary.title = name
      section.append(summary)
      section.open = !!query[0] || list.includes(selected)
      for (const o of list.sort((a, b) => title(a.role).localeCompare(title(b.role)))) {
        const b = document.createElement('button')
        b.value = o.role
        b.textContent = partLabel(o.role)
        if (isZh()) b.title = englishName(o.role)
        b.setAttribute('aria-pressed', String(selected === o))
        b.onclick = () => {
          $('views').hidePopover()
          choose(o === selected ? null : o)
        }
        section.append(b)
      }
      tree.append(section)
    }
    tree.scrollTop = 0
  }
  $('search').oninput = listParts
  $('views').addEventListener('beforetoggle', (e) => {
    if (e.newState === 'open') {
      $('search').value = ''
      listParts()
    }
  })
  $('search').onkeydown = (e) => {
    if (e.key === 'Enter') {
      e.preventDefault()
      document.querySelector('#inspect details[open] button')?.click()
    }
  }
  function renderScope() {
    const choices = Object.entries(viewsFor(kind)).filter(
      ([key]) => kind !== 'pregnancy' || key === 'body' || area(key) === area(actions.scope()),
    )
    $('scope').replaceChildren(...choices.map(([id, name]) => new Option(groupLabel(name), id)))
    $('scope').value = scope
    $('names').replaceChildren()
    for (const role of names[scope] || []) {
      const o = items.find((o) => o.role === role)
      if (!o) continue
      const tag = document.createElement('button')
      tag.value = role
      tag.textContent = isZh()
        ? partLabel(role).replace(/(心房|心室)腔$/, '$1')
        : title(role).replace(' pulmonary vein', '').replace(' valve', '').replace(' lumen', '')
      if (isZh()) tag.title = englishName(role)
      tag.onclick = () => choose(o)
      $('names').append(tag)
    }
  }
  function configure(next, initial = false) {
    if (!viewsFor(kind)[next]) next = 'body'
    hideHover()
    scope = next
    selected = null
    solo = false
    renderScope()
    if (initial) {
      bodyCamera = detailCamera = guideCamera = null
      bodyAngles = undefined
      bodyAdjusted = false
      exploring = false
      focusPoint = null
      body = false
      home()
    } else if (
      !drag &&
      !body &&
      !exploring &&
      guideScope &&
      area(guideScope) !== area(next) &&
      next === actions.scope() &&
      next !== guideScope
    )
      frameView(framing(next))
    if (next === actions.scope()) {
      if (guideScope && area(guideScope) !== area(next)) {
        guideCamera = null
        detailCamera = null
      }
      guideScope = next
    }
    visibility()
  }
  // Both views use the same pose, materials and camera states. Render the
  // secondary view first and copy it before drawing the main viewport.
  const mini = new T.PerspectiveCamera(37, 1, 0.1, 1600)
  function locator() {
    const { renderer } = twin
    const w = 210,
      h = 210,
      ratio = renderer.getPixelRatio()
    if (!pose || canvas.width < w * ratio || canvas.height < h * ratio) return
    const view = secondaryCamera()
    const { yaw, pitch, distance, target, up } = view
    const c = Math.cos(pitch)
    mini.up.fromArray(up)
    mini.position
      .set(Math.sin(yaw) * c, Math.cos(yaw) * c, Math.sin(pitch))
      .multiplyScalar(distance)
      .add(vector(target))
    mini.lookAt(vector(target))
    paint(!body)
    renderer.setViewport(0, 0, w, h)
    renderer.setScissor(0, 0, w, h)
    renderer.setScissorTest(true)
    try {
      renderer.render(twin.scene, mini)
      const inset = $('locator')
      inset
        .getContext('2d')
        .drawImage(
          canvas,
          0,
          canvas.height - h * ratio,
          w * ratio,
          h * ratio,
          0,
          0,
          inset.width,
          inset.height,
        )
    } finally {
      renderer.setScissorTest(false)
      renderer.setViewport(0, 0, twin.lastWidth, twin.lastHeight)
    }
  }
  function update(seated, profile, lesion, windowMm, groupsInPlane) {
    pose = seated
    aperture = profile.apertureFraction
    active = groupsInPlane
    if (patch !== lesion.patchId) {
      patch = lesion.patchId
      if (selected?.patchId && selected.patchId !== patch) choose(null)
    }
    const origin = scanOrigin(pose),
      normal = vector(pose.width).cross(vector(pose.beam)).normalize()
    ring.position.fromArray(pose.contact)
    ring.quaternion.setFromUnitVectors(new T.Vector3(0, 0, 1), vector(pose.beam))
    clip.set(normal.x, normal.y, normal.z, -normal.dot(vector(origin)))
    cart.value.fromArray(windowMm)
    fan.value.set(pose.lensRadiusMm, (pose.sectorHalfAngleDeg * Math.PI) / 180, pose.fieldDepthMm)
    texture.needsUpdate = true
    const [w, y, h, x] = windowMm
    track(origin, w, y, h, x)
    for (const [i, [a, b]] of [
      [x, y],
      [x + w, y],
      [x + w, y + h],
      [x, y + h],
    ].entries()) {
      for (let c = 0; c < 3; c++) edges.array[i * 3 + c] = origin[c] + pose.width[c] * a + pose.beam[c] * b
    }
    edges.needsUpdate = true
    // The engine enables the entire group on update. Draw only after applying the inspection scope.
    updating = true
    try {
      twin.update(pose, profile, lesion)
    } finally {
      updating = false
    }
    visibility()
  }
  function toolButton(id) {
    const [key, label, , symbol] = tools[id]
    return icon(symbol) + t(label) + '<kbd>' + key + '</kbd>'
  }
  const current = () => drag?.action || tool
  function describe() {
    const activeTool = current()
    $('dragButton').innerHTML = toolButton(activeTool)
    $('dragButton').dataset.tool = activeTool
    let hint = tools[activeTool][2]
    if (drag?.action === 'move') hint = drag.grip ? 'gripHint' : 'relativeHint'
    if (drag?.action === 'orbit') hint = drag.depth ? 'gripOrbit' : 'centerOrbit'
    $('hint').textContent = t(hint)
    $('pivot').hidden = drag?.action !== 'orbit'
    for (const b of $('actions').children) b.setAttribute('aria-pressed', String(tool === b.value))
  }
  for (const [id, [key]] of Object.entries(tools)) {
    const b = document.createElement('button')
    b.innerHTML = toolButton(id)
    b.value = id
    b.setAttribute('aria-keyshortcuts', key)
    b.onclick = () => selectTool(id)
    $('actions').append(b)
  }
  // Updating text must not trigger configure(), which resets selection and framing.
  function localize() {
    for (const button of $('actions').children) button.innerHTML = toolButton(button.value)
    describe()
    if (!scope) return
    hideHover()
    renderScope()
    if ($('views').matches(':popover-open')) listParts()
    visibility()
  }
  function selectTool(id) {
    if ($('tools').matches(':popover-open')) $('tools').hidePopover()
    setTool(id)
    canvas.focus({ preventScroll: true })
  }
  function shortcut(key) {
    const id = Object.keys(tools).find((id) => tools[id][0] === key.toUpperCase())
    if (!id) return false
    selectTool(id)
    return true
  }
  function setTool(next) {
    tool = next
    // A captured drag finishes with its original action. Pointer up displays the next tool.
    if (drag) return
    hideHover()
    describe()
    visibility()
  }
  // Move in small tangent steps from the current contact. A camera ray through the
  // pointer can hit a completely different side of the body (or miss the skin).
  let slideState
  const gripStride = 3
  const pixelEpsilon = 1e-8 // avoid an extra step at a rounded diagonal endpoint
  function slide(dx, dy, { grip, follow = $('orientation').value === 'skin' } = {}) {
    if (!dx && !dy) return
    const start = actions.base()
    const cast = (point, n, radius) =>
      twin.skinHit(point.toArray(), n.clone().negate().toArray(), -radius, radius)
    const radius = 4
    // Estimate a local tangent across neighboring facets. A single triangle's
    // normal can change abruptly at its edge even during a sub-mm slide.
    function surfacePatch(at, n) {
      const x = new T.Vector3(1, 0, 0)
      if (Math.abs(n.x) > 0.8) x.set(0, 1, 0)
      x.cross(n).normalize()
      const y = n.clone().cross(x)
      const tangent = (axis) => {
        const a = cast(at.clone().addScaledVector(axis, -radius), n, 3)
        const b = cast(at.clone().addScaledVector(axis, radius), n, 3)
        return a && b ? vector(b.contact).sub(vector(a.contact)) : null
      }
      const u = tangent(x), v = tangent(y)
      return { normal: (u ?? x).cross(v ?? y).normalize(), incomplete: !u || !v }
    }
    if (start !== slideState?.pose) {
      const seed = cast(vector(start.contact), vector(start.beam).negate(), 8)
      if (!seed) return actions.notice(t('noSkin'))
      const point = vector(seed.contact)
      const { normal } = surfacePatch(point, vector(seed.normal))
      slideState = { point, normal, pose: start }
    }
    let state = slideState
    const facing = new T.Vector3(0, 0, 1).applyQuaternion(twin.camera.quaternion)
    // Sample the same screen path regardless of how the browser batches moves.
    // Subdivide even one pixel when zoomed out to keep steps at most 1 mm.
    const length = Math.hypot(dx, dy)
    const mmPerPixel = (twin.distance * 0.67) / canvas.clientHeight
    const step = grip ? gripStride : 1 / Math.ceil(mmPerPixel)
    const direction = new T.Vector3(dx, -dy, 0).normalize()
    // Pointer coordinates are single precision. Snap sub-per-mille noise
    // before it gets amplified by a foreshortened projection.
    if (grip) direction.multiplyScalar(1000).round().normalize()
    const rotation = new T.Quaternion()
    // Explore a local move without committing it. Both steering modes use
    // the same mesh, extent checks and curvature limits.
    function trial(delta, pixels, edgeAdjusted = false) {
      const count = Math.max(1, Math.ceil(delta.length()))
      const maxTurn = Math.min(delta.length() / (2 * radius), T.MathUtils.degToRad(2) * pixels)
      let at = state.point, n = state.normal
      const change = new T.Quaternion()
      const surfaceTurn = new T.Quaternion()
      for (let j = 0; j < count; j++) {
        const tangent = delta.clone().applyQuaternion(surfaceTurn).divideScalar(count)
        const hit = cast(at.clone().add(tangent), n, 3)
        if (!hit || !hit.contact.every((v, k) => v >= lower.getComponent(k) && v <= upper.getComponent(k))) return
        const facet = vector(hit.normal)
        if (facet.dot(n) < 0.65) return
        at = vector(hit.contact)
        const patch = surfacePatch(at, n)
        const target = rotation.setFromUnitVectors(n, patch.normal)
        const increment = new T.Quaternion().rotateTowards(target, maxTurn / count)
        change.premultiply(increment)
        const prior = n
        n = n.clone().applyQuaternion(increment).normalize()
        if (edgeAdjusted && patch.incomplete) {
          // A missing neighbor can leave the tangent pointing off a ridge.
          // Use the measured facet for the next cast, weighted by sin² of
          // the disagreement. This extra correction never turns the probe.
          n.lerp(facet, 1 - n.dot(facet) ** 2).normalize()
          surfaceTurn.premultiply(rotation.setFromUnitVectors(prior, n))
        } else surfaceTurn.premultiply(increment)
      }
      const base = state.pose
      const offset = vector(base.contact).sub(state.point).applyQuaternion(change)
      const transport = axis => follow ? vector(axis).applyQuaternion(change).toArray() : axis
      const pose = {
        ...base,
        contact: at.clone().add(offset).toArray(),
        beam: transport(base.beam),
        width: transport(base.width),
        free: false,
        valid: true,
      }
      return { point: at, normal: n, turn: change, maxTurn, pose }
    }
    let limited = false
    for (let i = 0; i * step < length - pixelEpsilon; i++) {
      const remaining = length - i * step
      const pixels = remaining + pixelEpsilon >= step ? step : remaining
      if (grip) {
        const result = grip({
          direction, pixels, mmPerPixel, state, follow,
          trial: (delta, edgeAdjusted) => trial(delta, pixels, edgeAdjusted),
        })
        state = result.state
        limited = result.limited
        continue
      }
      const { normal } = state
      if (facing.dot(normal) < 0) facing.negate()
      const delta = direction.clone()
        .applyQuaternion(twin.camera.quaternion)
        .applyQuaternion(rotation.setFromUnitVectors(facing, normal))
        .multiplyScalar(pixels * mmPerPixel)
      const next = trial(delta, pixels)
      if (!next) {
        limited = true
        break
      }
      state = next
    }
    if (limited) actions.notice(t('slideLimit'))
    else if ($('notice').textContent === t('slideLimit')) actions.notice('')
    if (state === slideState) return
    slideState = state
    actions.move(state.pose)
  }
  function flush(final = false) {
    cancelAnimationFrame(frame)
    frame = 0
    if (queued) {
      const [x, y] = queued
      queued = null
      const dx = x - drag.x,
        dy = y - drag.y
      const length = Math.hypot(dx, dy)
      if (!length) return
      // Carry incomplete steps into the next frame, including diagonal drags.
      const stride = drag.grip ? gripStride : 1
      const fraction = final ? 1 : Math.floor((length + pixelEpsilon) / stride) * stride / length
      slide(dx * fraction, dy * fraction, drag)
      drag.x += dx * fraction
      drag.y += dy * fraction
      if (fraction < 1) queued = [x, y]
    }
  }
  function queue(e) {
    queued = [e.clientX, e.clientY]
    if (!frame) frame = requestAnimationFrame(() => flush())
  }
  function ray(e) {
    const rect = canvas.getBoundingClientRect()
    twin.raycaster.setFromCamera(
      new T.Vector2(
        ((e.clientX - rect.left) / rect.width) * 2 - 1,
        1 - ((e.clientY - rect.top) / rect.height) * 2,
      ),
      twin.camera,
    )
    return twin.raycaster
  }
  function probeHit(e) {
    if (!twin.probe.visible) return
    // The gel film is a visual effect, not a handle.
    const solid = twin.probe.children.filter((o) => o.material.isMeshStandardMaterial)
    return ray(e).intersectObjects(solid, false)[0]
  }
  function anatomyHit(e) {
    const objects = items.filter((o) => o.mesh.visible && o.mesh.material.opacity > 0.24)
    return ray(e).intersectObjects(
      objects.map((o) => o.mesh),
      false,
    )[0]
  }
  function partAt(e) {
    if (probeHit(e)) return
    const hit = anatomyHit(e)
    return items.find((o) => o.mesh === hit?.object)
  }
  // Only decide what is being dragged on pointer down. Keep that choice when
  // the pointer crosses another mesh, including during a captured drag.
  function actionAt(e) {
    if (e.shiftKey || e.button === 1) return 'pan'
    if (e.button === 2 || e.altKey) return 'orbit'
    return current()
  }
  let hoverFrame = 0
  function hideHover() {
    cancelAnimationFrame(hoverFrame)
    $('hover').hidden = true
    if (drag) return
    canvas.style.cursor =
      { tilt: 'crosshair', roll: 'ew-resize', move: 'move', pan: 'move' }[current()] || 'grab'
  }
  function hover(e) {
    if (e.pointerType === 'touch') return
    cancelAnimationFrame(hoverFrame)
    hoverFrame = requestAnimationFrame(() => {
      const action = actionAt(e)
      const part = action === 'orbit' && !solo ? partAt(e) : null
      canvas.style.cursor = {
        move: action === 'move' && probeHit(e) ? 'grab' : 'move',
        pan: 'move',
        tilt: 'crosshair',
        roll: 'ew-resize',
        orbit: part ? 'pointer' : 'grab',
      }[action]
      const tip = $('hover')
      tip.hidden = !part
      if (!part) return
      tip.textContent = isZh() ? partLabel(part.role) + ' · ' + englishName(part.role) : title(part.role)
      tip.style.left = Math.min(e.offsetX + 14, canvas.clientWidth - tip.offsetWidth - 10) + 'px'
      tip.style.top = Math.max(8, e.offsetY - tip.offsetHeight - 12) + 'px'
    })
  }
  canvas.onpointerleave = hideHover
  canvas.oncontextmenu = (e) => e.preventDefault()
  canvas.onpointerdown = (e) => {
    if (drag || !pose) return
    hideHover()
    const action = actionAt(e)
    const handle = action === 'tilt' || action === 'roll' ? null : probeHit(e)
    const hit = action === 'orbit' || action === 'pan' ? handle ?? anatomyHit(e) : null
    cancelAnimationFrame(transition)
    canvas.style.cursor = 'grabbing'
    drag = {
      id: e.pointerId,
      action,
      follow: $('orientation').value === 'skin',
      depth: hit && -twin.camera.worldToLocal(hit.point.clone()).z,
      grip: action === 'move' && handle ? probeGrip(twin, canvas, pose, handle, aperture) : null,
      x: e.clientX,
      y: e.clientY,
      target: [...twin.target],
      base: actions.angles(),
    }
    canvas.setPointerCapture(e.pointerId)
    if (!['pan', 'orbit'].includes(action)) actions.pause()
    describe()
    labels()
  }
  canvas.onpointermove = (e) => {
    if (!drag) return hover(e)
    if (drag.id !== e.pointerId) return
    const dx = e.clientX - drag.x,
      dy = e.clientY - drag.y
    if (!drag.moved && Math.hypot(dx, dy) < 3) return
    drag.moved = true
    if (body && (drag.action === 'pan' || drag.action === 'orbit')) bodyAdjusted = true
    if (drag.action === 'move') {
      queue(e)
      return
    }
    if (drag.action === 'pan') {
      const m = twin.camera.matrixWorld.elements
      const scale = drag.depth ? pixelScale(drag.depth) : twin.distance * 0.65 / canvas.clientHeight
      twin.target = drag.target.map(
        (v, i) => v + (-dx * m[i] + dy * m[i + 4]) * scale,
      )
    } else if (drag.action === 'orbit') {
      // Rebase after each movement so a sideways turn still follows
      // the screen even halfway through a vertical orbit.
      drag.x = e.clientX
      drag.y = e.clientY
      return orbit(twin.camera.quaternion, dx, dy, drag.depth)
    } else {
      actions.steer(drag.action, drag.base, dx, dy)
      return
    }
    twin.draw()
  }
  canvas.onpointerup = (e) => {
    if (e.pointerId !== drag?.id) return
    if (drag.action === 'move') flush(true)
    else if (!drag.moved && drag.action === 'orbit' && e.button === 0) {
      const part = partAt(e)
      choose(part === selected ? null : part)
    }
    drag = null
    hideHover()
    describe()
    labels()
  }
  function cancel() {
    drag = null
    hideHover()
    describe()
    labels()
    queued = null
    cancelAnimationFrame(frame)
    frame = 0
  }
  canvas.onpointercancel = canvas.onlostpointercapture = (e) => {
    if (e.pointerId === drag?.id) cancel()
  }
  window.addEventListener('blur', cancel)
  function zoom(factor) {
    cancelAnimationFrame(transition)
    if (body) bodyAdjusted = true
    twin.distance = clamp(twin.distance * factor, 6, 1350)
    twin.draw()
  }
  canvas.onwheel = (e) => {
    hideHover()
    e.preventDefault()
    zoom(Math.exp(e.deltaY * 0.001))
  }
  canvas.onkeydown = (e) => {
    const dx = Number(e.key === 'ArrowRight') - Number(e.key === 'ArrowLeft')
    const dy = Number(e.key === 'ArrowDown') - Number(e.key === 'ArrowUp')
    if (!dx && !dy) return
    e.preventDefault()
    if (drag) return
    const id = current()
    if (body && (id === 'pan' || id === 'orbit')) bodyAdjusted = true
    if (id === 'move') slide(dx * 6, dy * 6)
    else if (id === 'orbit') orbit(twin.camera.quaternion, dx * 10, dy * 10)
    else if (id === 'pan') {
      const delta = new T.Vector3(-dx, dy, 0).applyQuaternion(twin.camera.quaternion)
      twin.target = vector(twin.target)
        .addScaledVector(delta, 0.02 * twin.distance)
        .toArray()
      twin.draw()
    } else actions.steer(id, actions.angles(), dx * 8, dy * 8)
  }
  $('focus').onclick = swap
  $('scope').onchange = () => {
    configure($('scope').value)
    $('views').hidePopover()
  }
  $('framePart').onclick = () => {
    if (body) swap()
    if (selected) frameView(bounds([selected]))
  }
  $('home').onclick = home
  $('zin').onclick = () => zoom(0.8)
  $('zout').onclick = () => zoom(1.25)
  $('plane').onclick = () => {
    plane = !plane
    visibility()
  }
  $('clear').onclick = () => choose(null)
  $('isolate').onclick = () => {
    solo = !solo
    if (solo && body) swap()
    else visibility()
  }
  return {
    install,
    localize,
    configure,
    update,
    setTool,
    explore,
    shortcut,
    cancel,
    valveMeshes,
    scope: () => scope,
    tool: () => tool,
    camera,
    restore,
    refresh() {
      texture.needsUpdate = true
      visibility()
    },
  }
}
