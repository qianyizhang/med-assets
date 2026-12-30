# Gallbladder display

Use the [maintained GLB](exports/metadata-cleanup-r01/gallbladder.glb) to distinguish the source exterior from the authored wall section and the separate schematic cystic duct. The four-second breathing motion illustrates translation. Use the [ultrasound surface](../gallbladder_s1233/README.md) for the saved sweep.

[Package and attribution](asset.record.json) · [Teaching assessment](../../records/campaigns/teaching-asset-review/current-coverage.md)

## Replay

Hydrate the [Workshop meshes](../../body/breathing/README.md#replay-and-verify). From the repository root, set `OUT` to an existing scratch directory with unused output names.

```sh
uv run python body/breathing/build_motion.py --output "$OUT/clips"
uv run python tools/patch_scene_metadata.py --patch models/gallbladder/recipes/metadata/approved-patch.json "$OUT/clips/gallbladder_breathing.glb" "$OUT/gallbladder.glb"
cmp "$OUT/gallbladder.glb" models/gallbladder/exports/metadata-cleanup-r01/gallbladder.glb
```
