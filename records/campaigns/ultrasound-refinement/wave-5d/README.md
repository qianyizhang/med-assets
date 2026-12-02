# Wave 5D · Worked pregnancy

Wave 5D covers 197 chapters in 12 visits with 2,160 baseline requirement rows. Serve the new routes as an opt-in overlay on the Wave 5B seal and carry the independently qualified Wave 5C routes forward byte-for-byte. Use each chapter's ordinary saved frame and preserve its clinical finding.

## 5D-0 · Astra High technical decisions

| Scope | Decision |
| --- | --- |
| Early pregnancy | Dispatch cleared for three independent visits. Use the native authored early frame at 1.5 mm per scene unit and the existing sac, amnion, yolk sac and embryo. Prove the case-specific embryo and cardiac fit. Use the fitted maternal exterior for transabdominal probes and the internal canal for transvaginal probes. The r01 ectopic donor requires its own fit, with distinct right ovary, tube, 18 mm extraovarian sac and separate yolk sac in both saved planes. Use the exact modeled bilateral adnexa, empty nonnormal cavity and localized acoustic limitation where called for. |
| First trimester | Use the native authored 12-week frame. The 60, 62 and 59 mm dating cases require visit-specific fetal landmark fits. The existing NT r01 donor provides separable fetal profile, fluid and display amnion. Calibrate separately to the 1.5 and 4.5 mm saved targets. The limited original and repeat must independently withhold NT while preserving the usable dating view. |
| Mid-trimester | Transform fetal-local cuts once into maternal RAS using the frozen mid-trimester placement. Reuse the independently audited native anatomy by exact export. Calibrated biometry, unobscured cardiac anatomy and variant wall, cord and limb geometry need their own saved-plane checks. |
| Omphalocele | Require the exact fitted 15 mm wall opening at frame 8. Keep the neck open across both planes, with separable membrane, continuous herniated bowel and cord attached at the apex. Verify all four named tissue anchors on frames 6–10 in `insertion` and `omphalocele-sagittal`, plus the intact normal control. |
| Late placenta | All 28 saved uses were compared with the fitted HRA-derived `pregnancy-late@r04:placenta`. Eleven crops changed and both contours were empty in 17 saved crops. Bind the same fitted donor across 3D, B-mode and tissue labels after verifying neighboring evidence frames, fetal clearance and cord entry. [Comparison rows](../../../../.artifacts/wave-5d-bundles/pre-dispatch/late-placenta-baseline-28.csv) |
| Late umbilical Doppler | The current saved gates sample whole cord. Nearby beam angles exceed 60°. The repeat called a free loop in `cases/pregnancy/playable-chapters.js` and the pregnancy README sits 9.97 mm inside the fitted r04 placenta and 4.50 mm inside the retained r01. Qualify a governed intraluminal artery and two physical extra-placental gates before assigning the two-site result. Otherwise retain the unsupported saved chapters on ordinary playback. [Exact sections and sample points](../../../../.artifacts/wave-5d-bundles/pre-dispatch/placenta-cuts.json) |
| M-mode | The seven available chapters save frame 38. Use the visible registered cardiac interface for the M-line and correlate the same spatial motion across B-mode, 3D and the trace. Measure three complete cycles. Missing, off-heart or acoustically masked inputs withhold the measured rate and any dependent impression. |

New exports require four rubric scores of at least 3 and reproducible cuts and endpoints within 0.5 mm of their authored reference. Proposed exceptions carry exact chapter IDs and their review evidence. The independent consult pins 92 source exports and a 197-chapter ordinary replay. [Astra High decision](../../../../.artifacts/wave-5d-bundles/pre-dispatch/decision.md) · [Exact registration audit](../../../../.artifacts/wave-5d-bundles/pre-dispatch/registration.json)

## Stage gates

- [5D-1 · Early pregnancy](batch-1.md) passed independent review for all 19 chapters. Three chapter-scoped exception proposals are preserved for the lead. The cumulative candidate retains all accepted vascular routes and duplex stations.
- [5D-2 · First trimester](batch-2.md) passed independent review for all 46 chapters. The two opt-in measurements retain distinct skin and amnion, and the limited visits withhold NT at both attempts.
- [5D-3 · Mid-trimester](batch-3.md) passed independent review for 103 chapters and the exact ordinary abnormal AC hold. The three registered vertical fluid rulers measure the selected physically clear interval.
- [5D-4 · Late trimester](batch-4.md) passed independent review for 27 chapters. The abnormal fluid chapter remains on ordinary playback. The registered growth and Doppler report depends on the verified biometry and arterial gates.
- [Cumulative Wave 5D gate](gate.md) passed with 195 registered pregnancy chapters, two ordinary holds and the complete Wave 5C overlay.

## 5D-2 · First-trimester dispatch

Astra High cleared three disjoint visits after the 5D-1 gate. Use the 12-week maternal frame and scale the longitudinal fetal parts by CRL/63, preserving the maternal geometry. The 60, 62 and 59 mm saved CRLs yield 87, 88 and 87 days with the corrected Robinson–Fleming curve. Require a registered midsagittal view with distinct skin, NT fluid and amnion for the 1.5 mm normal and 4.5 mm abnormal spans. The limited initial and repeat views withhold NT and retain their independently supported CRL. Bind the M-line to the sampled cardiac interface and check both extrema of its signed motion. Disk preflight found 170 GiB free. [Independent dispatch decision](../../../../.artifacts/wave-5d-bundles/batch-1/independent/stage-2-dispatch.json)

The first-trimester limb text in `cases/pregnancy/playable-chapters.js` describes paired distal shafts. The 12-week source in `pregnancy_anatomy.py` provides enveloping limb surfaces, and `cases.json` calls for four-limb identification. The opt-in 12-week chapters use separable laterality and joint landmarks and teach the external contour. The paired-shaft acquisition belongs to the supported mid-trimester scope.

## 5D-3 · Mid-trimester dispatch

Astra High cleared 104 saved chapters across the three 20-week visits after the 5D-2 gate. Work in the native maternal frame and apply the frozen fetal-local rotation and translation once. The runtime extensions get mid-trimester routes so earlier opt-in byte identities remain pinned. Three workers cover four anatomical groups. One owns biometry, neuro-face, spine and limbs. One owns the thorax, cardiac traces, outflows and their limited repeats. One owns the abdominal organs, omphalocele, cord, maternal landmarks and fluid. Each supplies independent fragments. The orchestrator owns the three assembled visit files. [Astra High dispatch decision](../../../../.artifacts/wave-5d-bundles/batch-2/independent/stage-3-dispatch.json)

The measured 15 mm umbilical opening stays open at both frame-8 lesion planes. The membrane covers continuous bowel through the opening and the cord attaches at the apex. Keep all four tissue anchors visible and test the intact control. Distinct 20-week limb shafts, the visible cardiac interface, actual biometry contours and the pocket's physical endpoints each require a registered structural source. The maternal-vertical fluid ruler carries the same two endpoints into B-mode and 3D. [Exact anatomy and negative controls](../../../../.artifacts/wave-5d-bundles/batch-2/independent/stage-3-dispatch.json)

## 5D-4 · Late-trimester dispatch

Astra High cleared three late visits after the mid-trimester gate. Use the native 32-week frame and the same exact fitted HRA-derived r04 placenta across 3D, B-mode and annotation. The 28-row comparison pairs each ordinary override with the donor cut. Eleven saved masks change and 17 views exclude both cuts. Assess source clearance, cord entry and adjacent views before binding the fitted donor. [28 override rows](../../../../.artifacts/wave-5d-bundles/pre-dispatch/late-placenta-baseline-28.csv)

Use measured HC, AC and FL to recompute the current Hadlock weight. Keep the existing prior 28-week point and withhold the current weight when a current input is unavailable. The native late cavity contains an eligible 26.7 mm vertical interval, so the 17 mm abnormal ruler needs coherent same-case fluid geometry and relevant survey evidence before assigning low fluid. Preserve ordinary playback for any unsupported finding.

Cord nodes 6 and 8 are separated candidate free-loop sites outside the fitted placenta and fetal exterior. The saved repeat at node 12 is intraplacental. The proposed new sites require a governed arterial lumen and full visible gates at verified angles of at most 60° with unaliased sampling. Use both valid distinct sites for a modeled persistence claim. Withhold EDV and resistance classification if the trace is interrupted. [Independent dispatch decision](../../../../.artifacts/wave-5d-bundles/batch-3/independent/stage-4-dispatch.json)
