# Ultrasound player runtime

[Regional](regional/) owns study loading, station selection, pose, assets and drawing for [Guides and Scanner](../../sites/workbench/README.md). The [candidate selection](regional/guided-studies.json) pins the renderer in [volumetric](volumetric/). Preserve the distinction between renderer identity and the two viewer interfaces.

## Historical packed runtime

The [archived player](../../sites/workbench/README.md#development) supplies its own UI. Use [Worked cases](../../experiments/ultrasound-sweep/cases/README.md#replay-and-review) for the chapter records, measurement algorithms and acquisition checks. The case scene adapters still use the assembled layout for Three.js, scene loading, transducer geometry and the registered cardiac torso. Preserve [the chapter reader](tours/case-evidence.mjs), [pose definitions](anatomy-poses.json), mesh slicing and B-mode generation with their consumers.

Run `npm --prefix packages/ultrasound-runtime test` from the repository root with Node 24. The suite tests the mesh slicer and B-mode renderer without hydrated media. The [Workbench checks](../../sites/workbench/README.md#build-and-serve) cover frozen playback. The [Gallery browser gates](../../sites/anatomy-gallery/README.md#recipes-and-checks) verify Library delivery and retired routes.

## Frozen geometry-stage witnesses

The [experiment](../../experiments/ultrasound-sweep/) retains four files at paths consumed by digest-pinned recipes. `build_study.py` copies the original `index.html`, `study.css` and `study.js` into its intermediate directory. `prepare_scenes.py` copies the original `scene.js`. The exact areola and fetal-detail recipes also verify that original scene file’s hash. Keep these witnesses at their `99df08d8` bytes. The historical assembler replaced the intermediate files when packing the player.
