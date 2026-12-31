# Review evidence

Start with [current teaching assessments](teaching-assessments/current-assessments.json)
or the [ultrasound bindings](ultrasound/README.md) for a current decision.

## October 2026 review records

The [October review tree](https://github.com/qianyizhang/med-assets/tree/1a081e6c8bf46d869ad2780a2997f549f134c354/reviews)
preserves closed migration and transport checks, [baseline decisions](https://github.com/qianyizhang/med-assets/blob/1a081e6c8bf46d869ad2780a2997f549f134c354/reviews/accounting/2026-10-23/baseline-decisions.json)
and the [Firefox heart and lymph run](https://github.com/qianyizhang/med-assets/blob/1a081e6c8bf46d869ad2780a2997f549f134c354/reviews/runtime/2026-10-23-software-ci-heart-lymph/README.md).
Use that checkout for paths in dated receipts, including the [heart morph fixture](https://github.com/qianyizhang/med-assets/blob/1a081e6c8bf46d869ad2780a2997f549f134c354/reviews/runtime/2026-10-23-software-ci-heart-lymph/source-expected-morph-fixture.json).
Some October instructions refer to validators that had already retired.
Use the [current verification guide](../docs/WORKFLOW.md#verification) for new work.

The bounded transfer preserved selected model bytes, attribution and review
limits. It established neither complete source reconstruction nor anatomical
approval. The Firefox result covers four sampled phases and software-rendered
scenes. It leaves hardware performance, native controls and the lymph key 7
label conflict unresolved. Keep current teaching records, package inputs,
licenses and Gallery plates with their owners.

### October 23 source and export checks

The [original review folders](https://github.com/qianyizhang/med-assets/tree/4327f833c742af1ce25ff6a5682feac028802ba3/reviews) retain 22 supporting manifests for nine studies. Read the dated files together in that checkout for the original hashes, credits and decisions.

- Anterior eye and placenta · Camera and sheet records, cornea comparisons and material checks support only the reviewed exports. Keep the [placenta rendering inputs](placenta/2026-10-23-hra-v1.1-r02/historical-render-manifest.json) with the replay.
- Both kidneys, liver and spleen · The derivative records document the source, coordinate checks and material or normal changes. Use the individual source and license records for reuse.
- Lymph node, prostate and uterus · Layer keys, visibility and export tests describe the original source selections. The lymph label conflict remains open. Hidden layers do not establish a physical section.

## Review images at the original revision

For the [blood-cell and tongue studies, anterior eye, lymph node, respiratory motion and trial plates](https://github.com/qianyizhang/med-assets/tree/eed6ba363f311c3c174aa8b9a89660e1f0bfe80c/reviews), use the relative paths and hashes in the original receipts at `eed6ba36`. Hydrate those paths with Git LFS in that separate checkout. The same revision preserves the external-eye SVG, ovarian contact sheet and posterior testis view. Current teaching selections use their own retained views.

## Historical comparisons

The [3ab8a616 review tree](https://github.com/qianyizhang/med-assets/tree/3ab8a616/reviews)
preserves 41 supporting images from the October migrations, exterior contact
sheets and later trials. The dated migration inventories, image hashes and
render receipts refer to their original checkout. The reviewed models,
current plates, editable masters and evidence used by active recipes stay
with their owners. For example, the ovary comparison still consumes its
original contact sheet.

To inspect an older view in a separate full clone, select that revision and
hydrate the recorded path. For example, use the matched marrow controls:

```sh
GIT_LFS_SKIP_SMUDGE=1 git switch --detach 3ab8a616db66e4bb0cc4754dec8d2dfca5bbd350
git lfs pull --include='reviews/bone_marrow/2026-11-22-lattice-economy-trial/*.jpg'
```

Verify each restored image against its original Git LFS object ID and size.
The [marrow measurements](bone_marrow/2026-11-22-lattice-economy-trial/README.md)
and [form decisions](teaching-assessments/refinement-form/README.md) retain
their original task limits. Issued Gallery paths are unchanged.
