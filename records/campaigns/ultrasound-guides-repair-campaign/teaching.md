# Eighteen teaching experiments

**These are the frozen teaching questions.** The [results and reopening tests](results.md#teaching-decisions) supersede the provisional dispositions below. Saved severities refer to the issued views. See the [owner decisions](../ultrasound-guides-repair-campaign.md#nine-view-checkpoint) and [Phase 1A readings](phase-1a.md) for the starting evidence.

Use the original [issue retests](https://github.com/qianyizhang/med-assets/blob/0e3eb8fe6d728a3f43ac3ebba36c898b0ac8ea95/sites/workbench/guides/known-issues.json) and [route definitions](../../../sites/workbench/guides/guides.js). Each target originally opens on one-based cut 13. Keep every failed attempt as a control. Freeze new physically distinct challenges against the full history including 1A. Reuse matching controls by digest. Record a new hypothesis in a separate [trial sheet](../../../docs/ultrasound/experiment-template.md).

## 01 · Neck membranes

`pregnancy-first-normal--nt` · `#first/1/0` · Misleading · Hold · signal diagnosis

**Question.** Why is the outer membrane lost when a narrow inner slit is visible? In the fine field, the registered membrane is present at the central column on all five sections at about 65% of image height. The readers assigned the membrane to a line near 38–42%. The [normal and wider cases](../../../models/nuchal_translucency_ultrasound/README.md) share the same tapered window under different role names. Its 0.14 mm maximum departure from the donor is a construction check.

**Test.** Keep the geometry and caliper fixed. Compare the two identities on the source section, native grid, repeated labels and freshly sampled field. Record continuity along the membrane as well as its central presence. Measure thickness along the beam, incidence, surrounding materials, receive signal and final grayscale separately. Both surfaces have code 13 in the [normal recipe](../../../experiments/ultrasound-sweep/volumetric/gestation.py). Equal codes alone do not explain two structures at different depths. Test a supported local sampling or acoustic change only at the earliest proven loss. Preserve the half-station and thin-beam failures. Repeat after G1.

**Decision.** Follow each boundary separately across cuts before revealing the map. Reject tracing the broad external fluid band as the narrow internal space. Use #02 as a paired challenge with its own anatomy and settings. Protect the original neck landmarks and caliper reference. Hold if the source or either edge is ambiguous. Protect the modeled 1.5 and 4.5 mm pockets independently. Do not thicken the shared shell under G1. Bring any proposed reconstruction back with its evidence and affected uses.

## 02 · Wider pocket

`pregnancy-first-abnormal--nt` · `#first/1/1` · Misleading · Curved target · delivery held

**Question.** Did the visible margins depend on the finer field, the narrower beam, or both? The fluid was connected, yet a bright interruption broke the lower edge on the issued field.

**Test.** Cross issued versus fresh local detail with 6.4 versus 1.6 mm elevation at 4 MHz. Include the repeated-label control and remove detail at the winning setting. Keep the displayed window fixed. Confirm in an isolated abnormal case before seeking a full-study representation. Test both cases with their own source geometry. Use the [variant experiment](variant-detail.md) only if the benefit needs an added field.

**Decision.** Require continuous upper and curved lower margins through the center on neighboring sections. Reject the conspicuous bright block left by beam alone, even if a reader can trace the center. Preserve the issued display scale and the distinct wider shape without substituting external fluid. Use the 1.6 mm beam with freshly sampled detail as the visual target. [Test delivery](variant-detail.md) without changing the normal case. Recheck all 25 variant positions and protect the 275 normal positions.

## 03 · Early spine

`pregnancy-first-normal--first-spine` · `#first/2/2` · Unusable · Hold

**Question.** Are individual central ossification echoes inseparable from skin at the source or only after sectioning? Eleven source components survived by count with diagonal neighbors. Two were extremely small. The earlier cut 12 and finer sampling still left the center ambiguous.

**Test.** At registered levels, compare source-to-skin distances and disjoint section identities with the sampled and rendered trace. Keep cut 12 as a failure control. If the source supports separation, test one source-guided oblique plane with the same receiver, field and framing. Isolate beam incidence only after the proposed section contains the required echoes. Assess the actual separation in relation to the active grid and beam. A distance below 1 mm alone cannot rule out a usable section.

**Decision.** Locate distinct central spinal echoes separately from skin across neighboring cuts. Reject a brighter skin line or a count-only gain. Check the known visible outer echoes and preserve the first-trimester trunk. If the source relationship fails, document the missing evidence and the separate model decision required.

## 04 · Right arm

`pregnancy-first-normal--limb-0` · `#first/3/3` · Misleading · Rejected trial

**Question.** After [G1](geometry.md#g1--first-trimester-arm-and-free-cord), can a reader trace the true elbow through both segments? The original cut showed two disconnected arm sections. Carry forward the independent and combined geometry conditions separately. On the prior oblique view a reader followed the cord to a false tip.

**Test.** Freeze the original cut and the previous 17 mm slide, −36° rotation and 11° tilt. Cross the G1 survivor and issued anatomy with those two acquisitions after the four geometry conditions have been compared. Keep the crop matched for causal comparison, then verify the full field. Use the reported tip at 59% across and 22% down as a withheld identity check after reading. A new wrist-directed plane requires a fresh source section showing shoulder, elbow and distal arm clear of the cord. A change in limb pose must not disclose the winning condition to the reader.

**Decision.** Find the joint and trace arm on both sides through adjacent cuts. Require the marked bend and distal segment to remain in the arm masks. A convincing bend that switches to cord fails. Recheck all 11 normal presets and the genuine abdominal and placental insertions. Keep the geometric and teaching results separate.

## 05 · Posterior fossa

`pregnancy-mid-normal--posterior-fossa` · `#pregnancy/3/2` · Limited · Hold

**Question.** Did recovering the back of the skull also recover the internal cerebellar outline? The saved crop lost 439 of 2,778 skull samples. The lower crop recovered the skull but still lost both ends of the cerebellar margin.

**Test.** Reproduce the display-only control at fixed width 99.361 mm, moving the top from 23.089 to 36.65 mm. Require full-field identity. Then use a full record to test one adjacent plane through the fitted cerebellar and cisterna magna boundaries at that window. Compare the tissue transition at both ends before testing a local field. Preserve the current intracranial fit and head biometry.

**Decision.** Follow the internal cerebellar outline at both ends on the saved plane and both neighbors. Recovery of the skull rim alone is a negative result. Check the head, ventricular and posterior-fossa views. Repeat after G6 if their inputs change.

## 06 · Upper lip

`pregnancy-mid-normal--upper-lip` · `#pregnancy/6/1` · Misleading · Severity adjudication · no tuning

**Question.** Is the apparent gap reproducible in the original lip? The saved mask is connected. The previous section has three groups but 881 of 890 samples lie together. Readers disagreed on the original.

**Test.** Submit the unchanged five-section reading and the later notch on cuts 16–17 for a severity judgment. Both readers followed the broad band beneath the nostrils. They disagreed on its precise edges, lost the ends and saw no definite full gap. Preserve the competing tissue and both traces. Stop tuning.

**Decision.** Propose Limited for this task. Keep the existing Misleading status until adjudicated. Retain the open issue and zero improvement credit under either result. Reopen a comparison only on evidence of a specific loss or false gap.

## 07 · Facial profile

`pregnancy-mid-normal--profile` · `#pregnancy/6/2` · Unusable · Private candidate · display only

**Question.** Can widening and recentering restore the complete contour while preserving legibility? The original 31.32 mm window clipped the profile. The nose and lip masks cannot prove the forehead and chin are present.

**Test.** Compare the original window, width alone, center alone and the combined window [74, 11.1, 51.8, −47] mm in width, top, height, left order. Keep acquisition, tissue and receiver fixed. Compare full-field bytes under every display condition. Use the earlier close-up as the clipping control.

**Decision.** Trace forehead, nose, lip and chin in a single plane through the relevant profile sweep at teaching size. A tiny but technically present chin is insufficient. Require both margins, full-field identity, neighboring cuts and exact display rollback. Escalate any pose or field change to a full record. Advance the 74 mm recentered version to private integration. Width alone left the chin near the lower edge.

## 08 · Sac attachment

`pregnancy-mid-abnormal--omphalocele-sagittal` · `#pregnancy/7/1` · Unusable · Wave 2 · failed trial retained

**Question.** Can readers distinguish the cord attachment from the bowel that seems to continue below it? The altered cord meets the membrane over 7.551111 mm³ but the grid has zero shared centers. The membrane samples as ten groups. [G6](geometry.md#g6--normal-mid-pregnancy-cord) concerns a different cord.

**Test.** Compare issued, repeated-label and freshly sampled local fields at fixed acquisition. Reproduce the prior 48 mm display with 1.6 mm elevation. Isolate both settings separately. Verify the lengthwise and 90° transverse views. In the earlier transverse series, five images occupied one physical plane. Rotate first, translate along the **new** plane normal, reseat and verify distinct cuts on both sides in each condition. Remove the field at the same pose as a failure control. Keep the original wall opening, sac fluid, bowel and cord relationships.

**Decision.** Keep the issued stop. Reject the fine-field comparison for Wave 1. The rim is clearer, but a reader can follow bowel as a continuation of the cord. On the central transverse trial the cord ends near 41% of image height and bowel extends to 94%. In Wave 2 compare the separate memberships, shared material and projected contents on both planes. Require the correct attachment and stopping point. A dark lengthwise interior alone cannot establish absent bowel. No loader work for this task.

## 09 · Axial spine

`pregnancy-mid-normal--axial-spine` · `#pregnancy/8/1` · Unusable · One display test at cut 22

**Question.** Can the reader find all three landmarks together, separated from skin? Cut 13 had no detailed vertebral samples. Cut 22 had 112 in three groups. The first close-up still confused skin with a posterior echo.

**Test.** At cut 22 test one 80 × 56 mm window with top 52.516 mm and left −40.392 mm. The direct fetal section and its registered silhouette together span about 70.52 × 42.70 mm across the five archived cuts. Centering on that envelope leaves an estimated 4.74 mm per side. Treat this as a prediction. Compare against 32 mm and 195.88 mm at fixed 7 MHz, 6.72 depth compensation and 1.6 mm elevation. Require identical full-field pixels across crops. Separately verify moving the saved acquisition from cut 13, retaining valid positions on either side and the original pelvic and spinal detail. Do not clamp a shifted sweep at its endpoint.

**Decision.** The torso outline and all three correct centers must be identifiable together in one existing display on the saved and neighboring sections. Reject clipping, a third point on skin, or reliance on a second zoom. Confirm a fresh path and protect longitudinal spine and pelvic controls. No player UI change.

## 10 · Forearm shafts

`pregnancy-mid-normal--limb-0` · `#pregnancy/9/0` · Unusable · Hold

**Question.** Is the second shaft lost to material assignment, incidence or sampling? Two source pieces become one 47-cell group with code 13. The earlier fitted plane recovered two shafts in the tissue map. Applying the existing femoral properties produced only one stable bright line.

**Test.** Verify the right-side, level and material evidence for the forearm before trying another material. With the fitted plane and registration fixed, compare repeated labels and fresh source sampling. If both source sections remain intact, compare a supported side-by-side beam direction against the depth-stacked section. Check the thigh, chest and pelvis detail priority. Only then test an independently supported material assignment alone and with the field. Stop unsupported material work even if one line brightens.

**Decision.** Follow both distinct shafts on neighboring cuts, keeping elbow and wrist direction. Reject fused bars, isolated beads or a second shaft visible only on the map. The unchanged thigh and the old single bright trace are controls. Without an independent material basis, record the specific evidence gap and stop that arm.

## 11 · Hand and fingers

`pregnancy-mid-normal--right-hand` · `#pregnancy/9/1` · Unusable · Private candidate · no added detail

**Question.** Does the supported hand plane work without a new field? Nine source parts become two sampled groups. A second reader identified individual echoes after removing detail. The earlier single-state screen found 140 changed positions out of 715 across seven presets.

**Test.** Reuse the archived wrist-anchored pose from the field-off comparison. Verify the 81/81 elements achieved on all five previous test cuts versus 77/81 at the original station. The archived Scanner original used −0.43/+0.57 mm while its field-off trial used −0.54/+0.38 mm. Repeat both with the same fresh offsets. Hold anatomy fixed. Separate the pose, 40 mm window and 1.6 mm elevation. Check the chosen setting without the extra hand field against the earlier field-on result. Preserve the wrist throughout the sweep and compare the forearm and femur controls.

**Decision.** Require a distinct hand contour and separate finger echoes that stay attached to the same hand through the sweep. Reject a broad paddle or jumping identities. Exact digit count is outside this retest. Advance the wrist-centered 40 mm view with the 1.6 mm beam and no extra hand field. The detail experiment changed 280 of 1,432 normal positions over both valve states.

## 12 · Pancreatic tail

`abdomen-survey--abd-tail` · `#abdomen/3/2` · Unusable · Hold

**Question.** Can the intended tail and spleen both be identified in this subject? The earlier flank approach cleared 2,197 of 2,197 tested paths, yet the reader chose other tissue. The previous closest sampled organ vertices were about 54 mm apart. That estimate cannot establish an anatomical error.

**Test.** Verify s1233 donor identity, native-to-regional transforms, segmentation extent, tail endpoint, spleen and adjacent vessel labels. Inspect both surfaces in the original and flank planes. Use the earlier flank pose at 155 mm depth as a clear-path failure control. It restored support from 76/81 elements at the original station to 81/81 on all five test cuts. Only if the source supports the task, compare a registered endpoint-directed approach with the same receiver and depth, then isolate framing. Check the pancreatic head and obstructed approach separately.

**Decision.** Mark the tail beside the spleen before revealing either structure. Confirm the mark on the correct side of the channel and through neighboring cuts. Reject an image with excellent access to the wrong tissue. If the source cannot establish the relation, keep the task open with a donor or registration question. Do not translate an organ to fit the intended picture.

## 13 · Renal branches

`abdomen-renal-obstruction--renal-right-hydro` · `#abdomen/9/0` · Limited · Hold

**Question.** Can one branch be followed continuously into the main collecting space on the right long axis? The earlier −3° tilt lengthened an arc. The targeted upper offshoot retained a gap that widened on neighboring cuts.

**Test.** Verify the registered pelvis and named offshoot in source sections. Trace the junction under the actual renal field. Compare the prior long arc with a supported long-axis plane that crosses the branch neck and main channel together. Reserve cuts on both sides. Use the transverse obstruction preset for identity only. If the source is continuous and the native field loses the narrow neck, isolate local sampling from plane choice. The 1,312 issued collecting-space cells form one face-connected component. Use the [authored upper branch course](../../../models/renal_obstruction_s1233/rebuild.py) to test a junction in section. Compare elevation separately at 1.6 mm. Protect both obstruction presets over 50 positions. Widening a branch requires a separate source decision.

**Decision.** A reader must trace continuously into a named branch on grayscale, then confirm the same junction on the map. Reject separate dark pools, a lone arc, or a junction visible only in cross section. Protect the right kidney outline, transverse view and original long-axis teaching direction.

## 14 · Short iliac

`aaa-negative--right-iliac-short` · `#abdomen/10/1` · Misleading · Opening discrepancy · later wrong vessel

**Question.** Can readers keep identifying the right iliac artery when the larger vena cava enters the image? The earlier central trace cannot settle this. Preserve the separate 3.31 mm source gap to the aorta and reject a false fork.

**Test.** Both readers found the right iliac at cut 13. On separately presented cuts 17–21 both tentatively preferred the vena cava. At cut 19 the openings cover 170 and 641 registered pixels respectively. Compare the issued display against one fixed 92 mm window (top 81.8 mm, left −46 mm). Keep both openings in frame wherever present. Check direct entry without showing the central answer first. Separately trace from 13 through 21 and in reverse with no labels or feedback. Counterbalance the order of the conditions. Record first choice, uncertainty and any switch by cut.

**Decision.** Require correct identification on direct entry and during both tracking directions. A correct opening, a hidden vein or no fork claim is insufficient. Preserve the actual one-vessel task. The [live cue](../../../sites/workbench/guides/guides.js) already asks for a cross section. The fork wording belongs to the [issue summary](https://github.com/qianyizhang/med-assets/blob/0e3eb8fe6d728a3f43ac3ebba36c898b0ac8ea95/sites/workbench/guides/known-issues.json) and [Chinese equivalent](../../../sites/workbench/guides/lessons-zh.js). Reconcile both separately in proposed copy. Copy alone earns zero credit. Do not change the arterial origin or the vein to make this test easier.

## 15 · Long iliac

`aaa-positive--right-iliac-long` · `#abdomen/10/2` · Unusable · Private candidate · same-case turn

**Question.** Does the alternate contact support the whole lumen and correct axis? The saved view had 482/943 interrupted paths. The 25 mm displacement lost two of 81 elements. The 17 mm trial kept all 81 with zero of 1,238 paths interrupted.

**Test.** At fixed depth compare entry shift alone, orientation alone and their combination. Reproduce the 17 mm displacement, 7.5° tilt and 17° rotation. Separate the 87 mm crop. Retain the unsupported 25 mm attempt as a failure control. The archived short-axis preset on positive anatomy supplies the oblique control. Verify both new views reach the same right iliac segment. Repeat after [G3](geometry.md#g3--aneurysm-channel-and-vena-cava).

**Decision.** Trace a continuous long-axis lumen and confirm its direction on the same positive subject. Inspect all three positive presets. In the private candidate, explicitly distinguish this case from the preceding negative stop in both languages. Start with the saved 17 mm approach and neutral manual offsets. Verify a 90° turn at the same contact using the [existing controls](../../../sites/workbench/guides/index.html), then reset and recover the long view. Hold if the player cannot reproduce it. Keep the 58.76° companion as an oblique control. Retain 123 stops.

## 16 · Right ventricular inflow

`echo-normal--rv-inflow-section` · `#heart/1/1` · Limited · Hold

**Question.** Can a reader locate the tricuspid valve and distinguish the two right chambers before labels? Prior central samples found competing membership at 1,503 of 7,645 right ventricular samples. The close-up separately counted 14,436 ambiguous blood pixels among 61,106. One valve sheet missed three cuts. Motion alone did not establish identity.

**Test.** Reproduce the same view at 0.20, 0.35 and 0.50 with scale fixed. Compare the same phase sequence before and after [G4](geometry.md#g4--cardiac-great-vessels). Isolate window changes. Inspect the registered hinge, leaflet and cavity sections. For verification, display only unique interiors on a separate identity layer and leave ambiguous cells unassigned. Toggle the layer and require identical underlying scan and tissue hashes.

**Decision.** Mark atrium, valve and ventricle correctly in grayscale and describe the change across saved phases. Reject a moving border between the wrong chambers or a label-assisted answer. Preserve the clear and obstructed checks, RV-focused and outflow controls. If a disputed chamber boundary still prevents assignment, hold the task separately from the great-vessel result.

## 17 · Carotid fork

`carotid-normal--right-bifurcation-gray` · `#carotid/0/2` · Misleading · Rejected trial

**Question.** Can a reader follow the common artery into two true branches without adopting the jugular as a daughter? Only 38 of 2,304 sampled internal-branch positions on the saved cut were exclusive among the tested rivals.

**Test.** After [G2](geometry.md#g2--carotid-fork-and-jugular), repeat the original plane and the earlier −16 mm failure section on both assemblies. Compare transverse identity upstream, at the bulb and downstream. Use a separately supported oblique acquisition only after demonstrating a clean route in the source. Verify side samples as well as the center plane. Recheck after G7 if the lumen or plaque changes.

**Decision.** Require a trace from one common channel into the correct internal and external branches through successive cuts. Identify the separate vein and reject an apparent daughter already visible upstream. Repeat all six carotid presets. External-branch credit alone cannot close #17.

## 18 · Thyroid node

`thyroid-normal--thyroid-node` · `#thyroid/2/0` · Limited · Hold

**Question.** Is the difficulty in finding the rim caused by the chosen section, small center or weak contrast? The source node and vessel are distinct. The previous transverse close-up remained uncertain at reduced elevation. Turning 90° removed the vessel required for comparison.

**Test.** Use the registered right cortex and fatty center to select a small transverse fan that retains both the node and vessel. Compare the saved and proposed cuts at equal display scale. Isolate the prior 38 mm crop. Only test a local sampling change if the cortex or core disappears in the field. Preserve the nearby jugular and carotid and the original nodule controls. Only the node preset activates the lateral-node patch. On the opening cut, 335 of 356 registered core samples carried fat material. Check the actual visible boundary before inferring dropout. Guard all seven thyroid presets for a shared change.

**Decision.** Identify the node separately from the vessel on grayscale, then verify its center and rim on matching maps across adjacent cuts. Reject success obtained by removing the vessel, merging the two or labeling the answer. Keep the seven thyroid presets available for shared-field regression and the nodule and core containments intact.
