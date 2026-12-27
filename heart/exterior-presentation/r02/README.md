# Static opaque heart exterior r02

The recommended static exterior in Anatomy Gallery is [`exports/static-opaque-exterior-repacked.glb`](exports/static-opaque-exterior-repacked.glb). The lossless repack retains the 124 selectable exterior objects of the Workshop derivative and saves 5,543,680 bytes (61.93%). The [review](../../../reviews/heart_exterior/2026-11-21-static-repack/README.md) records clean reimport, exact decoded geometry and materials, and identical pixels at both matched views.

| Export | Bytes | SHA-256 |
| --- | ---: | --- |
| [Generated static r01](../README.md#reproduce-and-check) | 8,951,936 | `595380d0aff153db4494fc5f9e8ffba062d0732c2bf0886242ebe1a188d3806f` |
| Static r02 | 3,408,256 | `221c8be48c44f49ebbc4a52b2ce4094a5c4b15ea1be01db39038ac8a8f4a52b5` |

## Local recovery

Use `git lfs checkout heart/exterior-presentation/r02/exports/static-opaque-exterior-repacked.glb` to hydrate a pointer from the local Git LFS store. If the object is absent, follow the [r01 recipe](../README.md#static-repack-candidate) with a fresh output path. Verify the result against the r02 identity above. With the working path absent or containing its unchanged Git LFS pointer, copy the verified GLB to `exports/static-opaque-exterior-repacked.glb` in this package. The read-only Gallery preview checks the bytes at request time. **Retry 3D** loads the restored file.

## Scope and delivery

The model depicts the project-authored analytic Cardiac Atlas. The [r01 attribution and limits](../README.md#attribution-and-limits) still apply. Vessel joins, surface gaps and internal anatomy have the same presentation limits. Use the source recipe for the two retired r01 files. The separate fitted animation retains its own historical identity.

Gallery [0.3.0](../../../sites/anatomy-gallery/changelog.md) introduced the static exterior. The [public r02 download](https://med-assets-model-survey.landy123007.chatgpt.site/assets/221c8be48c44f49ebbc4a52b2ce4094a5c4b15ea1be01db39038ac8a8f4a52b5/static-opaque-exterior-repacked.glb) serves the repacked GLB above. See the [Library and Stage routes](../../../docs/gallery/routes-and-api.md#page-links) and the original adoption decision in [AG-GAL-020](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/AG-GAL-020-adopt-static-heart-repack.md)
