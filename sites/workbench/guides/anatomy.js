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
const fallback = { survey: 'Regional anatomy', body: 'All anatomy' }
export function viewsFor(kind) {
  return views[kind] ?? fallback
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
export const cardiac =
  /atrium|ventricle$|^ventricular|valve|papillary|pulmonary|fetal-heart|vessel-wall|cava|outflow|ductus|foramen|moderator|trachea/
export const hide = /^biliary-|^liver-kidney-right|^amniotic-cavity|airway-lumen/
export const skin = /^torso$|^uterus$|^bio-fetus$|^bones$|^cartilage$/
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
export function color(item) {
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
export const names = {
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
export function belongs(role, scope, kind) {
  if (scope === 'body') return true
  if (scope === 'survey') return !skin.test(role)
  if (kind === 'heart' && (scope === 'heart' || scope === 'cut'))
    return /^(lv|rv|la|ra|lvot|rvot|aorta|pulmonary-artery)-|papillary|valve|hinge|sheet|cusp|calcific/.test(
      role,
    )
  if (groups[scope]) return groups[scope].test(role)
  return kind === 'pregnancy' ? cardiac.test(role) : !skin.test(role)
}
export function opacity(role, scope, kind) {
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

export function category(role, kind) {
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
