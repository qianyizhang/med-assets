import paths from '../app/src/probe-paths.json'
import cardiac from '../app/src/cardiac.json'

const fetal = 'pregnancy-mid-normal--'
const belly = 'abdomen-survey--'
const echo = 'echo-normal--'
const stop = (id, label, cue, scope, related) => ({ id, label, cue, scope, related })
function stations(title, steps) {
  return { title, steps: steps.map((step, index) => ({ ...step, index })), last: steps.length - 1 }
}
function sweep(title, view, steps) {
  const path = paths.views[fetal + view]
  return {
    title,
    path,
    steps: steps.map(([index, label, cue, scope, related]) => ({
      index,
      label,
      cue,
      scope,
      id: fetal + view,
      related: fetal + related,
    })),
    last: path.steps.length - 1,
  }
}

// A sweep visits every registered pose. A sequence of independent stations
// changes acquisitions explicitly, without inventing a trajectory between them.
export const regions = {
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
    ],
  },
}

export function target(guide, position, presets) {
  const step = guide.steps.findLast((s) => s.index <= position)
  const preset = presets.get(step.id)
  const station = guide.path?.steps[position] ?? step.plane
  const { windowMm, displayZoomWindowMm, ...axes } = station || {}
  return {
    step,
    preset,
    pose: { ...preset.pose, ...axes },
    windowMm: windowMm ?? displayZoomWindowMm ?? preset.displayZoomWindowMm ?? preset.windowMm,
    console: { ...preset.console, ...guide.path?.console },
  }
}
