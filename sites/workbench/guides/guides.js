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
      related: related === null ? null : fetal + related,
    })),
  }
}

// Independent acquisitions are joined at stops without interpolating between them.
function collection(title, prefix, scope, rows) {
  return stations(title, rows.map(([suffix, label, cue]) => stop(prefix + suffix, label, cue, scope)))
}

// An explicit null withholds a comparison only for this stop, even on a shared sweep.
export function referenceId(step) {
  return step.related === undefined ? step.id : step.related
}

export const regions = {
  early: {
    name: 'Pregnancy',
    subtitle: 'Early',
    id: 'pregnancy-early',
    guides: [
      collection('Gestational sac', 'pregnancy-early-normal--', 'survey', [
        ['ta-orientation', 'Orientation', 'Start at the bladder and find the uterus, then locate the sac.'],
      ]),
    ],
  },
  first: {
    name: 'Pregnancy',
    subtitle: 'First trimester',
    id: 'pregnancy-first',
    guides: [
      collection('Early survey', first, 'survey', [
        ['plurality', 'Fetal number', 'Sweep across the sac and follow the outline of the fetus.'],
        ['crl', 'Crown–rump', 'Follow the curve of the back from the crown to the rump.'],
        ['first-placenta', 'Placenta', 'Use Anatomy to locate the placenta along the wall of the uterus.'],
      ]),
      collection('Nuchal views', '', 'survey', [
        [first + 'nt', 'Baseline', 'Use Anatomy to find the narrow space inside the neck. The broad dark band is outside.'],
        ['pregnancy-first-abnormal--nt', 'Variant', 'Compare the neck contour with the baseline in Anatomy. The fluid edges are unclear.'],
      ]),
      collection('Head and spine', first, 'survey', [
        ['axial-head', 'Head', 'Follow the skull outline around the paired structures inside.'],
        ['first-profile', 'Profile', 'Follow the forehead toward the face. The nose and jaw blend together.'],
        ['first-spine', 'Spine', 'Trace the back contour. Use Anatomy to locate the spine beneath it.'],
      ]),
      collection('Abdomen and limb', first, 'survey', [
        ['first-abdomen', 'Abdomen', 'Find the stomach inside the abdominal wall.'],
        ['first-bladder', 'Bladder', 'Locate the bladder within the lower abdomen.'],
        ['first-cord', 'Cord', 'Use Anatomy to find the short cord segment at the abdominal wall.'],
        ['limb-0', 'Limb', 'Find the elbow. Trace the arm toward the shoulder and wrist.'],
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
        [24, 'Upper chest', 'Find the dark vessel profiles. Use Anatomy to locate the airway.', 'arches', '3vt'],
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
        [0, 'Approach', 'Sweep toward the pelvis until the bladder comes into view.', 'pelvis', null],
        [20, 'Bladder', 'Find the two vessel profiles on either side.', 'pelvis', 'bladder'],
        [40, 'Far side', 'Compare with the middle stop. The bladder has left the plane.', 'pelvis', null],
      ]),
      stations('Head and brain', [
        stop(fetal + 'biometry-head', 'Head', 'Trace the skull outline around the brain.', 'head'),
        stop(fetal + 'transventricular', 'Ventricles', 'Find the two narrow spaces beside the midline. Check their position in Anatomy.', 'head'),
        stop(fetal + 'posterior-fossa', 'Posterior fossa', 'Find the back of the head in Anatomy. Part of the outline is outside the frame.', 'head'),
      ]),
      stations('Abdomen and limbs', [
        stop(
          fetal + 'biometry-abdomen',
          'Abdomen',
          'Locate the stomach in the abdominal section.',
          'abdomen',
        ),
        stop(fetal + 'kidneys', 'Kidneys', 'Find the spine. Use Anatomy to locate the kidneys on either side.', 'abdomen'),
        stop(fetal + 'biometry-femur', 'Femur', 'Trace the bright shaft along its long axis.', 'thigh'),
      ]),
      collection('Chest survey', fetal, 'chambers', [
        ['mid-overview', 'Overview', 'Find the head and follow the spine toward the pelvis at the edge of the image.'],
        ['chest-diaphragm', 'Diaphragm', 'Use Anatomy to locate the boundary between the chest and abdomen.'],
        ['four-chamber', 'Chambers', 'Find the four chambers. Use Anatomy to locate the spine below them.'],
        ['3vv', 'Three vessels', 'Compare the positions of the three vessel profiles.'],
      ]),
      collection('Facial planes', fetal, 'head', [
        ['orbits', 'Orbits', 'Tilt the plane to bring both orbits into view together.'],
        ['upper-lip', 'Upper lip', 'Follow the upper lip below the nose. Its corners fade on nearby cuts.'],
        ['profile', 'Profile', 'Follow the short facial contour. The full profile is outside this view.'],
      ]),
      collection('Cord insertion', '', 'abdomen', [
        [fetal + 'insertion', 'Insertion', 'Follow the cord toward the front of the abdomen.'],
        ['pregnancy-mid-abnormal--omphalocele-sagittal', 'Omphalocele', 'Find the projection at the abdominal wall. Its junction with the cord is unclear.'],
      ]),
      collection('Spine', fetal, 'survey', [
        ['long-spine', 'Long axis', 'Follow the bright spinal echoes beneath the skin along the back.'],
        ['axial-spine', 'Axial', 'Trace the torso. Find one central and two posterior spinal echoes.'],
      ]),
      collection('Extremities', fetal, 'survey', [
        ['limb-0', 'Long bones', 'Sweep across the short limb segment and watch the bright spots change.'],
        ['right-hand', 'Hand', 'Follow the limb toward its tip. Individual fingers are hard to see.'],
        ['right-foot', 'Foot', 'Trace the lower leg toward the heel and foot.'],
      ]),
      collection('Placenta and fluid', fetal, 'survey', [
        ['mid-placenta', 'Placenta', 'Use Anatomy to locate the placenta along the deeper uterine wall.'],
        ['mid-cervix', 'Cervix', 'Follow the cervical canal toward the uterus.'],
        ['placental-insertion', 'Insertion', 'Find the short cord segment at the placental surface in Anatomy.'],
        ['fluid', 'Fluid pocket', 'Find the fluid pocket and identify the tissue on either side.'],
      ]),
    ],
  },
  late: {
    name: 'Pregnancy',
    subtitle: 'Late',
    id: 'pregnancy-late',
    guides: [
      collection('Late survey', late, 'survey', [
        ['presentation', 'Presentation', 'Find the lower uterus and identify the nearest part of the fetus.'],
        ['late-placenta', 'Placenta', 'Trace the placenta along the uterine wall.'],
        ['fluid', 'Fluid', 'Follow the visible edges of the fluid pocket. Part of it leaves the frame.'],
      ]),
      collection('Head, abdomen and femur', late, 'survey', [
        ['biometry-head', 'Head', 'Follow the visible skull arc and find the midline. The rim is incomplete.'],
        ['biometry-abdomen', 'Abdomen', 'Locate the stomach within the abdominal outline.'],
        ['biometry-femur', 'Femur', 'Follow the bright femoral shaft from one end to the other.'],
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
        stop(belly + 'abd-right-kidney', 'Right long', 'Find the right kidney by its long, curved outline.', 'renal'),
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
        stop(belly + 'pancreatic-head', 'Head', 'Use Anatomy to locate the pancreatic head above the long dark vessel.', 'pancreas'),
        stop(belly + 'abd-tail', 'Tail', 'Find the pancreatic tail in Anatomy. Check how much the shadow hides.', 'pancreas'),
        stop(belly + 'spleen-trans', 'Spleen', 'Use Anatomy to locate the edge of the spleen beside the kidney.', 'spleen'),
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
        stop('aaa-negative--mid-aorta', 'Baseline', 'Find the two round vessels above the spine. Identify the aorta in Anatomy.', 'vessels'),
        stop(
          'aaa-positive-sac',
          'Aneurysm',
          'Compare the sac wall, thrombus and open channel in cross section.',
          'vessels',
        ),
        stop(
          'aaa-positive--sac-long-axis',
          'Long axis',
          'Follow both ends of the sac lengthwise. Check the open channel.',
          'vessels',
          null,
        ),
      ]),
      collection('Biliary stone', 'abdomen-biliary-stone--', 'biliary', [
        ['biliary-stone-transverse', 'Transverse', 'Find the bright focus in the gallbladder and follow the shadow behind it.'],
      ]),
      collection('Limited pancreas', 'abdomen-limited-pancreas--', 'pancreas', [
        ['abd-pancreas-limited', 'Bowel gas', 'Find where the gas shadow obscures the pancreatic outline.'],
      ]),
      collection('Splenic survey', belly, 'spleen', [['abd-spleen', 'Long axis', 'Trace the visible edge of the spleen and look for vessels along its inner border.']]),
      collection('Renal obstruction', 'abdomen-renal-obstruction--', 'renal', [
        ['renal-right-hydro', 'Long axis', 'Follow the dark space into a lower branch. Check it in Anatomy.'],
        ['renal-right-hydro-trans', 'Transverse', 'Locate the small dark spaces in the kidney in cross section.'],
        ['renal-bladder', 'Bladder', 'Trace the bladder wall around the fluid space.'],
        ['renal-bladder-sagittal', 'Sagittal', 'Follow the bladder outline in the lengthwise plane.'],
      ]),
      collection('Distal vessels', '', 'vessels', [
        ['aaa-indeterminate--anterior-distal-attempt', 'Distal aorta', 'Look for the distal aorta. Gas obscures part of this plane.'],
        ['aaa-negative--right-iliac-short', 'Iliac short', 'Case without aneurysm. Find the right iliac artery in cross section.'],
        ['aaa-positive--right-iliac-long', 'Iliac long', 'Aneurysm case. Trace the right iliac artery. In Explore, rotate 90° in place.'],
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
        stop(echo + 'rv-focused-section', 'Right ventricle', 'Locate the right ventricle in Anatomy. Follow the visible part of its outer wall.', 'heart'),
        stop(echo + 'a5c-section', 'Five chambers', 'Use Anatomy to trace the outflow from the left ventricle.', 'heart'),
        stop(echo + 'a3c-section', 'Three chambers', 'Trace the left ventricle into the aorta.', 'heart'),
      ]),
      stations('Parasternal views', [
        stop(echo + 'plax-section', 'Long axis', 'Locate the mitral valve and aortic root in Anatomy, then in the long-axis scan.', 'heart'),
        stop(
          echo + 'rv-inflow-section',
          'RV inflow',
          'Use Anatomy for orientation. The atrium and ventricle can look reversed here.',
          'heart',
        ),
        stop(
          echo + 'rv-outflow-section',
          'RV outflow',
          'Find the narrow outflow in Anatomy and follow it toward the pulmonary trunk.',
          'heart',
        ),
      ]),
      stations('Short axis', [
        stop(echo + 'psax-av-section', 'Aortic valve', 'Locate the aortic valve in short axis.', 'heart'),
        stop(echo + 'psax-mv-section', 'Mitral valve', 'Find the mitral valve in Anatomy. Look for a curved line across the opening.', 'heart'),
        stop(
          echo + 'psax-papillary-section',
          'Papillary',
          'Find the papillary muscle projecting into the dark ventricular cavity.',
          'heart',
        ),
        stop(echo + 'psax-apical-section', 'Apex', 'Compare the cavity shape with the previous short-axis plane.', 'heart', null),
      ]),
      stations('Great vessels', [
        stop(
          echo + 'subcostal-ivc-section',
          'Vena cava',
          'Follow the dark diagonal vessel. Use Anatomy to locate the atrial end.',
          'vessels',
        ),
        stop(echo + 'subcostal-aorta-section', 'Aorta', 'Compare the course of the aorta.', 'vessels'),
        stop(echo + 'suprasternal-arch-section', 'Arch', 'Follow the arch and its branches.', 'vessels'),
      ]),
      stations('Aortic valve comparison', [
        stop(echo + 'plax-section', 'Baseline', 'Locate the aortic valve in Anatomy. Find the thin bright line across the root.', 'valves'),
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
      collection('Subcostal short axis', echo, 'heart', [['subcostal-sax-section', 'Short axis', 'Follow the curved outflow above the chambers toward the pulmonary artery.']]),
    ],
  },
  breast: {
    name: 'Breast & axilla',
    subtitle: 'Adult',
    id: 'breast-left-hra',
    guides: [
      collection('Retroareolar cyst', '', 'survey', [
        ['breast-cyst-radial', 'Radial', 'Find the cyst outline and compare the echoes behind it with nearby tissue.'],
        ['breast-retroareolar-cyst--breast-cyst-anti', 'Antiradial', 'Find the same cyst across its short axis.'],
      ]),
      collection('Compression', 'breast-limited--', 'survey', [
        ['breast-retro-limited', 'Anterior', 'Locate the nipple shadow and the tissue visible beside it.'],
        ['breast-retro-limited-repeat', 'Peripheral', 'Compare the tissue beside the shadow with the previous view in Anatomy.'],
      ]),
      collection('Breast survey', 'breast-supplemental-screening--breast-screen-right-', 'survey', [
        ['0', 'Upper field', 'On the left model, use Anatomy to compare the gland with the deeper muscle.'],
        ['1', 'Central field', 'On the left model, locate the nipple and the tissue beneath it.'],
        ['2', 'Lower field', 'On the left model, compare the lower breast layers with the chest wall.'],
      ]),
      collection('Axillary node', 'breast-axillary-node--axillary-node-', 'survey', [
        ['long', 'Long axis', 'On the left model, trace the node along its long axis.'],
        ['short', 'Short axis', 'On the left model, compare the rim and center in cross section.'],
        ['opposite', 'Comparison', 'Compare this second modeled node with the long-axis view.'],
      ]),
    ],
  },
  carotid: {
    name: 'Carotid',
    subtitle: 'Adult',
    id: 'carotid-neck',
    guides: [
      collection('Right carotid', 'carotid-normal--right-', 'survey', [
        ['transverse', 'Transverse', 'Compare vessel widths. Sweep back to the common artery and follow the split.'],
        ['cca-gray', 'Common', 'Trace the upper and lower walls of the long dark channel.'],
        ['bifurcation-gray', 'Carotid bulb', 'Trace the bulb. Name a branch only if you can see what distinguishes it.'],
        ['ica-gray', 'Internal', 'Follow the bend of the internal carotid until it leaves the plane.'],
      ]),
      collection('Carotid plaque', 'carotid-plaque--right-', 'survey', [
        ['transverse', 'Transverse', 'Find the plaque along the wall and trace the remaining lumen.'],
        ['bifurcation-gray', 'Bifurcation', 'Find the bright plaque along the wall and trace the dark lumen beside it.'],
      ]),
    ],
  },
  thyroid: {
    name: 'Thyroid',
    subtitle: 'Adult',
    id: 'thyroid-neck',
    guides: [
      collection('Thyroid lobes', 'thyroid-normal--thyroid-', 'survey', [
        ['axial', 'Axial', 'Find the isthmus above the dark arch and follow it toward both lobes.'],
        ['right-long', 'Right lobe', 'Trace the visible edge of the right thyroid lobe in long axis.'],
        ['left-long', 'Left lobe', 'Follow the visible outline of the left thyroid lobe.'],
      ]),
      collection('Thyroid nodule', '', 'survey', [
        ['thyroid-nodule-trans', 'Transverse', 'Locate the nodule within the thyroid and compare it with surrounding tissue.'],
        ['thyroid-nodule--thyroid-nodule-long', 'Long axis', 'Trace the same nodule along its long axis.'],
      ]),
      collection('Cervical nodes', 'thyroid-normal--thyroid-', 'survey', [
        ['node', 'Lateral', 'Find the node above the vessels. Check the faint lower edge in Anatomy.'],
        ['node-central', 'Central', 'Use Anatomy to locate the thyroid above the dark arch in the central neck.'],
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
