# Single lymph node teaching edition

Use the exact-color tissue edition and two section planes for regional localization. Retain the form exemption for fine medullary relief and the capsule aperture.

Keeping all 114,498 encoded triangles and four separate tissue primitives preserves the medulla crevices that failed the earlier contraction check. Re-encoding the exactly constant color attributes saves 687,480 bytes (23.0%). The matched capsule, exposed tissues and reverse medulla are pixel-identical.

The capsule and tissue regions remain identifiable. Two source-mesh sections resolve the region silhouettes across depth, but show fine irregular medullary loops where there is no linked specimen annotation. The capsule aperture likewise lacks a registered identity. Filling these features could imply an intact capsule or erase a regional interface.

[Teaching plate](../../../../reviews/teaching-assessments/reopen-paired/plates/lymph-teaching.webp) · [Original and updated views](../../../../reviews/teaching-assessments/reopen-paired/plates/lymph-comparison.webp) · [Replay and evidence](../../../../reviews/teaching-assessments/reopen-paired/README.md) · [Exact input and output](../../../../reviews/teaching-assessments/reopen-paired/build.json)

Kristen Browne and Heidi Schlehlein, 2022. 3D Reference Organ for Lymph Node, Male v1.2, HuBMAP. CC BY 4.0. [Source](https://doi.org/10.48539/HBM299.VVXH.634) · [Attribution and original scope](../../ATTRIBUTION.md)

## Rebuild

From the repository root, use the hydrated source and Python 3.12. The recipe checks the new output against the reviewed SHA-256 and byte count before writing it to a fresh directory.

```sh
uv run python tools/rebuild_asset.py models/lymph_node/recipes/tissue-color-pack-r02.json .artifacts/rebuild-lymph_node-tissue-color-pack-r02
```
