# 5D-2 · First trimester

The stage covers 46 saved chapters across three modeled 12-week visits. The exact saved frame is 8 for sections and 38 for fetal M-mode. Independent placement uses the governed maternal frame at 1.5 mm per mesh unit. The local fetal crown and rump fits preserve the case-specific calibrated endpoints after longitudinal scaling. Maternal geometry remains on its original scale. [Dispatch](README.md#5d-2--first-trimester-dispatch)

| Visit | Calibrated CRL | Dating | NT handling |
| --- | ---: | ---: | --- |
| `pregnancy-first-normal` | 60.0 mm | 87 days | 1.5 mm with distinct posterior skin and amnion on the same registered line |
| `pregnancy-first-abnormal` | 62.0 mm | 88 days | 4.5 mm with distinct posterior skin and amnion on the same registered line |
| `pregnancy-first-limited` | 59.0 mm | 87 days | Withheld at both original and alternate oblique attempts |

The NT renderer requires fluid, skin and amnion in the correct order, a registered midsagittal section, and each interface inside the visible acquired field. It checks the independently measured skin-to-amnion gap within 0.5 mm and yields the same measurement for either ruler direction. Missing or displaced anatomy withholds the affected finding. Limited NT never receives a valid ruler. The alternate attempt changes the obliquity and the acoustic window while still obscuring both relevant interfaces.

The live M-mode measurement in each visit uses three visible modeled cycles in 1.20 seconds from the registered cardiac interface, yielding 150 bpm. Per-visit evidence checks the signed motion excursion and rejects wrong-line, dark, clipped, wrong-depth and missing-mesh conditions. `signal-measurement` and `procedural-motion` are proposed for the `first-mmode` chapter in each visit. `acoustic-phenomenon` is proposed for `pregnancy-first-limited/nt-initial` and `pregnancy-first-limited/nt-repeat`.

The opt-in first-trimester limb instructions identify the expected side, joint and exterior contour. The inherited shaft wording in `cases/pregnancy/playable-chapters.js` describes structure absent from the modeled 12-week limb envelopes. This stage preserves the four-limb finding defined by `cases.json` and keeps the original routes frozen.

The original normal and abnormal `first-placenta` labels called out the internal os without a separate canal surface. All three opt-in visits now bind the same governed unscaled cervical canal at frame 8. The independent continuous reference confirms the canal contour within 0.065 mm at p95 and supports the expected cavity relationship.

## Exact replay

Pinned Chromium 153.0.8010.12 reopened all 46 saved chapters at 1280 × 800 and DPR 1. Grayscale, overlay, orbit, playback, 12 missing-mesh recovery checks and three unrelated controls passed. Timing passed both scan modes for every chapter, with a peak of 10 ms. Rebuilding the 19 accepted early-pregnancy chapters reproduced their route index and overlay receipt byte-for-byte. [Browser log](../../../../.artifacts/wave-5d-bundles/batch-2/playback-final.log) · [Early-stage identity check](../../../../.artifacts/wave-5d-bundles/batch-2/early-control-identities.log)

| Verified artifact | SHA-256 |
| --- | --- |
| Stage route index, 8,171 frozen routes and 84 additions | `d528e7d4bc36b70261599571f03b58d8949ac861730e84e46ead234b51ea61c5` |
| Stage overlay receipt | `074325754dc67487f11eaccd7c656ca7513392101c71b533f32ef2e447794762` |
| Browser verification | `624f1fb38dc30587e502a79f820659e40bae8998ff152607ebcae832790b2d67` |
| Stage verification receipt | `d976ce51bb129a9c277a106f250b7bb61bd881c39b870a24917eb3e46bc5b01a` |
| Astra High review and advance verdict | `d20b996bcafc6bae18cf582249ba9e50d8339d34af7397f8dfe051a51b8549c6` |
| Cumulative route index | `8009a5635df9f279fdc3e28e810f3bdf477e672640a647c3a4799ca79ca067f4` |
| Cumulative overlay receipt | `3b1cf31b9dd4561614b172123ceaecc880137c3057bcce9ac98fc31ea4b98788` |
| Cumulative verification receipt | `f0be7ee177e55b86a3fe4f9b2b2a9510a97965565d579891ed9516365d841ab6` |

Astra High passed all 46 chapters and rated each of the 47 active new exports at least 3 on all four axes. Three independent browser failures preserved unaffected CRL, withheld the affected impression and recovered at the same saved frame. Offline, hydrated payload and AssetKit checks passed. [Independent review](../../../../.artifacts/wave-5d-bundles/batch-2/independent/review.json) · [Retry evidence](../../../../.artifacts/wave-5d-bundles/batch-2/independent/retry.json) · [Offline](../../../../.artifacts/wave-5d-bundles/batch-2/offline.log) · [Payload integrity](../../../../.artifacts/wave-5d-bundles/batch-2/payload-integrity.log) · [AssetKit tests](../../../../.artifacts/wave-5d-bundles/batch-2/assetkit-tests.log)
