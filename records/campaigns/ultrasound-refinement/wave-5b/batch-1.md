# Wave 5B Batch 1 · Thyroid gate

The local opt-in candidate covers all three thyroid visits and their 21 saved chapters. The lead approved Batch 1 and opened Batch 2 on 2026-12-01. The [campaign record](README.md) owns the current batch status.

## Candidate

| Item | Identity and evidence |
| --- | --- |
| Campaign checkout at dispatch | `3a94e2405ca5e6fbc73eb1809df852664ccceff5` |
| Tested implementation | `95b2628bd550b7388c532771ab73f27cdc5de0be` on `codex/ultrasound-anatomy-wave-5` |
| Wave 5A manifest and rollback | `e4d2b3236c8d852bf07942a893ff6adcd6ef882ae41aba7ccab7a4db108beb49` · [Wave 5A delivery](../wave-5a/delivery.json) |
| Final route index | `d4451ce02ce35024fb0f4c632490e1c0b3b860afbb4900cff66c04fc22958501` · [exact route and payload digests](../../../../.artifacts/wave-5b-bundles/batch-1/candidate-report/routes.json) |
| Overlay receipt | `fd41de41a778b52faf4c2cb15d91f1c135a22d2330b590d930680a19232fbd6e` · [three declarations, nine replacements and 30 added routes](../../../../.artifacts/wave-5b-bundles/batch-1/candidate-report/overlay-receipt.json) |

A second fresh assembly reproduced the route index and overlay receipt byte-for-byte. The overlay replaces three documents per selected visit. All 8,007 other baseline player routes matched their exact membership and bytes. The 85 Worked receipt fingerprints and the 15 Development compatibility links passed separate checks. [Fresh assembly](../../../../.artifacts/wave-5b-bundles/batch-1/replay-report-assembly.log) · [Baseline input freeze](../../../../.artifacts/wave-5b-bundles/batch-1/preflight.json)

## Teaching disposition

| Visit | Resolved uses and remaining limits |
| --- | --- |
| `thyroid-normal` | All six pilot uses and their accepted measurements replayed. Prior diffuse-interface approvals apply to their six named chapters. [Pilot decision](../wave-5b-trial/README.md#lead-decision) |
| `thyroid-nodule` | The superior survey clears the lesion and shows all five gland calipers. The registered survey changes the gland readings, including right width/AP from 20.7/15 to 13.6/25.1 mm in the new oblique plane. Right-long shows the smooth lesion within both lobe endpoints. Left-long and three nodal chapters reuse the approved pilot poses. Both dedicated cuts show the same smooth lesion, with 8.0 mm width, 11.0 mm AP and 14.0 mm length. The same-scale companion switches to the irregular margin and punctate foci while preserving the smooth lesion's measurements and seven-point explanation. The linked impression suppresses the size-based assessment during a missing nodule mesh and restores it on retry. [Poses, caliper changes and recipe](../../../../lessons/ultrasound-anatomy/visits/thyroid-nodule/README.md) |
| `thyroid-limited` | The transverse, right-long and three nodal chapters reuse pilot acquisitions. Both left-long attempts retain the full gland in the pose view. The registered clavicular shadow shifts 5.57 mm at 45 mm depth, masking the inferior pole in grayscale and overlay across the two scrub ranges. Left-lobe length and target TI-RADS remain unassigned. [Pose and caliper ledger](../../../../.artifacts/wave-5b-bundles/batch-1/limited/README.md) |

### Lead decision

On 2026-12-01 the lead approved the tested `d4451ce0` overlay, all 17 chapter-scoped exceptions below, and Go for Batch 2. The approved exception wording keeps the two uses of the left clavicle shadow within their recorded scrub ranges and limits strap muscle to diffuse context. Batch 3 and closeout each require a separate lead Go.

| Teaching use | Exact chapters | Scope and evidence |
| --- | --- | --- |
| Strap muscle diffuse interface, nodule visit | `thyroid-axial-superior`, `thyroid-right-long-nodule`, `thyroid-left-long`, `thyroid-nodule-trans`, `thyroid-nodule-long`, `thyroid-node`, `thyroid-node-left`, `thyroid-node-central` | Diffuse native material context. The independently demonstrated hypoechogenicity compares the lesion with surrounding thyroid. Strap muscle has no separate label or validated intensity reference. [Nodule review](../../../../lessons/ultrasound-anatomy/visits/thyroid-nodule/README.md#strap-muscle-exception) |
| Strap muscle diffuse interface, limited visit | `thyroid-axial`, `thyroid-right-long`, `thyroid-long-limited`, `thyroid-left-lower-retry`, `thyroid-node`, `thyroid-node-left`, `thyroid-node-central` | Diffuse native material context. [Limited visit declaration](../../../../lessons/ultrasound-anatomy/visits/thyroid-limited/visit.json) |
| Left clavicular acoustic shadow, limited visit | `thyroid-long-limited`, `thyroid-left-lower-retry` | A registered bone label governs the blocked rays. Independent hidden and visible samples verify the teaching window. [Shadow witness](../../../../.artifacts/wave-5b-bundles/batch-1/limited/shadow-witness.json) |

Independent review passed the named tasks and found no chapter hold. The review covers exact served identities, the superior and revised dedicated longitudinal views, containment in r04, companion switching, and the targeted impression recovery follow-up. Review SHA-256 is `cb0723eefabdc94cdbe255951354b0da9bc54135694eecd6463b8f8f0a5dc4ef`. [Independent review](../../../../.artifacts/wave-5b-bundles/batch-1/independent-review.md)

## Verification

| Gate | Result |
| --- | --- |
| Native accuracy | CT contour p95 was at most 1.36 mm, and the largest independent CT endpoint error was 1.09 mm, both within 1.5 mm. Authored cuts and endpoints passed 0.5 mm. Right-long uses the pinned CT gland and length references and the independent smooth-lesion cut. [Pilot CT](../../../../.artifacts/wave-5b-bundles/batch-1/candidate-report/verification/thyroid-normal/ct-accuracy.json) · [Nodes](../../../../.artifacts/wave-5b-bundles/batch-1/candidate-report/verification/thyroid-normal/nodes-accuracy.json) · [Nodule](../../../../.artifacts/wave-5b-bundles/batch-1/candidate-report/verification/thyroid-nodule/nodule-accuracy.json) · [Limited windows](../../../../.artifacts/wave-5b-bundles/batch-1/candidate-report/verification/thyroid-limited/shadow-witness.json) |
| Browser and recovery | Pinned Chromium 153.0.8010.12, 1280 × 800, DPR 1. Reopened all 21 saved frame-12 links, exercised overlays, orbit, playback and reports, and recovered required-mesh failures in every visit with a healthy chapter available. Replayed 65 control chapters. The nodule retry restored the exact lesion calipers and impression. [Browser evidence and HTTP identities](../../../../.artifacts/wave-5b-bundles/batch-1/candidate-report/verification/browser.json) |
| Idle timing | Each saved chapter passed p95 ≤16 ms and max ≤33 ms after a discarded warm-up sweep per mode. Worst chapter p95 was 10.4 ms and the slowest observed frame was 10.7 ms. [Per-chapter p50, p95 and max](../../../../.artifacts/wave-5b-bundles/batch-1/candidate-report/verification/verification.json) |
| Workbench | The ordinary build passed against the Wave 5A seal. The opt-in build from `95b2628b` passed `check` and `check-assets` through loopback port 8874. All 21 coverage links and the accuracy and timing receipts opened on port 8875 with exact bytes. [Ordinary build](../../../../.artifacts/wave-5b-bundles/batch-1/workbench-baseline.log) · [Opt-in build](../../../../.artifacts/wave-5b-bundles/batch-1/workbench-overlay-build.log) · [Workbench checks](../../../../.artifacts/wave-5b-bundles/batch-1/checks/workbench-check.log) · [Assets check](../../../../.artifacts/wave-5b-bundles/batch-1/checks/workbench-check-assets.log) · [Live link checks](../../../../.artifacts/wave-5b-bundles/batch-1/checks/workbench-live-links.log) |
| Failure injection | The native gate rejected a falsified lesion endpoint reference. The browser rejected an exposed outline inside each hidden area. The assembly check rejected different bytes at a shared route and served identical bytes once. The initial cumulative verifier failed when reused cut maps shared mutable pilot entries. A regression check covers the fix. [Bad reference](../../../../.artifacts/wave-5b-bundles/batch-1/nodule/wrong-reference.log) · [Collision and reference isolation checks](../../../../tests/test_worked_slicer_scaffold.py) · [Verifier failure](../../../../.artifacts/wave-5b-bundles/batch-1/checks/failed-pilot-reference-alias.log) |
| Repository | Offline and hydrated payload integrity passed. AssetKit tests and the involved hydrated native ports passed. Hooks and scoped lint passed. [Offline](../../../../.artifacts/wave-5b-bundles/batch-1/checks/final-offline.log) · [Payload integrity](../../../../.artifacts/wave-5b-bundles/batch-1/checks/final-payload-integrity.log) · [AssetKit tests](../../../../.artifacts/wave-5b-bundles/batch-1/checks/final-assetkit.log) · [Ports](../../../../.artifacts/wave-5b-bundles/batch-1/checks/assetkit-ports.log) · [Hooks](../../../../.artifacts/wave-5b-bundles/batch-1/checks/implementation-commit.log) |

The integration verification receipt SHA-256 is `2c5f48ef3a2f09b4456b9c644659634adc329d2b7bba633a8b92793e637f9e9d`. [Final frozen-input check](../../../../.artifacts/wave-5b-bundles/batch-1/checks/final-inputs.json)

## Replay

Use the [pinned sweep environment](../../../../experiments/ultrasound-sweep/worked_slicer/README.md), hydrated AssetKit exports and the local [pilot inputs](../wave-5b-trial/README.md#verification-and-evidence-ownership). Obtain native TotalSegmentator v2.0.1 s1127 CT and label inputs through the [sweep source instructions](../../../../experiments/ultrasound-sweep/README.md#replay). The [pilot freeze](../../../../.artifacts/wave-5b-trial/right-long-consult/frozen-inputs-with-right-long.json) pins full volume identities, affine and browser settings. The nodule and limited reference recipes accept `S1127_CASE` for a relocated copy of those bytes. Each visit declaration pins the media and reference bytes it consumes.

Run the historical replay from the Wave 5 compact landing at `23465228` using Bash or Zsh, Node 24 and a fresh `FRESH_OUTPUT` path. This checkout contains the original visit paths and the thyroid-normal pilot declaration read by the limited reference recipe.

```sh
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/sites/anatomy-gallery/tools"
release=.artifacts/ultrasound-wave5-b7-production/packed/release
pilot=.artifacts/wave-5b-trial
batch=.artifacts/wave-5b-bundles/batch-1
visit_root=experiments/ultrasound-sweep/worked_slicer/visits
visits=(--visit "$visit_root/thyroid-normal/visit.json"
        --visit "$visit_root/thyroid-nodule/visit.json"
        --visit "$visit_root/thyroid-limited/visit.json")
uv run --with numpy==2.2.6 --with Pillow==11.3.0 python -m worked_slicer.overlay "$release" \
  --manifest-sha256 e4d2b3236c8d852bf07942a893ff6adcd6ef882ae41aba7ccab7a4db108beb49 \
  "${visits[@]}" --bundle "$pilot" --batch-bundle "$batch" --output "$FRESH_OUTPUT"
uv run --with numpy==2.2.6 --with Pillow==11.3.0 --with scipy==1.16.1 \
  --with scikit-image==0.25.2 --with trimesh==5.2.0 python -m worked_slicer.verify_overlay \
  "$FRESH_OUTPUT" --release "$release" "${visits[@]}" --bundle "$pilot" --batch-bundle "$batch"
```

The [limited replay recipe](../../../../experiments/ultrasound-sweep/worked_slicer/visits/thyroid-limited/reference.py) reconstructs the cropped clavicle mask and native witness. The [nodule replay recipe](../../../../experiments/ultrasound-sweep/worked_slicer/visits/thyroid-nodule/reference.py) rebuilds the independent contours, endpoints and containment evidence. Keep the digest-pinned candidate, witnesses, test receipts and the source pins with the batch through cumulative acceptance and closeout.
