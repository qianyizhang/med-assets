# Replay the nasal cast and its two teaching views

The original run used Blender 4.3.2, Python 3 and Pillow. Set `SOURCE` to the pinned NIH workflow STL in [provenance](../../../../sources/nose_sinuses/nih3d-airspace-r01/provenance.json). Run from the repository root with fresh output directories.

The historical schematic URL returned HTTP 404 on 2026-12-22. The annotated comparison remains available through [Gallery recovery](../../../../sites/anatomy-gallery/README.md#restore-original-review-pngs). The [original replay](https://github.com/qianyizhang/med-assets/tree/dffe440a6abaf95c1b7bf3551b28bc7a57ccde25/tests/nose_sinuses/nih3d-airspace-r01) documents its composition. Current rendering needs only the source-preserved cast.

```sh
T=models/nose_sinuses/recipes/nih3d-airspace-r01
R=reviews/nose_sinuses/2026-10-26-nih3d-airspace-r01
C=$(uv run python transport/tools/fetch_asset.py --recovery models/nose_sinuses/exports/nih3d-airspace-r01/nasal_airspace.glb)
blender -b --python-exit-code 1 --python "$T/build.py" -- --source "$SOURCE" --out new-build
blender -b --python-exit-code 1 --python "$T/export_verify.py" -- --source "$SOURCE" --candidate "$C" --record "$R/export-record.json" --out new-check
blender -b --python-exit-code 1 --python "$T/render.py" -- --candidate "$C" --out new-renders
python3 "$T/compose.py" --renders new-renders --out new-evidence
```

The build and render reject changed inputs or existing outputs. The export verifier checks the inverse display transform, oriented topology and known defects. The two lossless WebPs reproduce their rendered PNG pixels. Rendering across Blender versions can change pixels.
