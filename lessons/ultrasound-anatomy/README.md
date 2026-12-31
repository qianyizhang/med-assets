# Ultrasound Anatomy · Abdomen

The fixed gallbladder exercise and packed tours below are historical. For current teaching work use the [regional selection and review method](../../docs/ultrasound/README.md). The original exercise asked the learner to find the gallbladder along the liver edge.

## Pose and source

[abdomen-gallbladder.json](abdomen-gallbladder.json) defines the fixed pose, frame, projection and exercise markers. The recipe reads the pinned s1233 liver and gallbladder segmentation files and shared 1.5 mm RAS grid from the [Workshop input record](../../assemblies/workshop-s1233/inputs.json). The authored contact sits near the anterior body boundary at RAS (72, 298.9, 333.7) mm. The ray center points posteriorly in axial slice 195. The 68° field displays 125 mm of radial depth, with patient right at image left. The contact is an illustration choice within the case frame.

The separately authored [anterior body locator](../../body/2d-v4/whole-body-anatomy-v4-spatial/README.md) has an approximate right upper abdominal probe marker. That atlas has its own schematic frame. The asset review keeps the [Body Systems assembly](../body-systems/README.md) and the [gallbladder model study](../../reviews/teaching-assessments/target-risk/README.md) as contextual evidence, with links to their exact media. The model's authored duct and cutaway anatomy remain separate from the sampled mask.

The two views sample the same label boundaries. The grayscale uses illustrative brightness, boundary highlights and texture. Only liver and gallbladder use sampled tissue labels. The near field and other tissues are graphic approximations. Use this view for the named landmark exercise. Independent ultrasound reference review is still needed for scanner appearance, the walls, and the modeled probe placement.

## Replay and identity

Use Python 3.12, NumPy 2.3.5 and Pillow 12.2.0 with libwebp 1.6.0. The masks are the exact public TotalSegmentator v2.0.1 files in s1233's segmentations directory. Credit Jakob Wasserthal, TotalSegmentator contributors and University Hospital Basel. Preserve the [Workshop terms](../../body/anatomy-workshop-r1/docs/licenses/NOTICE.md) for the derivative.

```sh
uv run --no-project --python 3.12 --with numpy==2.3.5 --with Pillow==12.2.0 \
  python lessons/ultrasound-anatomy/render_abdomen.py --masks "$S1233_MASK_DIR" \
  --output .artifacts/ultrasound-abdomen-replay
```

The renderer verifies both compressed inputs, their grid, the pose's slice position, and the markers' label occupancy before writing. Compare the size and SHA-256 of `gallbladder-grayscale.webp` and `gallbladder-section.webp` against the [last delivery index containing both files](https://github.com/qianyizhang/med-assets/blob/9956c63275b2208006e4039cf2f4f6c3cb27bd29/sites/anatomy-gallery/app/src/content/assets/local-delivery.json). Gallery has retired the exercise.

## Worked visits

Use the [Exams case table](../../experiments/ultrasound-sweep/cases/README.md) to select a scenario and locate its simulation.

The [visit folders](visits/) preserve 32 frozen declarations with exact meshes, saved chapters and acquisition settings. For the 29 original browser adapters, carotid ratio helper and two echo helpers, use the [historical visit tree](https://github.com/qianyizhang/med-assets/tree/eed6ba363f311c3c174aa8b9a89660e1f0bfe80c/lessons/ultrasound-anatomy/visits). Their imports depend on the assembled player. The three AAA declarations pin their shared adapters in the [pretrial source tree](https://github.com/qianyizhang/med-assets/tree/1a081e6c8bf46d869ad2780a2997f549f134c354/experiments/ultrasound-sweep/worked_slicer/pretrial_visits). The [shared carotid ratio helper](https://github.com/qianyizhang/med-assets/blob/eed6ba363f311c3c174aa8b9a89660e1f0bfe80c/lessons/ultrasound-anatomy/visits/shared/carotid-ratios.js) keeps the issued name `wave5c-carotid-ratios.js` in the player.

The AAA and carotid pilots tested limited signal and measurement exceptions. Their illustrative flow and beam geometry remain historical evidence. Read the declarations' original paths at `1a081e6c` to check their SHA-256 pins. The standalone player and the pilot copies have retired. The two maintained first-trimester rebuilds use [shared ellipsoid placement](../../experiments/ultrasound-sweep/first_trimester_placement.py).

Use [Development](../../sites/workbench/README.md#historical-playback) to reopen a saved chapter. [Pack assembly](../../experiments/ultrasound-sweep/gallery-worked/README.md#rebuild-the-canonical-local-packs) requires the historical checkout. The authoring recipes in the visit notes use the original paths from the Wave 5 compact landing at `23465228` and the exact bundles named in those notes. Run those recipes from that checkout when a visit does not name a more specific revision. The [opt-in replay instructions](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/experiments/ultrasound-sweep/worked_slicer/README.md) also describe the original overlay.

The sealed declarations and the frozen Workbench inventory scope preserve the evidence paths recorded at approval. The current evidence is available in the lesson.

- [Abdomen survey inventory evidence](visits/abdomen-survey/README.md) for the original `worked_slicer/visits/abdomen-survey/README.md` scope entry
- [Renal obstruction hold](visits/abdomen-renal-obstruction/README.md)
- [Axillary node hold](visits/breast-axillary-node/README.md)
- [Thyroid nodule strap muscle exception](visits/thyroid-nodule/README.md#strap-muscle-exception)
