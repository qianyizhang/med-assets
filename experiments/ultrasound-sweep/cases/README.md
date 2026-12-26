# Worked ultrasound cases

[Browse tours](http://127.0.0.1:8874/tours/index.html) or [open the casebook](http://127.0.0.1:8874/cases/index.html) from the local ultrasound study. Select an exam family and a referral. The player follows a single modeled visit through its ordered chapters. Play the whole exam, select a chapter, scrub with the exam position slider or select a measurement or observation to restore its evidence frame. **Tissue overlay** labels the sampled tissue in the B-mode frame. **Orbit** rotates the modeled anatomy, probe and field together while preserving the scan. The casebook collects the corresponding labeled plates and source images. Use **Views in this case** to jump to a particular acquisition and **Acquired comparisons** to inspect independently sourced clinical images. A limited visit shows what the repeat attempt resolved and what the report must leave open.

| Package | Material |
| --- | --- |
| [Vascular](vascular/README.md) | Negative, positive and indeterminate AAA screens, diagnostic aneurysm characterization, and bilateral carotid duplex with focal stenosis and limited visualization. |
| [Abdominal and superficial organs](organs/README.md) | Abdominal survey, biliary and urinary tract exams, thyroid and nodules, bilateral breast screening, and targeted retroareolar and axillary findings. |
| [Pregnancy](pregnancy/README.md) | Early location and dating, the 11–14-week scan, mid-trimester anatomy and third-trimester interval growth. Each stage has its own independent cases. |
| [Adult echo](echo/build.mjs) | A normal baseline, a high-gradient aortic stenosis case with two CW Doppler windows, and an incomplete jet envelope. The LV volumes and RV area change use the same chamber contours as the interactive echo study. Velocities are prescribed. The mean gradient integrates the squared velocity across ejection. |

The [ten surveyed scenarios](../../../docs/gallery/use-cases/ultrasound-anatomy.md#exam-coverage-survey) have local playable visits with accompanying illustrated records. The four pregnancy stages reuse the underlying anatomy volumes. The adult heart uses the same beating geometry and registered windows as the standalone echo study. The abdominal, superficial-organ and vascular packages document their case-specific models. Case Doppler signals are illustrative. Sonographer review of clinical coverage, anatomy and fidelity is pending.

## Replay and review

The four families supply 32 cases across ten scenarios for future Exams work. The [case reader](../../../src/assetkit/ultrasound/cases.py) validates each presentation, source and comparison. The [chapter reader](../../../packages/ultrasound-runtime/tours/case-evidence.mjs) uses the family simulation modules. Preserve the corresponding [visit declarations](../../../lessons/ultrasound-anatomy/visits/), held chapters, acquired comparison rights and [teaching evidence](../development/asset-reviews/).

From the repository root with Node 24, run the headless simulation checks. Hydrate LFS for the second command, which replays the illustrated cases and exercises malformed inputs.

```sh
uv run python -m unittest discover -s tests -p test_worked_simulation.py
uv run python experiments/ultrasound-sweep/cases/verify_cases.py
```

The [frozen Workbench](../../../sites/workbench/README.md#build-and-serve) owns playback. Its original asset review frames and registered playback frames can differ for the same chapter. Use the saved route and frame together. For a restored snapshot, set `WORKED` to its absolute `portable/ultrasound-player/worked` directory. These checks read the archived meshes, viewer dependencies and scan poses without running the old UI.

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

The companion SVGs can be reproduced from their family recipes.
