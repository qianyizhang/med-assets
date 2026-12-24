# Wave 5 · Combined local canonical closeout

The lead authorized one local Wave 5C–5E canonical seal over Wave 5B on `codex/ultrasound-anatomy-wave-5`. The [decision](wave-5-closeout.json) pins the cumulative overlay and its independent review, all visit declarations, their approved exceptions and holds, the predecessor, and the exact allowed route changes. The [delivery record](delivery.json) binds the candidate, local Gallery and Workbench verification, and rollback.

## Playback scope

- 32 Worked visits with 388 registered chapters and 22 ordinary-playback holds. Both Wave 5B abdominal Doppler holds remain in ordinary playback. The two AAA bifurcations, both pregnancy holds, and all ten held normal Echo chapters retain their exact saved addresses. Positive AAA retains 40.7 mm AP and 43.9 mm transverse. Labels describe the verified pregnancy fluid intervals in their selected planes.
- 18 standalone duplex stations and 17 standalone cardiac views. The duplex context and manual-gate limits, unsupported normal Echo M-mode, and three obstructed standalone cardiac traces remain held. The standalone EF of 58% is labeled geometric practice and the acquired EF remains unavailable.
- The plaque and limited carotid reports identify registered geometry and modeled Doppler. The normal Echo 3D locator uses Bones and Cartilage. Its registered report labels the ten ordinary links and describes their blockers without carrying forward their unsupported values.
- The independent review found a collision between the late growth chart's current value and a percentile label. The current value now sits to the left of its plot point. The qualified numbers and frame are preserved.

## Evidence

| Check | Record |
| --- | --- |
| Canonical replay | Independent freezes under different Python hash seeds reproduced the catalog, receipt, three archives and route index. A fresh Gallery reader restore from the cold Wave 5B player verified 9,901 route claims. A different review digest was rejected before output. [Preparation](../../../.artifacts/wave-5-combined-closeout/replay-a/preparation.json) · [Restore](../../../.artifacts/wave-5-combined-closeout/restored/verification.json) · [Draft metadata gate](../../../.artifacts/wave-5-combined-closeout/strict-draft-metadata.log) · [Rejected review](../../../.artifacts/wave-5-combined-closeout/bad-digest.log) |
| Historical requirement rows | 2,037 Wave 5C, 2,160 Wave 5D and 1,480 Wave 5E. The ledgers preserve exact bindings, holds and rows with no verified equivalent. The Wave 5C ledger was qualified at the earlier preparation checkpoint. [5C](../../../.artifacts/wave-5c-closeout-preparation/inventory-final/receipt.json) · [5D and 5E](../../../.artifacts/wave-5-combined-closeout/historical/receipt.json) |
| Browser | Pinned Chromium at 1280×800 and DPR 1. [Canonical replay browser receipt](../../../.artifacts/wave-5-combined-closeout/browser/receipt.json) |
| Wave 5B rollback | Cold portable export verified all 8,171 routes. The legacy freezer rebuilt both archives and the exact original receipt and catalog. [Wave 5B delivery](wave-5b/delivery.json) · [Cold export](../../../.artifacts/wave-5-combined-closeout/rollback.log) · [Archived strict gate](../../../.artifacts/wave-5-combined-closeout/strict-wave5b/receipt.json) |
| Installed Gallery and Workbench | The Gallery manifest and browser, Workbench and repository gates are recorded alongside the installed package. [Strict packed Gallery](../../../.artifacts/wave-5-combined-closeout/strict-packed/receipt.json) · [Workbench build](../../../.artifacts/wave-5-combined-closeout/workbench-build.log) · [Workbench playback](../../../.artifacts/wave-5-combined-closeout/workbench-check.log) · [Workbench assets](../../../.artifacts/wave-5-combined-closeout/workbench-check-assets.log) · [Repository gates](delivery.json) |
| Installed review | The independent Astra High receipt binds its verdict to the exact local commit, reconstructed package and live playback evidence. [Independent review](../../../.artifacts/wave-5-combined-closeout/independent-review.json) |

The delivery record describes the original Wave 5 seal. Its exact decision and Worked receipt resolve at `23465228`. The original replay wrote its receipt, catalog shards and ZIPs to `.artifacts/wave-5-combined-closeout/replay-a/worked-package/`. That scratch path may be absent in a relocated checkout. In the relocated checkout, verify those ZIPs against the current [Worked receipt and restore procedure](../../../experiments/ultrasound-sweep/gallery-worked/README.md#restore-the-playback-packs).

## Replay

Run from the repository root with the local runtime dependencies. Use a fresh scratch destination.

```sh
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/sites/anatomy-gallery/tools"
wave=.artifacts/wave-5e-bundles/wave-gate
previous=.artifacts/wave-5b-closeout
decision=records/campaigns/ultrasound-refinement/wave-5-closeout.json
scratch=.artifacts/wave-5-combined-replay
uv run python -m worked_slicer.canonical "$wave/cumulative" "$previous/packed/release" \
  "$previous/worked-final" "$scratch/prepared" --decision "$decision" \
  --review "$wave/independent/review.json"
node transport/tools/gallery_release.mjs export "$previous/packed/release" \
  --manifest-sha256 18ec1207cd34654a1fbc279b304881554bb21e7a632129e85e56a0d49bc486c0 \
  --output "$scratch/rollback"
uv run python -m worked_slicer.verify_canonical_replay "$scratch/prepared" "$scratch/restored" \
  --baseline-player "$scratch/rollback/ultrasound-player"
```

The [Worked package instructions](../../../experiments/ultrasound-sweep/gallery-worked/README.md) cover restoring the combined archives and rebuilding the Wave 5B archives separately. Each catalog table stays under the indexed size limit and has a digest in the catalog. Packing from those tables reproduced the same Gallery manifest. The [asset map](../../../docs/ultrasound/asset-map.md#inventory-replay-and-checks) gives the strict packed Gallery command. Workbench uses the release manifest to open the exact registered routes and carries the saved historical review frames separately.

The closeout was verified locally on `codex/ultrasound-anatomy-wave-5`. Retain that branch for the exact source revisions named in the delivery and rollback evidence. The compact landing history groups those changes for review. Main integration and public Gallery delivery are separate decisions.
