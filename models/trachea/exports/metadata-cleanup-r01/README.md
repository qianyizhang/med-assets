# Historical s1233 trachea metadata cleanup

The metadata-only variant corrected the scene description of the original Workshop display. Its exact review remains in the [bounded record](../../../../reviews/trachea/2026-10-23-metadata-cleanup-r01/record.json). The [open teaching scene](../teaching-economy-r02/README.md) and [cutaway](../open-airway-r06/README.md) now supply the Gallery's airway orientation and C-band study.

From repository root, regenerate the original 2,858,536-byte file from the hydrated Workshop export and its [approved extras patch](../../recipes/metadata/approved-patch.json). The tool verifies both SHA-256 identities and preserves the GLB geometry and animations. The output SHA-256 is `04667b54ff0b71e3841975dc23bae31930898e4917092a42d7d1ad553fd8b3c8`.

```sh
uv run python tools/patch_scene_metadata.py \
  body/anatomy-workshop-r1/meshes/trachea.glb .artifacts/trachea-metadata-cleanup-r01.glb \
  --patch models/trachea/recipes/metadata/approved-patch.json
```

[TotalSegmentator and Workshop attribution](../../../../body/anatomy-workshop-r1/docs/licenses/NOTICE.md)
