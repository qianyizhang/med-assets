// Only the exact exports inspected at these angles get a guided starting view.
// Directions use the decoded scene axes. Similarity uses its own shared camera.
const guides = new Map([
  [
    'anatomy:s1233:spleen@r01:spleen',
    {
      sha256: '76e01c95fe395952d2bfae3333fb9d228b75ff2016e736a5ebe67bd1a02b5a03',
      title: 'Scan orientation · s1233',
      note: 'Use the medial indentation to orient the frame 12 sweep. The stepped edges at the poles come from the segmented surface. For an isolated exterior study, use the HRA model from a separate specimen.',
      views: [
        ['Medial', [-1.4, 0.75, -4]],
        ['Convex face', [1.4, 0.75, 4]],
        ['Pole', [0.3, 4, 1.8]],
      ],
      related: ['Open HRA spleen', 'anatomy:hra:spleen@hra-female-v1-10-r03:exterior'],
    },
  ],
  [
    'anatomy:hra:spleen@hra-female-v1-10-r03:exterior',
    {
      sha256: '4e2637cf6c844aef85ab77c2c1049d4e7647348a13c34d784795b98825f7c8c7',
      title: 'Exterior study · HRA',
      note: 'Find the hilum on the concave face, then turn to the rounded surface. The five regions belong to a different specimen from the s1233 scan.',
      views: [
        ['Hilum', [1.4, 0.75, 4]],
        ['Reverse', [-1.4, 0.75, -4]],
      ],
      related: ['Open s1233 sweep mesh', 'anatomy:s1233:spleen@r01:spleen'],
    },
  ],
  [
    'anatomy:authored:esophageal-wall@authored-cutaway-r01:teaching',
    {
      sha256: 'e4f51a86040ef115776fe06a33443982f7b63243332681e53dadaa77f81c05f5',
      title: 'Four tunics · five parts',
      note: 'Start at the folded lumen. Use Isolate part to follow the layers outward. The two muscle compartments form one tunic. The wedge, folds and thicknesses are illustrative.',
      views: [
        ['Cutaway', [0.3, 4, 1.8]],
        ['End view', [0, 4, 0.01]],
        ['Length', [1.4, 0.75, 4]],
      ],
    },
  ],
  [
    'anatomy:z-anatomy:parathyroids@z-localization-r01:thyroid-context',
    {
      sha256: '7759008c5682ac76e77f39f68f5cd421ea42cfe5252cebe9bd82ecc54dc04345',
      title: 'Posterior locator',
      note: 'Find both upper and lower pairs against the thyroid. Choose Four glands under Isolate part to remove the context. This atlas uses simplified forms and shows one arrangement.',
      views: [
        ['Posterior', [0, 0, -4]],
        ['Oblique', [-1.4, 0.75, -4]],
        ['Side', [4, 0.22, 0]],
      ],
      groups: [
        ['Four glands', [
          'Superior parathyroid gland.r.001', 'Superior parathyroid gland.l.001',
          'Inferior parathyroid gland.r.001', 'Inferior parathyroid gland.l.001',
        ]],
      ],
    },
  ],
  [
    'anatomy:hra:lymph-node@tissue-color-pack-r02:reference',
    {
      sha256: 'd0b8ac731f187c10e1c7f23a15d6f4ec285b7727cc98bf9feed26fb97e5ee692',
      title: 'Capsule and interior',
      note: 'Choose Inside capsule under Isolate part to reveal the internal regions. Compare them with the section plate in Review evidence. The capsule opening and fine medullary relief remain unresolved.',
      views: [
        ['Profile', [0, 0, 4]],
        ['Oblique', [0.3, 4, 1.8]],
        ['Reverse', [-1.4, 0.75, -4]],
      ],
      groups: [
        ['Inside capsule', ['Yao_follicles', 'Yao_medulla_of_lymph_node', 'Yao_paracortex']],
      ],
    },
  ],
  [
    'anatomy:nih3d:nasal-airspace@index-pack-r02:cast',
    {
      sha256: '49a5253df26078a4cb8241788352bc6f142b95ff34266bb699a7f6edceceae50',
      title: 'One airspace cast',
      note: 'Compare the narrow central channels with the broad spaces on either side. The lower cutoff is part of the cast. See Review evidence for the two sections.',
      views: [
        ['Front', [0, 0, 4]],
        ['Oblique', [1.4, 0.75, 4]],
        ['Side', [4, 0.22, 0]],
      ],
    },
  ],
  [
    'anatomy:z-anatomy:penile-components@z-native-components-r04:components',
    {
      sha256: 'c44d35e13be11d2fb35141747d819d4609a45ca0a5527c89e1015618d17cab70',
      title: 'Internal relationships',
      note: 'Use Isolate part to distinguish the three gross components. The glans has source edge defects. The model omits the external envelope and a continuous urethral lumen.',
      views: [
        ['Oblique', [-1.4, 0.75, -4]],
        ['Straight on', [0, 0, -4]],
        ['Side', [4, 0.22, 0]],
      ],
    },
  ],
])

export function guideFor(row) {
  const guide = guides.get(row.key)
  return guide && guide.sha256 === row.sha256 ? guide : null
}
