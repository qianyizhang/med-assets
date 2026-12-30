# Nasal / sinus airspace teaching edition

Use the index-packed cast and two sections to distinguish the central channels from the broad lateral spaces. Retain the form exemption for specimen relief and the inferior cutoff.

Two ordered 16-bit index ranges reduce GLB bytes by 1,154,188 (24.3%) at identical shape, material and node scope. Splitting the draw repeats 1,474 vertex records. All triangle corners are exact, the three silhouettes match, and at most six pixels per 640-pixel camera differ by 1/255.

The two planar cuts resolve broad lateral spaces around the thin central channels while retaining their exact boundaries. Crowded central relief and the uneven inferior cutoff remain conspicuous externally. The creator identifies a posterior right-maxillary indentation but the released surface has no registered CT, local annotation or patient-side transform to distinguish all nearby relief.

[Teaching plate](../../../../reviews/teaching-assessments/reopen-paired/plates/nose_sinuses-teaching.webp) · [Original and updated views](../../../../reviews/teaching-assessments/reopen-paired/plates/nose_sinuses-comparison.webp) · [Replay and evidence](../../../../reviews/teaching-assessments/reopen-paired/README.md) · [Exact input and output](../../../../reviews/teaching-assessments/reopen-paired/build.json)

Nevit Dilmen (nevitdilmen), Upper respiratory airways cast, NIH 3D 3DPX-002305. CC BY 4.0. [Source](https://3d.nih.gov/entries/2305) · [Attribution and original scope](../../../../sources/nose_sinuses/nih3d-airspace-r01/ATTRIBUTION.md)

## Rebuild

From the repository root, fetch the original into the local Gallery cache and use Python 3.12. The recipe checks the new output against the reviewed SHA-256 and byte count before writing it to a fresh directory.

```sh
uv run python transport/tools/fetch_asset.py --recovery models/nose_sinuses/exports/nih3d-airspace-r01/nasal_airspace.glb
uv run python tools/rebuild_asset.py models/nose_sinuses/recipes/index-pack-r02.json .artifacts/rebuild-nose_sinuses-index-pack-r02
```
