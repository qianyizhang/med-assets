# Wave 5B Batch 2 · Abdomen gate

The cumulative opt-in candidate registers 63 of the 70 scheduled chapters across seven visits. The four abdomen visits contribute 42 registered chapters. Seven chapters retain ordinary playback at their saved links and are held for the exact tasks below. The lead approved Batch 1 and opened Batch 2 on 2026-12-01. [Batch 1 decision](batch-1.md#lead-decision) · [Campaign](README.md)

## Candidate

| Item | Identity |
| --- | --- |
| Tested implementation | `ba3eea799a111ddcae983c44011d584a83cb0f8a` on `codex/ultrasound-anatomy-wave-5` |
| Wave 5A packed manifest and rollback | `e4d2b3236c8d852bf07942a893ff6adcd6ef882ae41aba7ccab7a4db108beb49` · [Wave 5A delivery](../wave-5a/delivery.json) |
| Batch 1 lead-approved route index | `d4451ce02ce35024fb0f4c632490e1c0b3b860afbb4900cff66c04fc22958501` |
| Batch 2 route index | `1d7616efb9c26177985ea95400af31734341321376f496287a6e304a0626f66f` · [Route and payload digests](../../../../.artifacts/wave-5b-bundles/batch-2/candidate/routes.json) |
| Batch 2 receipt | `116013df57c4b75a8ec3331924062d40fe60d6fd9401f27faea93342fe55ce77` · [Seven visit declarations and routes](../../../../.artifacts/wave-5b-bundles/batch-2/candidate/overlay-receipt.json) |

A separate fresh assembly reproduced the route index and receipt byte-for-byte. The overlay preserves the exact membership and bytes of 7,995 baseline routes and replaces only the three documents per selected visit. The exact frozen sweep bytes also supply the held chapter aliases. The 85 Worked receipt inputs and 15 Development links passed separately. [Assembly](../../../../.artifacts/wave-5b-bundles/batch-2/candidate-assembly.log) · [Fresh replay](../../../../.artifacts/wave-5b-bundles/batch-2/replay-assembly.log) · [Frozen-input checks](../../../../.artifacts/wave-5b-bundles/batch-2/checks/final-inputs.json)

## Teaching disposition

| Visit | Registered task and remaining scope |
| --- | --- |
| Biliary stone | The same registered section shows both stone positions and a 14.18 mm projected shift. Both anterior-wall chords read 1.8 mm, compared with the schematic 2 mm. The transverse view retains the bright echo and posterior shadow. The acquired duct comparison remains separate. [Biliary scope and evidence](../../../../experiments/ultrasound-sweep/worked_slicer/visits/abdomen-biliary-stone/README.md) |
| Renal obstruction | Right hydronephrosis persists in the same longitudinal plane after voiding. The prevoid and postvoid bladder envelopes share a rigid native neck registration. Left renal length is 97.9 mm, compared with the schematic 113 mm. Sagittal grayscale shows visible prevoid fluid, and overlay and pose support dome-to-neck tracing. Posterior wall layers, bilateral UVJ localization, quantitative right cortex thickness and a continuous right pole-to-pole caliper remain held. [Renal scope and evidence](../../../../experiments/ultrasound-sweep/worked_slicer/visits/abdomen-renal-obstruction/README.md) |
| Abdominal survey | Native CT supports the selected paired organ and vessel stations and the new splenic tail window. Aortic AP is 19.9 mm, compared with the schematic 18 mm. Liver, spleen and left renal long-axis spans and the normal anterior gallbladder wall remain unavailable where the acquired views or labels cannot support them. The right renal orientation chord crosses the medial recess. The r02 pancreas surface supports exterior orientation. Its raw body-section contour exceeds the 1.5 mm accuracy gate. [Shared station and caliper ledger](../../../../experiments/ultrasound-sweep/worked_slicer/visits/abdomen-survey/README.md) |
| Limited pancreas | The two native bowel-gas windows keep the head visible. The projected shadow shifts 4.75 mm at 110 mm depth. Across both timelines the sampled body and in-field tail stay obscured in grayscale and overlay. The report withholds their characterization and measurements. The full r02 surface remains in the pose view for orientation. [Paired shadow proof](../../../../.artifacts/wave-5b-bundles/batch-2/survey/final/abdomen-limited-pancreas/abdomen-accuracy.json) |

### Held chapters

| Exact chapter and visits | Evidence required |
| --- | --- |
| `abd-cbd` in biliary stone, survey and limited pancreas | A registered extrahepatic lumen and independent inner-wall endpoints for the original 4 mm measurement. The available acquired comparison shows another subject. |
| `bladder-uvj` in renal obstruction | Bilateral ureterovesical-junction geometry in the same pelvic frame as the bladder envelope. |
| `abd-left-liver` in survey | A shared native and fitted subxiphoid window with the left portal landmark. The bounded pose search found no match. |
| `abd-portal-doppler` in survey | A binding between the native portal geometry, sample beam and gate, and the illustrated hepatopetal signal. |
| `abd-hepatic-vein-doppler` in survey | Native hepatic-vein geometry or a registered governed substitute, plus an independent binding between the beam, gate and phasic trace. The distinct authored confluence remains an orientation companion. |

### Lead decision

On 2026-12-01 the lead approved the scoped `1d7616ef` overlay and the five acoustic exceptions below, carried the seven held chapters into Batch 3, and gave Go for Batch 3. Carry-forward keeps the exact teaching limits and original playback for those chapters. Canonical closeout requires its own decision and recorded dispositions of the open uses.

| Part and scope | Exact chapters | Evidence |
| --- | --- | --- |
| Mobile calculus posterior acoustic shadow | `biliary-stone-supine`, `biliary-stone-transverse`, `biliary-stone-roll` | The exact authored stone geometry supplies the bright first return and obscured posterior pixels. Separate ray references cover both positions and the short-axis view. [Biliary scope and evidence](../../../../experiments/ultrasound-sweep/worked_slicer/visits/abdomen-biliary-stone/README.md) |
| Registered bowel-gas acoustic visibility | `abd-pancreas-limited`, `pancreas-retry` | The pinned native CT and gut labels supply the barrier. Independent probes expose the visible head and conceal the body and in-field tail in both scan modes. [Shadow gate](../../../../.artifacts/wave-5b-bundles/batch-2/survey/final/abdomen-limited-pancreas/abdomen-accuracy.json) |

The 17 accepted Batch 1 exceptions retain their original scope. The established pancreatic exterior orientation and right-kidney caliper limits remain in force. Whole-chapter and task-level holds need a recorded disposition before canonical closeout.

## Verification

| Gate | Result |
| --- | --- |
| Independent review | Passed 42 registered abdomen acquisitions and seven ordinary retained chapters on route index `1d7616ef`. No additional chapter hold emerged. Review SHA-256 `9d1ac98fb7cf5c978394336a9d956207f30830cee8d7d6304f36fa018dad9d4d`. [Independent review](../../../../.artifacts/wave-5b-bundles/batch-2/independent-review.md) |
| Native accuracy | Registered CT contour and caliper endpoint tasks passed the separate 1.5 mm limits. Authored contours and endpoints passed 0.5 mm. The survey liver p95 of 1.495 mm is close to the 1.5 mm limit. Pancreas orientation and the continuous right renal caliper retain their documented scopes. [Biliary](../../../../.artifacts/wave-5b-bundles/batch-2/candidate/verification/abdomen-biliary-stone/abdomen-accuracy.json) · [Renal](../../../../.artifacts/wave-5b-bundles/batch-2/candidate/verification/abdomen-renal-obstruction/abdomen-accuracy.json) · [Survey](../../../../.artifacts/wave-5b-bundles/batch-2/candidate/verification/abdomen-survey/abdomen-accuracy.json) · [Limited pancreas](../../../../.artifacts/wave-5b-bundles/batch-2/candidate/verification/abdomen-limited-pancreas/abdomen-accuracy.json) |
| Saved playback | Pinned Chromium 153.0.8010.12 at 1280 × 800, DPR 1, reopened 63 registered frame-12 chapters and exercised overlay, orbit, playback, and report links. Required mesh failure and retry passed in each visit. The 16 unselected controls and all seven held baseline pixel comparisons passed. [Browser evidence](../../../../.artifacts/wave-5b-bundles/batch-2/candidate/verification/browser.json) |
| Idle timing | The worst chapter p95 was 13.5 ms and the slowest observed frame was 20.3 ms, within the 16 and 33 ms limits. Verification receipt SHA-256 `c276643228427ccc3da0887a40348c7452de1f9d77cf97df86bc88c960d15cf2`. [Per-chapter timings](../../../../.artifacts/wave-5b-bundles/batch-2/candidate/verification/verification.json) |
| Workbench | The ordinary Wave 5A build passed. The live opt-in build used `ba3eea79` with clean build inputs and passed `check` and `check-assets` at port 8874. Coverage matched all 63 registered chapters and seven holds. Every chapter, accuracy and verification link matched the served bytes on port 8875. [Baseline build](../../../../.artifacts/wave-5b-bundles/batch-2/workbench-baseline.log) · [Opt-in build](../../../../.artifacts/wave-5b-bundles/batch-2/workbench-overlay-build.log) · [Live links](../../../../.artifacts/wave-5b-bundles/batch-2/checks/workbench-live-links.log) · [Workbench check](../../../../.artifacts/wave-5b-bundles/batch-2/checks/workbench-check.log) · [Assets check](../../../../.artifacts/wave-5b-bundles/batch-2/checks/workbench-check-assets.log) |
| Rejection checks | Separate biliary and renal replays rejected forged caliper endpoint references. The displayed probe checks reject overlay leakage. Shared route collisions reject different bytes. The early survey browser check matched an unavailable label before chapter navigation completed. The final check waits for the affected chapter to attach before testing its unavailable calipers. [Biliary negative replay](../../../../.artifacts/wave-5b-bundles/batch-2/biliary/reference-negative.log) · [Renal negative replay](../../../../.artifacts/wave-5b-bundles/batch-2/renal/wrong-ref-replay.log) · [Early behavior log](../../../../.artifacts/wave-5b-bundles/batch-2/integration-behavior.log) |
| Repository | Offline, hydrated payload integrity, AssetKit tests, and 30 exact hydrated abdomen ports and four visit declarations passed. Normal hooks and scoped Ruff and Node tests passed. [Offline](../../../../.artifacts/wave-5b-bundles/batch-2/checks/offline-preflight.log) · [Payloads](../../../../.artifacts/wave-5b-bundles/batch-2/checks/payload-integrity.log) · [AssetKit tests](../../../../.artifacts/wave-5b-bundles/batch-2/checks/assetkit-tests.log) · [Ports](../../../../.artifacts/wave-5b-bundles/batch-2/checks/assetkit-ports.log) |

## Replay inputs

Use the [pinned slicer environment](../../../../experiments/ultrasound-sweep/worked_slicer/README.md), a hydrated checkout and the preserved [Wave 5A seal](../wave-5a/delivery.json). Set `S1233_CASE` to the digest-matching native case obtained through the [sweep source instructions](../../../../experiments/ultrasound-sweep/README.md#replay). The [common s1233 recipe](../../../../experiments/ultrasound-sweep/worked_slicer/prepare_abdomen_inputs.py) rebuilds the pinned grid and material volume. The visit declarations pin the separate references, exact exports and derived media, including the copied Batch 1 claims in the cumulative batch bundle.

Use the [Batch 1 cumulative command pattern](batch-1.md#replay) with all seven declarations. Add `abdomen-biliary-stone`, `abdomen-renal-obstruction`, `abdomen-survey` and `abdomen-limited-pancreas` under the same visit root. Use `.artifacts/wave-5b-bundles/batch-2` for `--batch-bundle`, and use a separate fresh output for replay. The registered candidate and independent evidence stay in the ignored batch bundle. The campaign branch is the local integration point.
