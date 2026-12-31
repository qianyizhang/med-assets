# Baseline review accounting · 23 October 2026

| Ledger | Outcome and limits |
| --- | --- |
| [Original baselines](https://github.com/qianyizhang/med-assets/blob/1a081e6c8bf46d869ad2780a2997f549f134c354/reviews/accounting/2026-10-23/baseline-decisions.json) | 62 initial decisions: 26 failed, 27 need revision, 7 need review, 2 scoped visual passes. The 28 later visual decisions bind original GLB identities and public URLs to 32 unmodified native inspection PNGs. Four source-limited cases remain needs-review. |
| [Metadata equivalence](https://github.com/qianyizhang/med-assets/blob/1a081e6c8bf46d869ad2780a2997f549f134c354/reviews/accounting/2026-10-23/metadata-equivalence.json) | 16 derivatives with commit-pinned paths and verified LFS pointers. Visual status inherits only the linked scope supported by unchanged BIN and non-metadata JSON. No fresh derivative-pixel or pixel-identity claim. |
| Independent scope | The separate 35 scoped studies do not change original-baseline counts. Historical reviews retain their own dates, evidence and limits. Anatomy, clinical use and intended-consumer runtime require separate review. |

[PR #21](https://github.com/qianyizhang/med-assets/pull/21/artifacts/1) holds 20 historical inspection sheets.
Resolve the ledger’s original image paths against the [reviewed tree](https://github.com/qianyizhang/med-assets/tree/6be0e293c881372b522ee471844c3dfe234a92f0/reviews)
and check each SHA-256 before reuse. The review retained 12 images for Gallery views, replay and other reviews.

## Metadata-only replay

The Workshop aorta, pulmonary vein and L3 use their corrected GLBs everywhere in the working library. The three original patch inputs remain as digest-pinned Gallery recovery sources in the corresponding model records. Use a fresh directory for replay. This example selects L3. For the other two use `aorta` or `pulmonary_vein`.

```sh
organ=vertebrae_L3
patch="models/$organ/recipes/metadata/approved-patch.json"
scratch="$(mktemp -d)"
sha="$(uv run python -c 'import json,sys; print(json.load(open(sys.argv[1]))["sourceSha256"])' "$patch")"
uv run python transport/tools/fetch_asset.py "body/anatomy-workshop-r1/meshes/$organ.glb" --commit fac25c20277005f2ee9ffde90d2f0ee0a4ff5870 --cache-dir "$scratch"
uv run python tools/patch_scene_metadata.py --patch "$patch" "$scratch/$sha" "$scratch/verified.glb"
cmp "$scratch/verified.glb" "models/$organ/exports/metadata-cleanup-r01/$organ.glb"
```

Generate respiratory inputs with the [breathing recipe](../../../body/breathing/README.md). Keep the original source and result identities with the dated review.

- **Outcome** · Corrected scene extras. Original baseline, geometry, materials, transforms, source-node attribution, BIN and animation data retained. No new study approval or browser/hosted CI claim.
- **Inputs** · Exact original GLB bytes and the asset's approved patch. Python standard library and a fresh output path.
- **Acceptance** · Patcher verifies pinned source/target hash and size and reviewed old/new values. The archived October validator checked the bound evidence. Current visual scope comes from the linked review, with deferred native comparisons identified there.
- **Display** · Motion, source-derived and authored scope live in the individual patch and review. Bladder, brain and bronchial tree are authored schematics. Teaching sections and routes in source-derived displays are authored where present.
- **Credits** · Source-specific notices stay with the originals. Segmented s1233 surfaces use [TotalSegmentator v2.0.1](https://zenodo.org/records/10047263), CC BY 4.0, with the separate Apache 2.0 label notice retained.

```sh
python3 tools/patch_scene_metadata.py --patch "$approved_patch" "$baseline_glb" "$fresh_output"
# The October validator is archived in Git. Use the current verifier for checkout checks.
uv run python tools/verify.py offline
```

### Patches and reviews

The nine linked October records that name a representative pixel report use the [original checkout](https://github.com/qianyizhang/med-assets/tree/4327f833c742af1ce25ff6a5682feac028802ba3/reviews/metadata-cleanup-2026-10-23/). Resolve their paths there. The current packages retain exact review identities. The five reports cover a closed metadata check.

- [Breathing models](https://github.com/qianyizhang/med-assets/tree/4327f833c742af1ce25ff6a5682feac028802ba3/reviews/metadata-cleanup-2026-10-23/breathing-nonheart) · Nine replays preserved binary data and JSON outside scene extras. The stomach and left lung each matched in two sampled views.
- [Static models](https://github.com/qianyizhang/med-assets/tree/4327f833c742af1ce25ff6a5682feac028802ba3/reviews/metadata-cleanup-2026-10-23/static-nonheart) · Six replays met the same metadata contract. The brain comparison changed 20 and 19 pixels. Even identical input changed 63 and 23 pixels on repeat. The cause remains unresolved and the original failed visual assessment stands.

The sampled views give no additional anatomy, motion or per-model visual approval.

| Export | Approved changes | Exact review |
| --- | --- | --- |
| [aorta](../../../models/aorta/exports/metadata-cleanup-r01/) | [Patch](../../../models/aorta/recipes/metadata/approved-patch.json) | [Review](https://github.com/qianyizhang/med-assets/blob/1a081e6c8bf46d869ad2780a2997f549f134c354/reviews/aorta/2026-10-23-metadata-cleanup-r01/record.json) |
| [bladder](https://med-assets-model-survey.landy123007.chatgpt.site/assets/6ee9d015de96057953452403bcfd2f2d9aac991fd218bfb3cf5f0e4c57c6841a/bladder.glb) | [Patch](../../../models/bladder/recipes/metadata/approved-patch.json) | [Review](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/reviews/bladder/2026-10-23-metadata-cleanup-r01/record.json) |
| [brain](https://med-assets-model-survey.landy123007.chatgpt.site/assets/22c0740411c3ef80ed40ca2637dda47e4271bd877ab200602c154c7a2893494a/brain.glb) | [Patch](../../../models/brain/recipes/metadata/approved-patch.json) | [Review](https://github.com/qianyizhang/med-assets/blob/1a081e6c8bf46d869ad2780a2997f549f134c354/reviews/brain/2026-10-23-metadata-cleanup-r01/record.json) |
| [bronchial_tree](https://med-assets-model-survey.landy123007.chatgpt.site/assets/e3bd69d8ded88d09f22d1171c524849ba6ad11b314fdfb948d663ef22c40c640/bronchial_tree.glb) | [Patch](../../../models/bronchial_tree/recipes/metadata/approved-patch.json) | [Review](https://github.com/qianyizhang/med-assets/blob/1a081e6c8bf46d869ad2780a2997f549f134c354/reviews/bronchial_tree/2026-10-23-metadata-cleanup-r01/record.json) |
| [gallbladder](../../../models/gallbladder/exports/metadata-cleanup-r01/) | [Patch](../../../models/gallbladder/recipes/metadata/approved-patch.json) | [Review](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/reviews/gallbladder/2026-10-23-metadata-cleanup-r01/record.json) |
| [kidney_left](https://med-assets-model-survey.landy123007.chatgpt.site/assets/d2139a88cf85b70bdd7981e6134841faff99fcf18d7a480f04224d7e74c73c28/kidney_left.glb) | [Patch](../../../models/kidney_left/recipes/metadata/approved-patch.json) | [Review](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/reviews/kidney_left/2026-10-23-metadata-cleanup-r01/record.json) |
| [kidney_right](https://med-assets-model-survey.landy123007.chatgpt.site/assets/0a5df031b7d9afcd43e451762717e00f817fe1f00d54c6e858ebea2c02741d64/kidney_right.glb) | [Patch](../../../models/kidney_right/recipes/metadata/approved-patch.json) | [Review](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/reviews/kidney_right/2026-10-23-metadata-cleanup-r01/record.json) |
| [liver](https://med-assets-model-survey.landy123007.chatgpt.site/assets/05abdf049c36658fc3e723071858c0167294d880f7120e7250ac6b5bc6439ea6/liver.glb) | [Patch](../../../models/liver/recipes/metadata/approved-patch.json) | [Review](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/reviews/liver/2026-10-23-metadata-cleanup-r01/record.json) |
| [lung_left recovery](../../../models/lung_left/asset.record.json) | [Patch](../../../models/lung_left/recipes/metadata/approved-patch.json) | [Review](https://github.com/qianyizhang/med-assets/blob/1a081e6c8bf46d869ad2780a2997f549f134c354/reviews/lung_left/2026-10-23-metadata-cleanup-r01/record.json) |
| [lung_right](../../../models/lung_right/exports/metadata-cleanup-r01/) | [Patch](../../../models/lung_right/recipes/metadata/approved-patch.json) | [Review](https://github.com/qianyizhang/med-assets/blob/1a081e6c8bf46d869ad2780a2997f549f134c354/reviews/lung_right/2026-10-23-metadata-cleanup-r01/record.json) |
| [pancreas](https://med-assets-model-survey.landy123007.chatgpt.site/assets/e1c2e335e183df5b588fd7ca1af68110a2d710219bbc5548f738065175df8833/pancreas.glb) | [Patch](../../../models/pancreas/recipes/metadata/approved-patch.json) | [Review](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/reviews/pancreas/2026-10-23-metadata-cleanup-r01/record.json) |
| [pulmonary_vein](../../../models/pulmonary_vein/exports/metadata-cleanup-r01/) | [Patch](../../../models/pulmonary_vein/recipes/metadata/approved-patch.json) | [Review](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/reviews/pulmonary_vein/2026-10-23-metadata-cleanup-r01/record.json) |
| [spleen replay](../../../models/spleen_s1233/README.md) | [Patch](../../../models/spleen/recipes/metadata/approved-patch.json) | [Review](https://github.com/qianyizhang/med-assets/blob/1a081e6c8bf46d869ad2780a2997f549f134c354/reviews/spleen/2026-10-23-metadata-cleanup-r01/record.json) |
| [stomach recovery](../../../models/stomach/exports/teaching-economy-r02/README.md#rebuild) | [Patch](../../../models/stomach/recipes/metadata/approved-patch.json) | [Review](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/reviews/stomach/2026-10-23-metadata-cleanup-r01/record.json) |
| [trachea](../../../models/trachea/exports/metadata-cleanup-r01/) | [Patch](../../../models/trachea/recipes/metadata/approved-patch.json) | [Review](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/reviews/trachea/2026-10-23-metadata-cleanup-r01/record.json) |

The [October record validator](https://github.com/qianyizhang/med-assets/blob/584542cff0c4233b81031587bdd36ea1bd059d14/tests/review_records/validate_record.py) remains available with the historical receipts.
