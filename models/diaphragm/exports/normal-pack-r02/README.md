# Diaphragm teaching edition

Use the compact isolated diaphragm to compare dome heights and the source-bound insets to locate the projected caval opening and descending contours alongside L1.

Packing only the normals saves 77,624 bytes (11.1%) with all 38,868 triangles, four original boundary edges, dome crests and narrow rims intact. The maximum normal direction change was 0.00145 degrees. All three 640-pixel silhouettes match and the maximum channel difference was 1/255.

The neutral anterior, upper and lower views distinguish both domes. The same-atlas thoracic caval cross-section center falls inside the projected superior opening, 1.53 mm from its centroid. At the lower cut, the two descending contours flank the L1 body. Preserve these source relationships for the gross task. Rims and vessel profiles only partially coincide.

[Teaching plate](../../../../reviews/teaching-assessments/reopen-paired/plates/diaphragm-teaching.webp) · [Original and updated views](../../../../reviews/teaching-assessments/reopen-paired/plates/diaphragm-comparison.webp) · [Replay and evidence](../../../../reviews/teaching-assessments/reopen-paired/README.md) · [Exact input and output](../../../../reviews/teaching-assessments/reopen-paired/build.json)

Z-Anatomy, Kousaku Okubo, Gauthier Kervyn and Marcin Zielinski. BodyParts3D / The Database Center for Life Science. Source-derived edition and renders retain CC BY-SA 4.0 and historical CC BY-SA 2.1 Japan credit. [Source](https://github.com/Z-Anatomy/Models-of-human-anatomy) · [Attribution and original scope](../z-native-static-r01/ATTRIBUTION.md)

## Rebuild

From the repository root, use the hydrated source and Python 3.12. The recipe checks the new output against the reviewed SHA-256 and byte count before writing it to a fresh directory.

```sh
uv run python tools/rebuild_asset.py models/diaphragm/recipes/normal-pack-r02.json .artifacts/rebuild-diaphragm-normal-pack-r02
```
