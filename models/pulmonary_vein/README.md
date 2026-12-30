# Pulmonary vein component

Use the [static display](exports/metadata-cleanup-r01/pulmonary_vein.glb) in posterior context to find the component’s two main external profiles. The [teaching assessment](../../records/campaigns/teaching-asset-review/current-coverage.md) covers this orientation task. The geometry does not establish complete branching or motion.

## Replay

Use the [original Gallery source pin](asset.record.json) with the [recovery procedure](../../src/assetkit/README.md#historical-source-recovery). Set `ORIGINAL` to the verified original GLB and `OUT` to an existing scratch directory with an unused output name. From the repository root run

```sh
uv run python tools/patch_scene_metadata.py --patch models/pulmonary_vein/recipes/metadata/approved-patch.json "$ORIGINAL" "$OUT/pulmonary_vein.glb"
cmp "$OUT/pulmonary_vein.glb" models/pulmonary_vein/exports/metadata-cleanup-r01/pulmonary_vein.glb
```

The [metadata review](../../reviews/pulmonary_vein/2026-10-23-metadata-cleanup-r01/record.json) explains the removed controls. Keep the attribution and license in the package record.
