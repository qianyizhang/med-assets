# Review evidence

Start with [current teaching assessments](teaching-assessments/current-assessments.json)
or the [ultrasound bindings](ultrasound/README.md) for a current decision.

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
