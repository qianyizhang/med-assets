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
results. The retained original canvas PNGs and display crops are under
`images/`. Identical captures share one image. Separate provenance and
independent recheck files bind the exact sources, browser and render results.

The [manifest](MANIFEST.json) pins the original `frame-results.json` with the
full visibility lists and all 2,552 morph evaluations. Restore it into a fresh
directory with the collection command. Resolve its relative image entries
against this review directory.

```sh
uv run python transport/tools/restore_collection.py rgc004-heart-lymph-frame-results \
  --output .artifacts/heart-lymph-frame-results
```

Pass `--from-zip` with a verified local copy of the collection ZIP to restore
offline. Full browser screenshots, logs, profiles and temporary paths were
excluded from the public handoff. The original CI ZIP was recorded as local at
closeout. The named collection recovers only the handoff frame evidence.

This supplemental evidence remains bound to the exact sources and recorded test
conditions. The manifest records the local files and recovered raw evidence.
