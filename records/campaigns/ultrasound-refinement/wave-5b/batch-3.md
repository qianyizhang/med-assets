# Wave 5B Batch 3 · Breast and axilla gate

The verified cumulative local candidate registers 78 of 86 chapters across 11 visits. Batch 3 adds 15 registered chapters and retains the original axillary-tail exercise. Seven previously approved carry-forward chapters retain their original playback. [Batch 2 decision](batch-2.md#lead-decision) · [Campaign](README.md)

## Candidate

| Item | Identity |
| --- | --- |
| Dispatch revision | `daf39b0c` |
| Tested implementation | `7ae021afb76da607b0fd3c6517676ee002a3a724` on `codex/ultrasound-anatomy-wave-5` |
| Wave 5A packed manifest and rollback | `e4d2b3236c8d852bf07942a893ff6adcd6ef882ae41aba7ccab7a4db108beb49` · [Wave 5A delivery](../wave-5a/delivery.json) |
| Batch 3 route index | `196644ee3e72ae9d1976d9f0b42df28d3711ba0102021b8a4b99964112915158` · [Exact routes and payloads](../../../../.artifacts/wave-5b-bundles/batch-3/candidate-final/routes.json) |
| Batch 3 receipt | `7018eb8b0da2a689a7a5526b5061d8041321036a218188db846c5396d8436f51` · [Visit and route receipt](../../../../.artifacts/wave-5b-bundles/batch-3/candidate-final/overlay-receipt.json) |
| 324 regional controls | `499530b39b1ad72c99672fe5e695c009bf944ae873bd3b0866d19cbdf38d5cba` · [Saved playback pins](../../../../.artifacts/wave-5b-bundles/batch-3/regional-controls.json) |

Fresh output reproduced the route index and receipt byte-for-byte. The overlay preserves the exact membership and bytes of 7,983 baseline routes. The 85 Worked receipt inputs and 15 Development compatibility links matched their pins. [Fresh assembly](../../../../.artifacts/wave-5b-bundles/batch-3/replay-final-assembly.log) · [Frozen-input check](../../../../.artifacts/wave-5b-bundles/batch-3/checks/frozen-inputs.json)

## Teaching disposition

| Visit | Registered scope and limits |
| --- | --- |
| Supplemental screening | Seven saved views use the bilateral HRA survey surface for the overview, upper, central and lower passes. The overview shows the planned scan direction. In `breast-screen-right-0` and `breast-screen-left-0`, qualification covers visible layers and pectoralis. Native glandular axillary-tail localization remains open. The registered passes support regional orientation within the modeled negative survey. [Survey slice evidence](../../../../.artifacts/wave-5b-bundles/batch-3/survey/README.md) |
| Retroareolar cyst | Native left radial and antiradial stations show the same smooth 12 × 10 × 8 mm anechoic cyst with posterior enhancement. All three saved calipers and BI-RADS 2 agree. The right-sided reference remains a distinct orientation scene. The linked report withholds the registered dimensions while the cyst asset is unavailable and restores them after retry. [Cyst record](../../../../experiments/ultrasound-sweep/worked_slicer/visits/breast-retroareolar-cyst/README.md) |
| Axillary node | The right level I node shows 5.0 and 4.9 mm focal anterior cortex on the two axes, a retained deeper hilum, and 28.0 mm long axis. The independently seated left comparator has a 2.7 mm anterior cortex and preserved hilum. The standalone reference stays separate. [Axillary visit record](../../../../experiments/ultrasound-sweep/worked_slicer/visits/breast-axillary-node/README.md) |
| Limited window | The adjacent left breast view orients the papilla. Two registered incomplete retroareolar efforts show a 3.64 mm shift in the simulated papillary shadow and keep the hidden target out of grayscale and overlay. The report preserves BI-RADS 0 and withholds lesion dimensions. [Limited view and evidence](../../../../.artifacts/wave-5b-bundles/batch-3/survey/README.md#verification) |

### Whole-chapter and task holds

- New whole-chapter hold `axillary-tail-diagnostic`. The HRA source cannot establish continuous glandular tail coverage and the full posterior context. The original saved exercise remains available.
- The seven Batch 2 holds retain their exact original playback. [Approved carry-forward and requirements](batch-2.md#held-chapters)
- Both screening upper stations have a narrower named scope. Their native glandular tail localization, Worked duct orientation and tracing, and any lumen continuity or patency claim remain open. The 12,000-triangle allowance applied to the reviewed standalone duct exports and named uses. [Duct evidence and scope](../../../../models/breast_ultrasound/README.md#wave-5a-standalone-displays)
- The registered cases carry forward earlier task-level limits, including the pancreas exterior-orientation scope and the continuous right-kidney caliper hold. [Batch 2 teaching disposition](batch-2.md#teaching-disposition)

### Exceptions reviewed at the Batch 3 gate

| Part and scope | Exact chapters | Evidence |
| --- | --- | --- |
| Simple-fluid posterior enhancement | `breast-cyst-radial`, `breast-cyst-anti` | The closed fluid envelope supports dark interior probes and a brighter posterior band in both saved planes. The disabled-enhancement control preserves geometry and removes the demonstrated effect. [Cyst reference and raster evidence](../../../../experiments/ultrasound-sweep/worked_slicer/visits/breast-retroareolar-cyst/README.md) |
| Left papillary acoustic shadow | `breast-retro-limited`, `breast-retro-limited-repeat` | Closed native papilla geometry defines the two modeled shadow masks. Independent in-field probes preserve visible tissue beside the shielded region. [Limited slice evidence](../../../../.artifacts/wave-5b-bundles/batch-3/survey/README.md) |

The 17 thyroid exceptions and five abdomen exceptions already have lead approval for their named uses. See the lead decision below for the four acoustic proposals and eight whole-chapter holds. Any authorized reseal must account for all 86 chapter dispositions and reconcile the 2,023 baseline Worked gap rows.

## Independent review

The independent reviewer reopened every new saved chapter and the original axillary-tail exercise using the exact candidate. The eight new mesh exports each cleared fidelity, form, readability and economy for their scoped tasks. The reviewer supports the four proposed acoustic uses and the axillary-tail hold. The independent report SHA-256 is `83bf7a0f7acf46817bce4a723cc18e2fcd41dbfebc6d589a3866fdf4a482311c`. Its browser receipt SHA-256 is `637c07d9dc573603ed8c1f191e2b7f4c3c6c86b541a72225aba16bc3d07f1fc3`. [Independent verdict and captures](../../../../.artifacts/wave-5b-bundles/batch-3/independent-review.md) · [Independent browser receipt](../../../../.artifacts/wave-5b-bundles/batch-3/independent/candidate-final/browser-review.json)

## Verification

| Check | Result |
| --- | --- |
| Native authored checks | Passed saved-cut limits with maxima of 0.033 mm for the cyst, under 0.05 mm for axillary morphology, 0.050 mm for survey and 0.153 mm for the limited breast passes. The cyst and axillary measured endpoints pass the 0.5 mm limit. Deliberately altered endpoints, disabled enhancement and wrong pins were rejected by their owning checks. [Native checks and saved-frame captures](../../../../.artifacts/wave-5b-bundles/batch-3/candidate-final/verification/) |
| Runtime playback and recovery | Passed all 78 registered saved chapters at frame 12 in Chromium 153.0.8010.12 at 1280 × 800, DPR 1. Checked both scan modes, orbit, playback, reports and required-mesh retry in all 11 visits. All eight held chapters replayed the frozen ordinary acquisition. All 324 vascular, pregnancy and echo controls matched their saved scan pins. Browser receipt SHA-256 `a762a4a44bfc63bab1690b10a9cbc210966c977d08fbdfc79d3d79cff4c63348`. [Browser evidence](../../../../.artifacts/wave-5b-bundles/batch-3/candidate-final/verification/browser.json) |
| Idle timing | A worst chapter p95 of 8.3 ms and a worst frame of 10.6 ms pass the 16 ms and 33 ms limits. Verification SHA-256 `ff91a3063ad18d5c83c99c577f79a4534da5cd22e8bcb1957b04e2ea1c58d912`. [Per-chapter timings and accuracy identities](../../../../.artifacts/wave-5b-bundles/batch-3/candidate-final/verification/verification.json) · [Gate log](../../../../.artifacts/wave-5b-bundles/batch-3/candidate-final-verification.log) |
| Workbench | Both the ordinary Wave 5A build and the opt-in build passed. The opt-in build used `7ae021af` with clean build inputs. Live `check` and `check-assets` passed on port 8874. All 78 chapter links and 15 accuracy links matched the exact served bytes on port 8875. All eight hold dispositions, the assembly receipt and the verification receipt matched. [Opt-in build](../../../../.artifacts/wave-5b-bundles/batch-3/workbench-overlay-build.log) · [Live link checks](../../../../.artifacts/wave-5b-bundles/batch-3/checks/workbench-live-links.log) · [Workbench check](../../../../.artifacts/wave-5b-bundles/batch-3/checks/workbench-check.log) · [Assets check](../../../../.artifacts/wave-5b-bundles/batch-3/checks/workbench-check-assets.log) |
| Repository | Offline, hydrated LFS payload integrity, AssetKit tests and the native ports and visit declarations passed. The exact port scan included the 20 hydrated breast and axilla entries and four new visit declarations. [Payload and offline checks](../../../../.artifacts/wave-5b-bundles/batch-3/checks/payload-integrity.log) · [AssetKit tests](../../../../.artifacts/wave-5b-bundles/batch-3/checks/assetkit.log) · [Port and visit checks](../../../../.artifacts/wave-5b-bundles/batch-3/checks/assetkit-ports.log) |

A provisional fat binding altered the frozen standalone AssetKit record and the ordinary Workbench rejected its digest. The dedicated Worked fat owner restored the exact standalone inputs and the baseline Workbench passed. A separate screening smoke test exposed full-mesh serialization on redraw. Comparing only legend labels and colors removed that work while preserving the rendered geometry. [Ordinary Workbench](../../../../.artifacts/wave-5b-bundles/batch-3/workbench-baseline-rerun.log) · [Worked fat owner](../../../../models/breast_worked_fat/README.md)

## Rebuild and controls

Use the [pinned slicer environment](../../../../experiments/ultrasound-sweep/worked_slicer/README.md), hydrated governed exports and the preserved packed Wave 5A seal. Set `S1233_CASE` and `HRA_SKIN` to their digest-matching native sources. The [HRA freeze recipe](../../../../experiments/ultrasound-sweep/worked_slicer/prepare_hra_inputs.py) validates the focused and survey source identities and common scale. Specific placements and tissue profiles are pinned in the individual declarations. The new fat owner preserves the frozen standalone breast record. [Worked fat recipe and economy trial](../../../../models/breast_worked_fat/README.md)

Use the [Batch 1 command pattern](batch-1.md#replay) with all 11 declarations. Pass the common thyroid trial bundle as `--bundle` and `.artifacts/wave-5b-bundles/batch-3` as `--batch-bundle` to both commands. The cumulative bundle contains all prior immutable claims and the new HRA evidence. Add these arguments to verification:

```sh
--regional-controls .artifacts/wave-5b-bundles/batch-3/regional-controls.json \
--regional-controls-sha256 499530b39b1ad72c99672fe5e695c009bf944ae873bd3b0866d19cbdf38d5cba
```

The [control request builder](../../../../experiments/ultrasound-sweep/worked_slicer/prepare_control_request.py) verifies a portable Wave 5A export against the independent manifest pin and lists the 21 unselected tours. [Control capture](../../../../experiments/ultrasound-sweep/worked_slicer/freeze_controls.mjs) opens their saved chapter links and freezes the 324 scan identities in pinned Chromium. The regional receipts and decisive browser witnesses stay with the batch through closeout.

## Lead decision

On 2026-12-01 the lead accepted the exact Batch 3 overlay and gave Go for canonical local closeout. The decision approves both left cyst posterior-enhancement uses with the closed fluid envelope and disabled-enhancement control, and both left papillary shadow uses with the closed native papilla barrier. The ledger carries all eight original-playback holds, the pancreas r02 exterior scope, the continuous right-kidney caliper hold, and the Worked duct and native glandular axillary-tail limits. [Canonical decisions](closeout.json)
