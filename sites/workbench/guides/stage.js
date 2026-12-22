import { AnatomyScene, ContactSurface } from '../../../packages/ultrasound-runtime/volumetric/index.js'
import { scanOrigin, clamp } from '../../../packages/ultrasound-runtime/volumetric/geometry.js'

const $ = (id) => document.getElementById(id)
const press = (id, on) => $(id).setAttribute('aria-pressed', String(on))
const chambers = ['left-atrium', 'right-atrium', 'left-ventricle', 'right-ventricle']
const views = {
  pregnancy: {
    chambers: 'Chambers',
    arches: 'Arches',
    cut: 'Cutaway',
    veins: 'Veins',
    valves: 'Valves',
    abdomen: 'Fetal abdomen',
    pelvis: 'Fetal pelvis',
    head: 'Head',
    thigh: 'Thigh',
    body: 'Whole body',
  },
  abdomen: {
    liver: 'Liver',
    biliary: 'Gallbladder',
    renal: 'Kidneys',
    vessels: 'Vessels',
    pancreas: 'Pancreas',
    spleen: 'Spleen',
    body: 'Whole body',
  },
  heart: { heart: 'Heart', cut: 'Cutaway', valves: 'Valves', vessels: 'Vessels', body: 'Whole body' },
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
  if (kind === 'heart' && (scope === 'heart' || scope === 'cut'))
    return /^(lv|rv|la|ra|lvot|rvot|aorta|pulmonary-artery)-|papillary|valve|hinge|sheet|cusp|calcific/.test(
      role,
    )
  if (groups[scope]) return groups[scope].test(role)
  return kind === 'pregnancy' ? cardiac.test(role) : !skin.test(role)
}
function opacity(role, scope, kind) {
  if (role === 'torso') return 0.115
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
    items = [],
    scope,
    tool = 'orbit',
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
          section,
          shade,
          grid,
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
          'varying vec3 positionMm;uniform vec4 cut; uniform float section,shade,grid,outer,wall; uniform vec3 lower,upper;\n' +
          shader.fragmentShader
        shader.fragmentShader = shader.fragmentShader.replace(
          '#include <opaque_fragment>',
          `
      float sd=dot(cut,vec4(positionMm,1.));
      if(section>.5 && wall>.5 && sd*dot(cut,vec4(cameraPosition,1.))>0.)discard;
      float edge=pow(1.-clamp(abs(dot(normal,normalize(vViewPosition))),0.,1.),2.);
      outgoingLight+=edge*(vec3(.055,.086,.116)+diffuse*.36);
      outgoingLight+=vec3(.26,.62,.66)*shade*(1.-smoothstep(.04,.42,abs(sd)));
      if(outer>.5){
        vec3 dist=min(positionMm-lower,upper-positionMm);
        if(min(dist.x,min(dist.y,dist.z))<0.)discard;
        vec3 coord=positionMm/19.;
        vec3 w=fwidth(coord);
        vec3 lines=abs(fract(coord-.5)-.5)/max(w,vec3(.0001));
        float l=1.-min(1.,min(lines.x,min(lines.y,lines.z)));
        outgoingLight=mix(outgoingLight,vec3(.44,.85,.86),.2+l*.65);
        diffuseColor.a=.046+edge*.26+grid*l*.19;
      }
      #include <opaque_fragment>`,
        )
      }
    }
    scope = null
    twin.select('scan')
    $('scope').replaceChildren(...Object.entries(views[kind]).map(([id, name]) => new Option(name, id)))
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
  function fit(list) {
    const box = new T.Box3()
    for (const o of list) box.union(o.mesh.geometry.boundingBox)
    if (box.isEmpty()) return
    const d = box.getSize(new T.Vector3())
    twin.target = box.getCenter(new T.Vector3()).toArray()
    twin.distance = Math.max(12, Math.max(d.x, d.y, d.z) * 2.27)
  }
  function home() {
    twin.camera.up.set(0, 0, 1)
    twin.yaw = 0.25
    twin.pitch = 0.23
    const set = (target, distance, yaw, pitch) => Object.assign(twin, { target, distance, yaw, pitch })
    if (scope === 'body') {
      if (kind === 'pregnancy') set([5, 57, 100], 425, -0.58, 0.34)
      if (kind === 'abdomen') set([220, 224, 272], 790, 0.29, 0.23)
      if (kind === 'heart') set([-14, 74, -24], 520, 2.4, -0.5)
    } else if (kind === 'pregnancy' && ['chambers', 'arches', 'veins', 'valves', 'cut'].includes(scope)) {
      twin.camera.up.set(0.956304756, 0, 0.292371705)
      if (scope === 'arches') set([21, 36, 113], 87, 0.57, 0.18)
      else if (scope === 'valves') set([13, 37, 110], 54, 3.73, 0.06)
      else if (scope === 'veins') set([7.6, 27.1, 111.4], 60, 3.02, -0.08)
      else {
        twin.camera.up.set(0.61, -0.78, 0.16)
        set([18, 36, 113], 87, -1.56, -0.4)
      }
    } else if (kind === 'heart') {
      twin.camera.up.set(0.1, 1, 0.14)
      set([0, 88, -7], 394, 2.95, 1.38)
      if (scope === 'vessels') fit(items.filter((o) => belongs(o.role, scope, kind)))
      if (scope === 'valves') fit(items.filter((o) => /cusp|sheet|hinge/.test(o.role)))
    } else {
      fit(items.filter((o) => belongs(o.role, scope, kind) && o.role !== 'torso' && !o.patchId))
      if (scope === 'biliary') {
        fit(items.filter((o) => o.role.includes('gallbladder')))
        twin.distance *= 1.15
      }
      if (scope === 'renal') twin.yaw = 2.91
      if (scope === 'abdomen' || scope === 'pelvis') twin.camera.up.set(0.956, 0, 0.292)
    }
    if (solo && selected) fit([selected])
    // Reserve room for the camera tools and HUD on a narrow laptop pane.
    if (canvas.clientWidth / canvas.clientHeight < 0.88) twin.distance *= 1.1
    twin.draw()
  }
  function labels() {
    if (!scope) return
    const width = canvas.clientWidth,
      height = canvas.clientHeight,
      used = []
    for (const node of $('names').children) {
      node.hidden = true
      if (solo || selected || width < 415) continue
      const item = items.find((o) => o.role === node.value)
      if (!item?.mesh.visible) continue
      const c = item.mesh.geometry.boundingSphere.center.clone().project(twin.camera)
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
  function visibility() {
    const full = scope === 'body'
    $('focus').hidden = !full
    section.value = Number(scope === 'cut' && !solo)
    grid.value = Number(full && tool === 'move')
    const show = plane && !solo && !['veins', 'valves'].includes(scope)
    shade.value = show ? 0.63 : 0
    for (const o of items) {
      const { role, mesh, patchId } = o,
        mat = mesh.material,
        lit = o === selected
      mesh.visible = (!solo || lit) && (!patchId || patchId === patch) && belongs(role, scope, kind)
      if (!mesh.visible) continue
      let alpha = opacity(role, scope, kind)
      if (
        full &&
        kind === 'pregnancy' &&
        !skin.test(role) &&
        !active.some((group) => belongs(role, group, kind))
      )
        alpha *= 0.24
      if (selected && !lit) alpha *= 0.15
      if (lit) alpha = 1
      mat.emissive.set(color(o)).multiplyScalar(lit ? 0.22 : 0.025)
      mat.opacity = alpha
      if (mat.transparent !== alpha < 0.99) {
        mat.transparent = alpha < 0.99
        mat.depthWrite = !mat.transparent
        mat.needsUpdate = true
      }
      mat.side = role === 'torso' || (role.endsWith('wall') && scope !== 'cut') ? T.FrontSide : T.DoubleSide
      mesh.renderOrder = role === 'torso' ? 4 : role === 'bio-fetus' ? 3 : role.endsWith('wall') ? 2 : 0
    }
    twin.probe.visible = full
    ring.visible = full && tool === 'move'
    twin.outline.visible = twin.wedge.visible = full && show
    field.visible = show
    $('picked').hidden = !selected
    $('inspect').value = selected?.role || ''
    $('isolate').textContent = solo ? 'Show all' : 'Isolate'
    if (selected) $('part').textContent = title(selected.role)
    twin.draw()
  }
  function choose(o) {
    const wasSolo = solo
    solo = false
    selected = o
    if (wasSolo) home()
    visibility()
  }
  function configure(next, reset = true) {
    if (!views[kind][next]) next = 'body'
    scope = next
    selected = null
    solo = false
    $('scope').value = scope
    const available = items.filter((o) => belongs(o.role, scope, kind) && (!o.patchId || o.patchId === patch))
    $('inspect').replaceChildren(
      new Option('Inspect part…', ''),
      ...available.map((o) => new Option(title(o.role), o.role)),
    )
    $('names').replaceChildren()
    for (const role of names[scope] || []) {
      const o = available.find((o) => o.role === role)
      if (!o) continue
      const tag = document.createElement('button')
      tag.value = role
      tag.textContent = title(role).replace(' pulmonary vein', '').replace(' valve', '').replace(' lumen', '')
      tag.onclick = () => choose(o)
      $('names').append(tag)
    }
    if (reset) home()
    visibility()
  }
  function update(seated, profile, lesion, windowMm, groupsInPlane) {
    pose = seated
    active = groupsInPlane
    if (patch !== lesion.patchId) {
      patch = lesion.patchId
      configure(scope, false)
    }
    const origin = scanOrigin(pose),
      normal = vector(pose.width).cross(vector(pose.beam)).normalize()
    ring.position.fromArray(pose.contact)
    ring.quaternion.setFromUnitVectors(new T.Vector3(0, 0, 1), vector(pose.beam))
    clip.set(normal.x, normal.y, normal.z, -normal.dot(vector(origin)))
    cart.value.fromArray(windowMm)
    fan.value.set(pose.lensRadiusMm, (pose.sectorHalfAngleDeg * Math.PI) / 180, pose.fieldDepthMm)
    texture.needsUpdate = true
    planeMat.opacity = scope === 'body' ? 0.59 : 0.21
    const [w, y, h, x] = windowMm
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
  function setTool(next) {
    tool = next
    if (tool === 'move' && (scope !== 'body' || solo || selected)) configure('body')
    if (tool === 'move' && !plane) {
      plane = true
      press('plane', true)
    }
    if (tool !== 'orbit') actions.pause()
    for (const k of ['move', 'tilt', 'roll', 'orbit']) press(k, k === tool)
    canvas.style.cursor = tool === 'orbit' ? 'grab' : tool === 'move' ? 'move' : 'crosshair'
    $('hint').textContent = {
      orbit: 'Drag to orbit · Scroll to zoom · Shift-drag to pan',
      move: 'Drag on the skin to scan · Right-drag to orbit',
      tilt: 'Drag vertically to tilt · Horizontally to rock',
      roll: 'Drag horizontally to rotate the probe',
    }[tool]
    visibility()
  }
  function place(x, y) {
    const rect = canvas.getBoundingClientRect()
    const hit =
      x >= rect.left && x <= rect.right && y >= rect.top && y <= rect.bottom
        ? twin.atPointer({ clientX: x, clientY: y })
        : null
    if (!hit || !hit.contact.every((v, i) => v >= lower.getComponent(i) && v <= upper.getComponent(i))) {
      actions.notice('Outside scan area · Last position held')
      return
    }
    actions.move(hit)
  }
  function flush() {
    cancelAnimationFrame(frame)
    frame = 0
    if (queued) place(...queued)
    queued = null
  }
  function queue(e) {
    queued = [e.clientX + drag.ox, e.clientY + drag.oy]
    if (!frame) frame = requestAnimationFrame(flush)
  }
  function screenPoint() {
    const rect = canvas.getBoundingClientRect(),
      pos = vector(pose.contact).project(twin.camera)
    return [rect.left + (rect.width * (1 + pos.x)) / 2, rect.top + (rect.height * (1 - pos.y)) / 2]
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
  canvas.oncontextmenu = (e) => e.preventDefault()
  canvas.onpointerdown = (e) => {
    if (drag || !pose) return
    const handle =
      (tool === 'orbit' || tool === 'move') &&
      twin.probe.visible &&
      ray(e).intersectObject(twin.probe, true).length > 0
    const action =
      e.shiftKey || e.button === 1 ? 'pan' : e.button === 2 || e.altKey ? 'orbit' : handle ? 'move' : tool
    if (action === 'move' && tool !== 'move') setTool('move')
    const [x, y] = screenPoint()
    drag = {
      id: e.pointerId,
      action,
      x: e.clientX,
      y: e.clientY,
      ox: handle ? x - e.clientX : 0,
      oy: handle ? y - e.clientY : 0,
      yaw: twin.yaw,
      pitch: twin.pitch,
      target: [...twin.target],
      base: actions.angles(),
    }
    canvas.setPointerCapture(e.pointerId)
    if (action === 'move') {
      actions.pause()
      if (!handle) queue(e)
    }
  }
  canvas.onpointermove = (e) => {
    if (!drag || drag.id !== e.pointerId) return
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
      twin.yaw = drag.yaw - dx * 0.009
      twin.pitch = clamp(drag.pitch + dy * 0.008, -1.55, 1.55)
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
      const objects = items.filter((o) => o.mesh.visible && o.mesh.material.opacity > 0.24)
      const hit = ray(e).intersectObjects(
        objects.map((o) => o.mesh),
        false,
      )[0]
      choose(objects.find((o) => o.mesh === hit?.object))
    }
    drag = null
  }
  function cancel() {
    drag = null
    queued = null
    cancelAnimationFrame(frame)
    frame = 0
  }
  canvas.onpointercancel = canvas.onlostpointercapture = cancel
  function zoom(factor) {
    twin.distance = clamp(twin.distance * factor, 6, 1800)
    twin.draw()
  }
  canvas.onwheel = (e) => {
    e.preventDefault()
    zoom(Math.exp(e.deltaY * 0.001))
  }
  canvas.onkeydown = (e) => {
    const dx = Number(e.key === 'ArrowRight') - Number(e.key === 'ArrowLeft')
    const dy = Number(e.key === 'ArrowDown') - Number(e.key === 'ArrowUp')
    if (!dx && !dy) return
    e.preventDefault()
    if (tool === 'move') {
      const [x, y] = screenPoint()
      place(x + dx * 6, y + dy * 6)
    } else if (tool === 'orbit') {
      twin.yaw -= dx * 0.1
      twin.pitch = clamp(twin.pitch + dy * 0.1, -1.55, 1.55)
      twin.draw()
    } else actions.steer(tool, actions.angles(), dx * 8, dy * 8)
  }
  for (const k of ['orbit', 'tilt', 'move', 'roll'])
    $(k).onclick = () => {
      setTool(k)
      if (k === 'move') actions.scan()
    }
  $('focus').onclick = () => {
    const view = kind === 'pregnancy' ? active[0] : actions.scope()
    configure(view || actions.scope())
    setTool('orbit')
  }
  $('scope').onchange = () => {
    configure($('scope').value)
    setTool('orbit')
  }
  $('inspect').onchange = () => choose(items.find((o) => o.role === $('inspect').value))
  $('home').onclick = home
  $('zin').onclick = () => zoom(0.8)
  $('zout').onclick = () => zoom(1.25)
  $('plane').onclick = () => {
    plane = !plane
    press('plane', plane)
    visibility()
  }
  $('clear').onclick = () => choose(null)
  $('isolate').onclick = () => {
    solo = !solo
    home()
    visibility()
  }
  return {
    install,
    configure,
    update,
    setTool,
    cancel,
    valveMeshes,
    scope: () => scope,
    tool: () => tool,
    camera: () => ({
      yaw: twin.yaw,
      pitch: twin.pitch,
      distance: twin.distance,
      target: [...twin.target],
      up: twin.camera.up.toArray(),
    }),
    restore({ up, ...camera }) {
      Object.assign(twin, camera)
      twin.camera.up.fromArray(up)
      twin.draw()
    },
    refresh() {
      texture.needsUpdate = true
      twin.draw()
    },
  }
}
