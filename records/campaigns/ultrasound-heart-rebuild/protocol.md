# Common protocol and control record

Historical source checkpoint `5b5ecf71` predates the PR rewrite. It identifies a local run against the issued study `e3269372`. Use the linked replay instructions and pinned inputs for new comparisons.

[Campaign](../ultrasound-heart-rebuild.md) · [Evidence](baseline.md) · [Trial cards](trials.md) · [Decisions](decisions.md)

Apply this record and the corresponding H card together under the [full scaffold](../../../docs/ultrasound/experiment-template.md). One record per explanation. Only a crop on identical full-field pixels qualifies for the compact tier. The private packet holds the unrounded values and file digests.

## Control and rollback

**H0 · Can we reconstruct the control before testing a change?** The rival explanation is stale study, registration or rendering inputs. The investigation used revision `5b5ecf712f5862bd98810c9367d332f68cab8583` on 29 December 2026, Node 24.21.0, Python 3.12.13, headless Chrome 159.0.8154.113 on Apple M5 Pro Metal. Codex was the operator. Earlier masked readings and independent source review are historical evidence. Name the new operator, reference selector, technical reviewer, readers and execution revision **before** any new arm.

| Frozen input | Identity or obligation |
| --- | --- |
| A · Issued | [Selection](../../../packages/ultrasound-runtime/regional/guided-studies.json), `e3269372dba428793c547c4c1f7358c51d0d65b0e516e0fc1eeaf204c374ed09`. Preserve renderer `219f8737`, catalog `5efc592f`, reference and filling pins. Read the complete hashes from the selection and private manifest. |
| B · Independent reload | Fresh private restoration of the same bytes. Reproduce the opening, neighboring planes, all selected phases and adverse evidence. Treat disagreement as a provenance failure. |
| Negative control | Rejected `thoraxFit` study `ec7f8ea944785cdfe7ff20a41a268f75d3a31776135f58d38138e4c559abffcf`. It must still fail the fork inspection after passing named separation. Reuse archived images in matched poses. |
| A-return | Reload the original in a fresh session after every comparison. Recover the original manifest, full field, grayscale, map, support, clock, camera and traversal. An unexplained difference invalidates the comparison. Keep the first failed load. |
| Acquisition | `#heart/1/1`, `echo-normal--rv-inflow-section`, saved cut 13 at 0.35. Use the [registered player](../../../sites/workbench/guides/README.md). The issued full and displayed PNG agree at `52f6bda868de53ebe06be866b03e07888165c5057240ccdfa83cfb8973f77a8e`. Tissue PNG `7859bd84e342`. The images at 0.20 and 0.50 start `2547b929b4dd` and `b1880b0fb8a0`. Do not compare encoded PNG hashes to raw GPU buffers. |
| Fixed scan settings | Native sector, 153 mm depth, 36° half-angle, width 222.322 mm, 0.35 mm gel, zero compression, seating 1.006834 mm at opening, seed 8. Console frequency 4, elevation 6.4, gain −15, dynamic range 47, TGC 3.84, speckle mix 0.92, mode 0. Window 218.574 × 153.002 mm, 500 × 350 pixels. Use exact settings from the manifest and seated capture. |
| Coordinates | Native echo mm. Opening contact (−0.869, 35.540, −55.798), beam (−0.3483, 0.6006, 0.7197), lateral (0.0449, 0.7776, −0.6271). Use the full saved vectors. Record [body registration](../../../experiments/ultrasound-sweep/cardiac/torso/registration.js), handedness and [rib-derived patient axes](../../../sites/workbench/guides/README.md) separately. Headward differs from atlas up by about 11.1°. A camera turn does not change a section. |

### Reproduction already checked

- The [chamber replay](../../../models/cardiac_echo_chambers/README.md#replay-and-readouts) confirmed 35 ports, 101 indexed phases, 140 topology checks, 68 standalone and 37 Worked cuts. The [valve replay](../../../models/cardiac_echo_valves/README.md#replay) matched exports and its geometry check passed across 16 phase entries and ten named cuts. The [three chest meshes](../../../models/cardiac_echo_chest/README.md#replay-and-checks) matched their packed bytes. The original pericardial limitation remains.
- The historical composer is `cf33cbbce56f37e45bd7ef1a1d2c5fbef0f767b5`. Verified its nine source files against Git, all 216 mounted surface instances against the registered inputs and all five acoustic grids byte for byte. Each grid has 208 × 224 × 208 cells at approximately 1.231 × 1.239 × 1.209 mm. No adult details or patches. Preserve paint order and the named mitral and caval wall exclusions on normal only. Stenosis uses a separate 21 mm left outflow transform and restricted cusps. Do not add a tricuspid painting exception to make a path test pass.
- The original `saved-echo.json` and complete signed historical bundle are unavailable here. For [Worked authoring](../../../lessons/ultrasound-anatomy/README.md#worked-visits), recover the documented historical checkout and exact evidence first. Hold flow, signed cage qualification and claims of historical equivalence. Grayscale investigation may proceed in isolation. Never substitute regenerated answers for a signed baseline.

### Replay instructions

Use fresh [private scratch](../../../docs/WORKFLOW.md#scratch-workspaces), the [study restore](../../../sites/workbench/README.md#prepare-a-guided-study) and the [scientific setup](../../../sites/workbench/validation/README.md#inspect-the-current-study). That setup defines `AUDIT` and `run_occupancy`. Run on the verified selection. Keep the installed study read-only.

```sh
CONTROL="${WORKBENCH_DATA:-$PWD/.local/ultrasound}/v1"
run_occupancy sites.workbench.validation.test_inspect_heart_paths
run_occupancy sites.workbench.validation.inspect_heart_paths "$CONTROL/study" > "$AUDIT/paths.json"
shasum -a 256 "$AUDIT/paths.json"
run_occupancy sites.workbench.validation.relationship_gate "$CONTROL" "$AUDIT/report/audit.json" "$AUDIT/baselines"
```

The [path report](../../../sites/workbench/validation/inspect_heart_paths.py) was identical on the installed and isolated copies. It contains 402 pair–state rows, 53 face paths, 34 additional diagonal-only paths and no missing seeds. The full report is 197,267 bytes, SHA-256 `ab810b148c1df1f6c17e163c5d5a1646a9a73b2d536c87633ec5bca5fb323973`. It includes intended joins. No count is a failure total. The reader takes the selected study only. During execution use its pair calculation on **verified private** inputs separately from the [comparison gate](../../../sites/workbench/validation/README.md#compare-a-private-repair).

Private evidence lives under `.artifacts/heart-rebuild-plan.sy5gRkdL/`. Retain `index.html`, `SHA256SUMS`, the scripts and measurement records there alongside the [previous evidence](../ultrasound-guides-calibration/results.md#local-review-and-recovery). `beam.json` and `access.json` bind the earlier displayed images to fitted sections, `cycle.json` to the source clock, `composer.json` to field reproduction, `routes.json`, `matrix.json` and `ui.json` to the selectable presentations. The [evidence ledger](decisions.md#evidence-index) records the archive identity. These records leave the selection unchanged.

## Affected views

The unit of geometry is one co-mounted case at one phase. The unit of teaching is one task at one stop. Use [preset paths](../../../sites/workbench/guides/guides.js) and the [phase selector](../../../sites/workbench/guides/main.js). All 18 adult routes open at local cut 13. The two normal long-axis stops share pixels but ask different questions.

| Routes after `#heart/` | Views in order | Protect or challenge |
| --- | --- | --- |
| `0/0–3` | Four chambers, RV focused, five chambers, three chambers | Septa and side, RV free wall, both outflows, aortic root. SVC–RPA reaches 9, 18, 15 and 0 authored cuts respectively, including side-only hits. |
| `1/0–2` | Parasternal long axis, RV inflow, RV outflow | Mitral rival and root, right inlet, true pulmonary continuation. Ascending–pulmonary reaches 25/25 on the first and third. SVC–RPA reaches 25/25 on inflow. |
| `2/0–3` | Short axis at aortic valve, mitral valve, papillary level, apex | Cusp opening, mitral line, papillary identity and cavity shape. Aortic valve at 0.20 sees the SVC conflict on 16 cuts. |
| `3/0–2` | Caval return, subcostal aorta, suprasternal arch | Entry to the right atrium, aortic continuity, branch order. Caval at 0.50 sees SVC–RPA on 20 cuts. The arch view exposes three arterial conflicts on 25 cuts each. |
| `4/0–2` | Normal long-axis comparison, stenosis long axis, stenosis short axis | Compare like phase with like phase. Keep deposits, restriction, left outflow and root aligned. Test the normal comparison links in both directions. |
| `5/0` | Subcostal short axis | Follow outflow to the pulmonary artery without substituting the adjacent aorta. Ascending–pulmonary reaches 15 cuts and arch–pulmonary reaches seven. |

Exposure is the archived center or side beam estimate on default sweeps. Count a cut once per pair, with center priority. It is not a reading. Recompute it after each relevant change.

- **Saved sweeps.** Normal uses 13 presets at 0.35 plus one each at 0.20 and 0.50. Two stenosis presets open at 0.35 and 0.20. All 17 × 25 = 425 original scan, map and aperture records matched.
- **Selectable states.** Guides allows all three normal phases on each of 15 normal presets, and two phases on each stenosis preset. Replay (15 × 3 + 2 × 2) × 25 = **1,225** scan/map pairs, including the 425. This is a supplemental adult check. The investigation replayed all 49 series through the renderer and verified 52 opening/phase presentations plus 18 next-cut and 18 return states in the player. The slider resets to the preset phase. Select the intended phase again after stepping. Scanner uses the authored variant on replay. Never claim 1,225 UI actions or a continuous cine from this evidence.
- **Aperture controls.** Short-axis apex cuts 20–25 have 79, 78, 78, 78, 77 and 77 of 81 elements. Subcostal short-axis cuts 11–12 have 80/81. These eight deficits repeat across three selectable phases. Require no worse support at any cut, preserve clear #16 and inspect all newly blocked paths.
- **Wider impact.** A single #16 acquisition affects its 25 positions and 75 selectable frames plus transition controls. One changed normal phase can affect all 15 normal presets. A shared heart rebuild requires all 17, including stenosis. Verify unchanged files and controls outside the declared scope. The 49-position [three-vessel and trachea sweep](../../../sites/workbench/guides/guides.js) belongs to mid-pregnancy. Keep it in whole-study regression and in shared-engine changes.

## Masked reading

The exact retest is “Locate the valve between the right atrium and ventricle in grayscale and compare the saved phases.” Give readers the same neutral prompt for every condition.

> Mark the two chambers and the structure between them. Name each, say which side of the heart you see and describe what changes across the three images. Point to the clue you used. Mark any uncertain part and the first cut where you lose it.

1. Use two fresh, independent readers for #16, any previously misleading task and every proposed closure. A single reader can screen low-risk engineering options. Randomize condition and case. Hide labels, axes, tissue map, answer key, cue, filenames, success claims and each other's responses. Include matched mitral distractors and near misses. Keep phase order within a sequence, randomize sequence order and challenge reverse playback separately.
2. Start cold at teaching size on the saved section, both neighbors and at least one unseen physical section on each side in each phase. Separately test entering from long axis and returning from outflow. If context was revealed, use fresh readers or untouched randomized cases for the cold test. Record chamber points, valve trace, motion, alternatives and uncertainty before disclosure. Retain the exact counterexample even when the overall result improves.
3. Check the mark against the corresponding fitted surface, independent membership and active material. The atrium and ventricular inlet must each have an identifiable interior. A point shared by ventricle and outflow cannot alone establish inflow. A valve mark must lie on registered tricuspid tissue and separate the two named chambers. Verify trace and phase change against the moving source. Do not demand three distinct opening sizes. Two saved phases can both show closure.
4. Test identification and [form and orientation](../../../docs/ultrasound/protocol-benchmark.md#review-form-and-orientation) separately. Require the correct chamber order, a believable intervening valve and an interpretable return to the wider field. One credible wrong side, valve or chamber blocks. Ambiguity or unsupported shape holds. No averaging. Map-only naming, reader cueing and severity changes earn zero credit. Independent simulator readings do not establish student or clinical performance.

## Freeze each trial

1. Copy the [scaffold](../../../docs/ultrasound/experiment-template.md) and the matching card into a fresh private directory. Include the current parent digest, explicit owner, reader and selector identities, revision, date, environment, reference provenance, use rights, plane, side, phases, rubric, material definitions and known holds. Keep the historical study as A0 even when a surviving previous arm becomes the local A.
2. Predeclare the exact factor, permitted displacements, units, pivots, affected paths, valid support for dimensions and failure control. Recompute dependencies when an input changes. Freeze the finite list of poses or parameter tuples and the ranking before looking at outputs. At most one principal comparison and one refinement per explanation. Reopen only if a new observation predicts a different result. Preserve failed attempts.
3. Operators tune on the saved views and declared development poses. A separate reviewer seals two offsets on each side within reachable travel, one near the opening and one nearer the edge, plus a tempting miss. Sample both sides of entry and exit for a moving boundary. Compare against **all** earlier seated poses, including the earlier −0.3117 and +0.3498 mm pair. Reject reuse, in-plane repeats, unsupported offsets and lost seating. Log actual offsets, angle, depth, aperture and pose hashes before exposing results. Never count earlier images, the 101 known source samples or chosen training angles as unseen.
4. Use A, B, A-return for one factor. For two interacting changes add C for the second alone and D for both. Freeze all unlisted factors. Record infeasible combinations rather than inventing a false independent effect. An inseparable bundle can earn a combined result only. Interleave timing runs. Compare new field and old field on matched anatomy where possible.
5. For #16 the issued fan spans 7° on either side of center. At 0.35, cuts 12 and 14 are each about 0.914° from the opening and shift the seated origin by +0.888 and −0.888 mm along the opening lateral × beam normal. The inlet comparison uses parallel sections 0.4 mm apart. Use [actual seated sections](../../../docs/ultrasound/protocol-benchmark.md#verify-neighboring-planes), matched travel, both directions and a skip from 12 to 14. Reserve parallel and angular tests in their own units. Record source intersections, center, side-only and interrupted paths distinctly.
6. At every changed site test positive and adverse controls at the same resolution. Repeat original poses and any rematched plane needed after movement. Use source solids only when oriented and closed. Test the open chest with surface triangles. Record faces, components, containment, attachment extent and minimum signed distances with numerical error. A new contact, identity loss, untethered cap, inverted face, change of side, new false path or worse named pair cannot be traded for another win. A shifted seam, diagonal disagreement, nearly tangent result or newly exposed view requires explicit inspection.

## Handoff for each arm

| Append after execution | Required evidence |
| --- | --- |
| Condition and reproducibility | Operator, time, parent and child digests, exact delta, commands, source and fitted hashes, full image, displayed scan, map, registration, supports, evidence paths and independent A-return. List changed and unchanged controls. |
| Geometry and motion | Per pair and state, intended site, mm³, cells, 6/26 connectivity, exclusivity, named route, contact location, motion event, protected controls and worst section. Include a counterexample and any unsettled tolerance. |
| Teaching | Exact prompt, two separate locked answers, adjudicated marks and dissent, saved and challenge results, cue, contents, shape, laterality, original retest, severity and net issue count. Keep a separate [scoped rating](../../../docs/ultrasound/protocol-benchmark.md#rate-a-new-capture). |
| Disposition | Reject, hold with reopening evidence, or propose for review. Give the causal limit, one transferable observation and rollback proof. Separate geometry, visibility, delivery, asset acceptance and release. Record pending owner decision, then reviewer, date, decision and permitted scope. |

Do not close a parent on a child result. Do not publish, replace owner pins, edit accepted assessments or change the installed selection during this campaign.
