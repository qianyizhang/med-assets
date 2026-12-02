# Wave 5C · Canonical closeout preparation

The December 2 lead decision approved the independently reviewed chapter and station exceptions at their recorded scopes. It authorized a local replay on `codex/ultrasound-anatomy-wave-5` and reserved a separate Go for resealing. The [per-wave decision](closeout-preparation.json) pins the accepted overlay, independent review, Wave 5B predecessor, exact source declarations and permitted HTML edits. [Overnight handoff](../wave-5-overnight-summary.md) · [Wave gate](gate.md)

The prepared player opens the six registered vascular visits and the 18 standalone bilateral duplex stations from the Worked indexes. The plaque Limits now identify registered vascular and plaque geometry with modeled Doppler. The positive AAA saved acquisition keeps the 40.7 mm AP and 43.9 mm transverse calipers. Both held AAA bifurcation chapters open their original frame-14 playback. Distal localization and manual PW scope remain held where the review withheld them.

## Verification

| Check | Result |
| --- | --- |
| Historical inventory | Accounted for all 2,037 rows, including 1,605 Worked and 432 standalone duplex rows. 823 rows have qualified or contextual bindings, 33 retain ordinary-playback or task holds, and 1,181 remain documented gaps without a supported binding for that historical use. [Row ledger](../../../../.artifacts/wave-5c-closeout-preparation/inventory-final/gap-reconciliation.csv) · [Inventory receipt](../../../../.artifacts/wave-5c-closeout-preparation/inventory-final/receipt.json) |
| Canonical Worked replay | Two independent freezes produced identical receipts, catalog, archives and route indexes. A fresh restore through the Gallery Worked reader verified 9,181 route claims across 9,172 files. The freezer rejected a review with the wrong digest before creating a package. [Preparation receipt](../../../../.artifacts/wave-5c-closeout-preparation/replay-final/preparation.json) · [Restore receipt](../../../../.artifacts/wave-5c-closeout-preparation/restored-final/verification.json) · [Rejected input](../../../../.artifacts/wave-5c-closeout-preparation/rejected.log) |
| Browser | Chrome for Testing 153.0.8010.12 opened the plaque visit and duplex stations using keyboard navigation. The two AAA holds matched their original frame-14 player addresses. The browser verified the positive calipers and both sides of the duplex selector. With the plaque CCA mesh missing, the dependent headline and ipsilateral ratio withdrew. Retry restored the report and its ratio while preserving the healthy side. [Browser receipt](../../../../.artifacts/wave-5c-closeout-preparation/browser.json) |
| Wave 5B rollback | The cold portable export verified 8,171 routes from manifest `18ec1207cd34654a1fbc279b304881554bb21e7a632129e85e56a0d49bc486c0`. The legacy freezer also reproduced the installed Wave 5B catalog, receipt and both archives byte for byte. Its archived backing choices remain pinned as the AssetKit inventory grows. [Rollback export](../../../../.artifacts/wave-5c-closeout-preparation/rollback.log) · [Wave 5B delivery](../wave-5b/delivery.json) |

The prepared route index is `4278a8dc3d9d026f9e6a1bb5fef57c78eeb4cd7cb7c539884bdbff78212382d9`. The prepared Worked receipt is `9b8e51745101cfd66f16ba01700b0d40e9680504bdb2be75b8ef3d3a313d8f01`. The historical row ledger is `6d04d5e0d0c0f714b3d9c8ff0f93809bc63434152cce5f0b06db7e4f04485ee2`.

## Replay

Run from the repository root at the historical checkpoint `ecd3a05a`. Choose a fresh scratch path. The historical CSV must match the [baseline survey](../wave-5-survey.json).

```sh
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/sites/anatomy-gallery/tools:$PWD/lib:$PWD/src/assetkit/src"
scratch=.artifacts/wave-5c-preparation-replay
overlay=.artifacts/wave-5c-bundles/batch-3/cumulative
review=.artifacts/wave-5c-bundles/batch-3/independent/wave-gate.json
decision=records/campaigns/ultrasound-refinement/wave-5c/closeout-preparation.json
previous=.artifacts/wave-5b-closeout
uv run python -m worked_slicer.canonical "$overlay" "$previous/packed/release" \
  "$previous/worked-final" "$scratch/prepared" --decision "$decision" --review "$review"
uv run python -m worked_slicer.verify_canonical_replay "$scratch/prepared" "$scratch/restored"
uv run python -m worked_slicer.wave5c_inventory "$scratch/prepared" \
  .artifacts/ultrasound-asset-governance/chapter-asset-inventory.csv "$decision" "$overlay" \
  .artifacts/wave-5c-bundles/batch-2/neck/saved-section-intersections.json "$scratch/inventory"
node transport/tools/gallery_release.mjs export "$previous/packed/release" \
  --manifest-sha256 18ec1207cd34654a1fbc279b304881554bb21e7a632129e85e56a0d49bc486c0 \
  --output "$scratch/rollback"
```

## Reseal gate

This was a scratch checkpoint at `ecd3a05a`. The lead later authorized one combined Wave 5C–5E seal over Wave 5B. That scope includes the inventory and release gates for both standalone namespaces and the canonical Workbench links. [Combined decision and verification](../wave-5-closeout.md)
