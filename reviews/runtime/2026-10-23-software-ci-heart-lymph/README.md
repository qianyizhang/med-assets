# Exact-source software-CI render evidence

**Scoped pass, not a general runtime or anatomy pass.**

[Run 39937314430](https://github.com/qianyizhang/med-assets/actions/runs/39937314430)
used stock headed Firefox 157.0 + Mesa software rendering and exact Three r180.
Both exact source hashes in `record.json` loaded and rendered. Fourteen real
canvas/display captures matched RGB pixels exactly. Lymph capsule hide changed
28,083 pixels and restore returned exactly. Full-heart 0.2/0.4 s changed
14,642/15,918 pixels; valve-only diagnostic changed 11,405/7,788 pixels.
All 2,552 recorded morph evaluations matched independent source expectations
with zero error; 0.8 s, exact loop return, paused state and visibility restoration
returned to their expected pixels.

These are deterministic scene API/mixer checks, **not native UI clicks, production
whole-site interaction, hardware performance, anatomy or clinical validation**.
The requested four phases miss the early atrial peak. The isolated valve images
are diagnostic, not a complete heart. Lymph key 7's identity conflict remains.
Existing review gates are unchanged.

[The scope record](record.json) and [frame summary](frame-summary.json)
retain all 14 capture states, sampled times, image identities and comparison
results. [PR #13](https://github.com/qianyizhang/med-assets/pull/13/artifacts/1)
holds all eight distinct canvas and display pairs. The `images/` paths in the
records refer to the [original capture directory](https://github.com/qianyizhang/med-assets/tree/755ec0030f9a06ccb34483a8bfb961203f4f7d4b/reviews/runtime/2026-10-23-software-ci-heart-lymph/images).
Keep the [attribution](ATTRIBUTION.md) with the images.

## Recover the original run

Restore the frame results into a fresh directory. Place the 16 PNGs from
the pinned revision in `images/` beside the recovered `frame-results.json`.
The [manifest](MANIFEST.json) lists their original names, sizes and SHA-256
values under `captureArtifact`. Identical captures share the same bytes.

```sh
uv run python transport/tools/restore_collection.py rgc004-heart-lymph-frame-results \
  --output .artifacts/heart-lymph-frame-results
```

Pass `--from-zip` with a verified collection ZIP to restore the frame results
offline. The collection contains only `frame-results.json`. Full browser
screenshots, profiles and logs remain outside this public handoff.
