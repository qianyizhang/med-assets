# Ultrasound player runtime

[Regional](regional/) owns study loading, station selection, pose, assets and drawing for [Guides and Scanner](../../sites/workbench/README.md). The [candidate selection](regional/guided-studies.json) pins the renderer in [volumetric](volumetric/). Preserve the distinction between renderer identity and the two viewer interfaces.

## Historical packed runtime

The remaining package files provide shared browser code for standalone sweeps, composed tours, worked cases, pathology companions and Worked overlays. The historical study assembler and Gallery preparation copied the files directly to the established player routes. The canonical Worked pack restores its verified copies at those same routes. Workbench reads the packed or portable player and uses this package’s Node runners for chapter evidence and scene inventory.

Browser imports resolve in the assembled player. `study.js` loads `scene.js` and `probe-steering.js` on demand. The case viewers load each family’s `playable.js` and `playable-scene.js` through the delivered paths. Worked overlays load the declared acquisition script and its renderer there too. The case-specific scripts, data, cardiac and carotid standalone applications, and AAA tour payloads live with their acquisition owners. The [Ultrasound Anatomy lesson](../../lessons/ultrasound-anatomy/README.md#worked-visits) owns the maintained visit declarations and their per-visit scripts.

Run `npm --prefix packages/ultrasound-runtime test` from the repository root with Node 24. The suite tests the mesh slicer and B-mode renderer without hydrated media. The [Workbench checks](../../sites/workbench/README.md#build-and-serve) cover frozen playback. The [Gallery browser gates](../../sites/anatomy-gallery/README.md#recipes-and-checks) verify Library delivery and retired routes.

## Frozen geometry-stage witnesses

The [experiment](../../experiments/ultrasound-sweep/) retains four files at paths consumed by digest-pinned recipes. `build_study.py` copies the original `index.html`, `study.css` and `study.js` into its intermediate directory. `prepare_scenes.py` copies the original `scene.js`. The exact areola and fetal-detail recipes also verify that original scene file’s hash. Keep these witnesses at their `99df08d8` bytes. Current assembly takes the serving copies from this package and replaces the intermediate files.
