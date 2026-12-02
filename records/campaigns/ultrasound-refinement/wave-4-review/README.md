# Wave 4 independent follow-up

The two dedicated thyroid views open on a smooth right mid-lobe nodule. The superior survey shows the gland above it, and the longitudinal survey places it in the whole right lobe. The irregular nodule and punctate foci remain a selectable comparison. The [final mesh and section measurements](../../../../experiments/ultrasound-sweep/development/asset-reviews/thyroid-nodule-wave-4a/measurements.json) bind the 8 × 11 × 14 mm teaching shape. The 2,208-face export saves 57% of the packed bytes of the initial smooth trial.

Three independent agent reviewers assessed the visible surfaces and measured alternatives for nine packages. The original local deliveries had 67 scoped reviews. This follow-up has 80 exact export–chapter tasks across 29 pathology companions. Twelve meet all four workbench anchors. Specialist clinical sign-off remains open.

| Package | Current tasks | Four top scores | What the review supports |
| --- | ---: | ---: | --- |
| [Gallbladder](../../../../experiments/ultrasound-sweep/development/asset-reviews/gallbladder-wave-4a/reviews.json) | 11 | 3 | Trace the windowed wall rim against its donor and distinguish the calculus seats. |
| [Renal and bladder](../../../../experiments/ultrasound-sweep/development/asset-reviews/renal-obstruction-wave-4a/reviews.json) | 11 | 0 | Trace renal branches, recognize persistent dilation on recheck and compare bladder states. Acquired postvoid reference evidence is open. |
| [Hepatic junction](../../../../experiments/ultrasound-sweep/development/asset-reviews/hepatic-veins-wave-4a/reviews.json) | 3 | 0 | Distinguish the CT caval exterior from the authored vein entries. |
| [AAA](../../../../experiments/ultrasound-sweep/development/asset-reviews/aaa-thrombus-wave-4a/reviews.json) | 6 | 0 | Separate the posterior crescent from the channel. Halving the faces moved the thin thrombus tip by over six display pixels. |
| [Carotid](../../../../experiments/ultrasound-sweep/development/asset-reviews/carotid-bifurcation-wave-4a/reviews.json) | 7 | 3 | Identify the bifurcation exterior in three worked views. Plaque detail has separate task scores. |
| [Thyroid](../../../../experiments/ultrasound-sweep/development/asset-reviews/thyroid-nodule-wave-4a/reviews.json) | 11 | 2 | The two dedicated views of the smooth nodule match the worked feature set and section dimensions. |
| [AV leaflets](../../../../experiments/ultrasound-sweep/development/asset-reviews/atrioventricular-leaflets-wave-4b/reviews.json) | 20 | 4 | Trace the open annular paths from the superior views. The worked acquisition supplies motion and flow. |
| [Right tubal ectopic](../../../../experiments/ultrasound-sweep/development/asset-reviews/ectopic-pregnancy-wave-4b/reviews.json) | 8 | 0 | The launch shows the separate ovary and the tube’s ampullary endpoint. The isolation state exposes both nested sacs. |
| [Nuchal translucency](../../../../experiments/ultrasound-sweep/development/asset-reviews/nuchal-translucency-wave-4b/reviews.json) | 3 | 0 | Identify the fluid pocket and separate amnion. A lighter fetal profile fell below the pocket-to-skin clearance requirement. |

## Chapter coverage

The assembled inventory has **59 distinct governed chapters among 410**. The seven additional companions below contribute six new chapter identities. The prior CT exemplar and its review binding remain available on the survey IVC chapter.

| Visit | Added worked companion |
| --- | --- |
| Biliary stone | Short-axis and neck, with the supine calculus |
| Renal obstruction | Right hydronephrosis in short-axis and the prevoid bladder in sagittal profile |
| Abdominal survey and limited-pancreas visit | IVC long-axis, with CT context and selectable authored confluence in both visits |
| Thyroid nodule | Superior gland above the nodule and longitudinal right-lobe context |

The [Library admission](../../../../sites/anatomy-gallery/library-admission.json) adds 33 native exports in 11 revisions across the nine packages. The earlier standalone selection contributes 41 exports and 19 owners. The [worked pack](../../../../experiments/ultrasound-sweep/gallery-worked/README.md) binds the packed files, scene states, chapter identities and two archives. Restricted comparisons remain citation-only and the separate cardiac reference player has its own delivery scope. The [asset map](../../../../docs/ultrasound/asset-map.md#held-and-deferred-3d-tasks) records the remaining gaps.

## Replaying the lighter-mesh measurements

Run this replay from the root of the [pinned historical checkout](../historical-script-replay.md).

From the repository root, run the `lighter_trial.py` with the package-pinned build, then use Python with NumPy, Pillow and SciPy for the `compare_trials.py`. Use fresh output directories.

```sh
review=records/campaigns/ultrasound-refinement/wave-4-review
scratch=.artifacts/us-wave4-review/replay
blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
  --python "$review/lighter_trial.py" -- "$scratch/trials"
python "$review/compare_trials.py" "$scratch/trials" "$scratch/comparisons"
```

The trial halves each source’s face count using Blender’s collapse modifier. Each comparison uses the same part, overall framing, focus and orthographic preset as the worked companion, with a 1,200 × 360 CSS-pixel canvas and 2× raster sampling. The report gives the maximum bidirectional contour distance, its screen coordinate, projected area change and both packed identities. Orange marks original-only area, blue marks trial-only area. These projections measure outline cost. The package reviews separately identify tissue thickness, joins, contacts and clearances affected by reduction.

The local scratch bundle in `.artifacts/us-wave4-review/` retains the verified Gallery in `final-gallery/`, the assembled study in `final-study/`, and the trial report and overlays in `all-comparisons/`. The checked-in worked package owns the frozen archives. Keep the package-owned witnesses and assessment measurements for the current teaching tasks. Reassess the remaining scratch by 2026-12-29.

## Local verification

The [delivery record](delivery.json) pins the tested change from `aac37e37` to `a17b74d0`, the portable pack and the lighter-trial report. The offline Gallery opened all nine packages, verified each exact download, decoded the review figures and resolved the worked chapter links. Chrome also read all 80 current score rows in the study workbench. Two clean assemblies froze the same catalog, receipt and archive bytes. The prior 28 sweep hashes and the mesh identities of all 53 previously governed chapters matched the Wave 4B build.

The hydrated offline gate, AssetKit tests, register check, recipe replay, altered-byte rejection and staged-file hooks passed locally. The evidence covers desktop teaching orientation. Specialist review, hosted CI and publication remain open. The concurrent storage-policy commit `aac37e37` names both playback ZIP collections in AG-GAL-033. This delivery re-freezes the existing worked pack locally. Its R2 migration and branch reconciliation remain separate work.
