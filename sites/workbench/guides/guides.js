import { station } from '../../../packages/ultrasound-runtime/regional/regional-sweep.ts'
import cardiac from '../../../packages/ultrasound-runtime/regional/cardiac.json' with { type: 'json' }

const fetal = 'pregnancy-mid-normal--'
const first = 'pregnancy-first-normal--'
const late = 'pregnancy-late-normal--'
const belly = 'abdomen-survey--'
const echo = 'echo-normal--'
const stop = (id, label, cue, scope, related) => ({ id, label, cue, scope, related })
function stations(title, steps) {
  return { title, steps: steps.map((step, index) => ({ ...step, index })), last: steps.length - 1 }
}
function sweep(title, view, steps) {
  return {
    title,
    registered: true,
    steps: steps.map(([index, label, cue, scope, related]) => ({
      index,
      label,
      cue,
      scope,
      id: fetal + view,
      related: fetal + related,
    })),
  }
}

// Independent acquisitions are joined at stops without interpolating between them.
function collection(title, prefix, scope, rows) {
  return stations(title, rows.map(([suffix, label]) => stop(prefix + suffix, label, '', scope)))
}

export const regions = {
  early: {
    name: 'Pregnancy',
    subtitle: 'Early',
    id: 'pregnancy-early',
    guides: [
      collection('Gestational sac', 'pregnancy-early-normal--', 'survey', [
        ['ta-orientation', 'Orientation'],
      ]),
    ],
  },
  first: {
    name: 'Pregnancy',
    subtitle: 'First trimester',
    id: 'pregnancy-first',
    guides: [
      collection('Early survey', first, 'survey', [
        ['plurality', 'Fetal number'],
        ['crl', 'Crown–rump'],
        ['first-placenta', 'Placenta'],
      ]),
      collection('Nuchal views', '', 'survey', [
        [first + 'nt', 'Baseline'],
        ['pregnancy-first-abnormal--nt', 'Increased NT'],
      ]),
      collection('Head and spine', first, 'survey', [
        ['axial-head', 'Head'],
        ['first-profile', 'Profile'],
        ['first-spine', 'Spine'],
      ]),
      collection('Abdomen and limb', first, 'survey', [
        ['first-abdomen', 'Abdomen'],
        ['first-bladder', 'Bladder'],
        ['first-cord', 'Cord'],
        ['limb-0', 'Limb'],
      ]),
    ],
  },
  pregnancy: {
    name: 'Pregnancy',
    subtitle: '20 weeks',
    id: 'pregnancy-mid',
    guides: [
      sweep('Fetal heart', '3vt', [
        [0, 'Four chambers', 'Find the septum between the two ventricles.', 'chambers', 'four-chamber'],
        [24, 'Upper chest', 'Follow the vessels above the ventricles toward the airway.', 'arches', '3vt'],
        [48, 'Arches', 'Look for the junction of the two arches near the trachea.', 'arches', '3vt'],
      ]),
      stations('Outflow tracts', [
        stop(
          fetal + 'lvot',
          'Left outflow',
          'Follow the channel from the left ventricle into the aorta.',
          'arches',
        ),
        stop(
          fetal + 'rvot',
          'Right outflow',
          'Trace the pulmonary trunk across the round aortic section.',
          'arches',
        ),
        {
          ...stop(
            fetal + 'rvot',
            'Pulmonary fork',
            'Find the two branches on the anatomy map.',
            'arches',
            fetal + 'rvot',
          ),
          plane: cardiac.outflows.branches,
        },
      ]),
      sweep('Fetal pelvis', 'bladder', [
        [0, 'Approach', 'Look for the bladder between the pelvic bones.', 'pelvis', 'bladder'],
        [20, 'Bladder', 'Find the two vessel profiles on either side.', 'pelvis', 'bladder'],
        [40, 'Far side', 'Observe how the bladder leaves the plane.', 'pelvis', 'bladder'],
      ]),
      stations('Head and brain', [
        stop(fetal + 'biometry-head', 'Head', 'Inspect the outline of the calvarium.', 'head'),
        stop(fetal + 'transventricular', 'Ventricles', 'Look for the ventricular spaces.', 'head'),
        stop(fetal + 'posterior-fossa', 'Posterior fossa', 'Locate the cerebellum in this plane.', 'head'),
      ]),
      stations('Abdomen and limbs', [
        stop(
          fetal + 'biometry-abdomen',
          'Abdomen',
          'Locate the stomach in the abdominal section.',
          'abdomen',
        ),
        stop(fetal + 'kidneys', 'Kidneys', 'Inspect the renal tissue beside the spine.', 'abdomen'),
        stop(fetal + 'biometry-femur', 'Femur', 'Trace the bright shaft along its long axis.', 'thigh'),
      ]),
      collection('Chest survey', fetal, 'chambers', [
        ['mid-overview', 'Overview'],
        ['chest-diaphragm', 'Diaphragm'],
        ['four-chamber', 'Chambers'],
        ['3vv', 'Three vessels'],
      ]),
      collection('Facial planes', fetal, 'head', [
        ['orbits', 'Orbits'],
        ['upper-lip', 'Upper lip'],
        ['profile', 'Profile'],
      ]),
      collection('Cord insertion', '', 'abdomen', [
        [fetal + 'insertion', 'Insertion'],
        ['pregnancy-mid-abnormal--omphalocele-sagittal', 'Omphalocele'],
      ]),
      collection('Spine', fetal, 'survey', [
        ['long-spine', 'Long axis'],
        ['axial-spine', 'Axial'],
      ]),
      collection('Extremities', fetal, 'survey', [
        ['limb-0', 'Long bones'],
        ['right-hand', 'Hand'],
        ['right-foot', 'Foot'],
      ]),
      collection('Placenta and fluid', fetal, 'survey', [
        ['mid-placenta', 'Placenta'],
        ['mid-cervix', 'Cervix'],
        ['placental-insertion', 'Insertion'],
        ['fluid', 'Fluid pocket'],
      ]),
    ],
  },
  late: {
    name: 'Pregnancy',
    subtitle: 'Late',
    id: 'pregnancy-late',
    guides: [
      collection('Late survey', late, 'survey', [
        ['presentation', 'Presentation'],
        ['late-placenta', 'Placenta'],
        ['fluid', 'Fluid'],
      ]),
      collection('Biometry planes', late, 'survey', [
        ['biometry-head', 'Head'],
        ['biometry-abdomen', 'Abdomen'],
        ['biometry-femur', 'Femur'],
      ]),
    ],
  },
  abdomen: {
    name: 'Abdomen',
    subtitle: 'Adult',
    id: 'abdomen-s1233',
    guides: [
      stations('Liver and gallbladder', [
        stop(
          'abdomen-liver-baked-vs-live',
          'Liver',
          'Explore the liver and its neighboring vessels.',
          'liver',
        ),
        stop(belly + 'liver-trans', 'Transverse', 'Compare vessel profiles across the liver.', 'liver'),
        stop(belly + 'abd-gb', 'Gallbladder', 'Trace the gallbladder along its long axis.', 'biliary'),
        stop(belly + 'abd-gb-short', 'Short axis', 'Find the same lumen in cross section.', 'biliary'),
      ]),
      stations('Kidneys', [
        stop(belly + 'abd-right-kidney', 'Right long', 'Locate the kidney beneath the liver.', 'renal'),
        stop(
          belly + 'abd-right-kidney-trans',
          'Right short',
          'Compare the renal outline in cross section.',
          'renal',
        ),
        stop(belly + 'abd-left-kidney', 'Left long', 'Find the opposite kidney near the spleen.', 'renal'),
        stop(belly + 'abd-left-kidney-trans', 'Left short', 'Trace the left renal outline.', 'renal'),
      ]),
      stations('Aorta and vena cava', [
        stop(belly + 'abd-vessels', 'Vessels', 'Locate the round vessel sections.', 'vessels'),
        stop(belly + 'aorta-long', 'Aorta', 'Follow the abdominal aorta lengthwise.', 'vessels'),
        stop(belly + 'ivc-long', 'Vena cava', 'Inspect the course of the inferior vena cava.', 'vessels'),
      ]),
      stations('Pancreas and spleen', [
        stop(
          belly + 'abd-pancreas',
          'Pancreas',
          'Find the pancreatic body anterior to the vessels.',
          'pancreas',
        ),
        stop(belly + 'pancreatic-head', 'Head', 'Trace the pancreatic head.', 'pancreas'),
        stop(belly + 'abd-tail', 'Tail', 'Follow the tail toward the spleen.', 'pancreas'),
        stop(belly + 'spleen-trans', 'Spleen', 'Inspect the splenic outline.', 'spleen'),
      ]),
      stations('Stone comparison', [
        stop(
          belly + 'abd-gb',
          'Baseline',
          'Find the gallbladder lumen before comparing the stone.',
          'biliary',
        ),
        stop(
          'abdomen-gallstones',
          'Stone',
          'Inspect the modeled calculus and its acoustic shadow.',
          'biliary',
        ),
      ]),
      stations('Aortic comparison', [
        stop('aaa-negative--mid-aorta', 'Baseline', 'Inspect the aortic cross section.', 'vessels'),
        stop(
          'aaa-positive-sac',
          'Aneurysm',
          'Compare the outer wall and the lumen in this variant.',
          'vessels',
        ),
        stop(
          'aaa-positive--sac-long-axis',
          'Long axis',
          'Inspect the sac lengthwise.',
          'vessels',
          'aaa-positive-sac',
        ),
      ]),
      collection('Biliary stone', 'abdomen-biliary-stone--', 'biliary', [
        ['biliary-stone-transverse', 'Transverse'],
      ]),
      collection('Limited pancreas', 'abdomen-limited-pancreas--', 'pancreas', [
        ['abd-pancreas-limited', 'Bowel gas'],
      ]),
      collection('Splenic survey', belly, 'spleen', [['abd-spleen', 'Long axis']]),
      collection('Renal obstruction', 'abdomen-renal-obstruction--', 'renal', [
        ['renal-right-hydro', 'Long axis'],
        ['renal-right-hydro-trans', 'Transverse'],
        ['renal-bladder', 'Bladder'],
        ['renal-bladder-sagittal', 'Sagittal'],
      ]),
      collection('Distal vessels', '', 'vessels', [
        ['aaa-indeterminate--anterior-distal-attempt', 'Distal aorta'],
        ['aaa-negative--right-iliac-short', 'Iliac short'],
        ['aaa-positive--right-iliac-long', 'Iliac long'],
      ]),
    ],
  },
  heart: {
    name: 'Heart',
    subtitle: 'Adult',
    id: 'echo-thorax',
    guides: [
      stations('Apical views', [
        stop('echo-normal-a4c', 'Four chambers', 'Look for the two atria and ventricles.', 'heart'),
        stop(echo + 'rv-focused-section', 'Right ventricle', 'Follow the right ventricular wall.', 'heart'),
        stop(echo + 'a5c-section', 'Five chambers', 'Find the aortic outflow between the chambers.', 'heart'),
        stop(echo + 'a3c-section', 'Three chambers', 'Trace the left ventricle into the aorta.', 'heart'),
      ]),
      stations('Parasternal views', [
        stop(echo + 'plax-section', 'Long axis', 'Identify the mitral valve and aortic root.', 'heart'),
        stop(
          echo + 'rv-inflow-section',
          'RV inflow',
          'Inspect the tricuspid valve and right heart.',
          'heart',
        ),
        stop(
          echo + 'rv-outflow-section',
          'RV outflow',
          'Follow the right ventricle toward the pulmonary trunk.',
          'heart',
        ),
      ]),
      stations('Short axis', [
        stop(echo + 'psax-av-section', 'Aortic valve', 'Inspect the aortic valve in short axis.', 'heart'),
        stop(echo + 'psax-mv-section', 'Mitral valve', 'Find the mitral valve opening.', 'heart'),
        stop(
          echo + 'psax-papillary-section',
          'Papillary',
          'Find the papillary muscles in the ventricle.',
          'heart',
        ),
        stop(echo + 'psax-apical-section', 'Apex', 'Observe the change in cavity shape.', 'heart'),
      ]),
      stations('Great vessels', [
        stop(
          echo + 'subcostal-ivc-section',
          'Vena cava',
          'Trace the inferior vena cava toward the atrium.',
          'vessels',
        ),
        stop(echo + 'subcostal-aorta-section', 'Aorta', 'Compare the course of the aorta.', 'vessels'),
        stop(echo + 'suprasternal-arch-section', 'Arch', 'Follow the arch and its branches.', 'vessels'),
      ]),
      stations('Aortic valve comparison', [
        stop(echo + 'plax-section', 'Baseline', 'Inspect the baseline aortic valve.', 'valves'),
        stop(
          'echo-aortic-stenosis--plax-section',
          'Stenosis',
          'Compare the modeled valve in the same window.',
          'valves',
          echo + 'plax-section',
        ),
        stop(
          'echo-aortic-stenosis--psax-av-section',
          'Short axis',
          'Examine the altered valve in short axis.',
          'valves',
          echo + 'psax-av-section',
        ),
      ]),
      collection('Subcostal short axis', echo, 'heart', [['subcostal-sax-section', 'Short axis']]),
    ],
  },
  breast: {
    name: 'Breast & axilla',
    subtitle: 'Adult',
    id: 'breast-left-hra',
    guides: [
      collection('Retroareolar cyst', '', 'survey', [
        ['breast-cyst-radial', 'Radial'],
        ['breast-retroareolar-cyst--breast-cyst-anti', 'Antiradial'],
      ]),
      collection('Compression', 'breast-limited--', 'survey', [
        ['breast-retro-limited', 'Anterior'],
        ['breast-retro-limited-repeat', 'Peripheral'],
      ]),
      collection('Breast survey', 'breast-supplemental-screening--breast-screen-right-', 'survey', [
        ['0', 'Upper field'],
        ['1', 'Central field'],
        ['2', 'Lower field'],
      ]),
      collection('Axillary node', 'breast-axillary-node--axillary-node-', 'survey', [
        ['long', 'Long axis'],
        ['short', 'Short axis'],
        ['opposite', 'Comparison'],
      ]),
    ],
  },
  carotid: {
    name: 'Carotid',
    subtitle: 'Adult',
    id: 'carotid-neck',
    guides: [
      collection('Right carotid', 'carotid-normal--right-', 'survey', [
        ['transverse', 'Transverse'],
        ['cca-gray', 'Common'],
        ['bifurcation-gray', 'Bifurcation'],
        ['ica-gray', 'Internal'],
      ]),
      collection('Carotid plaque', 'carotid-plaque--right-', 'survey', [
        ['transverse', 'Transverse'],
        ['bifurcation-gray', 'Bifurcation'],
      ]),
    ],
  },
  thyroid: {
    name: 'Thyroid',
    subtitle: 'Adult',
    id: 'thyroid-neck',
    guides: [
      collection('Thyroid lobes', 'thyroid-normal--thyroid-', 'survey', [
        ['axial', 'Axial'],
        ['right-long', 'Right lobe'],
        ['left-long', 'Left lobe'],
      ]),
      collection('Thyroid nodule', '', 'survey', [
        ['thyroid-nodule-trans', 'Transverse'],
        ['thyroid-nodule--thyroid-nodule-long', 'Long axis'],
      ]),
      collection('Cervical nodes', 'thyroid-normal--thyroid-', 'survey', [
        ['node', 'Lateral'],
        ['node-central', 'Central'],
      ]),
    ],
  },
}

export function bindGuides(manifest) {
  const approved = new Set(manifest.presets.map(p => p.id))
  for (const r of Object.values(regions)) {
    const region = manifest.regions.find((v) => v.id === r.id)
    const paths = new Map(region.sweeps.map((p) => [p.id, p]))
    for (const g of r.guides) {
      let next = 0
      if (g.registered) g.path = paths.get(g.steps[0].id)
      for (const step of g.steps) {
        const path = paths.get(step.id)
        if (!path) throw Error('Missing sweep ' + step.id)
        if (!approved.has(step.id)) throw Error('Missing standard preset ' + step.id)
        if (g.registered) continue
        step.start = next
        step.path = step.plane ? undefined : path
        step.index = next + (step.path?.target ?? 0)
        next += step.path?.steps.length ?? 1
      }
      g.last = g.path ? g.path.steps.length - 1 : next - 1
      g.opening = g.steps[0].index
    }
  }

}

export function target(guide, position, presets) {
  const step = guide.steps.findLast((s) => (s.start ?? s.index) <= position)
  const preset = presets.get(step.id)
  const path = guide.path ?? step.path
  if (path) {
    const scan = station(preset, path, path.steps[position - (step.start ?? 0)])
    if (path.kind !== 'registered' && preset.displayZoomWindowMm) scan.windowMm = preset.displayZoomWindowMm
    return { step, preset, ...scan }
  }
  // The pulmonary fork is a separate saved plane, outside the registered path.
  const { displayZoomWindowMm, ...pose } = step.plane
  return {
    step,
    preset,
    pose: { ...preset.pose, ...pose },
    windowMm: displayZoomWindowMm ?? preset.windowMm,
    console: preset.console,
  }
}
