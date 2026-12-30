# L3 — metadata-only refinement

Use [the corrected s1233 L3](exports/metadata-cleanup-r01/vertebrae_L3.glb) for Workshop and standalone use. Only seven scene extras differ from the historical file. Positions, indices, materials, textures, placement and node attribution share the exact binary chunk. This is a gross exterior with the limitations of the underlying segmentation and repair. Fine anatomy and clinical use are outside its review.

The [metadata replay](../../reviews/accounting/2026-10-23/README.md#metadata-only-replay) uses the verified original recovery input and [approved patch](recipes/metadata/approved-patch.json). See the [dated evidence](https://github.com/qianyizhang/med-assets/blob/1a081e6c8bf46d869ad2780a2997f549f134c354/reviews/vertebrae_L3/2026-10-23-metadata-cleanup-r01/record.json) for attribution and checks.

The retained independent offline comparison found **0 changed RGBA pixels** in front and superior views. PNG hashes differ because render metadata differs. The report and exact image hashes are included; native PNGs and editable inspection scene are deferred, not silently substituted with other renders. These are offline tests, not browser QA or CI claims.

See the dated review record for concise failure/cause/fix/retest/lesson and source notices for attribution.
