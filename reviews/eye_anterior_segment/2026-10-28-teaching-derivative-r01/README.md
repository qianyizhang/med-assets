# Three-structure eye order study — local draft derivative

This is the original draft review. The [later teaching target review](../../teaching-assessments/target-risk/README.md) selected the exact derivative for the local broad-order task and retained the seven-part diagnostic export.

This successor to [issue100](https://github.com/qianyizhang/med-assets/issues/100)
and [PR113](https://github.com/qianyizhang/med-assets/pull/113) removes unsupported
ciliary/zonular geometry from an actual export. It retains only cornea, iris and
lens for the already accepted broad anterior order. **Draft; parent visual/scope
review pending.** It is separate from the unchanged diagnostic export and approved
assets. No binary or new LFS pointer is included in this code/text package.

The [accepted claim/reference decisions](../2026-10-28-teaching-scope-r02/README.md)
apply unchanged. The pupil is an opening surrounded by the iris; the opaque blue
disk is the lens behind that opening. The omission must not imply that living eyes
lack support tissues. This is neither a normal atlas nor an attachment lesson.
No corneal shape/thickness, optical, accommodation, surgical or clinical validity
is claimed. Illustrative transparency, opaque lens, double-sided surfaces and
inherited open/faceted boundaries remain limitations. No source defect is repaired
or relabeled to imply anatomical validity.

## Exact derivation and preservation

The [recipe](../../../models/eye_anterior_segment/recipes/teaching/build.py) accepts only the exact existing
[diagnostic export](https://med-assets-model-survey.landy123007.chatgpt.site/assets/457b08b1edab5fc39db3b49e09635091721847e06262b7cb937fd006223c6750/anterior_segment.glb),
SHA-256 `457b08b1edab5fc39db3b49e09635091721847e06262b7cb937fd006223c6750`,
10,054,784 bytes. Its seven nodes are independent scene roots with no nonidentity
ancestor relationship to reconstruct. Copying the three selected nodes preserves
their local/world relationship. Node extras retain source labels as provenance,
not independent anatomical proof.

The derivative deletes the ciliary body, ciliary muscle, ciliary processes and
suspensory ligament nodes, their meshes/materials and unused accessors/buffer data.
The nine referenced accessors retain exact indices, positions and normals; retained
node metadata/transforms and materials compare exactly. Unreferenced historical
normal arrays are removed too. No geometry simplification, new surface, cap,
normal regeneration or material change occurs. Root extras carry draft status,
scope, exact baseline hash and the original provenance extras.

The [build receipt](build-receipt.json) identifies the local output
`eye-order-study.glb`: SHA-256
`f19ee7388a85d9661f8cad7cec7a1033d5406e2fda3ee8e4b98597572d8ba2da`,
2,594,032 bytes, 3 mesh nodes and 44,301 triangles (baseline: 150,793 triangles).
Size/triangle reductions describe this omission; they are not measured viewer
performance improvements. Original diagnostic and raw source bytes stay intact.
The provider-specific metadata/distribution discrepancy remains unresolved.

Source: HRA Eye Male Right v1.3, Kristen Browne and Heidi Schlehlein; Visible Human
Male / National Library of Medicine. [Attribution and CC BY 4.0](../../../models/eye_anterior_segment/ATTRIBUTION.md),
[intact source/provenance](../../../sources/datasets/hra/eye-male-right-v1.3/source.json).
Derivative change: editorial omission and compact repacking only. No endorsement.

## Reproduce locally

Python 3.11+ uses only the standard library for export/integrity. Blender 4.3.2 is
needed for clean native import and pixels; Pillow and DejaVu Sans compose labeled
comparisons without resampling the native panels. Supply an already authorized exact
diagnostic payload; the recipe does not download or hydrate it. Use new output
directories; existing artifacts are never overwritten.

```sh
# Historical replay from Git revision 584542cf
python3 -m unittest discover -s tests -p test_eye_teaching_derivative.py
python3 -O -m unittest discover -s tests -p test_eye_teaching_derivative.py
python3 models/eye_anterior_segment/recipes/teaching/build.py --source /path/to/anterior_segment.glb --output /tmp/eye-order-NEW
python3 models/eye_anterior_segment/recipes/teaching/build.py --source /path/to/anterior_segment.glb --output /tmp/eye-order-REPLAY
cmp /tmp/eye-order-NEW/eye-order-study.glb /tmp/eye-order-REPLAY/eye-order-study.glb
blender -b --python models/eye_anterior_segment/recipes/teaching/review_blender.py -- --baseline /path/to/anterior_segment.glb --candidate /tmp/eye-order-NEW/eye-order-study.glb --output /tmp/eye-order-NEW/review
python3 models/eye_anterior_segment/recipes/teaching/compare.py --review /tmp/eye-order-NEW/review
python3 tools/verify.py offline
```

The six focused tests cover removal, changed retained data/material/transform,
hidden unused payload, reintroduced nodes, unsupported hierarchy/dependencies,
wrong source, malformed output and missing scope/provenance. The same checks run
under optimized Python without relying on assertions. Actual replay binds the
pinned payload and byte-identical output separately from synthetic CI checks.

The native review imports both actual exports into clean scenes, compares retained
imported geometry/normals, transforms and material assignments, then renders two
matched pairs: anterior context and superior oblique detail. Camera, framing,
lighting, exposure and background are shared; no visibility trick hides candidate
nodes. The detail is diagnostic evidence of omission, not an attachment lesson.
Inspect actual pixels separately from the technical receipt.

## Gates and remaining work

- Technical: six focused tests passed with normal and optimized Python; two exact
  builds match byte-for-byte. Actual same-size corruption and LFS-pointer inputs
  are rejected, and an existing output directory is preserved. Clean native
  reimports match retained geometry/normals, transforms and material assignments.
  [Reimport/render receipt](reimport-render-receipt.json) binds all four frames.
  The required offline scope passed 167 tests; it is not media/runtime acceptance.
- Visual: the worker inspected four native frames plus the labeled context,
  detail and grayscale comparisons. Omission is effective; broad order remains
  readable with the caption. The inherited angular corneal rim remains visible.
  The detail samples one superior sector, not every surface or tissue relationship.
  [Comparison receipt](comparison-receipt.json) verifies native color-panel pixels,
  matched cameras, hashes and visibility. Parent independent visual/scope review
  remains pending; this is not approved-asset promotion.
- Anatomy: reuse only the accepted broad-order reference screening; no new approval.
- Runtime: browser/actual review-gallery acceptance remains unverified. The existing
  `tests/runtime/glb_runtime_probe.py` is restricted to its reviewed GitHub Actions job; it was
  not run locally or bypassed. Issue99 consumer work remains paused and separate.
  Native Blender import/render does not establish browser runtime.
- Delivery: code, recipes and text receipts only. GLB/PNG outputs remain local.
  No Site, transport, LFS publication or canonical promotion. Parent reviews before
  merge; publication and downstream consumer work require separate acceptance.

Native import observations: 0.256 s baseline and 0.068 s candidate on this executor;
context renders 22.7/17.1 s and detail renders 49.2/28.5 s (baseline/candidate).
These are single-run Blender CPU timings, not controlled benchmarks, browser
load costs or desktop performance claims. The [decision](decision.json) records
technical, visual, anatomical and runtime gates separately.
