# Wave 5B · Worked organs

Wave 5B closed locally on 2026-12-01. The canonical Gallery and Workbench register 78 chapters and preserve eight original-playback chapters across all 11 visits. The [lead decision](closeout.json) approves four new chapter-scoped acoustic uses and carries forward the documented task limits. [Local delivery receipt](delivery.json) · [Batch 3 decision](batch-3.md) · [Batch 2 decision](batch-2.md) · [Batch 1 decision](batch-1.md) · [Wave 5 plan](../../../../docs/ultrasound/wave-5-plan.md)

## Canonical local delivery

- The packed Gallery manifest is `18ec1207cd34654a1fbc279b304881554bb21e7a632129e85e56a0d49bc486c0`. The Worked replay reproduced the catalog, receipt and both archives byte-for-byte. The prior Wave 5A seal and Worked package remain available as verified rollback. [Packed manifest](../../../../.artifacts/wave-5b-closeout/packed/release/manifest.json) · [Worked rebuild](../../../../experiments/ultrasound-sweep/gallery-worked/README.md#rebuild-the-canonical-local-packs) · [Rollback verification](../../../../.artifacts/wave-5b-closeout/rollback-verify.log)
- All 2,023 baseline Worked gap rows reconcile to 76 registered primary uses, 407 orientation-only uses, 1,285 legacy gaps with no active equivalent, 234 rows in original-playback holds and 21 task-hold rows. These are part-use rows. [Inventory receipt](../../../../.artifacts/wave-5b-closeout/inventory/receipt.json) · [Exact row ledger](../../../../.artifacts/wave-5b-closeout/inventory/worked-gap-reconciliation.csv)
- The preliminary packed Gallery matched all accepted player routes, and the 188 added or replaced routes matched over HTTP before drawer retirement. The final player changes only the thyroid nodule tour page to remove two duplicate drawers. The dedicated variant comparisons still operate at the saved frame. All 15 Development source links were retired after auditing readers, verifying the maintained targets and rehearsing Git recovery. [Pre-retirement HTTP evidence](../../../../.artifacts/wave-5b-closeout/pre-retirement-http.json) · [Independent review](../../../../.artifacts/wave-5b-closeout/independent/README.md) · [Source retirement audit](../../../../.artifacts/wave-5b-closeout/retirement/README.md)
- Workbench now serves the new manifest through the normal build on port 8874. Its 78 registered links open frame 12 and its eight held links preserve their original acquisition. Both Workbench commands and all 15 maintained Development responses passed. [Workbench evidence](../../../../.artifacts/wave-5b-closeout/workbench-live.json)

## Teaching decisions

The lead accepted these case and delivery decisions on 2026-12-01.

Preserve the findings in the [Worked cases](../../../../experiments/ultrasound-sweep/cases/organs/cases.json). Derive new measurements from the registered acquisition, record before and after values, and keep the saved frame, calipers and impression in agreement. A deliberate change to a finding needs a separate lead decision.

| Visit | What the learner must see | Acceptance |
| --- | --- | --- |
| Thyroid nodule | The right mid-lobe primary lesion is the smooth, solid, hypoechoic, taller-than-wide `worked-r01:worked-nodule` with no echogenic foci. In both dedicated lesion chapters, the learner can select the existing same-scale 3D companion to inspect the irregular `r01:tr5-nodule` and punctate foci. | Reopen the right-long and both dedicated lesion chapters. Verify the saved scan, calipers and seven-point explanation against the smooth lesion. Switch the 3D companion between its two states at the same scale. [Case binding](../../../../experiments/ultrasound-sweep/cases/organs/consumer.json) · [Asset recipe](../../../../models/thyroid_nodule_s1127/README.md) |
| Limited thyroid | On the first left-long view and the angled inferior-pole retry, a registered clavicular barrier casts a shadow. The repeat shifts the shadow. The 3D pose shows the full anatomy for orientation. The scan overlay suppresses tissue tint, outlines and labels behind the shadow. | Reopen each attempt and toggle the overlay. The inferior pole must stay untraceable in grayscale and overlay, and the full-length caliper must stay unavailable. Capture both poses and scan modes. Verify the linked report withholds the left-lobe length and the reported target’s score. A chapter-scoped acoustic exception may be approved at the batch gate when its evidence passes. Hold an unsupported chapter for a geometry decision. [Existing retry](../../../../experiments/ultrasound-sweep/cases/organs/playable-neck-breast.js) |
| Axillary node | The right level I node has focal eccentric cortical thickening and a retained, displaced fatty hilum. The contralateral node has a thin cortex and preserved hilum. | Verify those findings in the right long- and short-axis views and the left comparison before accepting a reused or newly authored variant. [Existing axillary asset scope](../../../../models/axilla_ultrasound/README.md) |

Apply the [accuracy contract](../../../../docs/ultrasound/refinement-spec.md#wave-5-primary-acquisition) to each measured structure. The runtime right-long nodule view needs CT-mask evidence for the gland contour and both lobe-length endpoints (1.5 mm limits), and independent authored cuts for the lesion (0.5 mm limit). Check both endpoints of each saved lesion caliper against the authored reference. Batch 1 needs these nodule checks and the two shadow witnesses in addition to the pilot’s CT and node checks.

Batch 2 registered the [atlas-local bladder states](../../../../models/renal_obstruction_s1233/README.md) into the abdominal scene. The pancreas exception covers exterior orientation. The right-kidney continuous-tissue caliper and Worked breast duct tasks still require their own evidence. [Held teaching tasks](../../../../docs/ultrasound/asset-map.md#held-and-deferred-3d-tasks)

## Batch gates

Use the [Sol handoff](sol-handoff.md) to dispatch the current batch, verify its cumulative overlay and resume after a lead decision.

| Gate | Cumulative opt-in chapters | Control replay |
| --- | ---: | --- |
| 1 · Thyroid nodule and limited window | 21 across 3 visits | 65 remaining organs chapters |
| 2 · Abdomen | 70 across 7 visits | 16 breast and axilla chapters |
| 3 · Breast and axilla | 86 across 11 visits | 324 vascular, pregnancy and echo chapters |

The batches assembled over the [Wave 5A seal](../wave-5a/delivery.json) pinned at `e4d2b3236c8d852bf07942a893ff6adcd6ef882ae41aba7ccab7a4db108beb49`. The campaign started at `1b6d6349`. Each batch preserved the unselected player routes and all 85 [Wave 5A Worked receipt](../../../../.artifacts/wave-5b-closeout/rollback-worked/receipt.json) inputs. The 15 Development compatibility symlinks had separate pins through the batch gates.

At each gate, retain the tested revision, tracked rebuild recipes, retrievable digest-pinned inputs, overlay receipt, independent review and a ledger of resolved and open teaching uses. Reproduce the overlay from those inputs in a fresh output directory. Record accuracy, served chapter and mesh identities, saved-frame playback, missing-mesh recovery, idle timing and control replay. The three thyroid visits must share identical pinned mesh payloads and reject conflicting bytes claimed for a shared route. [Overlay and replay](../../../../experiments/ultrasound-sweep/worked_slicer/README.md)

Each subsequent batch and closeout opens on its own lead decision. At authorized closeout, reconcile all 86 chapter dispositions and preserve any original chapter playback authorized by the lead. Verify served identities before retiring redundant drawers, and check symlink targets and readers before retirement. Reseal Worked and the local packed Gallery and report the strict hydrated inventory delta against the 2,023 baseline gap rows. Merge and publication have separate authorization.
