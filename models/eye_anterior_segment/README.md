# Right anterior-segment layer study

**Static anterior-order study; seven source components retained for diagnosis. Not a complete eye or replacement for the failed whole-eye draft.**

- Source: HRA Eye Male Right v1.3, CC BY 4.0; native source frame.
- The [three-structure study](exports/eye-order-r01/README.md) stays in Git LFS. Recover the [seven-structure diagnostic export](https://med-assets-model-survey.landy123007.chatgpt.site/assets/457b08b1edab5fc39db3b49e09635091721847e06262b7cb937fd006223c6750/anterior_segment.glb) from Gallery and the original source from the [HRA archive](../../sources/datasets/hra/README.md).
- POSITION/index/UV bytes and transforms retained. Materials are illustrative; only lens/cornea normals receive a guarded change. Corneal rim faceting remains.
- 16 source meshes excluded. The pinned GLB has no **separately named** optic-nerve, extraocular-muscle, or long-posterior-ciliary-artery mesh; it does name an optic disc and ciliary muscle. Provider prose describes broader changes, and that mismatch remains unresolved. See the [source-coverage screen](../../reviews/eye_anterior_segment/2026-10-27-source-coverage-r01/README.md). Zonule insertion, optics, motion and anatomy completeness are not validated.
- The [bounded teaching decision](../../reviews/eye_anterior_segment/2026-10-28-teaching-scope-r02/README.md) permits only broad cornea–pupil–lens order. Use its three-structure view, which omits the four ciliary/zonular nodes. Source-named zonular/ciliary geometry is rejected for teaching attachment anatomy and retained only for diagnosis. Do not label the pale-blue lens seen through the pupil opening as a pupil surface.
- Visual scope is layer readability; broad order is reference-screened. Exact shape, thickness, attachment, optical/clinical behavior and runtime remain unverified. No automatic canonical promotion.

## Reproduce

From the repository root, rebuild the teaching study from the exact diagnostic export. Use a fresh output directory.

```sh
control=$(uv run python transport/tools/fetch_asset.py --recovery models/eye_anterior_segment/exports/hra-v1.3-r01/anterior_segment.glb)
uv run python models/eye_anterior_segment/recipes/teaching/build.py --source "$control" --output .artifacts/eye-order
```

To repeat the original four variants, restore the HRA input first.

```sh
uv run python transport/tools/restore_collection.py hra-replay-sources
uv run python models/eye_anterior_segment/recipes/replay.py --output /tmp/eye-study-replay
```

The fresh output directory contains all four exact deterministic variants and preservation checks. Optional `--render` requires Blender 4.3.2 on PATH and produces offline Cycles views; render PNG hashes can vary by runtime and are not automatically visual passes. Hidden-layer views are inspection aids, not physical cutaways. The zonule isolation is diagnostic only.

The 3 WebP review images are lossy display derivatives; original PNG hashes and the 3 distinct comparison-artifact hashes are recorded. Native PNGs, broader diagnostic history and old BP3D failure evidence are deferred, not silently claimed as uploaded. Historical review paths describe the original package, not this smaller repository layout.
