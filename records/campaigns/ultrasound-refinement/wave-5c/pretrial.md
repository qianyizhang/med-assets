# Wave 5C vascular pretrial

The lead approved the Phase 0 scope, isolated pilot runtime and independent scratch reclamation on 2026-12-01. The campaign is local on `codex/ultrasound-anatomy-wave-5`. The subsequent overnight objective opened full Wave 5C batching in opt-in overlays with independent Astra High review. [Wave 5C decisions](README.md) · [Wave 5 plan](../../../../docs/ultrasound/wave-5-plan.md)

## Frozen starting point

| Input | Identity |
| --- | --- |
| Wave 5B closeout commit | `8c5679da` |
| Packed Gallery manifest | `18ec1207cd34654a1fbc279b304881554bb21e7a632129e85e56a0d49bc486c0` |
| Worked receipt | `1087c2bbe46dad8c8ce389f6a842a2dbda34042b646b8ce5a5fee5783f518cd1` |
| Wave 5C inventory scope | 90 Worked chapters, 18 separate duplex stations, 2,037 baseline gaps |

The 2,037 baseline rows comprise 110 Worked AAA, 1,495 Worked carotid and 432 standalone duplex. [Wave 5 survey](../wave-5-survey.json) · [Wave 5B local delivery](../wave-5b/delivery.json)

## Phase 0

Use indexed hygiene checks, a manifest-keyed portable cache, and version 2 declarations for new pilot records. Keep the existing Wave 5B declarations and acceptance signatures byte-exact. Retroactive declaration compaction and repository-wide ledger reformatting belong to separate work.

- [Indexed guardrails](../../../../transport/repo-hygiene.json) apply size, line count and media checks with shrink-only legacy limits. [Full offline and hydrated gate](../../../../.artifacts/wave-5c-pretrial/phase0-payload-integrity.log) · [AssetKit tests](../../../../.artifacts/wave-5c-pretrial/phase0-assetkit-tests.log) · [AssetKit validation](../../../../.artifacts/wave-5c-pretrial/phase0-assetkit-validate.log) · [Teaching register and scorecard](../../../../.artifacts/wave-5c-pretrial/phase0-assetkit-review.log)
- [Compact authoring](../../../../experiments/ultrasound-sweep/worked_slicer/compact.py) expands runtime pose and CT raster tables to the existing player representation. The representative runtime fixture shrank from 4,115 to 637 lines and reproduced the rendered page byte-for-byte. Both the cached and clean exports verified all 8,171 player routes. The cache clone shares sampled APFS extents. [Extent proof](../../../../.artifacts/wave-5c-pretrial/cache-apfs-proof.json)
- Fresh reproductions matched the frozen Wave 5B Gallery manifest, Worked catalog, receipt and both archives byte-for-byte. [Gallery reproduction](../../../../.artifacts/wave-5c-pretrial/phase0-wave5b-packed-replay.log) · [Worked reproduction](../../../../.artifacts/wave-5c-pretrial/phase0-wave5b-worked-replay.log)
- The independent scratch lane retired five exact duplicate player trees. It kept each pinned recovery tree and verified the live loopback surfaces, retained evidence and both seals after removal. Available space rose by about 1.5 GiB during the operation. [Reclamation receipt](../../../../.artifacts/scratch-reclamation-wave-5b-closeout/README.md)

## Pilot scope

| Slice | Gate |
| --- | --- |
| C0-A | Positive AAA transverse and long section at frame 14, authored exterior calipers against independent cuts, and both incomplete distal windows with shifted registered shadow. Exercise affected and healthy playback with a missing required part. |
| C0-B | Two representative Worked Doppler stations. Tie modeled color and PW to the visible governed lumen and verify withholding for gate, angle, aliasing and mesh failures. Check the positive AAA long-axis color binding where supported. |
| C0-C | Audit all 18 standalone duplex stations, branch correction provenance and contact invariance. Compare the native bilateral atlas with the s1127/atlas hybrid for later Worked carotid placement. Keep tracked-section reconstruction evidence separate from source-anatomy evidence. |

The [pilot assembler](../../../../experiments/ultrasound-sweep/worked_slicer/pretrial.py) adds its routes alongside the original 8,171 player routes. It verifies exact baseline membership and bytes before and after assembly. A failed source or verification check holds the affected use while the other pilot work proceeds.

## Tested candidate

The cached candidate and fresh clean export produced identical route indexes and receipts. The route index SHA-256 is `18b84eefd27f7f313e38bb845ca0fa30a2adb88c24b8d115f493c1979c5fe47a`. All 36 additions served their expected digests. The 8,171 Wave 5B routes retain exact membership and bytes. [Candidate receipt](../../../../.artifacts/wave-5c-pretrial/candidate-final/pilot-receipt.json) · [Clean replay](../../../../.artifacts/wave-5c-pretrial/replay-final-assembly.log) · [Independent identity replay](../../../../.artifacts/wave-5c-pretrial/independent/candidate-identities.json)

| Slice | Observed result |
| --- | --- |
| C0-A · Positive AAA | The largest sampled external AP chord is 40.66 mm. The retimed saved transverse and long-axis views agree at frame 14. The transverse width at that station is 43.87 mm. The legacy illustrative values are 43 mm AP and 46 mm transverse. The first long-axis implementation selected one wall interval and reported wall thickness. The corrected outer chord uses the exterior intersections and matches the independent saved-plane endpoints. [Registration reference](../../../../.artifacts/wave-5c-pretrial/aaa/positive-reference.json) |
| C0-A · Limited windows | The two legacy poses exposed the distal target. Registered replacements for the anterior and left-oblique approaches obscure the same native target in all 58 modeled frames. Independent target probes stayed dark in grayscale and overlay, and both reports withhold the distal caliper. [Native gas and window reference](../../../../.artifacts/wave-5c-pretrial/aaa/indeterminate-reference.json) |
| C0-B · Model color and PW | The CCA and proximal ICA jet stations at frame 14 use in-lumen, 58° gates and preserve their respective authored velocity envelopes. Negative checks reject out-of-lumen, invalid-angle, aliased and missing-lumen readings. The same-pose hidden/visible transition rechecks current visibility independently of its geometry cache. The cross-visit ICA/CCA ratio remains held. An independent synthetic same-visit fixture checks the ratio helper. [Carotid station evidence](../../../../.artifacts/wave-5c-pretrial/doppler-browser-final/browser-review.json) · [Visibility transition](../../../../.artifacts/wave-5c-pretrial/independent/doppler-transition-final.json) |
| C0-B · AAA color compatibility | A separate steered frame 7 on `sac-long-axis` displays a modeled directional color signal within the patent channel. The independent mask check found zero outside-lumen or mural color. The probe supplies no PW measurements. Frame 14 retains the saved external AP caliper. [Color browser receipt](../../../../.artifacts/wave-5c-pretrial/aaa/color-browser.json) |
| C0-C · Bilateral duplex | Verified all 18 stations, 656 acquisition payloads, 297 matching first skin hits, and the 3.36 mm authored fork correction. The corrected reconstruction matched its historical metrics and retained its separate source comparison. The s1127 archive has bilateral native subclavian masks. It also has bilateral native CCA masks and separately governed CT-traced IJV exports. The inspected source has no separate ICA, ECA or vertebral labels or verified cross-subject transform. Standalone playback and volume review ran in an isolated stage. [Duplex audit and caseframe recommendation](../../../../.artifacts/wave-5c-pretrial/duplex/README.md) |

Pinned Chromium reopened all six frame-14 chapters, checked saved reports and controls, and passed the five missing-mesh retries. The worst pilot chapter p95 was 7.4 ms and the longest sampled frame was 8.0 ms. Two representative, byte-unchanged Wave 5B controls passed the same timing thresholds. [Cumulative browser receipt](../../../../.artifacts/wave-5c-pretrial/candidate-final-browser/browser.json) · [Per-chapter idle timing](../../../../.artifacts/wave-5c-pretrial/candidate-final-timing/browser.json)

The ordinary proximal and mid-aorta stations retained identical scan pixels while both required positive-pilot meshes were blocked. The indexed offline and hydrated payload gates passed on the authored pilot records. The independent reviewer recommends acceptance for the six scoped pilot chapters and records the remaining choices for scaling. [Healthy-station check](../../../../.artifacts/wave-5c-pretrial/healthy-proximal.json) · [Repository gates](../../../../.artifacts/wave-5c-pretrial/pretrial-payload-integrity.log) · [Independent pretrial review](../../../../.artifacts/wave-5c-pretrial/independent/README.md)

## Replay

Use the [AAA evidence recipe](../../../../experiments/ultrasound-sweep/worked_slicer/pretrial_visits/aaa-positive/README.md) and [carotid evidence recipe](../../../../experiments/ultrasound-sweep/worked_slicer/pretrial_visits/carotid-normal/README.md) with the pinned local source and dependency versions. Expand the compact declarations with the isolated assembler. The cache is the default. Use `--clean-export` for an independent replay. Serve the completed candidate root on loopback and verify the named routes in the pilot receipt. The candidate stays separate from the canonical Gallery and Workbench.

## Lead gate

Astra High selected the Worked carotid frame and cleared AAA dispatch under the overnight objective. The lead still owns canonical adoption of the updated AAA values and the proposed acoustic and signal scopes. Keep the two held abdominal Doppler chapters in a separate follow-up. [Overnight decision record](README.md)
