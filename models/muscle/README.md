# Muscle teaching editions

The Body Systems survey uses the [original source-frame export](exports/z-anatomy-r02/README.md) to render its whole-body plate. Gallery selects the [compact teaching edition](exports/teaching-economy-r02/README.md). Both identities and their distinct uses are in the [package record](asset.record.json).

The transport hold in the source-frame README describes its original migration. For current recovery use the [verified Gallery fetch](exports/teaching-economy-r02/README.md#rebuild). The [survey jobs](../../lessons/body-systems/jobs.json) retain the original render input.

## Shared regional parts

Coordinate changes through the [pinned Z-Anatomy member](../../sources/datasets/muscle-bounded/external-source-map.json). The [maintenance plan](../../reviews/asset-similarity/README.md) binds the named parts and independent teaching selections. Retain the original GLBs for replay and recovery.

| Group | Source parts | Oriented triangles | Preserve in the regional study |
| --- | ---: | ---: | --- |
| [`jaw-muscles`](../salivary_glands/exports/z-native-shared-r01/README.md) | 6 | 12,544 | The mandible, gland and duct selection. Repeat the [crossing check](../salivary_glands/recipes/native-region/verify_crossing.py) after changes to mylohyoid. |
| [`cuff-muscles`](../joints/recipes/z-right-arm/README.md) | 4 | 9,072 | The right humerus, scapula, contrasting finishes and teaching views. |
| [`calf-muscles`](../joints/recipes/z-right-leg/README.md) | 4 | 22,519 | Four bones and the conditional heel seam. Keep the first winding of two opposed duplicate faces. |
| [`eye-muscles`](../eye_exterior/README.md) | 14 | 17,924 | Two unilateral scenes, globe surfaces, optic segments and the mirrored left transforms. Each side has six muscles and one trochlea. |

The first three pairs pass the general partial overlap test. The eye pair qualifies for [shared source](../../src/assetkit/GLOSSARY.md#similarity) maintenance. The default right scene stores local positions and transforms. The atlas bakes those positions into world coordinates. Their fitted separation reaches 1.89 millionths of span, above the strict limit of one millionth. The native check compares each part with the Blender source in its original frame. It covers both eye scenes.

With Blender 4.3.2 and the [recovered full atlas](exports/teaching-economy-r02/README.md#rebuild), run from the repository root.

```sh
blender -b --factory-startup --disable-autoexec --threads 4 --python-exit-code 1 \
  -P models/muscle/recipes/check_shared.py -- --source /path/to/Startup.blend
uv run python tools/rebuild_shared_parts.py
uv run python tools/rebuild_shared_parts.py --group eye-muscles \
  --edited /path/to/edited-full-muscle-atlas.glb --output .artifacts/eye-position-review
```

The [native check](recipes/check_shared.py) compares all 28 evaluated parts to the compact atlas exactly, including face order and winding, and checks 14 eye source hashes. For position proposals, the projection tool requires a one-to-one mapping of ordered corners and native placement within `1e-7` scene units. It transfers displacements into each local frame. Review normals, materials, saved views and registration again before adopting any candidate.

### Eye replay boundary

On 2026-12-27 the issued [eye package](../../reviews/eye_exterior/2026-10-30-z-native-courses-r01/README.md) passed its payload check. Both Blender builds reproduced the 14 shared parts’ source positions. The complete [eye recipe](../eye_exterior/recipes/build_blender.py) stops at `Cornea.l` on Apple Silicon Blender 4.3.2. Independent evaluation found four different world hashes across the corneas and sclerae. Intel Blender 4.3.2 under Rosetta reproduced all 20 position and index streams and the entire GLB JSON with one and four threads. Its output differs from the issued file in 72 normal vectors, with maximum vector distance under `1.34e-7`. Keep the issued GLB, original source hashes and the strict replay guard. These checks grant no new teaching acceptance.
