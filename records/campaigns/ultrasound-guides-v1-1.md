---
description: Current Guides repair handoff and original visibility experiments for the 18 known limitations.
scope: Ultrasound Guides v1.1
status: experimental
last_update: 2026-12-29
document_class: coordination
---

# Ultrasound Guides v1.1 · Can learners find the landmark?

Historical source checkpoints `2663e716`, `8d4edfe8`, `58455f59`, `0be33679`, `bd875696` predate the PR rewrite. They identify local runs against the issued study `e3269372`. Use the linked replay instructions and pinned inputs for new comparisons.

## Current handoff

**30 December 2026 · [v1.0.1 selection](../../docs/ultrasound/release-v1.0.1.md).** Six tasks passed their original retests. Twelve issues remain. Keep #16 and G4 on the [separate cardiac track](ultrasound-heart-rebuild/results.md#reopening-conditions). G5 requires independent registration. The v1.1 threshold and all learning objectives stand.

## Pre-promotion decisions

**29 December 2026 UTC · Decide one repair at a time.** Across four campaigns, no repair has entered the installed study. Selection `e3269372` retains 116 presets, 123 stops, 18 [open teaching issues](https://github.com/qianyizhang/med-assets/blob/0e3eb8fe6d728a3f43ac3ebba36c898b0ac8ea95/sites/workbench/guides/known-issues.json) and seven [open assembly groups](ultrasound-relationship-repairs.md). The private comparisons await owner decisions.

| Decision | Presets | What carries forward |
| --- | --- | --- |
| Review for an isolated change | 04, 09, 13, 14, 15 | Five candidates. Recheck the original task on the exact proposed study. |
| Retain partial evidence | 01, 02, 03, 08, 11, 17, 18 | Keep the adverse examples. #01 missed shallow boundaries. #08 still has faint side echoes and a changed patch assignment. |
| Hold for a missing boundary or source | 05, 07, 10, 12 | Require a new anatomical or acquisition finding before tuning again. |
| Decide severity separately | 06 | Proposed Limited. Keep the fading corners and cut 17 notch. No resolution credit. |
| Reject the combined heart fit | 16 | A genuine valve echo coexists with chamber reversals. The sampled hinge and long-axis views regressed. |

The [v1.1 conditions](../../docs/ultrasound/README.md#known-issues-and-the-v11-target) still require eight net resolutions and zero misleading interpretations. Five retirements would leave 13 issues. Even adding #01 and #08 would leave 11. The separate right foot, language corrections and geometry checks earn no credit against this count.

### First delivery decision

**The first candidate was #13, the lower renal branch.** The private comparison changes the longitudinal sweep, elevation setting and display window. Its obstruction anatomy and transverse control are unchanged. Both readers located the junction and branch tip on five central and offset sections. Other pockets can look detached. Keep the claim specific to the tested branch.

Isolate that acquisition on the issued study. Recheck the opening, both neighbors, both historical offsets, fresh sections, all 25 positions in each obstruction sweep and the non-obstruction control. Require a continuous grayscale trace into the branch before checking the map. Keep the adverse island example, both-player opening and return, and the [selection checks](../../docs/ultrasound/README.md#make-a-change). Stop at a scoped decision. Only an explicitly approved [promotion PR](../../docs/adr/0008-promote-ultrasound-guides-by-pr.md) changes teaching.

Next review #09 with the full torso and all three spinal landmarks, then #14 and #15, then #04 with G1. Keep the two iliac cases explicit in both languages. #14 is the negative case. Verify #15 by turning within the positive case. Check the right foot separately for its opening field, heel and return. Do not import a combined build to deliver one result.

### Evidence to reuse

| Source | What changed the decision |
| --- | --- |
| [Original trials](#closeout) and [two waves](ultrasound-guides-repair-campaign/results.md) | Only #09 and #15 from the original six remain in the five. An in-plane rotation can repeat one physical section. Correct tracking can hide an error on direct entry. Preserve both challenges. |
| [Calibration and acquisition](ultrasound-guides-calibration/results.md#follow-up-comparisons) | The two revisions match throughout #09, #13, #14, #15 and the right foot. None of the 25 #04 scan/map pairs match across them. Bind elbow evidence to the exact first-trimester assembly. |
| [Assembly results](ultrasound-guides-calibration/results.md#registered-assemblies) | G1, native G2 with G7, G3 and G6 had scoped technical successes. Keep G7’s painted-label discrepancy and #17’s identity problem open. G5 needs independent registration. In the reduced study, 12 resolved case checks yielded zero eligible claims because #16 still failed. The wider study also fails stock compatibility. |
| [Heart](ultrasound-heart-rebuild/results.md) | Hold G4. Check anchors and three protected openings before expanding. A sampled path, real tissue response, correct chamber order and credible moving anatomy need separate evidence. |
| [Validation](ultrasound-validation.md#study-wide-review-of-116-presets) and [architecture trials](ultrasound-guides-calibration/results.md#appearance-screen) | Adding appearance alerts increased referrals from 37 to 75 of 116. Keep them for triage. The bounded [AssetKit fit](../../src/assetkit/README.md#propose-an-assembly-fit) proposes changes for review. The hybrid renderer exceeded the GPU budget on repeat runs. Keep the current renderer. |

Use the [early screen](../../docs/ultrasound/protocol-benchmark.md#screen-before-expanding) and [trial record](../../docs/ultrasound/experiment-template.md). Expand only for a surviving change or a bounded diagnostic that can affect a decision. Keep current priorities here and leave dated ledgers, source identities and recovery instructions with their original comparisons.

## Destination

The following record covers the original visibility trials. Even nine successes in A and C would have left five of the six baseline misleading tasks. Assess the unchanged retest, the specific misleading cue and formal qualification separately.

## Campaign result · 28 December 2026

**Release held.** Six trial settings have independent evidence of an improved learner action. Even if all six were approved with no new issues, 12 affected presets would remain. The limit is ten. The review found concrete false continuations in 04 and 17. The original 01 membrane task also remains unresolved. There is no evidence for a zero-misleading selection.

| Decision | Presets | Count |
| --- | --- | ---: |
| Candidate for further review | 02, 07, 08, 09, 11, 15 | 6 |
| Reconcile the baseline before crediting improvement | 06, 14 | 2 |
| Reject a convincing wrong interpretation | 04, 17 | 2 |
| Hold for incomplete evidence | 01, 03, 05, 10, 12, 13, 16, 18 | 8 |

**No promotion.** The selected 123 stops, all 18 issue entries and the original severity register remain unchanged. Zero entries retired, zero added. A favorable reading on a private comparison cannot remove an entry. The counterexamples below belong to existing tasks. No clinical sign-off or user study has been performed.

See the [outcomes and handoff](#closeout) for all 18 decisions.

## Model relationship

The [guide catalog](../../sites/workbench/guides/guides.js) chooses the displayed stop. The [study selection](../../packages/ultrasound-runtime/regional/guided-studies.json) pins anatomy inputs and rendering. Compare the source geometry, sampled tissue, beam path, grayscale output and final crop in that order when tracing a failure. Change the earliest layer shown to be wrong. Keep shared anatomy and rendering intact when a local viewing change suffices.

Use the [original retest for each preset](https://github.com/qianyizhang/med-assets/blob/0e3eb8fe6d728a3f43ac3ebba36c898b0ac8ea95/sites/workbench/guides/known-issues.json), the [controlled comparison](../../docs/ultrasound/protocol-benchmark.md#run-a-controlled-comparison) and a fresh [trial record](../../docs/ultrasound/experiment-template.md). The [teaching review](../../.agents/skills/build-review-deck/DESIGN.md#teaching-review) owns severity. These ratings are provisional judgments about the saved task. They grant no clinical, asset or release approval.

## Baseline evidence

The local review at `2663e716` reproduced all 18 saved images from the earlier `8d4edfe8` comparison. It inspected the 25-frame sweeps, varied display and acquisition settings, and checked the underlying tissue or geometry. The earlier search was exploratory. Its best frames and angles below are leads for controlled tests. Do not use any of the 450 inspected frames as unseen validation data.

| Baseline severity | Review numbers | Meaning for this campaign |
| --- | --- | --- |
| Misleading · 6 | 01, 02, 04, 06, 14, 17 | Test the plausible wrong answer first. |
| Unusable · 8 | 03, 07, 08, 09, 10, 11, 12, 15 | Recover the named action at teaching size. |
| Limited · 4 | 05, 13, 16, 18 | Protect the useful orientation while testing the missing detail. |

**Evidence constraint.** The current private benchmark marks all 18 references partial. Ten selected primary bindings match and eight are absent. RV inflow also has a catalog hold. No formal numeric pass is available on these bindings. For 01, 02, 03, 05, 06 and 07 the displayed close-up and the stored benchmark capture have different pixels. Pin both. A severity improvement leaves source and scoring holds intact. Keep acquired images, AI drafts, review marks and trial records local.

## Original questions

- Which of the apparent improvements survive an independent grayscale check without cues? Which disappear on a slightly different cut?
- Where does loss occur between editable surfaces, sampling and beam mixing? A finer grid cannot supply a missing source feature.
- Which missing or partial references can support the exact landmark and plane? Resolve this independently of tuning. Record a hold if the reference cannot answer the question.

## Frozen procedure

1. **Diagnose all 18 before choosing fixes.** Restore and reproduce the saved study. Inspect surfaces, sampled cells, obstruction, image and framing. Slice registered source meshes for all seven D tasks before refining any grid. For 14 and 17 establish vessel identity and continuity first. Map each potential reconstruction to its uses. In parallel, audit reference evidence separately from trial outputs, starting with 01, 02, 04, 06, 14 and 17.
2. **Select bounded comparisons.** Start with 05 (display control) and 09 (plane crossed with zoom). Only the display changes in 05 and 07 qualify for a compact record. Check 12 with matched controls. Prioritize remaining misleading tasks. For D, start with paired 01 and 02 only if the source supports them. Apply the [regional dependency check](../../docs/ultrasound/refinement-spec.md#regional-scan-changes). Reconstruct when all affected uses can be tested here. Defer broad retests to a separate session and preserve release dependencies.
3. **Test and challenge.** Isolate factors. Run protected tasks and rollback before accepting evidence. Test anatomical identification separately from grayscale, starting with the chambers in 16. Build the [teaching comparison](../../packages/review-deck/README.md#teaching-review) after the independent reading. Record failures as well as gains.
4. **Reconcile.** Compare the evidence to each original retest. Count candidate improvements, severity changes, formal holds and promoted resolutions separately. Check the whole selection before recommending release. Leave the study unchanged when gates fail.

For each row, freeze the current station and reserve two new off-grid cuts or independently chosen nearby poses before tuning. Use the same offsets for the control and proposed setting. Inspect at least the immediate neighbors and the complete trace when continuity is claimed. For the first pass, test the named variation and one refinement at most, plus the required control combinations. Stop on a protected regression, loss of probe support, misleading cue, unexplained drift or insufficient evidence. Log the counterexample. Reopen with a new hypothesis instead of tuning to the test.

## Planned comparisons

Numbers follow the private review order. Preset IDs are the durable join keys. Each expected result below is a prediction to test. The linked issue retest remains the acceptance check.

### A · Recover a view without changing anatomy

| View and preset | First comparison | Expected improvement and reason to hold |
| --- | --- | --- |
| 05 · `pregnancy-mid-normal--posterior-fossa` | Move the display window down at fixed size and pose. Compare with the full sector. | Recover the back rim. Hold if the cerebellum still cannot be outlined or the opposite rim is lost. |
| 09 · `pregnancy-mid-normal--axial-spine` | Cross frame 13 versus 22 with original versus close framing. Check frame 21 as well. | Three distinct echoes appear together. Reject a map-only success or skin mistaken for bone. |
| 04 · `pregnancy-first-normal--limb-0` | Compare a 17 mm shift alone, an oblique orientation alone (−36° rotation, +11° tilt), then both. Reseat each time. | Follow both segments through the bend. Hold if the reader follows the cord or the bend disappears on adjacent cuts. |
| 07 · `pregnancy-mid-normal--profile` | Widen the 31 mm window toward 74 mm on the same plane. Test recentering separately. | Forehead, nose and chin fit together. A larger but unreadable silhouette still fails. |
| 13 · `abdomen-renal-obstruction--renal-right-hydro` | Compare frames 13, 5 and 1 at fixed scale. Test a small tilt separately. | Trace fluid into a branch. A longer dark pocket alone fails. Check a new cut beyond the candidate if the sweep ends there. |
| 18 · `thyroid-normal--thyroid-node` | Recenter by about 13 mm in cross section. Keep the 90° rotation as a private loss-of-context control. | Identify the smaller oval and bright center beside the vessel before revealing the map. Reject loss of vessel context. |

### B · Test continuity before improving vessel appearance

| View and preset | First comparison | Expected improvement and reason to hold |
| --- | --- | --- |
| 14 · `aaa-negative--right-iliac-short` | Verify identity in registered source sections and cells. Locate the right iliac in cross section and follow it across neighboring cuts. | Reject a false connection. Track reconstruction of the complete fork separately pending same-case evidence. An unclear fork still blocks release if it misleads on this task. |
| 17 · `carotid-normal--right-bifurcation-gray` | Inspect registered cross sections before and after the fork. Test segmentation and placement separately from a new sweep. | Trace both arterial branches back to the trunk while the jugular remains separate. A convincing Y with a vein in it fails. |

### C · Separate obstruction, alignment and phase

| View and preset | First comparison | Expected improvement and reason to hold |
| --- | --- | --- |
| 12 · `abdomen-survey--abd-tail` | Compare original and left-flank approaches aimed at the same tail. Match depth and window where possible. Then vary depth alone. | Recover direct paths and a recognizable tail near the spleen. Hold if only the map identifies it or increased gain reveals only texture. |
| 15 · `aaa-positive--right-iliac-long` | Cross original versus alternative contact with 0° versus 17° rotation at fixed gain. Trace blocked paths separately. | Continuous walls and lumen agree with a same-case cross section. View 14 is a different case. A longer shadow or more samples alone fails. |
| 16 · `echo-normal--rv-inflow-section` | Compare phases 0.20, 0.35 and 0.50 at fixed scale. Test magnification separately. Independently investigate [registered chamber identification](../../docs/ultrasound/protocol-benchmark.md#separate-tissue-appearance-from-identity) across phases. | Find the valve and distinguish the chambers before labels. Preserve the [clear approach](../../docs/ultrasound/README.md#decision-register) and obstructed control. Do not thicken the leaflet to force visibility. |

### D · Preserve small structures through sampling

After the source checks, rebuild only supported local fields from the same surfaces at a finer pitch. Compare original and finer fields with the receiver fixed. Only if the map recovers the cue and grayscale still fails, isolate material or beam effects against both fields. Check detail boundaries, memory, payload, startup and warm rendering before extending a technique. No global renderer change is proposed.

| View and preset | Distinguishing test | Expected improvement and reason to hold |
| --- | --- | --- |
| 01 · `pregnancy-first-normal--nt` | Compare the sampled fluid, skin and outer membrane with independent cuts through the source surfaces. | The narrow internal slit remains separate from external fluid. Reject selection of the broad outside band. |
| 02 · `pregnancy-first-abnormal--nt` | Repeat the same comparison on the wider pocket. Test beam thickness separately. | Both edges survive adjacent cuts. Hold if bright islands interrupt the pocket or the difference from 01 disappears. |
| 03 · `pregnancy-first-normal--first-spine` | Preserve individual bone components and check their position relative to skin on frames 12 and 13. | A row of echoes stays distinct beneath the skin. A sharper skin line alone fails. |
| 06 · `pregnancy-mid-normal--upper-lip` | Compare sampled lip and nostril contours to source sections, then isolate interface contrast. | Follow a continuous lip below both nostrils. Hold on any false gap or invented closure. |
| 08 · `pregnancy-mid-abnormal--omphalocele-sagittal` | Preserve the membrane at finer pitch, then vary material separation of membrane, bowel and cord. Check a perpendicular cut. | Trace the sac and cord insertion in both planes. Reject a single bright stalk or floating join. |
| 10 · `pregnancy-mid-normal--limb-0` | Verify two forearm shafts before and after sampling. Test a longer section independently. | Follow separate shafts through adjacent cuts. Reject a single fused bar or disconnected beads. Keep the thigh field unchanged. |
| 11 · `pregnancy-mid-normal--right-hand` | Compare the hand outlines and individual hard-tissue samples through a rotated sweep with the same wrist anchor. | See a palm and separate finger echoes. Hold if the hand merely broadens or finger identity jumps across cuts. |

## Prior observations

These are prior diagnostic observations, not results of this proposed campaign. Reproduce them on the pinned control before relying on them.

| Observation | Consequence |
| --- | --- |
| 05 had acquired depth beyond the crop. In 09 the saved cut contained zero spinal-center samples versus 112 on frame 22. | Isolate cropping from changing the plane. Beam samples do not measure learner recognition. |
| 14 had an isolated right iliac component. In 17 the external carotid and jugular overlapped by about 16 mm² on one section. | Inspect true connectivity and identity before treating two dark circles as a fork. |
| 12 had 1,656 of 1,656 central pancreatic paths interrupted. A different approach had 0 of 1,862, with changed depth and framing. | Repeat with matched controls. Do not attribute every shadow to a specific material without tracing it. |
| 15 improved from 482 of 943 interrupted central paths to 592 of 1,276 after rotation, about 51% to 46%. | More of the vessel entered the view, yet nearly half the sampled paths remained blocked. Report numerator and denominator together. |

## Closeout

### Phase 1 · identity and diagnosis

The `58455f59` player reproduced the earlier guide captures exactly in a fresh private restore. Both players accepted the study. The approved plan and comparison procedure were recorded at `0be33679`. All 18 × 25 sweep positions were replayed. The 54 live station and neighbor scan/map pairs matched both the earlier review and the regional rendering harness. For all seven D tasks the targeted raw exports matched the registered mesh bytes after applying the declared scale. The source sections were checked separately from tissue sampling. Six surfaces in 05 and 16 used transformed or phase-specific inputs, so their checks cover the mounted cerebellar, fluid, leaflet and chamber surfaces only.

An independent reference audit inspected 42 private clinical files. Thirteen tasks have partial landmark examples, 08, 15 and 16 have orientation examples only, and 14 and 17 lack a defensible matching acquisition. All 18 formal scores remain blocked. Preserve the historic catalog. Its `references.json` reports CC BY 4.0 for aortic-screening frames 30 and 48 while the [current source record](../../experiments/ultrasound-sweep/research/aortic-screening.json) and installation say 3.0. Neither was used as an iliac exemplar.

### Phases 2 and 3 · controlled outcomes

Four separate blinded agent readings covered 337 image presentations across the original comparisons, new mechanism tests and removal of trial layers. Presentation counts include repeats and controls. Trials used 500 × 350 grayscale, random arm ordering, matched neighbors and newly reserved off-grid cuts. Operators then verified locations against the tissue or registered part. Readers had no maps or variant identities during the initial reading. Each result below is local to the tested cut and settings.

| View | Decisive comparison | Disposition and condition to revisit |
| --- | --- | --- |
| 01 | At seven subdivisions per native axis the inner slit was distinguishable from the broad outside band. Neither 4 nor 7 MHz reliably exposed a separate amnion. | Hold. Trace skin and membrane independently across cuts. The internal fluid alone is insufficient. |
| 02 | At 4 MHz and 1.6 mm elevation both margins were traceable. On the same acquisition the issued field broke the lower boundary. An additional 7 MHz comparison also showed both margins. | Candidate. Preserve the wider pocket and check the entire paired sweep. Keep variant detail isolated. |
| 03 | Of eleven disconnected components, nine are substantial and two have about 0.00004 mm³ each. Finer sampling and cut 12 still left the central echoes against skin. | Hold. Recheck source separation before another receiver trial. Do not interpret the component count as eleven identifiable centers. |
| 04 | The 17 mm slide, −36° rotation and 11° tilt showed a bend. The reader's reported tip at 59% across and 22% down belonged to cord on all five cuts. The two masks share 25 native cells. | Reject. A bounded source-plane screen found no robust cord-free distal trace. Reopen with wrist and cord evidence and regression coverage for the 11 shared presets. |
| 05 | Moving the crop top from 23.09 to 36.65 mm at fixed width recovered the back rim. The full-field pixels matched. The cerebellar margin still vanished at both ends, including in a separate frequency trial. | Hold. Require the internal outline, beyond the skull margin. |
| 06 | Two readers followed the trial lip between the nostrils. They disagreed on the original. A region-wide field altered 164/715 positions. | Review only. Reconcile the baseline, then test whether the local field is necessary. No downgrade or count credit. |
| 07 | Widening to 74 mm, centered at −10 mm with top at 11.1 mm, retained forehead, nose and chin through nearby cuts. The full acquisition was identical. | Candidate. Keep the chin in frame through the profile sweep. |
| 08 | The cord intersects the membrane in the source. The membrane sampled into ten groups originally and one on the fine grid. Both planes supported tracing the rim to the attachment. Removing detail broke the rim again. | Candidate for the visible junction only. Check both planes and keep material sensitivity tests separate. |
| 09 | At cut 22 the first closer view still confused posterior echoes and skin. A separate 7 MHz test with matched compensation, 1.6 mm elevation and 32 mm framing let a fresh reader locate all three. Three registered groups persisted on five cuts. | Candidate. Retain the frequency and beam controls. No geometry change. |
| 10 | Two source shafts became one 47-cell group. A fitted plane and finer grid showed both in the map. Changing incidence and trying the existing femoral shaft properties still lost the second grayscale trace. | Hold. Require independent material evidence and two continuous echoes. Keep the experimental material out of the candidate. |
| 11 | A new supported plane through the hand plus a 40 mm window and 1.6 mm elevation showed individual finger echoes. Another reader succeeded after removing the finer hand field. | Candidate on the issued field. The extra layer changed 140/715 positions across seven presets. Keep it out. |
| 12 | At 155 mm depth the flank approach cleared all 2,197 sampled pancreatic paths. The reader chose tissue on the other side of the channel. Closest sampled organ vertices were about 54 mm apart. | Hold. Confirm the source frame and organ relationship before any model adjustment. Beam clearance alone was insufficient. |
| 13 | A −3° tilt showed a long arc. A separate source-guided plane through the upper offshoot showed a widening gap on neighboring cuts. | Hold. Require a traceable junction in the same renal long-axis view. |
| 14 | Two readers tracked the single right iliac section on both the original and the 92 mm close-up. Neither saw a split. | Review only. The original retest may already be met. Reconcile the fork language separately. No new fix credited. |
| 15 | The 25 mm entry shift with rotation lost 2/81 elements. At 17 mm displacement, 7.5° tilt and 17° rotation, 0/1,238 central paths were interrupted and all 81 elements stayed coupled. The same-case transverse check passed. | Candidate. The previous public stop is a different case. Preserve the private positive-case cross-check and clarify that distinction in any future bilingual promotion. |
| 16 | Motion was visible across 0.20, 0.35 and 0.50. Chamber identity remained uncertain. At 0.35, 14,436/61,106 close-up blood pixels matched multiple lumen masks. | Hold. A separate layer identified only unique chamber interiors across 30 registered map views. The 137-pair registration replay preserved the original scan and map pixels. No acoustic change. |
| 17 | At −16 mm, the [authored fork](../../models/carotid_fork_z_anatomy/README.md) reduced daughter overlap from 23.22 to 0 mm² but increased external artery–jugular overlap from 2.36 to 15.82 mm². The apparent daughter was present upstream. | Reject. Neither native nor authored placement solves both conflicts. Reconcile three vessels and revalidate all six carotid presets, including plaque, before another fork claim. |
| 18 | An 8 mm transverse shift kept the vessel and node visible. A 90° rotation lost the vessel. The node rim remained equivocal even at reduced beam thickness. | Hold. Require identification without the map across adjacent cuts. |

**Interpretation limits.** Sample counts refer to central beam locations registered to the native target mask. The spine count uses the active detail label instead. Overlap areas are projected model sections. The chamber layer excludes multi-lumen pixels and marks only large unambiguous interiors. Its contours are diagnostic aids. Never treat these quantities as patient measurements, prevalence or learning outcomes.

### Phase 4 · protection and handoff

The subsequent [nine-region occupancy audit](ultrasound-occupancy.md) reproduced the two false-continuation risks and recorded additional contacts for review. It leaves these campaign decisions and the selected models unchanged.

- **Rollback and reach.** All 363 original scan/map pairs matched across 123 Guides stops. Both players passed the 49-frame heart and 41-frame pelvis checks and the sealed cardiac replay. A separate 5,540-render challenge covered the full sweeps sharing the proposed fields, including repeated controls. Removing the fields reproduced every control. A changed pixel is a regression signal requiring review, not proof of a teaching defect. Do not mount the trial fields across whole regions.
- **Runtime.** On Chrome 159.0.8154.113 with Metal, 42 interleaved 40-frame runs on the original poses each met the existing 4 ms GPU p95 check. The highest observed p95 was 2.76 ms. Individual extra textures cost 5.22–15.41 MB decoded. These are probe measurements on one machine. They do not establish public payload, cold startup or whole-player acceptance.
- **Private study.** The selected digest starts `e3269372dba42879`. The isolated Scanner comparison starts `0e900cae2c6ceefd`. It includes the six candidates, two baseline reviews, their controls and complementary planes. All 93 scan/map pairs on 19 short sweeps reproduced, including return to grayscale and saved position. This compact study has no release or catalog standing. Keep the 123-stop selection for teaching.
- **Evidence.** The private workspace `.artifacts/us11-58455f59/` contains the frozen plans, local recipes, source checks, independent readings and comparison deck. At `bd875696` the [replay check](../../docs/ultrasound/protocol-benchmark.md#replay-an-isolated-trial) accepted `scanner/` with `scanner-proof.json` and rejected a substituted map digest at the exact frame. Keep private inputs and image hashes local. Review retention by 2027-01-27 while the defects remain open.
- **Handoff to the two waves.** The false continuations, #01 membrane and disputed #06 and #14 baselines went to the [repair campaign](ultrasound-guides-repair-campaign.md). See the [current handoff](#current-handoff) for the remaining decisions.

### Subsequent check of the archived poses

The [repair campaign](ultrasound-guides-repair-campaign.md#physical-independence-of-the-cuts) rechecked stored poses on 28 December 2026. The #08 transverse control and trial in the first read and field-removal comparison each contained five different images of one physical plane. The lengthwise and transverse orientations were distinct. Through-plane robustness of the transverse view remains unverified. The short Scanner #11 pair combined a control at −0.43/+0.57 mm with the field-off trial at −0.54/+0.38 mm. Repeat these comparisons with matched, physically distinct neighboring cuts. The earlier local observations, exact playback checks and six candidate designations stand within those limits.
