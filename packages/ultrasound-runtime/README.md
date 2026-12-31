# Ultrasound player runtime

[Regional](regional/) owns study loading, station selection, pose, assets and drawing for [Guides and Scanner](../../sites/workbench/README.md). The [study selection](regional/guided-studies.json) pins the renderer in [volumetric](volumetric/). Preserve the distinction between renderer identity and the two viewer interfaces.

## Historical packed runtime

The [archived player](../../sites/workbench/README.md#development) supplies its own UI. Use [Worked cases](../../experiments/ultrasound-sweep/cases/README.md#replay-and-review) for the chapter records, measurement algorithms and acquisition checks. Use the [original scene checks](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/experiments/ultrasound-sweep/cases/README.md#replay-and-review) with that checkout and its packed study to inspect the historical 3D surfaces. Preserve [the chapter reader](tours/case-evidence.mjs), [pose definitions](anatomy-poses.json), and mesh slicing for their current consumers.

Run `npm --prefix packages/ultrasound-runtime test` from the repository root with Node 24. The suite checks sections, masks and calipers without hydrated media. The [legacy mesh B-mode renderer](https://github.com/qianyizhang/med-assets/blob/eed6ba363f311c3c174aa8b9a89660e1f0bfe80c/packages/ultrasound-runtime/mesh-bmode.js) retired with the packed player. Regional studies use the volumetric renderer. The [Gallery browser gates](../../sites/anatomy-gallery/README.md#recipes-and-checks) verify Library delivery and retired routes.

## Geometry staging

The [sweep recipes](../../experiments/ultrasound-sweep/) produce geometry and acquisition data only. The [earlier checkout](https://github.com/qianyizhang/med-assets/tree/eed6ba363f311c3c174aa8b9a89660e1f0bfe80c/experiments/ultrasound-sweep) also staged an intermediate HTML viewer and Three.js files. Use it for historical player receipts. The current regional and volumetric modules own rendering.
