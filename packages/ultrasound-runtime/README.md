# Ultrasound player runtime

This package owns the shared browser files for standalone sweeps, composed tours, worked cases, pathology companions and Worked overlays. The raw study assembler and Gallery preparation copy the files directly to the established player routes. The canonical Worked pack restores its verified copies at those same routes. Workbench reads the packed or portable player and uses this package’s Node runners for chapter evidence and scene inventory.

Browser imports resolve in the assembled player. `study.js` loads `scene.js` and `probe-steering.js` on demand. The case viewers load each family’s `playable.js` and `playable-scene.js` through the delivered paths. Worked overlays load the declared acquisition script and its renderer there too. The case-specific scripts, data, cardiac and carotid standalone applications, and AAA tour payloads live with their acquisition owners. The [Ultrasound Anatomy lesson](../../lessons/ultrasound-anatomy/README.md#worked-visits) owns the maintained visit declarations and their per-visit scripts.

Run `npm --prefix packages/ultrasound-runtime test` from the repository root with Node 24. The suite tests the mesh slicer and B-mode renderer without hydrated media. The [Gallery browser gates](../../sites/anatomy-gallery/README.md#recipes-and-checks) and [Workbench checks](../../sites/workbench/README.md#build-and-serve) exercise the delivered player and its dynamic dependencies.

## Frozen geometry-stage witnesses

The [experiment](../../experiments/ultrasound-sweep/) retains four files at paths consumed by digest-pinned recipes. `build_study.py` copies the original `index.html`, `study.css` and `study.js` into its intermediate directory. `prepare_scenes.py` copies the original `scene.js`. The exact areola and fetal-detail recipes also verify that original scene file’s hash. Keep these witnesses at their `99df08d8` bytes. Current assembly takes the serving copies from this package and replaces the intermediate files.

## Canonical exterior binding

The local [RGC-007 pilot](../../records/work-items/items/RGC-007-canonical-body-exteriors-and-posture-transforms.md#local-pilot) uses one atlas-native HRA skin and five native breast shells. The per-slot binding identifies the canonical mesh and the exact mesh consumed by the saved scan. Identity placement loads the native export directly. An optional row-major 3 × 4 affine places native vertices into the scan's RAS coordinates. An optional EXT1 field selects vertices, adds displacements in that frame, and supplies the scan's triangle order. A saved scene unit is 1.5 mm on all three routes.

[The decoder](exterior-binding.js) accepts the canonical bytes, field and declared output dimensions. EXT1 is gzip-compressed, little-endian and has the following layout.

| Element | Contents |
| --- | --- |
| Header | Four ASCII bytes `EXT1`, then three uint32 counts for native vertices, output vertices and output triangles |
| Correspondence | One native vertex index per output vertex, delta-coded modulo 2³² starting at zero |
| Displacement | Three float64 arrays in x, y, z order, each with one additive offset per output vertex |
| Connectivity | Three uint32 indices per output triangle, delta-coded across the stream modulo 2³² starting at zero |

The browser verifies the SHA-256 of both inputs. [The pilot entry point](exterior-scene.js) resolves the field once on scene load and passes the resulting mesh through the ordinary renderer's output digest check. Pressure, picking, normals and locator rendering then share the reviewed geometry. The binary decoder works independently of a sweep ID. A Worked consumer adopting a binding must verify the decoded bytes against its own part pin before slicing. Current Worked visits retain their exact issued inputs.
