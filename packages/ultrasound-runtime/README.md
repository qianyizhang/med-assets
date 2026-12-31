# Ultrasound player runtime

[Regional](regional/) owns study loading, station selection, pose, assets and drawing for [Guides and Scanner](../../sites/workbench/README.md). The [study selection](regional/guided-studies.json) pins the renderer in [volumetric](volumetric/). Preserve the distinction between renderer identity and the two viewer interfaces.

## Historical packed runtime

The [archived player](../../sites/workbench/README.md#development) supplies its own UI. Use [Worked cases](../../experiments/ultrasound-sweep/cases/README.md#replay-and-review) for the chapter records, measurement algorithms and acquisition checks. The case scene adapters still use the assembled layout for Three.js, scene loading, transducer geometry and the registered cardiac torso. Preserve [the chapter reader](tours/case-evidence.mjs), [pose definitions](anatomy-poses.json), and mesh slicing for their current consumers.

Run `npm --prefix packages/ultrasound-runtime test` from the repository root with Node 24. The suite checks sections, masks and calipers without hydrated media. The [legacy mesh B-mode renderer](https://github.com/qianyizhang/med-assets/blob/eed6ba363f311c3c174aa8b9a89660e1f0bfe80c/packages/ultrasound-runtime/mesh-bmode.js) retired with the packed player. Regional studies use the volumetric renderer. The [Gallery browser gates](../../sites/anatomy-gallery/README.md#recipes-and-checks) verify Library delivery and retired routes.

## Frozen geometry-stage witnesses

The [experiment](../../experiments/ultrasound-sweep/) retains four files at paths consumed by digest-pinned recipes. `build_study.py` copies the original `index.html`, `study.css` and `study.js` into its intermediate directory. `prepare_scenes.py` copies the original `scene.js`. The exact areola and fetal-detail recipes also verify that original scene file’s hash. Keep these witnesses at their `99df08d8` bytes. The historical assembler replaced the intermediate files when packing the player.
