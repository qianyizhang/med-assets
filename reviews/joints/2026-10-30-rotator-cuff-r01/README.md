# Native cuff-muscle localization — bounded static review

[Historical inspection images](https://github.com/qianyizhang/med-assets/pull/172/artifacts/1) · The PR preserves the original render comparisons. The current package keeps the teaching views and source bindings.

![Six selected native surfaces with whole-subset and close views](v2/teaching.png)

The [accepted shoulder baseline](../2026-10-24-shoulder-bounded-migration/display/f9b8fb7db5fe35ef8e09d6f4e093af6852feaea15ddf2d6268ced5d87fafdcc2.webp)
and its detail were inspected before source work. They intentionally omit cuff
muscles. This new study adds anterior/posterior muscle localization against scapula
and humerus; it does not replace the baseline or diagnose a fault in that study.
These are different selections and cameras, not a registered Original / Updated pair.

- **Model:** one [GLB and canonical inventory](../../../models/joints/exports/z-rotator-cuff-r01/README.md),
  703,536 bytes / six surfaces / 38,678 triangles. Hash
  `edf5c2fc5322adc1c75703143b3fba5a2be3ecd87d5559bce1441c1977a4eb30`.
- **Source preflight:** exact pinned ZIP/member verified; six actual `.r` muscle/bone
  meshes and four native views independently inspected. No attachment-marker tissue.
- **Iteration:** V1 had a crowded S/4 legend. V2 shortens only the S caption;
  model, anatomy pixels, camera, lights and labels' surface targets stay unchanged.
  The failed V1 sheet is retired; this finding and the replay option remain.
- **Review:** [independent findings](independent-review.md). Color is preferred:
  [grayscale](v2/grayscale.png) is a diagnostic with weaker tissue contrast.
- **Limits:** localization only. Source topology warnings and missing structures
  remain; no attachment, tendon-continuity, action, clinical, motion or runtime pass.

## Source / Export and checks

![Matched native source and clean GLB reimport](v2/source-export.png)

This is **Source / Export**, with matched native cameras and display settings.
[checks.json](checks.json) contains exhaustive coordinate/triangle comparisons and
seven visible ray-hit label targets in both source and export. All 38,678 triangles
match as position-bound multisets; maximum world-coordinate error is
`1.2383438274810032e-7` native units, below the `5e-7` float32 accounting tolerance.
That tolerance is not an anatomical accuracy estimate. Reimport merges 25 duplicate
scapula vertices while preserving triangle surfaces and multiplicity.

Four matched raw source/export view pairs informed
[composition.json](v2/composition.json). Mean absolute RGB differences are
0.000018–0.000170 on a 0–255 scale; maximum individual channel difference is 14.
No visible shape/relationship difference was found. Different overview/detail
targets and scale are explicit in the shared recipe; each Source / Export pair matches.

Passed locally: source hash gate, clean import, byte-identical second GLB build,
actual payload/image hashes, five scoped failure tests and **210 aggregate offline
tests** (26 transport manifests, 25 historical records, 591 import references,
773 LFS pointers). Actual Blender wrong-source and existing-output refusals passed.
The reviewer's missing-label guard finding is fixed and covered by empty, omitted
and duplicate presentation-label cases. Existing shoulder and unrelated packages
are unchanged. All 13 new LFS payloads (7,495,712 bytes) passed fresh GitHub size/hash
readback into an empty store after branch upload. No hosted CI or browser-runtime
run is claimed by this local record.

Publication is not complete: automatic approval review denied the new public issue
because it did not recognize trusted authorization for that repository/publication.
No issue was created or retried, and #150 was not edited. The isolated branch is
uploaded; the concise issue/PR briefs are retained for the coordinator. No merge or
Site change. Exact tested implementation is `304a1594d5f8bae958f104f3f6e378236100cad6`;
this follow-up records delivery only and reuses those unchanged checks and artifacts.

## Rebuild and recompose

The [shared right-arm recipe](../../../models/joints/recipes/z-right-arm/README.md)
reproduces the exact cuff GLB from the pinned member in Blender 4.3.2.
Check the current GLB, retained images and labels with
`uv run python models/joints/recipes/rotator-cuff/verify.py`.
The [original composition recipe](https://github.com/qianyizhang/med-assets/blob/470bbfe4c5cadde2954a7f9d920600e84323c57a/models/joints/recipes/rotator-cuff/compose.py) and the [inspection images](https://github.com/qianyizhang/med-assets/pull/172/artifacts/1) record the historical layouts and matched views.

Resolved preparation failures: factory-empty scenes need an explicit World;
this Blender build lacks OpenImageDenoise, so denoising is disabled; Blender's
library load mutates its assigned name list, so the recipe passes a copy. The first
posterior S pick hit infraspinatus and was rejected; the retained pick hits scapula.
These were tool/pick failures, not anatomical repairs. No failed anatomy candidate
was hidden or replaced. Reused source license files avoid duplicate attribution copies.
