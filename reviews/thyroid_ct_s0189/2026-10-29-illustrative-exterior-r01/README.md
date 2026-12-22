# Thyroid: reduced surface corrugation

[Historical inspection images](https://github.com/qianyizhang/med-assets/pull/155/artifacts/1) · The PR preserves the original render comparisons. The current package keeps the teaching views and source bindings.

![Original and updated oblique overview and ridge detail](comparison.png)

*Matched offline Cycles exports, original left / updated right. Native pixels;
illustrative color. These are not browser screenshots.*

- **Positive:** repeated ridges soften while broad depressions, unequal lobes,
  deep U-shaped recess and narrow bridge remain readable.
- **Checks:** clean GLB reimport; one closed component; 4,172 vertices / 8,340
  triangles; zero detected nonadjacent contacts. Replay is byte-identical.
- **Independent review:** [pass with limitations](independent-review.md) across
  five matched view pairs. No further smoothing requested.
- **Pending:** exact same-sample tracheal relationship, clinical validity and
  live runtime remain unverified. [#148](https://github.com/qianyizhang/med-assets/issues/148)
  stays open; this draft addresses its isolated-exterior scope.

Takeaway: a useful separate illustrative exterior, with the original retained.

<details>
<summary>Identities, scale, recipe and checks</summary>

Candidate: `4c2dee513f713fd8d649e7d1928ba3859ce1d25e81468e707b65a5fbeeee216a`,
152,124 bytes. Source: `4add07e2efed2d67efb1d4ba225a109fe448043c79182e3d2e1a96e671534883`,
151,580 bytes, baseline revision `384b785c5f647234077dc34dcae56fbb10b6178c`.

[Recipe and rationale](../../../models/thyroid_ct_s0189/illustrative-exterior-r01/README.md)
· [attribution](../../../models/thyroid_ct_s0189/illustrative-exterior-r01/ATTRIBUTION.md)
· [review gates](review.json)
· [build](build-record.json)
· [export/reimport](export-check.json)
· [replay](replay-check.json)
· [failure guards](failure-guards.json).

The source is TotalSegmentator v2.0.1 s0189, a public clinical-source sample, not a
normal atlas. Existing 1.5 mm label-spacing/unit caveats remain. Blender's
Laplacian Smooth applies localized weights without adding topology. Measured
maximum movement is 0.609 mm, RMS 0.205 mm and central-band maximum 0.279 mm.
Fresh-import volume change is +0.00056%. These describe this operation, not
anatomical accuracy tolerances. Materials and source metadata are retained.

The silhouette evidence is the matched whole/oblique/reverse/side views and
reported source/candidate bounds. No source-variation normalization is intended.
The builder also inspected a grayscale conversion of the oblique pair: the same
ridge reduction and gross shape remain readable without relying on color.

Geometry checks use clean Blender reimports without seam welding. Nonadjacent
triangle contacts are screened with a BVH and finite-precision separating-axis
test; they are not an exact-arithmetic or anatomical proof. Same-case trachea is
absent from the retained export and local context; no unrelated trachea is used.

Reproduce the affected integrity check and validate hydrated evidence from the
repository root:

```sh
blender --background --factory-startup --python-exit-code 1 --python models/thyroid_ct_s0189/recipes/check_export.py -- --root . --candidate models/thyroid_ct_s0189/exports/illustrative-exterior-r01/thyroid-illustrative-exterior.glb --expected-sha256 4c2dee513f713fd8d649e7d1928ba3859ce1d25e81468e707b65a5fbeeee216a --out /tmp/thyroid-export-check.json
python3 models/thyroid_ct_s0189/recipes/verify_package.py
python3 tools/verify.py offline
```

Use a new receipt path. The package validator checks actual hydrated source/GLB
and all ten PNG hashes, matched cameras, source metadata/material and receipt
bindings; it does not rerender or promote visual/runtime approval. The repository
offline gate separately checks text/pointers and existing tests, not all media.

</details>

<details>
<summary>Other matched views and original pixels</summary>

[Raster bindings](renders/raster-bindings.json) · [comparison binding](comparison-binding.json).
All views use the same camera, scale, lighting and unchanged material within each
pair. View names refer to the comparison setup, not independently verified axes.

| View | Original | Updated |
| --- | --- | --- |
| Whole | [PNG](https://github.com/user-attachments/assets/71a144a2-b3c4-4218-8eb5-30e1b4d02e77) | [PNG](https://github.com/user-attachments/assets/b62ce690-a007-4026-b290-6156a7add032) |
| Oblique | [PNG](https://github.com/user-attachments/assets/84f75746-a0ec-450b-b2f7-9630a4df5b52) | [PNG](renders/updated-oblique.png) |
| Ridge detail | [PNG](https://github.com/user-attachments/assets/3e752e99-5bed-4cec-bddd-69b323d3d0ef) | [PNG](https://github.com/user-attachments/assets/db18e9f7-fdc1-4c55-8fc6-fe8e0b50c0b7) |
| Reverse | [PNG](https://github.com/user-attachments/assets/589c8a7f-ae7b-4b29-89ff-af71238b84c1) | [PNG](renders/updated-reverse.png) |
| Side | [PNG](https://github.com/user-attachments/assets/e62883d0-25d4-4c0e-b507-3c7c93c18aa6) | [PNG](https://github.com/user-attachments/assets/dfc25a69-015b-4dad-b61e-ca60f23f7ff7) |

The earlier retained oblique camera settings were unavailable. These new matched
views expose the same class of repeated ridge artifact on the exact retained
source. V1's wrong-face weighting and weak comparison setup were rejected; its
failed artifact and pixels are retired. V2 corrected the sampled face, detail
camera and matched lighting without increasing smoothing strength or iterations.

</details>
