# Compare a saved scan with a Protocol View

Use this private development benchmark when changing a regional scan, anatomy or renderer. The authored catalog supplies the grading criteria and matched images. A saved study carries only a subset. No Workbench server, campaign checkout or Gallery build is needed.

## Inspect the evidence

From the repository root with the Python environment installed, run the following commands. The private recovery receipt in `.local/ultrasound/recovery/README.md` describes the separate benchmark archive. Use `--root /path/to/empty-folder-after-extraction` to read a restored copy. Omit `--study` to inspect the catalog alone.

```sh
study=.local/ultrasound/v1/study
uv run --no-sync --with pillow==13.0.0 python -m med_assets.ultrasound.protocol_benchmark --study "$study"
uv run --no-sync --with pillow==13.0.0 python -m med_assets.ultrasound.protocol_benchmark --study "$study" --view abdomen-gallstones
```

The first command checks both editions, media bytes and decoding, overlay geometry, historical records, the regional manifest schema and saved capture hashes. It lists exact view IDs. The second gives the saved image path, authored rubric, guideline, clinical source credits and limits, generated targets, cues and original verdicts. Treat the whole output as private. Inspect generated images with their banner and credit visible. They illustrate intended appearance and never establish clinical support.

- The current catalog has 153 rubrics, including 19 held views. Use `--issued` for the 160-view v0.2 edition and its seven additional IDs. An alias helps navigation only. Keep the original station, side, repeat and question with the original ruling.
- The selected candidate has 116 presets. Only 21 embed rubrics and 14 carry paired target cues. The benchmark checks each cue against both original image hashes. Compare the catalog primary with the embedded primary before using coordinates. The saved selection has 86 identical keys, 27 absent and three different. A different or missing primary leaves a hold. One catalog view has no primary at all.
- The two 125-row direct-skin scorecards (`06ed6246` and `66b76d6b`), 115 original captures, 21 rulings and three pilot reviews with 28 matched frames have separate scopes. Inspect `historicalOnly` for the exact ID. Read the actor, evidence hashes, chapter, status and limitations. A technical gate, proposed exception or earlier acceptance grants no approval to a new scan. The reader checks recorded identities and scope. It does not recreate old gate computations or authenticate authors.

## Run a controlled comparison

Use one [trial record](experiment-template.md) per explanation you need to distinguish in a fresh [private workspace](../WORKFLOW.md#scratch-workspaces). Freeze the proposal before tuning and append results. The benchmark's `reviewTemplate` separately binds a rating to a specific saved capture.

| Record | When to use it | Required comparison |
| --- | --- | --- |
| Compact | Only the displayed crop, center or magnification changes on the **same acquisition**. | Verify identical full field and scan inputs. Compare windows at teaching size on the saved cut, both neighbors and withheld cuts. Check both margins and readability. Restore the control. |
| Full | Contact, pose, frame, depth, acoustic window, phase, sampling, geometry, renderer or teaching intervention changes. Use this tier when uncertain. | Follow the complete procedure below. Isolate interacting changes, including any accompanying crop. |

For either tier, a proposed repair must pass the original retest, independent reading, protected cases and rollback. The same [release criteria](README.md#known-issues-and-the-v11-target) apply. A compact record may link shared control evidence. If the full acquisition differs, stop and open a full comparison.

**Keep reference selection independent.** Before inspecting trial results, identify candidates by task, landmark, acquisition, side and phase. Check provenance, rights, coverage and pixel identity. Record exclusions and missing evidence as well as matches. Preserve the issued catalog. A change of reference needs its own review, even if it raises the score. Prioritize misleading tasks when evidence is incomplete.

1. **Define the decision before tuning.** State the action in plain language, the feature that would prove it and a convincing wrong answer. Pick a reference for that feature. Freeze the original [issue retest](../../sites/workbench/guides/known-issues.json), a positive control, a failure control, protected cases and an independent check. State the intervention, rival explanation, limits, attempt budget and stop rule. Reserve unseen physical sections or poses before fitting.
2. **Reproduce the control.** [Restore the study separately](../../sites/workbench/README.md#prepare-a-guided-study). Pin the manifest, renderer, guide catalog, exact case, preset, stop, frame and variants. Save the displayed grayscale image and its registered tissue map at the learner's scale. Record the full acquisition and displayed crop separately. [Guides can override the window](../../sites/workbench/guides/guides.js). A benchmark capture or a different stop sharing a preset may have different pixels. Compare identities before reusing a result. Stop on unexplained drift.
3. **Isolate the difference.** First rule out impossible [fixed constraints](#screen-before-expanding). Keep the same subject, field, pose, contact, phase, seed, console and display except for the declared change. Compare a wider display with the original plane first when clipping is plausible. Separate contact, angle, depth and gain. For two proposed changes, compare control, each alone and both together before attributing a combined gain. Disclose inseparable changes. Return to the original settings and verify the control again.
4. **[Screen the first openings](#screen-before-expanding).** Compare the target and protected views before a full sweep, masked panel or combined build. Trace the first loss from fitted surface through active cells, plane, beam path and grayscale. Check blocked and clear paths through the same target before changing gain. Stop a failed arm and preserve independent trials on unaffected inputs.
5. **Challenge a surviving arm.** Check both neighbors, the relevant sweep and phases, adverse examples, protected cases and rollback. Apply the [mesh checks](refinement-spec.md#before-a-mesh-change) to proposed geometry changes. A tissue count cannot prove readability. A dark channel cannot prove vessel identity.
6. **Decide on independent evidence.** Use the reserved sections. Have a second reviewer attempt the action on unlabeled control and trial images at teaching size before revealing overlays or variant identities. Record the wrong answers, limits and dissent. Then build the [teaching comparison and evidence deck](../../packages/review-deck/README.md#teaching-review). Record what changed and what did not, including failed attempts. Hold on missing proof, a new misleading cue, a protected regression or exhausted attempts. Record the condition for reopening. Keep any narrower task separate.

An exploratory improvement can justify another test. Record learner visibility, [Protocol View scoring](#rate-a-new-capture), [asset qualification](refinement-spec.md#qualification-and-acceptance) and [promotion](../adr/0008-promote-ultrasound-guides-by-pr.md) separately. Neither a severity change nor an illustrative match clears a hold. Follow the [release checks](README.md#make-a-change) for a proposed selection.

### Screen before expanding

Before fitting, pick the target and the smallest set of protected views likely to expose damage. Name the decisive failure in each and reserve independent sections for later. The operator checks the following as soon as each input exists. Keep the agreed owner review at its scheduled checkpoint.

1. **Can the proposed change work?** Check fixed anchors, required joins, competing structures and motion extrema. If a fixed boundary already makes the declared repair impossible, stop that proposal before fitting the rest.
2. **Can the learner still see the landmarks?** Compare the actual opening to its control at teaching size, then inspect the registered section, active materials, beam access and field edges. Check vulnerable neighboring cuts and phases. Confirm the loaded phase and active patch or detail. Keep the original pose and any predeclared rematch separate.
3. **What decision is still open?** Reject the arm if it loses a required cue, breaks a join, creates a false relationship or makes a protected view unusable. Hold uncertain evidence. Save the smallest decisive comparison, its contrary example, settings, counts, return check and reopening condition. Passing allows independent testing. Recheck after any shared input changes.

After a stop, run a diagnostic only if its possible results would change the next decision. Write down the question, smallest comparison and stopping point first. For example, [omitting a valve](../../records/campaigns/ultrasound-heart-rebuild/results.md#what-the-valve-test-changed) can explain a displaced mark on a rejected model. Keep the diagnostic separate from acceptance. Reserve full replay and packaging for surviving selections or a specific delivery question that requires them. Share control receipts by digest and apply [retention](../WORKFLOW.md#retention) to the evidence.

### Review form and orientation

Before committing to reconstruction, a delivery change or a proposed closure, separate three questions. Keep the original task and record the answers in the [trial record](experiment-template.md#result-and-handoff).

1. **Identification.** On randomized, unlabeled grayscale at teaching size, where did the independent reader point or stop tracing? Lock each answer and uncertainty before showing the reference, overlays, condition identity or other responses. For a previously misleading task or proposed closure, use two independent readers. A credible wrong answer holds the claim.
   Name the structures the task asks the reader to distinguish, without giving their positions or the expected answer. If a neutral prompt elicits a different task, retain that response and record the clarified question as a repeat. Include any section where a plausible competitor enters and keep that reading separate from the opening.
2. **Form.** In the [teaching review](../../packages/review-deck/README.md#teaching-review), inspect shape, contents, boundaries and joins on the saved and neighboring sections. Compare with the correct source and reference. Seek a competing explanation in an orthogonal view where relevant. A visible rim alone cannot establish what is inside. Keep absent evidence explicit.
3. **Orientation.** Locate the target in the full field, follow it into the learner's actual window, then back to the same surrounding landmarks. Show what was cropped out and whether scale, side and continuity still make sense. A readable detail can still lose its parent structure.

Record the reviewer's visual judgment, uncertainties, counterexample and permitted next action separately from the blinded results. Keep failures in the same queue. At an owner checkpoint, leave each decision pending until received. Hold a visually implausible or disorienting proposal even when readers identify its target. Keep the baseline severity until separately reassessed.

### Verify neighboring planes

A saved opening can match exactly while its neighbors replay differently. Compare **every deployed step** against the intended acquisition in both players. For an edited sweep, regenerate any stored `seatingMm` from the new contact and axes. Preserve implicit seating where it is computed at load. Bind each active section landmark to the fitted mesh actually cut. Keep the donor hash and previous witness as separate history. A lost witness stays visible even if a different part occupies the new center.

After a depth, sector or lens change, recompute the full display bounds from the active pose. Check the initial scanner field, the focused teaching frame, the map for each extent and the return to the initial field. Preserve intentional per-step framing on registered sweeps. A focused replay can hide an obsolete full-field window.

When a fitted boundary moves, keep two controls. Revisit the original poses to measure regressions. For the causal comparison, measure signed distance from the **current surface** on each side of the target after seating. Match true misses and shallow intersections separately, holding support extent, pitch, orientation and receiver settings fixed wherever possible. Report unmatched factors. A numbered cut can change from a miss to an intersection. Record a reader's restraint on misses separately from detection on partial positives.

When a task calls for continuity, report which positions have a positive-area source section, registered center samples, side-only samples and a correct grayscale trace. Treat empty or clipped sections as zero components. Check interrupted paths and competing objects. A whole-sweep claim needs evidence beyond the middle three frames. If translation leaves a thin target, compare rotation through a supported landmark at the same skin contacts. Retain the failed path, the full physical travel, independent offsets and reversal.

Check the final seated poses for each orientation. Save the beam and lateral axes, a point on the plane and the signed offsets from the center. The normalized cross product of the two axes gives the plane normal. With parallel normals, project the change of origin onto that normal to distinguish a new slice from motion within the same slice. For a fan, record the angular change and verify that the cut actually traverses the landmark. Image hashes can change within a single plane.

For an orthogonal companion, rotate first and plan translations along the new normal. Measure the angle between the actual planes and check that both intersect the intended segment in the same case. An oblique companion can still be informative. Label its actual angle. Recheck seating and aperture, then verify distinct sections on either side. Use matched offsets and units for the control and trial. Compare with earlier exposed poses before counting a cut as withheld. An exact replay proves reproducibility. Only distinct sections test through-plane continuity.

### Replay an isolated trial

For a private v2 study of ordinary slides and fans, use the [prepared Workbench and browser](../../sites/workbench/README.md#check-both-launchers). Keep the expected captures separate from the replay. In the private proof JSON, set `digest` to the exact manifest SHA-256. Under `images`, key each preset ID to an ordered array of `{ "scan": "…", "map": "…" }` objects, one per station. Use lowercase SHA-256 of the original 500 × 350 canvas PNG bytes for grayscale and tissue mode. Preserve the originating browser, renderer, proof and control settings in the trial record.

```sh
node --test sites/workbench/tests/trial-replay.test.mjs
node sites/workbench/tests/trial-replay.mjs "$TRIAL/study" "$TRIAL/proof.json"
```

The [replay](../../sites/workbench/tests/trial-replay.mjs) checks the read-only study, opening image, every cut and map, return to grayscale and return to the saved preset. A mismatch blocks reuse of the evidence. Run the separate paired-player checks for registered paths. Assess contact, identity, adjacent readability and protected tasks separately.

For a local sampling change, compare the issued field, the same labels repeated on the finer lattice and the freshly sampled source surfaces. Filtering and gradient steps can change the scan even when label assignments agree. Then remove the extra field at the chosen acquisition and have an independent reader repeat the task. Prefer the simpler acquisition if it suffices. Check all dependent sweeps with the field mounted, then verify the original bytes after removal. [The regional loader](../../packages/ultrasound-runtime/regional/volumetric-assets.ts) mounts region details on the base volume only. A variant needs an explicitly isolated study for a detail trial.

### Separate tissue appearance from identity

When several structures share one acoustic material, test identification on a separate registered layer. Verify the identity source, spatial alignment, laterality, phase changes and ambiguous boundaries. Compare the grayscale and tissue outputs with that layer disabled and enabled. Require unchanged underlying outputs. Test the original action before revealing identifiers. A label-assisted answer alone cannot close a grayscale issue.

For a thin boundary, record **where the mark landed**, **what produced the echo** and **which structure the reader identified** separately. Preserve the exact hit, distance in mm to the nearest active target sample, trace and competing memberships. When a response could extend beyond the mask, lock the marks first. Omit only the named structure during acoustic composition, compare intensity at the same points and a predeclared neighborhood, then restore the original. Hold pose, material settings, receiver, seed, phase and window fixed. Include a tempting rival.

A change can reflect the structure or its downstream effects. It cannot by itself identify the echo mechanism, establish correct orientation or justify a universal distance or intensity threshold. Keep the original scoring rule. Test any proposed revision prospectively on independent examples and misses.

## Rate a new capture

1. Use the [controlled comparison](#run-a-controlled-comparison) and the exact study you intend to rate. Confirm the command's `capture` and `scope.candidate.captureSha256` identify the image being judged. Record separate observations for a Guides close-up or exploratory render that differs. Never transfer its scores to the returned capture.
2. Inspect `definition.rubric` for required anatomy and exclusions, plane and framing, relative echogenicity and acoustic cues. Follow the view's proving checks. Keep each clinical comparison within its supported task, side and acquisition. Record uncertainties, missing proof and misleading cues. Review anatomy changes separately under [asset qualification](refinement-spec.md#qualification-and-acceptance).
3. Save only the returned `reviewTemplate` as a local JSON file. Leave `scope` intact. Fill in the reviewer, observation, any limiting factors in `caps`, and a Boolean `misleading`. Score anatomy, plane, echogenicity and acoustics separately with integers 0 through 4. Use null for unassessed. A missing score, any score below 3, a cap, a misleading cue or a scope hold blocks the numeric check. There is no averaging. A partial reference can inform a narrow comparison while the broader claim stays on hold.
4. Check the file with the same command and view plus `--review /path/to/private-rating.json`. A changed manifest, capture, edition, rubric or source binding requires fresh review. Keep the observation and supporting measurements with the trial. Only a [separate promotion PR](../adr/0008-promote-ultrasound-guides-by-pr.md) can change teaching. Share only authorized excerpts. A threshold result cannot replace independent review.

## Maintain the inputs

Keep the benchmark archive separate from regional player recovery. Under the private root, `replay/inputs/lessons/ultrasound-anatomy/protocol-views/` owns the catalog and overlays. `replay/baseline/` holds content-addressed media and original receipts. `benchmark/` supplies the scorecards, history checksums and supplemental clinical media. The sibling `qualification/` directory in the lesson is read only for historical evidence. No scratch path is required.

Edit new criteria in a working copy. Raise the rubric version when grading criteria change and compare editions with `require_rubric_versions` in [protocol_specs.py](../../src/med_assets/ultrasound/protocol_specs.py). Preserve the old archive and keep all historical records unchanged. Add positive and negative [contract fixtures](../../packages/contracts/README.md) for schema changes. Run the repository gates and verify the private command against a fresh extraction before replacing a local benchmark.
