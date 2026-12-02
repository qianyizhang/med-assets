# Wave 5B thyroid-normal trial

**Lead approved Go for the isolated six-chapter trial on 2026-12-01.** Independent Gate 2 passed after one fallback fix and a passing second review. The tested implementation commit is `aca8ff3ba914159b398edf5d5d22d90424f18107` on frozen base `847cfecd437751fc391a4157297c20c22c902d21`. The trial covers the six saved frame-12 chapters of `thyroid-normal`. Its history, assets and local evidence are consolidated on `codex/ultrasound-anatomy-wave-5`. The [Wave 5B campaign record](../wave-5b/README.md) owns the subsequent expansion decisions and batch gates.

## Acquisition and accuracy

| Saved frame-12 chapter | Acquisition | Accepted task |
| --- | --- | --- |
| `thyroid-axial` | `thyroid-right` frame 0, widened to 52 × 78 mm | Bilateral width and AP, isthmus AP |
| `thyroid-right-long` | `s1127-thyroid-right-long-reauthored` frame 0, 52 × 78 mm | Full right-lobe length |
| `thyroid-left-long` | `thyroid-left` frame 48, widened to 47 × 78 mm | Full left-lobe length |
| `thyroid-node` | Runtime section of registered native geometry | Right lateral node short axis |
| `thyroid-node-left` | Runtime section of registered native geometry | Identify the left fatty hilum within the cortex |
| `thyroid-node-central` | Runtime section of registered native geometry | Expected negative nodal survey |

The original 44 mm fields clipped the full left-width and longitudinal chords. The axial and left-long re-freeze preserves the archived planes, and the original 44 mm rasters replayed byte-for-byte. The right-long 54 mm proposal at the original pose failed the native aperture check. All aperture-compatible positions in the bounded same-plane re-seat put bone before at least one full-chord endpoint. The authorized Astra High consult accepted a nearby oblique plane with 0.28 mm probe-center displacement, 18.66° plane rotation, zero labeled bone before the full chord, and passing native and fitted torso contact. The previous `thyroid-right` frame 48 remains its provenance. [Original input freeze](../../../../.artifacts/wave-5b-trial/frozen-inputs.json) · [Re-freeze](../../../../.artifacts/wave-5b-trial/frozen-inputs-reframed-partial.json) · [Same-plane search](../../../../.artifacts/wave-5b-trial/slice-3/field-proposal/right-long-reseat-search.json) · [Withheld endpoint witness](../../../../.artifacts/wave-5b-trial/slice-3/field-proposal/right-long-withheld-bone-diagnostic.png) · [Accepted right-long consultation](../../../../.artifacts/wave-5b-trial/right-long-consult/README.md)

The worst bidirectional CT contour p95 across the three accepted gland acquisitions was **1.362 mm** (right-long trachea) against a 1.5 mm limit. Each endpoint of all seven gland calipers passed the separate 1.5 mm limit. These measurements compare the runtime mesh cuts with independently selected full anatomical chords from the pinned s1127 masks.

| Gland caliper | CT reference length (mm) | First endpoint error (mm) | Second endpoint error (mm) |
| --- | ---: | ---: | ---: |
| Right transverse width | 19.75 | 0.184 | <0.001 |
| Right transverse AP | 20.22 | 0.070 | 0.167 |
| Left transverse width | 20.34 | <0.001 | 0.124 |
| Left transverse AP | 20.51 | 0.161 | 0.076 |
| Isthmus AP | 9.21 | 0.682 | 0.059 |
| Right longitudinal length | 40.26 | 0.132 | 0.118 |
| Left longitudinal length | 33.30 | 0.127 | 0.140 |

[Combined freeze](../../../../.artifacts/wave-5b-trial/right-long-consult/frozen-inputs-with-right-long.json) · [Separate contour and endpoint results](../../../../.artifacts/wave-5b-trial/right-long-consult/accuracy/ct-accuracy.json)

The authored reference checks passed the 0.5 mm limit. Maximum sampled cut departures were 0.038 mm for right cortex, 0.034 mm for right hilum, 0.046 mm for left cortex and 0.045 mm for left hilum. The right short-axis mesh chord measured 5.797 mm. Its endpoint errors were 0.00011 and 0.00215 mm. The left hilum was visible in the independently reviewed grayscale and overlay. The roughly 13 mm superior margin beyond the CT crop stayed black. Both lateral node pairs were absent from the central cut. [Final authored reference gate](../../../../.artifacts/wave-5b-trial/slice-3/independent/nodes/nodes-accuracy.json) · [Independent runtime comparisons](../../../../.artifacts/wave-5b-trial/slice-3/independent/README.md)

## Independent asset ratings

| Exact part | Fidelity | Form | Readability | Economy | Triangles | Bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Left IJV | 3 | 3 | 3 | 3 | 1,692 | 30,488 |
| Right cortex | 3 | 3 | 3 | 3 | 1,600 | 28,832 |
| Right fatty hilum | 3 | 3 | 3 | 3 | 750 | 13,532 |
| Left cortex | 3 | 3 | 3 | 3 | 1,600 | 28,832 |
| Left fatty hilum | 3 | 3 | 3 | 3 | 750 | 13,532 |

The left IJV rating covers static orientation of the contrast-traced shell. The nodal ratings cover the authored HRA geometry in a CT-registered teaching placement. Both nodal sites were moved superiorly after the independent level III landmark check. Each part is a single closed shell. The reviews document the per-part economy, matching silhouettes, clean replays, AssetKit port identities and exact rendered witnesses. [Left IJV review](../../../../.artifacts/wave-5b-trial/slice-1/independent/README.md) · [Cervical node review](../../../../.artifacts/wave-5b-trial/slice-2/independent/README.md)

## Assembled-player gate

The opt-in trial player reopened all six canonical saved links, measured all eight calipers, and verified orbit, playback, overlay, visible caliper values and report links. The right-long chapter advances the tour timeline at one acquired CT plane. Axial and left-long playback uses the registered archived neighbors. The node chapters cut the same registered scene live. The fitted torso stays in the pose viewer and all eleven scene meshes are exact governed exports. A right cortex or thyroid mesh failure marks the affected calipers unavailable in the scan and linked impression while healthy results remain readable. Retrying the pose restores the exact values.

All 80 saved chapters across ten control visits reopened at the same frame, with the expected report link and matching scan image or raster path. Overlay round trips and playback passed in every control visit. 7,960 baseline routes kept their exact bytes. Only three pilot documents were replaced. The three redundant CT drawers were removed after served chapter, mesh and module digests matched, and the case page retains the three separate Choi citations. [80 control results](../../../../.artifacts/wave-5b-trial/slice-4/controls.json) · [Before-drawer digest readback](../../../../.artifacts/wave-5b-trial/slice-4/served-before.json) · [Final digest readback](../../../../.artifacts/wave-5b-trial/slice-4/served-final.json) · [Missing-mesh and impression retry](../../../../.artifacts/wave-5b-trial/gate-2/fallback-retry.json)

The opt-in assembled layer adds 23 routes and 825,779 net content-deduplicated bytes. The sum of served-route bytes increases by 3,188,627 bytes, including alternate paths to existing content. The final trial route index is SHA-256 `884123584066eda2eb44bd6352150d7a2df421bf910f4d449265b67fa9c381cd`. [Assembly receipt](../../../../.artifacts/wave-5b-trial/slice-4/receipt.json) · [Assembled player](../../../../.artifacts/wave-5b-trial/assembled/ultrasound-player/worked/tours/thyroid/thyroid-normal.html) · [Final route index](../../../../.artifacts/wave-5b-trial/slice-4/accepted-build/routes.json)

Saved frame-12 witnesses from the final assembled player

| Chapter | Overlay and pose | Grayscale and pose |
| --- | --- | --- |
| `thyroid-axial` | [Overlay](../../../../.artifacts/wave-5b-trial/slice-4/thyroid-axial.png) | [Grayscale](../../../../.artifacts/wave-5b-trial/gate-2/thyroid-axial-gray.png) |
| `thyroid-right-long` | [Overlay](../../../../.artifacts/wave-5b-trial/slice-4/thyroid-right-long.png) | [Grayscale](../../../../.artifacts/wave-5b-trial/gate-2/thyroid-right-long-gray.png) |
| `thyroid-left-long` | [Overlay](../../../../.artifacts/wave-5b-trial/slice-4/thyroid-left-long.png) | [Grayscale](../../../../.artifacts/wave-5b-trial/gate-2/thyroid-left-long-gray.png) |
| `thyroid-node` | [Overlay](../../../../.artifacts/wave-5b-trial/slice-4/thyroid-node.png) | [Grayscale](../../../../.artifacts/wave-5b-trial/gate-2/thyroid-node-gray.png) |
| `thyroid-node-left` | [Overlay](../../../../.artifacts/wave-5b-trial/slice-4/thyroid-node-left.png) | [Grayscale](../../../../.artifacts/wave-5b-trial/gate-2/thyroid-node-left-gray.png) |
| `thyroid-node-central` | [Overlay](../../../../.artifacts/wave-5b-trial/slice-4/thyroid-node-central.png) | [Grayscale](../../../../.artifacts/wave-5b-trial/gate-2/thyroid-node-central-gray.png) |

## Idle-machine scan timing

Playwright Chromium 153.0.8010.12 at 1280 × 800 and 1× DPR. After one discarded warm-up sweep per chapter and mode, 1,200 timed scrub frames measured slicing, drawing and synchronous scan readback. The pose is painted on its independent 3D schedule. The combined p50/p95/max was **2.8/8.2/8.7 ms**. Each chapter passed p95 ≤16 ms and maximum ≤33 ms. [Raw timings](../../../../.artifacts/wave-5b-trial/slice-4/timings.json)

| Chapter | p50 (ms) | p95 (ms) | Max (ms) |
| --- | ---: | ---: | ---: |
| `thyroid-axial` | 1.8 | 2.3 | 2.8 |
| `thyroid-right-long` | 1.6 | 2.0 | 2.3 |
| `thyroid-left-long` | 1.5 | 2.1 | 2.7 |
| `thyroid-node` | 6.3 | 6.8 | 7.1 |
| `thyroid-node-left` | 5.2 | 5.9 | 6.3 |
| `thyroid-node-central` | 7.1 | 8.4 | 8.7 |

## Lead decision

On 2026-12-01, the lead approved the isolated six-chapter `thyroid-normal` architecture at implementation commit `aca8ff3b` following independent Gate 2. The review reproduced the missing-mesh report fault, corrected the pilot-only status handoff, and verified restored numeric values through explicit retries. The [independent receipt](../../../../.artifacts/wave-5b-trial/gate-2/receipt.json) pins the reviewed route index and result. The lead approved the six chapter-scoped `Strap muscle` `diffuse-interface` exceptions for this pilot, consistent with the [Wave 5A precedent](../wave-5a/README.md#standalone-exception-decisions). The approval covers `thyroid-axial`, `thyroid-right-long`, `thyroid-left-long`, `thyroid-node`, `thyroid-node-left`, and `thyroid-node-central`. The frozen trial changed eight source fingerprints, which the [Gallery Worked receipt](../../../../experiments/ultrasound-sweep/gallery-worked/receipt.json) rejected as intended. The consolidated branch keeps all of the receipt's ordinary inputs byte-identical. The opt-in assembly uses the verified historical baseline and exact reviewed renderer. [Exception rows and archived-input guard](../../../../.artifacts/wave-5b-trial/slice-4/receipt.json)

## Verification and evidence ownership

The focused slicer suite and scoped Python lint and formatting passed under Python 3.12 and Node 24. The staged implementation passed pre-commit, the complete offline gate and hydrated payload integrity before being committed at the exact tested tree. All AssetKit tests passed on that implementation commit. The separate consolidated browser acceptance uses Playwright Chromium 153.0.8010.12 at 1280 × 800 and 1× DPR. [Focused checks](../../../../.artifacts/wave-5b-trial/reviewed-slicer-tests.log) · [Offline and hydrated payload checks](../../../../.artifacts/wave-5b-trial/final-payload-integrity.log) · [Pre-commit](../../../../.artifacts/wave-5b-trial/final-pre-commit.log) · [AssetKit tests](../../../../.artifacts/wave-5b-trial/final-assetkit-tests.log)

The [Wave 5 plan](../../../../docs/ultrasound/wave-5-plan.md#pilot-acquisition-and-acceptance) now states both endpoints of seven calipers and records the reauthored right-long source with its frame-48 predecessor. The [left IJV replay instructions](../../../../models/internal_jugular_left_s1127/README.md) identify the AssetKit runtime imports. The baseline browser replay used the canonical `/tours/` links because the portable worked package omits the legacy `/exams/` addresses expected by `verify-case-tours.mjs`. The staging receipts in `slice-2/` and `slice-3/` preserve earlier attempts. Use the linked independent reviews for accepted geometry and the consult’s combined freeze for the final gland fields.

The primary checkout retains the [local evidence bundle](../../../../.artifacts/wave-5b-trial/), including the assembly scripts, reframed and reauthored CT rasters, `neck-material.u8`, and the Gate 2 witnesses. Serve the [assembled directory](../../../../.artifacts/wave-5b-trial/assembled/) over loopback to open the approved [thyroid pilot](../../../../.artifacts/wave-5b-trial/assembled/ultrasound-player/worked/tours/thyroid/thyroid-normal.html). The [local replay](../../../../.artifacts/wave-5b-trial/replay-local.py) assembles it in a disposable tree from `aca8ff3b` and checks the approved route index. Formal promotion can reuse the additive assets and slicer and review the frozen renderer changes against the current Gallery.

Run from the repository root with the retained bundle and local LFS inputs available. Choose a fresh output path on the same filesystem as the bundle.

```sh
uv run --with numpy==2.2.6 --with Pillow==11.3.0 python \
  .artifacts/wave-5b-trial/replay-local.py "$FRESH_OUTPUT"
```

The consolidation replay reproduced route index `884123584066eda2eb44bd6352150d7a2df421bf910f4d449265b67fa9c381cd`. An offline Gallery build and pack verification reproduced the Wave 5A manifest `e4d2b3236c8d852bf07942a893ff6adcd6ef882ae41aba7ccab7a4db108beb49`. [Pilot replay](../../../../.artifacts/wave-5b-trial/reconcile-pilot.log) · [Gallery route comparison](../../../../.artifacts/wave-5b-trial/reconcile-gallery-routes.log)
