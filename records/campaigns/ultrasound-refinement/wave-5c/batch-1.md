# Wave 5C batch 1 · Worked AAA

The opt-in candidate covers 18 registered saved chapters. Two bifurcation chapters use their original saved playback. All 8,171 Wave 5B routes retain the same claims and bytes. The candidate adds 251 routes and opens the registered chapters at frame 14. [Route index](../../../../.artifacts/wave-5c-bundles/batch-1/repaired/routes.json) · [Overlay receipt](../../../../.artifacts/wave-5c-bundles/batch-1/repaired/overlay-receipt.json)

| Visit | Registered | Saved evidence |
| --- | ---: | --- |
| `aaa-negative` | 5 | Three aortic and two isolated iliac stations use native s1233 sections. The largest saved AP span is 23.6 mm. The curved sector matches the probe in both scan modes. [Declaration and replay](../../../../experiments/ultrasound-sweep/worked_slicer/visits/wave-5c/aaa-negative/README.md) |
| `aaa-indeterminate` | 4 | Proximal AP is 23.7 mm and mid AP is 19.4 mm. Two distinct distal windows keep their native bowel-gas shadow and withhold distal AP and maximum. [Declaration and replay](../../../../experiments/ultrasound-sweep/worked_slicer/visits/wave-5c/aaa-indeterminate/README.md) |
| `aaa-positive` | 9 | The two authored sac planes agree on the 40.659 mm AP chord. The transverse width is 43.873 mm. Seven other saved stations use registered normal segments. The steered frame 7 shows directional color limited to patent lumen. [Declaration and replay](../../../../experiments/ultrasound-sweep/worked_slicer/visits/wave-5c/aaa-positive/README.md) |

## Holds and proposals

The `iliac-bifurcation` chapters in `aaa-negative` and `aaa-positive` retain ordinary frame 14. Right and left iliac labels end 4.5 mm and 3.0 mm from the nearest aorta label center. Reopen with independently verified continuous same-case geometry that supports both joins and the saved transverse cut. [Continuity evidence](../../../../.artifacts/wave-5c-bundles/batch-1/aaa-negative/native-continuity.json)

| Category | Scoped chapters | Lead status |
| --- | --- | --- |
| `acoustic-phenomenon` | `aaa-indeterminate/anterior-distal-attempt` and `aaa-indeterminate/lateral-distal-repeat` | Proposed for the registered gas shadow and withheld distal AP. |
| `signal-measurement` | `aaa-positive/sac-long-axis` | Proposed for the frame-7 color-only example, with frame 14 reserved for the external-wall AP span. |

## Independent review and repair

Astra High replayed the source-label and authored geometry comparisons. The largest CT contour p95 was 0.731 mm and the largest individual CT endpoint error was 0.626 mm. The authored contour p95 was at most 0.047 mm, with saved endpoints agreeing to numerical precision. The nine reused exports match their existing AssetKit reviews at the four-axis floor for those prior tasks. The batch establishes separate caliper evidence. [Independent source audit](../../../../.artifacts/wave-5c-bundles/batch-1/independent/source-review.json)

The first browser review found a rectangular scan under a curved probe in the five negative chapters. The wave-scoped repair applies the declared angular and radial bounds to sampled B-mode and its annotations. The same independent browser oracle rejected lateral clipping and out-of-sector signal in the original views and passed both modes in the corrected views. The five calipers and report values match the original candidate. [Round-one verdict](../../../../.artifacts/wave-5c-bundles/batch-1/independent/round-1.json) · [Matched fan comparison](../../../../.artifacts/wave-5c-bundles/batch-1/independent/fan-browser.json)

Four independently specified missing-mesh probes recovered their saved reports in Chromium. The separate positive color check found 1,373 colored pixels inside patent lumen and zero outside it or in mural thrombus. The stored AP caliper resumed when returning to frame 14. [Retry replay](../../../../.artifacts/wave-5c-bundles/batch-1/independent/browser-replay.json) · [Color replay](../../../../.artifacts/wave-5c-bundles/batch-1/independent/color.json)

## Final candidate checks

The repaired candidate reopened all 18 saved chapters on Chromium 153.0.8010.12 at 1280×800 and device pixel ratio 1. Three unselected controls and both ordinary holds reproduced their captured scan bytes. After one discarded warm-up sweep per mode, the worst chapter p95 was 7.7 ms and the longest sampled frame was 11.4 ms. The verification receipt is `8841a7c20e68ae46848d6b5f054df4500874542b69d7e6a05142b58ec00ffb7c`. [Browser receipt](../../../../.artifacts/wave-5c-bundles/batch-1/repaired/verification/browser.json) · [Verification receipt](../../../../.artifacts/wave-5c-bundles/batch-1/repaired/verification/verification.json)

The route index is `40b07f786874783e1dcc2057e7c290e3990703f8c3d12dcdc8a53f4a6da372da`. The overlay receipt is `e65d30050c56f4b24903fe67e4579f99dcd0f6ba37f11783dc2956a84d36d6bb`. The offline, hydrated payload and AssetKit test gates passed. [Offline](../../../../.artifacts/wave-5c-bundles/batch-1/offline-final.log) · [Payload integrity](../../../../.artifacts/wave-5c-bundles/batch-1/payload-integrity-final.log) · [AssetKit tests](../../../../.artifacts/wave-5c-bundles/batch-1/assetkit-tests.log)

Astra High passed the repaired batch after checking each chapter and display mode separately. The largest mode-specific p95 was 7.9 ms. The independent receipt is `dbc4b47ec86c7173be0f1d736b5881e83b2be9138e5b0420adb7689e6263b80b`. Proceed to 5C-2 in the opt-in overlay. [Final independent review](../../../../.artifacts/wave-5c-bundles/batch-1/independent/round-2.json)
