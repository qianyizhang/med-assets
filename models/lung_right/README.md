# Right lung display

Use the horizontal and oblique fissures to distinguish the upper, middle and lower lobes on the [maintained GLB](exports/metadata-cleanup-r01/lung_right.glb). The three morph channels illustrate breathing over four seconds. The [paired lung study](../lung_pair/exports/teaching-economy-r01/README.md) has its own source and task.

[Package and attribution](asset.record.json) · [Teaching assessment](../../records/campaigns/teaching-asset-review/current-coverage.md)

## Replay

Hydrate the [Workshop meshes](../../body/breathing/README.md#replay-and-verify). From the repository root, set `OUT` to an existing scratch directory with unused output names.

```sh
uv run python body/breathing/build_motion.py --output "$OUT/clips"
uv run python tools/patch_scene_metadata.py --patch models/lung_right/recipes/metadata/approved-patch.json "$OUT/clips/lung_right_breathing.glb" "$OUT/lung_right.glb"
cmp "$OUT/lung_right.glb" models/lung_right/exports/metadata-cleanup-r01/lung_right.glb
```
