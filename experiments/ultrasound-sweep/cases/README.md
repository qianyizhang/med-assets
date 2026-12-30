# Worked ultrasound cases for Exams

Start with the learner question. Open the family file and search for a case ID.
Each of the **32 modeled cases** gives the indication, ordered views, observations,
measurements where applicable, impression, limitations and sources. The cases
are teaching prototypes. Clinical coverage and fidelity still await review.

| Scenario and family file | Normal or negative | Finding | Limited or indeterminate |
| --- | --- | --- | --- |
| [Aortic screening](vascular/cases.json) | `aaa-negative` | `aaa-positive` · sac and thrombus | `aaa-indeterminate` |
| [Bilateral carotid](vascular/cases.json) | `carotid-normal` | `carotid-plaque` · right internal carotid | `carotid-limited` |
| [Abdomen](organs/cases.json) | `abdomen-survey` | `abdomen-biliary-stone`, `abdomen-renal-obstruction` | `abdomen-limited-pancreas` |
| [Thyroid](organs/cases.json) | `thyroid-normal` | `thyroid-nodule` | `thyroid-limited` · inferior pole hidden |
| [Breast and axilla](organs/cases.json) | `breast-supplemental-screening` | `breast-retroareolar-cyst`, `breast-axillary-node` | `breast-limited` |
| [Adult echo](echo/cases.json) | `echo-normal` | `echo-aortic-stenosis` · two Doppler windows | `echo-limited` · incomplete envelope |
| [Early pregnancy](pregnancy/cases.json) | `pregnancy-early-normal` | `pregnancy-early-abnormal` · ectopic | `pregnancy-early-limited` · unknown location |
| [First trimester](pregnancy/cases.json) | `pregnancy-first-normal` | `pregnancy-first-abnormal` · increased nuchal translucency | `pregnancy-first-limited` · measurement unobtainable |
| [Mid trimester](pregnancy/cases.json) | `pregnancy-mid-normal` | `pregnancy-mid-abnormal` · wall defect | `pregnancy-mid-limited` · incomplete outflow views |
| [Late pregnancy](pregnancy/cases.json) | `pregnancy-late-normal` | `pregnancy-late-abnormal` · growth and flow | `pregnancy-late-limited` · growth and fluid |

## Follow one case

For `echo-limited`, compare the incomplete envelope with the two windows in
`echo-aortic-stenosis`. Follow the [chapters](echo/playable.js) to the
[measurement functions](../cardiac/measure/calculations.js). The authored
spectra and modeled measurements belong to their own cases. An
[acquired comparison](acquired/README.md) has its own subject, scale and rights.

Use the [chapter reader](../../../packages/ultrasound-runtime/tours/case-evidence.mjs)
to pair each observation with its saved frame. Look up the same ID in
[visits](../../../lessons/ultrasound-anatomy/visits/) for geometry, poses and
exceptions. Of 410 chapters, 388 have registered acquisitions. The other 22
retain their reasons under `heldChapters` and must stay out of registered
tasks. A limited case and a held chapter are different. For example,
[the baseline echo](../../../lessons/ultrasound-anatomy/visits/echo-normal/visit.json)
has ten held chapters.

## Replay and review

The four `cases.json` files are the source of truth. Edit their indications,
ordered observations, measurements and limits directly. The historical
`image` strings are stable view IDs. Chapters use them as `viewImage` and
acquired comparisons use their basenames as `afterView`. Preserve them when
editing text. Only an explicit `illustration.file` points to a case cutaway.

From the repository root with Node 24 and Python 3.12, run

```sh
uv run python -m unittest discover -s tests -p test_worked_simulation.py
```

This checks all 163 views against the visits, exercises the simulations and
tissue overlays, and checks the two cutaways and 12 acquired comparisons
against their recorded identities. Offline checkouts use LFS pointers.
Run `uv run python tools/verify.py payload-integrity` for hydrated bytes.

The [original drawings and generators](https://github.com/qianyizhang/med-assets/tree/e1a025ab/experiments/ultrasound-sweep/cases)
are historical evidence. They are independent of the private
[Protocol View targets](../../../docs/ultrasound/protocol-benchmark.md).

The [frozen Workbench](../../../sites/workbench/README.md#historical-playback) owns playback. Its original asset review frames and registered playback frames can differ for the same chapter. Use the saved route and frame together. For a restored snapshot, set `WORKED` to its absolute `portable/ultrasound-player/worked` directory. These checks read the archived meshes, viewer dependencies and scan poses without running the old UI.

```sh
cases=experiments/ultrasound-sweep/cases
node "$cases/verify-geometry.mjs" "$WORKED"
node "$cases/vascular/verify-surfaces.mjs" "$WORKED"
node "$cases/echo/verify-leaflets.mjs" "$WORKED"
```

## Editable anatomy and B-mode assets

The family scene adapters provide case geometry in patient coordinates to the [shared case scene](../../../packages/ultrasound-runtime/case-scene.js). The [3D modeling standard](../../../docs/gallery/use-cases/ultrasound-anatomy.md#3d-modeling-standard-for-sweeps-and-tours) defines the relationship to standalone sweeps and the checks at a saved finding.

| Family | Geometry, acquisition and inspection |
| --- | --- |
| Aorta and carotids | [Vessel centerlines, walls, lumens, thrombus and plaque](vascular/playable-model.js) · [probe paths, tissue sampling and spectra](vascular/playable.js) |
| Abdomen, thyroid and breast | [Abdominal anatomy](organs/playable-abdomen.js) · [neck and breast anatomy](organs/playable-neck-breast.js) · [physical planes and caliper intersections](organs/playable-geometry.js) · [B-mode and overlay](organs/playable-render.js) |
| Pregnancy | [Stage volume recipe](pregnancy/build_playable.py) · [case-specific anatomy](pregnancy/playable-model.js) · [acquisition planes and measurements](pregnancy/playable-chapters.js) · [B-mode, labels and time traces](pregnancy/playable.js) |
| Adult echo | [Beating heart geometry](../cardiac/heart-geometry.js) · [cardiac section intersections](../cardiac/heart-slice.js) · [B-mode renderer](../cardiac/heart-echo.js) · [case-specific valve, calipers, spectra and 3D view](echo/playable.js) |
