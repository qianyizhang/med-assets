# 5D-4 · Late-trimester growth and Doppler

Three 32-week visits cover 28 ordinary saved acquisitions. The registered cases retain the frozen maternal coordinate transform. The opt-in B-mode, 3D and tissue labels use the exact fitted `pregnancy-late@r04:placenta`. The pre-dispatch receipt compares all 28 ordinary r01 uses against r04, including all 11 visible changed masks. [Placenta comparison](../../../../.artifacts/wave-5d-bundles/pre-dispatch/late-placenta-baseline-28.csv) · [Dispatch decision](README.md#5d-4--late-trimester-dispatch)

## Growth and fluid

| Visit | HC / AC / FL at 32 weeks | Prior EFW at 28 weeks | Registered EFW at 32 weeks | Fluid |
| --- | --- | --- | --- | --- |
| Normal | 292 / 284 / 63 mm | 1190 g | 1970 g | 28.2 mm selected clear interval, compared with 46.0 mm on the ordinary plate |
| Abnormal | 279 / 239 / 55 mm | 1130 g | 1294 g | `fluid` retains ordinary frame 8 |
| Limited | 286 mm / withheld / 61 mm | 1205 g | Withheld | Original and repeat measurements withheld |

The live comparison derives Hadlock weight from the three saved registered marks and retains the existing 28-week point. Missing or shadowed AC removes the 32-week point. The normal registered fluid ruler uses an unbroken cavity interval with matching visible endpoints in B-mode and 3D. The abnormal native survey contains a 33.24 mm uninterrupted interval at the saved plane, so an isolated 17 mm ruler would misrepresent the site's original modeled low-fluid finding. Reopen with a coherent reduced-fluid cavity and verified surveyed maximum between visible tissue interfaces. The composite original impression is available on ordinary playback. [Ordinary abnormal fluid, frame 8](http://127.0.0.1:8877/ultrasound-player/worked/tours/pregnancy-late/pregnancy-late-abnormal.html?chapter=fluid&frame=8#exam) · [Abnormal fluid audit](../../../../.artifacts/wave-5d-bundles/batch-4/abnormal/fluid-audit.json)

## Arterial gates

The ordinary repeat position described as a free loop in `cases/pregnancy/playable-chapters.js` and the pregnancy README lies 9.97 mm inside r04 placenta. Both ordinary acquisition angles exceed 60° and the signal is bound to the whole cord. The opt-in model isolates the registered lumen within the governed cord. It uses steered extra-placental gates at nodes 6 and 8, measures the angle against the local arterial centerline and requires the full visible in-plane gate to clear placenta and fetus. The artery remains anechoic with nonzero acquired signal. A clipped or obscured gate has zero acquired signal. [Exact baseline conflict](../../../../.artifacts/wave-5d-bundles/pre-dispatch/placenta-cuts.json) · [Steered sites](../../../../.artifacts/wave-5d-bundles/batch-4/ua/steering.json)

Normal `ua` models positive diastolic flow at 42/16 cm/s. Abnormal `ua` and `ua-repeat` carry independent complete windows at 44/0 and 43/0 cm/s. Limited `ua` and `ua-repeat` preserve distinct interrupted acquisitions and withhold PSV, EDV and waveform classification. These five chapter-scoped `signal-measurement` exceptions are proposed for lead disposition. Limited `fluid`, `fluid-repeat`, `ac-initial` and `ac-repeat` carry proposed `acoustic-phenomenon` exceptions. [Limited shadow evidence](../../../../.artifacts/wave-5d-bundles/batch-4/limited/shadow-witness.json) · [Abnormal wrong-lumen evidence](../../../../.artifacts/wave-5d-bundles/batch-4/abnormal/artery-fit.json)

The registered head displays and the normal abdomen display widen the original depth crops around the same planes to expose full caliper spans. The normal and abnormal growth previews use their full head fields. The registered normal and limited femur sections use the selected governed shaft and local material. The coarse contextual fetal exterior exceeded the authored cut budget at the periphery of those planes. [Normal acquisition notes](../../../../experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/pregnancy-late-normal/README.md) · [Limited acquisition notes](../../../../experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/pregnancy-late-limited/README.md) · [Abnormal acquisition notes](../../../../experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/pregnancy-late-abnormal/README.md)

## Report recovery

The first independent review caught the unsupported fluid value in the registered evidence list and its inherited static plate. The registered list now flags the ordinary acquisition and gives the hold reason. The original plates and full impression open from labeled ordinary links. The registered impression requires current growth and both arterial samples. A pinned Chromium run made each of those inputs unavailable in turn, checked that the summary was withheld and retried at the same saved frame. [Scoped report recovery](../../../../.artifacts/wave-5d-bundles/batch-4/report-smoke/verification/browser-functional.json)

The review also found that the original acoustic settings obscured the required abnormal head landmarks and the limited cavum. The abnormal acquisition now renders the calvarial enclosure with soft intracranial scatter and distinguishable local tissues. The limited acquisition binds a separately governed soft intracranial volume inside the preserved calvarial boundary. Its replay now follows the production layer order, which independently retained 517 acquired cavum pixels and visible gray contrast to the surrounding tissue. The original caliper frame, contour and endpoint commitments remain intact. [Abnormal grayscale controls](../../../../.artifacts/wave-5d-bundles/batch-4/abnormal/cpu-playback.json) · [Limited contour and grayscale controls](../../../../.artifacts/wave-5d-bundles/batch-4/limited/authored-accuracy.json)

## Independent gate

Astra High passed 27 registered chapters and the one ordinary hold. All 28 new exports reproduced byte-for-byte and met the four-axis rubric floor. The 117 independent contour comparisons had a worst p95 of 0.219 mm. Chromium 153.0.8010.12 verified grayscale, overlays, saved controls and missing-mesh recovery at 1280×800 and DPR 1. The slowest mode had an idle p95 of 8.2 ms, with an overall maximum of 9.5 ms. Offline, payload integrity, AssetKit tests, selected port checks and clean-base replay passed. [Independent stage review](../../../../.artifacts/wave-5d-bundles/batch-4/independent/review.json) · [Indexed offline](../../../../.artifacts/wave-5d-bundles/batch-4/offline.log) · [Payload integrity](../../../../.artifacts/wave-5d-bundles/batch-4/payload-integrity.log) · [AssetKit tests](../../../../.artifacts/wave-5d-bundles/batch-4/assetkit-tests.log)

| Stage artifact | SHA-256 |
| --- | --- |
| Route index | `20b83ad493c9d6456a026a31472aa6049664b6f03edf3b279473731163dbc911` |
| Overlay receipt | `999424a57d1f9f4533ff9db4774099b2e5d512b7bbf6eeada59020c09f4a6c04` |
| Browser | `b07eefba55423ead7cd4766ac623ff59da3a9b9a6232bf4dd42cb010fdcdd4a1` |
| Stage verification | `6766eeeb31f46496db2c42f9a31641be5d8074377c84d8f0ec940f3bd01dc957` |
| Astra High review | `30b2d24b11cee3afe9bf093ce65a19b223e1004d9fd831c139a4b3cf47e29587` |

[Accepted route index](../../../../.artifacts/wave-5d-bundles/batch-4/review-candidate/routes.json) · [Overlay receipt](../../../../.artifacts/wave-5d-bundles/batch-4/review-candidate/overlay-receipt.json) · [Browser evidence](../../../../.artifacts/wave-5d-bundles/batch-4/review-candidate/verification/browser.json) · [Stage verification](../../../../.artifacts/wave-5d-bundles/batch-4/review-candidate/verification/verification.json)
