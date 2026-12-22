# Bounded handoff

1 corrected variant, not an additional organ/study count. Original baseline unchanged. Potential acceptance scope: ring-integration visual defect corrected. Entire anatomy/full asset remains limited, not approved.

[PR #51](https://github.com/qianyizhang/med-assets/pull/51/artifacts/1) holds the four source-scene views and two independent export renders.
Resolve the original evidence paths in the [pinned directory](https://github.com/qianyizhang/med-assets/tree/846b5d02d2d0a1aa87fa1c9e3005e4d3404502fd/reviews/trachea/2026-10-25-host-conforming-cbands-r05/evidence).
Check source renders against [their bindings](evidence-bindings.json) and export renders against [the independent hashes](independent-png-sanitization.json).

## Tested rebuild
From repository root, baseline Git LFS bytes fetched:
```sh
blender -b --disable-autoexec -t 2 --python models/trachea/recipes/cband-polish/rebuild.py -- --baseline body/anatomy-workshop-r1/meshes/trachea.glb --output /tmp/trachea-r05-replay
```
Output must not exist. Add `--render` for four source-scene diagnostic views. Tested Blender4.3.2 byte-identical GLB export; exact cross-version/render reproducibility not promised. Only existing baseline is needed—no rawCT, Z archive, site files or personal paths.

All packed PNG ancillary metadata removed with exact decoded pixel preservation. Independent GLB reimport receipt/images are separate evidence, not substituted for source renders. No publication/merge performed by this handoff.
