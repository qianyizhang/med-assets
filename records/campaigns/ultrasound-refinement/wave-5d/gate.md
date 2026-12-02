# Wave 5D · Opt-in wave gate

Astra High passed the cumulative gate and cleared the separate Wave 5E pre-dispatch consult. The independent gate rehashed the physical route payloads and matched 21 Chromium reference captures across the new pregnancy visits, both ordinary holds and earlier controls. [Independent Wave 5D verdict](../../../../.artifacts/wave-5d-bundles/wave-gate/independent/review.json)

The four pregnancy stages account for 197 ordinary saved chapters across 12 visits. The additive overlay registers 195 and preserves two ordinary holds at their saved frames. It also retains Wave 5C's 88 registered vascular chapters, two ordinary vascular holds and 18 standalone duplex stations.

| Stage | Registered | Ordinary holds | Scope |
| --- | ---: | ---: | --- |
| [Early pregnancy](batch-1.md) | 19 | 0 | Dating, location, the modeled right ectopic acquisition and limited adnexal visibility |
| [First trimester](batch-2.md) | 46 | 0 | Dating, fetal orientation, visible NT interfaces and missing evidence handling |
| [Mid-trimester](batch-3.md) | 103 | 1 | Anatomic survey, two-plane omphalocele, selected fluid intervals and fetal heart windows |
| [Late trimester](batch-4.md) | 27 | 1 | Registered placenta, derived interval growth and two independently steered umbilical artery sites |

## Saved ordinary playback

- `pregnancy-mid-abnormal/biometry-abdomen`, frame 8. The frozen 146 mm ellipse crosses the omphalocele. Reopen with an eligible closed abdominal contour that preserves the wall defect, using measurements independently checked on that acquisition. [Ordinary AC acquisition](http://127.0.0.1:8877/ultrasound-player/worked/tours/pregnancy-mid/pregnancy-mid-abnormal.html?chapter=biometry-abdomen&frame=8#exam) · [Measurement evidence](batch-3.md#biometry-limbs-and-fetal-heart)
- `pregnancy-late-abnormal/fluid`, frame 8. The native plane contains a 33.24 mm uninterrupted vertical interval, inconsistent with the ordinary 17 mm low-fluid ruler. Reopen with coherent same-case reduced fluid, a verified eligible-window maximum and visible matching endpoints. [Ordinary fluid acquisition](http://127.0.0.1:8877/ultrasound-player/worked/tours/pregnancy-late/pregnancy-late-abnormal.html?chapter=fluid&frame=8#exam) · [Native fluid evidence](batch-4.md#growth-and-fluid)

The selected mid- and late-trimester fluid intervals teach matched B-mode and 3D endpoints. A whole-cavity maximum requires a separate survey. Derived findings remain bound to the registered evidence named in the corresponding stage record. The 2,160 baseline gap rows describe historical requirements. The canonical review will reconcile those rows against the verified opt-in uses and holds.

## Reproduction

One clean packed export supplied the frozen player for all four stage replays. Each reproduced its accepted route index and overlay receipt byte-for-byte. The cumulative gate checks all frozen routes, then compares each prior Wave 5C route and the duplex receipt and verification. Seven pinned Chromium controls exercise ordinary liver and echo, additive AAA and carotid, early dating, first-trimester NT and mid-trimester omphalocele. [Clean packed export](../../../../.artifacts/wave-5d-bundles/wave-gate/clean-base.log) · [Early, first and mid replay](../../../../.artifacts/wave-5d-bundles/wave-gate/clean-replay.log) · [Late replay](../../../../.artifacts/wave-5d-bundles/wave-gate/clean-replay-late.log)

All seven control captures matched before and after the late-trimester addition. All 9,181 previously accepted Wave 5C routes and all 8,171 canonical Wave 5B routes remain byte-identical. Recorded timing passes each active chapter and each mode. Across the four stages the largest p95 was 9.5 ms and the maximum was 10.3 ms. [Route and control qualification](../../../../.artifacts/wave-5d-bundles/wave-gate/qualification.json) · [Pinned control captures](../../../../.artifacts/wave-5d-bundles/wave-gate/controls-after-late.json)

| Cumulative artifact | SHA-256 |
| --- | --- |
| Route index, 8,171 frozen and 1,405 added | `c1fb016a6cc6b779efc2fafac26b2a56e8e19de0ede0690c3d9bd602ec7a9e5e` |
| Overlay receipt | `7aa27158dbcd197565928b24c5fb684bc3eb7f5e31d8d72de431c8e17b67544d` |
| Verification receipt | `7cca229013adbbbf24fec74d8fbbfb35f1b6d6346c2f043df277baf73e7df2cf` |
| Clean replay and control qualification | `b95fb57e30b6409ef9e3a992f0c4825ccc35dc3506ec3913c6bd36bc23c168ed` |
| Astra High wave review | `d0565b51898d6aad8b6b1e5509287a5b303d9e6b0a2629c60126b7e52a436ca3` |

[Cumulative route index](../../../../.artifacts/wave-5d-bundles/batch-4/cumulative/routes.json) · [Overlay receipt](../../../../.artifacts/wave-5d-bundles/batch-4/cumulative/overlay-receipt.json) · [Verification receipt](../../../../.artifacts/wave-5d-bundles/batch-4/cumulative/verification/verification.json)

The refreshed Workbench on `:8874` and the opt-in preview on `:8877` identify the same cumulative overlay digest. Both `workbench check` and `check-assets` passed. The prior mid-trimester Workbench build and the sealed Wave 5B release remain available. [Live Workbench](http://127.0.0.1:8874/development/assets.html?panel=coverage) · [Build](../../../../.artifacts/wave-5d-bundles/batch-4/workbench-build.log) · [Workbench check](../../../../.artifacts/wave-5d-bundles/batch-4/workbench-check.log) · [Assets check](../../../../.artifacts/wave-5d-bundles/batch-4/workbench-check-assets.log) · [Live digest comparison](../../../../.artifacts/wave-5d-bundles/wave-gate/workbench.log)

The lead later approved the recorded exceptions and both ordinary holds for the [combined Wave 5C–5E local closeout](../wave-5-closeout.md). That record owns the canonical replay, historical reconciliation and rollback evidence.
