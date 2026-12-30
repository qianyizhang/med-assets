# Guides validation

Historical source checkpoints `5a29d602`, `4213ad17` predate the PR rewrite. They identify local runs against the issued study `e3269372`. Use the linked replay instructions and pinned inputs for new comparisons.

[Review of 18 known issues](#review-of-18-known-issues) · [Study-wide review of 116 presets](#study-wide-review-of-116-presets)

## Review of 18 known issues

**Nine of 18 known issues had a direct, reproducible failure mechanism.** Four more had a useful warning. Three escaped detection and two have disputed baselines. Sixteen presets raised at least one flag. Counting every flag as a successful detection would overstate coverage.

This is a retrospective comparison with the [v1.1 trial outcomes](ultrasound-guides-v1-1.md#closeout) on the [original tasks](https://github.com/qianyizhang/med-assets/blob/0e3eb8fe6d728a3f43ac3ebba36c898b0ac8ea95/sites/workbench/guides/known-issues.json). The task definitions were informed by those trials. No independent clean cohort was rated, so precision, false-positive rate and prospective sensitivity are unknown. The checks are report-only. All 18 issues stay open.

## What counted

A **direct** finding reproduces a documented defect or its measured mechanism on the intended part. A **warning** localizes a credible risk but leaves an alternative explanation. A **miss** gives no relevant warning. A **disputed** task needs the prior interpretation reconciled before scoring it. These are review judgments made after measurement. The runner only emits observations. It never assigns the verdicts below.

| Issue | Result | Decisive evidence on the selected study |
| --- | --- | --- |
| 01 Neck membranes | Warning | Skin and amnion split into 9 and 6 native groups. This cannot establish which boundary a reader follows. |
| 02 Wider fluid pocket | Warning | Skin split into 6 groups. The fluid itself stays connected on all three cuts. The missing grayscale boundary needs review. |
| 03 Early spine | Miss | Connectivity depends on adjacency, but all 11 source pieces survive by count with diagonal neighbors. No test distinguishes the central echoes from skin. |
| 04 Right arm | Direct | Two arm sections on all three cuts. The cord shares 25 native centers with the arm and forms a second fetal attachment. On the following cut 103 of 894 arm samples also belong to cord. |
| 05 Posterior fossa | Direct | The crop loses 439 of 2,778 skull samples on the saved cut. The alternate crop retains all. The cerebellum fits both windows and still needs an independent margin check. |
| 06 Upper lip | Disputed | The previous cut has three groups, but 881 of 890 samples belong to one. The saved cut is connected. Readers disagreed on the baseline. |
| 07 Profile | Miss | Nose and lip fit both windows. Forehead and chin lack separate masks and remain unverified. Nasal bone adjacency does not explain the missing chin. |
| 08 Sac attachment | Direct | A 7.55 mm³ source intersection becomes zero shared native centers. The membrane splits from 1 solid into 10 groups. |
| 09 Axial spine | Direct | Saved cut 13 has 12 coarse mask samples but zero detailed vertebral samples. Cut 22 has 112 detailed samples in three groups. |
| 10 Forearm | Direct | Two source pieces become one 47-cell group. The saved section has three patches. Counting patches cannot identify shafts. |
| 11 Hand | Warning | Nine source pieces become two native groups. A successful alternative plane on the original field limits the inference about fingers. |
| 12 Pancreatic tail | Direct | 1,656/1,656 pancreatic paths interrupted. The alternative clears all 2,197 but a reader still picked the wrong tissue. |
| 13 Renal branches | Warning | The collecting system splits into 8, 5 and 3 groups across the three sections. These counts cannot identify which branch should meet the channel. |
| 14 Short iliac | Disputed | The named section is present throughout. The original retest asks to track one vessel. A complete fork is a separate claim. |
| 15 Long iliac | Direct | 482/943 paths interrupted. The alternative has 0/1,238 and all 81 aperture elements supported. |
| 16 RV inflow | Direct | 1,503/7,645 right ventricular samples have competing lumen membership. One valve sheet misses all three cuts. These are central samples, distinct from the prior close-up pixel counts. |
| 17 Carotid fork | Direct | The external and internal branches share 986 and 401 native centers with the vein. Only 38/2,304 internal branch samples on the saved cut are exclusive among the tested rivals. |
| 18 Thyroid node | Miss | The node and vessel masks are distinct. The faint rim and grayscale confusion remain outside the test. |

## What the checks measure

[AssetKit](../../src/assetkit/anatomy/__init__.py) compares positive-volume intersections and independent registered occupancy masks. Sampling compares filled source pieces with 6- and 26-neighbor groups. Counts alone cannot distinguish loss from merger. Identity compares named rivals before material assignment. Shared membership can be intentional. A clear result says nothing about an unlisted rival.

[Acquisition checks](../../src/med_assets/ultrasound/validation/__init__.py) use the selected variant, actual aperture support and central rays on the saved cut and both neighbors. They test the displayed crop, declared section counts with 8-neighbor adjacency and upstream air along each ray, including outside the crop. They use native cell centers with the skin exemption and separately sample the oriented vertebral detail for 09. They omit lateral energy, grayscale interpretation, arbitrary free scanning and the other cardiac phases. Matched controls change only the measured acquisition or display inputs. Confirm clinical or teaching claims separately.

Compared with recorded GPU measurements, aperture counts agreed on 54/54 cuts. Full-field target counts agreed on 104/105 available comparisons. The 05 skull differed by one sample (2,778 versus 2,777). The CPU approximation is suitable for this crop discrepancy, with no claim of exact renderer parity.

## What changed outside a trial's target?

[Regression comparison](../../src/med_assets/ultrasound/validation/regression.py) used the original ordered scan and tissue digests and aperture support from eight archived trials. The scope was every sweep on the same region and variant. The intended target was one preset per field. The changed counts include repeated positions across trials. No new fields were installed or rendered.

| Trial | Changed positions / tested | Outside target | Changed presets |
| --- | ---: | ---: | ---: |
| 01 | 226/275 | 201 | 10 |
| 02 | 25/25 | 0 | 1 |
| 03 | 228/275 | 203 | 10 |
| 06 | 164/715 | 139 | 9 |
| 08 | 25/25 | 0 | 1 |
| 10 | 119/715 | 94 | 6 |
| 10 material variant | 140/715 | 115 | 7 |
| 11 | 140/715 | 115 | 7 |

Six trials changed 867 positions outside their targets. All 1,040 distinct control positions matched their recorded returns. A difference identifies review scope. It does not prove a teaching regression or count toward the nine direct findings.

## Replay and retention

Use the [regional replay commands](../../experiments/ultrasound-sweep/volumetric/README.md#screen-the-18-known-issues). The runner, synthetic failure tests and this record travel together on top of the [assembly audit](ultrasound-occupancy.md) at `5a29d602`. Two full runs produced identical private JSON, 170,259 bytes with SHA-256 `0d076daa2afeb31d500488d903bfa21a01ea5a1b9fa4b0da54a311e8f3137a7c`. The file records study identity, capture input digest and the original retests. Retain the original campaign captures under their existing private review plan. Regenerate detailed results locally. Keep decisions with the lesson owner.

## Study-wide review of 116 presets

**The new report retained all nine direct detections and four useful warnings. Likely false alarms fell from 38 to 14 among the other 98 presets.** One unresolved spleen view also left the queue. Keep the checks report-only.

The [follow-up appearance screen](ultrasound-guides-calibration/results.md#appearance-screen) adds independent boundary, competitor and continuity measurements. Its larger referral list is a research comparison. Keep this report as the routed baseline and judge new readings against the actual lesson prompt.

### Paired results

The [first study](#what-counted) assessed the 18 known issues. The next review compared the other 98 presets with the lesson cues, saved images and prior review notes. We kept both sets of judgments fixed before rerunning the measurements. The same cases informed the refinements. This is a retrospective workload estimate. Prospective sensitivity and specificity remain unknown.

| Measure | Original | Refined |
| --- | ---: | ---: |
| Direct failure mechanism detected | 9/18 (50.0%) | 9/18 (50.0%) |
| Direct finding or supporting warning | 13/18 (72.2%) | 13/18 (72.2%) |
| Any preset flag on known issues | 16/18 | 14/18 |
| Likely false alarms among comparison presets | 38/98 (38.8%) | 14/98 (14.3%) |
| Any preset flag among comparison presets | 55/98 | 23/98 |
| Presets referred for either local or shared review among comparison presets | 55/98 | 30/98 |
| Presets with a local review across the study | 71/116 | 37/116 |

The direct checks still identify the mechanisms in 04, 05, 08, 09, 10, 12, 15, 16 and 17. Warnings remain in 01, 02, 11 and 13. The unrelated alerts on 03 and 07 moved to diagnostics. They and 18 remain missed. The unresolved 06 still flags and 14 remains quiet. No original issue has been retired.

Of the 32 fewer comparison presets in the local queue, 24 were likely false alarms, seven moved entirely to shared review and one was the unresolved splenic hilum. All 43 previously quiet presets stayed quiet. The other four unresolved tasks remain flagged. The spleen sweep had 76/81 elements supported on the saved cut. Recheck the subtle hilar vessels independently. A small aperture loss does not establish that these structures are readable.

The 14 remaining likely false alarms involve ten sampling flags, three plane or contact flags and two acoustic flags, with one overlap. They include repeated spinal, valve and muscle findings. The two bladder views still trigger despite a visible outline. Measuring the first interface reached on each ray does not directly test perimeter readability.

### What changed

[Review routing](../../src/med_assets/ultrasound/validation/triage.py) preserves raw measurements, including failures and unavailable evidence. The three percentages below are experimental reporting choices, without clinical or release standing.

| Check | Rule and limits |
| --- | --- |
| Sampling | Report a change driven only by diagonal connectivity as diagnostic. Extra groups totaling at most 1% of occupied cells outside the expected largest groups are diagnostic. Keep complete dropout and fewer groups on required targets visible. A count cannot distinguish a lost part from a merger. |
| Plane and crop | Keep supporting parts separate from required targets. Where a task names a collective landmark, count the declared minimum number of members on each cut. Preserve missing required sections and clipped required outlines. Apply the 1% satellite rule to excess section groups only. Aperture loss below 10% stays diagnostic. |
| Acoustic access | Count beam columns reaching the displayed feature and the fraction interrupted before reaching its first sample. Keep the original blocked sample totals. Flag at least 10% interrupted columns except for declared shadow, supporting or map-only tasks. Full blockage of the intentionally obscured distal aorta is expected. The pancreatic tail still has 37/37 approaches interrupted and the long iliac 30/60. |
| Occupancy | Group by region and volume variant, then by relationship and both mesh digests. Record each evaluated preset and patch. Keep independent identity alerts on the local cut. The [assembly audit](ultrasound-occupancy.md) measures actual sweep exposure. |

Five assembly reviews retain eight distinct pair findings across 15 presets. They cover the first-trimester arm and cord, the mid-pregnancy membrane attachment, the carotid vessels, the aneurysm and vena cava, and the cardiac outflows. Eight of those presets also have a local flag. The resulting 44 unique presets with any review include 30 in the comparison group. Grouping does not repair the underlying conflicts.

### Evidence and replay

[Run the screen](../../experiments/ultrasound-sweep/volumetric/README.md#screen-the-18-known-issues) with the selected regional study. The comparison uses the unmodified study at baseline `4213ad17` and the implementation accompanying this record. It covers 347 saved and neighboring cuts, one station per preset. All 2,117 prior observations matched on status and the original measurement fields. The arches task also measures the ductus separately. All five added observations were clear. The study has 123 stops, so this result does not certify every cue or phase.

The separate regression comparison used eight archived field trials. Six have changes outside the intended target and all recorded returns match. These historical comparisons are not new renderings of all 116 sweeps. No trial changed the selected study.

Keep the private JSON, frozen baseline and comparison table in the local review bundle. The full report is 909,625 bytes, SHA-256 `66ef1947ac7924e7f1921155d76c153e66751feef7af347de8805e4889556a5a`. Review the reproducible bundle for retirement by 27 January 2027. Keep the original campaign evidence under its own retention decisions.
