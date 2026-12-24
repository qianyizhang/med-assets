import { overview, patientView } from '../app/src/regional-camera.ts'
import { icon } from './icons.js'
import { AnatomyScene, ContactSurface } from '../../../packages/ultrasound-runtime/volumetric/index.js'
import { scanOrigin, clamp } from '../../../packages/ultrasound-runtime/volumetric/geometry.js'

const $ = (id) => document.getElementById(id)
const chambers = ['left-atrium', 'right-atrium', 'left-ventricle', 'right-ventricle']
const views = {
  pregnancy: {
    survey: 'Regional anatomy',
    chambers: 'Chambers',
    arches: 'Arches',
    cut: 'Cutaway',
    veins: 'Veins',
    valves: 'Valves',
    abdomen: 'Fetal abdomen',
    pelvis: 'Fetal pelvis',
    head: 'Head',
    thigh: 'Thigh',
    body: 'All anatomy',
  },
  abdomen: {
    liver: 'Liver',
    biliary: 'Gallbladder',
    renal: 'Kidneys',
    vessels: 'Vessels',
    pancreas: 'Pancreas',
    spleen: 'Spleen',
    body: 'All anatomy',
  },
  heart: { heart: 'Heart', cut: 'Cutaway', valves: 'Valves', vessels: 'Vessels', body: 'All anatomy' },
}
const groups = {
  head: /calvarium|forebrain|cerebellum|ventricles|falx|choroid|cistern|cavum|thalami|orbits|nares|lip|nasal/,
  abdomen: /fetal-liver|wall-stomach|wall-umbilical-vein|wall-kidneys|renal-pelves|thorax-diaphragm/,
  pelvis: /iliac|fetal-bladder|umbilical-arteries|renal-pelves|wall-kidneys/,
  thigh: /femoral|femur|thigh/,
  liver: /^liver$|^ivc$|portal-vein|gallbladder|aorta|^pancreas$|kidney-/,
  biliary: /^liver$|gallbladder|calculus|^portal-vein/,
  renal: /kidney-left|^kidney-right|^right-kidney|right-collecting|^aorta$|^ivc$|^liver$|^spleen$/,
  pancreas: /pancreas|portal-vein|^aorta$|^spleen$|^ivc$/,
  spleen: /^spleen$|kidney-left|pancreas/,
  vessels:
    /aorta|artery|arch|cava|^ivc|^svc|aortic|pulmonary|iliac|aaa|mural|portal|brachiocephalic|subclavian|carotid/,
  valves: /valve|papillary|cusp|sheet|hinge|calcific/,
  veins: /pulmonary-vein|atrium/,
}
const cardiac =
  /atrium|ventricle$|^ventricular|valve|papillary|pulmonary|fetal-heart|vessel-wall|cava|outflow|ductus|foramen|moderator|trachea/
const hide = /^biliary-|^liver-kidney-right|^amniotic-cavity|airway-lumen/
const skin = /^torso$|^uterus$|^bio-fetus$|^bones$|^cartilage$/
const titles = {
  lv: 'Left ventricle',
  rv: 'Right ventricle',
  la: 'Left atrium',
  ra: 'Right atrium',
  ivc: 'Inferior vena cava',
  svc: 'Superior vena cava',
  aorta: 'Aorta',
  lvot: 'Left outflow',
  rvot: 'Right outflow',
  'fetal-heart-wall': 'Myocardium',
  'aortic-outflow': 'Aorta',
  'pulmonary-outflow': 'Pulmonary trunk',
  'bio-fetus': 'Fetus',
  torso: 'Body surface',
  'calculus-decubitus': 'Stone',
  aaa: 'Aortic sac',
}
export function title(role) {
  if (titles[role]) return titles[role]
  let text = role
    .replace(/^(bio|wall|thorax)-/, '')
    .replace(/^(lv|rv|ra|la|ivc|svc|lvot|rvot|aaa)-/, (_, id) => titles[id] + ' ')
    .replaceAll('-', ' ')
  return text[0].toUpperCase() + text.slice(1)
}
function color(item) {
  const role = item.role
  if (/pulmonary-vein|atrium/.test(role) && !role.includes('right-atrium')) return '#ec886f'
  if (/valve|sheet|cusp|hinge|calcific|calculus/.test(role)) return '#ffd8a4'
  if (/lv-|la-|^aort|artery|iliac-right|aaa-|outflow/.test(role) && !role.includes('pulmonary'))
    return role.includes('wall') ? '#c85544' : '#e66e58'
  if (/rv-|ra-|svc|ivc|pulmonary|portal-vein|right-atrium|right-ventricle/.test(role))
    return role.includes('wall') ? '#597bb0' : '#649edd'
  if (/gallbladder|bladder|trachea|stomach/.test(role)) return '#63ccb8'
  if (/kidney|liver|papillary/.test(role)) return '#ad5243'
  if (/pancreas/.test(role)) return '#edb074'
  if (/spleen/.test(role)) return '#ac6383'
  if (/bone|calvarium|femur|iliac|ribs|cartilage/.test(role)) return '#f3d3b1'
  if (/jugular|axillary-vein/.test(role)) return '#619ed5'
  if (/cca$|eca$|ica$|carotid-|axillary-artery/.test(role)) return '#d45c50'
  if (/thyroid$|left-extended-gland/.test(role)) return '#d58767'
  if (/cortex|hilum|worked-nodule|^target$/.test(role)) return '#6dc4af'
  if (role === 'torso') return '#ba8d83'
  return item.color || '#c08f83'
}
const names = {
  chambers,
  cut: chambers,
  heart: ['lv-lumen', 'rv-lumen', 'la-lumen', 'ra-lumen'],
  veins: [
    'left-superior-pulmonary-vein',
    'right-superior-pulmonary-vein',
    'left-inferior-pulmonary-vein',
    'right-inferior-pulmonary-vein',
  ],
  valves: ['mitral-valve', 'tricuspid-valve', 'aortic-valve', 'pulmonary-valve'],
}
function belongs(role, scope, kind) {
  if (scope === 'body') return true
  if (scope === 'survey') return !skin.test(role)
  if (kind === 'heart' && (scope === 'heart' || scope === 'cut'))
    return /^(lv|rv|la|ra|lvot|rvot|aorta|pulmonary-artery)-|papillary|valve|hinge|sheet|cusp|calcific/.test(
      role,
    )
  if (groups[scope]) return groups[scope].test(role)
  return kind === 'pregnancy' ? cardiac.test(role) : !skin.test(role)
}
function opacity(role, scope, kind) {
  if (role === 'torso') return 0.115
  if (role === 'gestational-rim' || role === 'calvarium') return 0.36
  if (role === 'wall' || role === 'fat') return 0.09
  if (
    /^(uterus|muscle|amniotic-fluid|gestational-sac|fetus|left-extended-gland|right-scm|right-omohyoid|right-sternohyoid)$/.test(
      role,
    )
  )
    return 0.18
  if (role === 'bio-fetus') return 0.23
  if (/bones|cartilage|uterus|ribs|placenta/.test(role)) return 0.13
  if (scope === 'veins' && role === 'pulmonary-vein-walls') return 0.08
  if (scope === 'veins' && role === 'right-atrium') return 0.13
  if (role === 'fetal-heart-wall') return scope === 'cut' ? 0.92 : scope === 'arches' ? 0.26 : 0.54
  if (/vein-walls|vessel-wall|gallbladder-wall/.test(role)) return 0.18
  if (kind === 'heart' && scope === 'heart' && /^(aorta|pulmonary-artery|[lr]vot)-/.test(role)) return 0.22
  if (kind === 'heart' && role.endsWith('-wall')) return scope === 'cut' ? 0.85 : 0.32
  if (role === 'liver') return scope === 'renal' ? 0.12 : scope === 'biliary' ? 0.2 : 0.73
  if (role === 'bio-calvarium') return 0.34
  if (role.includes('lung') || role === 'thigh-muscle') return 0.2
  return 1
}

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
    views[kind] ??= { survey: 'Regional anatomy', body: 'All anatomy' }
    axes = r.orientation
    bodyFrame = overview(r)
    if (!axes) throw Error('Missing patient orientation for ' + r.id)
    const up = vector(axes.up).normalize(),
      front = vector(axes.front).normalize()
    const patientAxes = new T.Matrix3()
      .setFromMatrix4(new T.Matrix4().makeBasis(front.clone().cross(up).normalize(), front, up))
      .transpose()
    pose = null
    selected = solo = drag = null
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
  function orbit(base, dx, dy) {
    const q = base
      .clone()
      .multiply(new T.Quaternion().setFromEuler(new T.Euler(dy * 0.008, -dx * 0.008, 0, 'YXZ')))
    const eye = new T.Vector3(0, 0, 1).applyQuaternion(q)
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
  let bodyCamera, detailCamera, guideCamera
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
    const state = {
      bodyView: full,
      target,
      distance: distance * Math.max(1, (0.92 * canvas.clientHeight) / canvas.clientWidth),
      ...patientView(axes, azimuth, elevation),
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
    $('swapLabel').textContent = body ? 'Anatomy' : 'Body & probe'
    $('focus').setAttribute('aria-label', body ? 'Swap to anatomy' : 'Swap to body and probe')
    $('plane').disabled = !!solo && !body
    $('plane').setAttribute('aria-checked', String(plane))
    locator()
    paint(body)
    $('picked').hidden = !selected
    if (selected) $('part').title = title(selected.role)
    $('isolate').textContent = solo ? 'Show all' : 'Isolate'
    if (selected) $('part').textContent = title(selected.role)
    twin.draw()
  }
  function choose(o) {
    hideHover()
    if (o) {
      const p = o.mesh.geometry.boundingSphere.center.clone().project(twin.camera)
      if (Math.max(Math.abs(p.x), Math.abs(p.y), Math.abs(p.z)) > 1)
        actions.notice('Outside this view · Choose Frame to center it')
    }
    solo = false
    selected = o
    visibility()
  }
  function category(role) {
    if (skin.test(role) || /ribs|bones|placenta/.test(role)) return 'Body & landmarks'
    if (kind === 'pregnancy') {
      if (/maternal|cervical|native-cord/.test(role)) return 'Body & landmarks'
      if (/trachea|lungs|thymus|spinal/.test(role)) return 'Chest & spine'
      if (/foot|forearm|hand|femoral|femur|thigh/.test(role)) return 'Limbs'
      if (/orbits|nares|lip|nasal/.test(role)) return 'Face'
      for (const k of ['head', 'pelvis', 'abdomen', 'thigh'])
        if (groups[k].test(role)) return views.pregnancy[k]
    }
    if (kind === 'breast') {
      if (/axill|node|cortex|hilum/.test(role)) return 'Axilla'
      if (/duct|gland|areola|target/.test(role)) return 'Breast'
    }
    if (kind === 'carotid' || kind === 'thyroid') {
      if (/cca|ica|eca|carotid|jugular|plaque/.test(role)) return 'Neck vessels'
      if (/thyroid|nodule|cortex|hilum/.test(role)) return 'Thyroid & nodes'
    }
    if (kind === 'abdomen') {
      if (/kidney|renal|collecting/.test(role)) return 'Kidneys'
      if (/liver|bile|gallbladder|calculus/.test(role)) return 'Liver & gallbladder'
      if (/spleen|pancreas/.test(role)) return 'Pancreas & spleen'
    }
    if (kind === 'heart') {
      if (/cusp|sheet|hinge/.test(role)) return title(role.split('-')[0]) + ' valve'
      if (/^(la|ra|lv|rv)-wall/.test(role)) return 'Chamber walls'
      if (/^(lvot|rvot)-/.test(role)) return 'Outflow tracts'
      if (/wall/.test(role) && groups.vessels.test(role)) return 'Arterial walls'
    }
    if (groups.valves.test(role) || role.includes('flap')) return 'Valves & supports'
    if (/vein|cava|^svc|^ivc/.test(role)) return 'Veins'
    if (/wall|septum|moderator/.test(role)) return 'Walls & septa'
    if (/atrium|ventricle$|^(la|ra|rv|lv)-/.test(role)) return 'Chambers'
    if (groups.vessels.test(role) || /outflow|ductus/.test(role)) return 'Arteries & outflows'
    return 'Other structures'
  }
  function listParts() {
    const query = $('search').value.trim().toLowerCase().split(/\s+/)
    const groups = new Map()
    const available = items.filter((o) => !o.patchId || o.patchId === patch)
    for (const o of available) {
      const group = category(o.role)
      const label = title(o.role)
      if (!query.every((word) => (group + ' ' + label).toLowerCase().includes(word))) continue
      if (!groups.has(group)) groups.set(group, [])
      groups.get(group).push(o)
    }
    const tree = $('inspect')
    tree.replaceChildren()
    if (!groups.size) tree.textContent = 'No matching parts'
    const rank = (list) => (list.some((o) => belongs(o.role, scope, kind)) ? 0 : 1)
    for (const [name, list] of [...groups].sort(
      ([a, l], [b, r]) => rank(l) - rank(r) || a.localeCompare(b),
    )) {
      const section = document.createElement('details'),
        summary = document.createElement('summary')
      summary.textContent = name + ' · ' + list.length
      section.append(summary)
      section.open = !!query[0] || list.includes(selected)
      for (const o of list.sort((a, b) => title(a.role).localeCompare(title(b.role)))) {
        const b = document.createElement('button')
        b.value = o.role
        b.textContent = title(o.role)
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
  function configure(next, initial = false) {
    if (!views[kind][next]) next = 'body'
    hideHover()
    scope = next
    selected = null
    solo = false
    const choices = Object.entries(views[kind]).filter(
      ([key]) => kind !== 'pregnancy' || key === 'body' || area(key) === area(actions.scope()),
    )
    $('scope').replaceChildren(...choices.map(([id, name]) => new Option(name, id)))
    $('scope').value = scope
    $('names').replaceChildren()
    for (const role of names[scope] || []) {
      const o = items.find((o) => o.role === role)
      if (!o) continue
      const tag = document.createElement('button')
      tag.value = role
      tag.textContent = title(role).replace(' pulmonary vein', '').replace(' valve', '').replace(' lumen', '')
      tag.onclick = () => choose(o)
      $('names').append(tag)
    }
    if (initial) {
      bodyCamera = detailCamera = guideCamera = null
      exploring = false
      focusPoint = null
      body = false
      home()
    } else if (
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
  const tools = {
    orbit: ['C', 'Orbit camera', 'Drag around the center · Click a part', 'orbit'],
    pan: ['Shift', 'Pan camera', 'Drag to shift the orbit center', 'move'],
    move: ['M', 'Slide probe', 'Drag anywhere to slide on skin', 'move'],
    tilt: ['T', 'Tilt / rock', 'Drag ↕ to tilt or ↔ to rock', 'tilt'],
    roll: ['R', 'Rotate probe', 'Drag ↔ to turn the probe', 'rotate'],
  }
  let held
  const current = () => drag?.action || held || tool
  function describe() {
    const activeTool = current(),
      [key, label, hint, symbol] = tools[activeTool]
    $('dragButton').innerHTML = icon(symbol) + label + '<kbd>' + key + '</kbd>'
    $('dragButton').dataset.tool = activeTool
    $('hint').textContent = hint
    $('pivot').hidden = !(activeTool === 'orbit' && (held || drag))
    for (const b of $('actions').children) b.setAttribute('aria-pressed', String(tool === b.value))
  }
  for (const [id, [key, label, , symbol]] of Object.entries(tools)) {
    const b = document.createElement('button')
    b.innerHTML = icon(symbol) + label + '<kbd>' + key + '</kbd>'
    b.value = id
    b.onclick = () => {
      $('tools').hidePopover()
      setTool(id)
      canvas.focus({ preventScroll: true })
    }
    $('actions').append(b)
  }
  function shortcut(key, down) {
    const id = Object.keys(tools).find((id) => tools[id][0].toLowerCase() === key.toLowerCase())
    if (!id) return false
    if (down) held = id
    else if (held === id) held = null
    if (!drag) {
      hideHover()
      describe()
      labels()
    }
    return true
  }
  function setTool(next) {
    tool = next
    hideHover()
    describe()
    visibility()
  }
  // Move in small tangent steps from the current contact. A camera ray through the
  // pointer can hit a completely different side of the body (or miss the skin).
  let contactPose, contactNormal
  function slide(dx, dy) {
    if (!dx && !dy) return
    const start = actions.base()
    const cast = (point, n, radius) =>
      twin.skinHit(point.toArray(), n.clone().negate().toArray(), -radius, radius)
    let point = vector(start.contact)
    // Estimate a local tangent across neighboring facets. A single triangle's
    // normal can change abruptly at its edge even during a sub-mm slide.
    function smooth(at, n) {
      const x = new T.Vector3(1, 0, 0)
      if (Math.abs(n.x) > 0.8) x.set(0, 1, 0)
      x.cross(n).normalize()
      const y = n.clone().cross(x)
      const tangent = (axis) => {
        const a = cast(at.clone().addScaledVector(axis, -4), n, 3)
        const b = cast(at.clone().addScaledVector(axis, 4), n, 3)
        return a && b ? vector(b.contact).sub(vector(a.contact)) : axis
      }
      return tangent(x).cross(tangent(y)).normalize()
    }
    const seed = cast(point, start === contactPose ? contactNormal : vector(start.beam).negate(), 8)
    if (!seed) return actions.notice('No nearby skin · Return to the saved pose')
    const offset = point.clone().sub(vector(seed.contact))
    point = vector(seed.contact)
    let normal = start === contactPose ? contactNormal : smooth(point, vector(seed.normal))
    const facing = new T.Vector3(0, 0, 1).applyQuaternion(twin.camera.quaternion)
    // Mirror the depth convention on the far side so right still means screen right.
    if (facing.dot(normal) < 0) facing.negate()
    const delta = new T.Vector3(dx, -dy, 0)
      .applyQuaternion(twin.camera.quaternion)
      .applyQuaternion(new T.Quaternion().setFromUnitVectors(facing, normal))
      .multiplyScalar((twin.distance * 0.67) / canvas.clientHeight)
    const steps = Math.max(1, Math.ceil(delta.length() / 1.5))
    delta.divideScalar(steps)
    const turn = new T.Quaternion()
    let moved = false
    for (let i = 0; i < steps; i++) {
      const hit = cast(point.clone().add(delta), normal, 3)
      if (
        !hit ||
        !hit.contact.every((v, k) => v >= lower.getComponent(k) && v <= upper.getComponent(k)) ||
        vector(hit.normal).dot(normal) < 0.65
      ) {
        actions.notice('Scan limit · Slide back toward the body')
        break
      }
      moved = true
      point = vector(hit.contact)
      const next = smooth(point, vector(hit.normal))
      const q = new T.Quaternion().setFromUnitVectors(normal, next)
      delta.applyQuaternion(q)
      turn.premultiply(q)
      normal = next
    }
    if (!moved) return
    const transport = (axis) =>
      $('orientation').value === 'skin' ? vector(axis).applyQuaternion(turn).toArray() : axis
    contactNormal = normal
    contactPose = {
      ...start,
      contact: point.add(offset.applyQuaternion(turn)).toArray(),
      beam: transport(start.beam),
      width: transport(start.width),
      free: false,
      valid: true,
    }
    actions.move(contactPose)
  }
  function flush() {
    cancelAnimationFrame(frame)
    frame = 0
    if (queued) {
      const [x, y] = queued
      queued = null
      slide(x - drag.x, y - drag.y)
      drag.x = x
      drag.y = y
    }
  }
  function queue(e) {
    queued = [e.clientX, e.clientY]
    if (!frame) frame = requestAnimationFrame(flush)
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
  function partAt(e) {
    const objects = items.filter((o) => o.mesh.visible && o.mesh.material.opacity > 0.24)
    const hit = ray(e).intersectObjects(
      objects.map((o) => o.mesh),
      false,
    )[0]
    return objects.find((o) => o.mesh === hit?.object)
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
    canvas.style.cursor =
      { tilt: 'crosshair', roll: 'ew-resize', move: 'move', pan: 'move' }[current()] || 'grab'
  }
  function hover(e) {
    if (e.pointerType === 'touch') return
    cancelAnimationFrame(hoverFrame)
    hoverFrame = requestAnimationFrame(() => {
      const action = actionAt(e)
      const part = action === 'orbit' && !solo ? partAt(e) : null
      canvas.style.cursor =
        action === 'move' || action === 'pan'
          ? 'move'
          : action === 'tilt'
            ? 'crosshair'
            : action === 'roll'
              ? 'ew-resize'
              : part
                ? 'pointer'
                : 'grab'
      const tip = $('hover')
      tip.hidden = !part
      if (!part) return
      tip.textContent = title(part.role)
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
    cancelAnimationFrame(transition)
    canvas.style.cursor = 'grabbing'
    drag = {
      id: e.pointerId,
      action,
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
    if (drag.action === 'move') {
      queue(e)
      return
    }
    if (drag.action === 'pan') {
      const m = twin.camera.matrixWorld.elements
      twin.target = drag.target.map(
        (v, i) => v + ((-dx * m[i] + dy * m[i + 4]) * twin.distance * 0.65) / canvas.clientHeight,
      )
    } else if (drag.action === 'orbit') {
      // Rebase after each movement so a sideways turn still follows
      // the screen even halfway through a vertical orbit.
      drag.x = e.clientX
      drag.y = e.clientY
      return orbit(twin.camera.quaternion, dx, dy)
    } else {
      actions.steer(drag.action, drag.base, dx, dy)
      return
    }
    twin.draw()
  }
  canvas.onpointerup = (e) => {
    if (e.pointerId !== drag?.id) return
    if (drag.action === 'move') flush()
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
    held = null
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
  window.addEventListener('keyup', (e) => shortcut(e.key, false))
  function zoom(factor) {
    cancelAnimationFrame(transition)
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
