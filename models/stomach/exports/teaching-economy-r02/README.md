# Stomach · s1233 · full-scene teaching edition

Distinguish the s1233 stomach exterior from the independent authored mucosal section and locate the repeated rugae cues.

This edition re-encoded each of the three embedded PNG textures losslessly. The image modes, every decoded channel value and image metadata match. Geometry, UVs and translation animation remain exact. The full 13-mesh scene uses 60,456 triangles and 2,992,144 bytes, saving 410,040 bytes (12.1%).

[Teaching views](../../../../reviews/teaching-assessments/reopen-economy/views/stomach-updated.webp) · [Original views](../../../../reviews/teaching-assessments/reopen-economy/views/stomach-original.webp) · [Historical measurements and comparison](../../../../reviews/teaching-assessments/reopen-economy/README.md) · [Source and terms](../../../../body/anatomy-workshop-r1/README.md)

The [original export](../metadata-cleanup-r01/stomach.glb) is the canonical input. Both files use the same model scope. The [review](../../../../reviews/teaching-assessments/reopen-economy/campaign-assessments.json) describes the protected landmarks and anatomical limits. Local size and image comparisons qualify the stated task. Distribution and frame-rate measurements require separate evidence.

## Rebuild

From the repository root, use the hydrated source and Python 3.12 and Pillow 13.0.0. The recipe checks the new output against the reviewed SHA-256 and byte count before writing it to a fresh directory.

```sh
uv run --with Pillow==13.0.0 python tools/rebuild_asset.py models/stomach/recipes/teaching-economy-r02.json .artifacts/rebuild-stomach-teaching-economy-r02
```
