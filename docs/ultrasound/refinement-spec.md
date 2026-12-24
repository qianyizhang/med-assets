# Ultrasound Anatomy asset refinement and qualification

This record describes the packed study and its review method. Start new changes from the [regional v1.0 candidate](README.md). Apply historical thresholds only to matching tasks.

**Wave 5 targets governed anatomy in the primary acquisition.** Every standalone sweep already uses at least one native export. Wave 4 established 59 scoped worked-chapter companion bindings and an offline Gallery delivery for 32 worked visits. The [asset map](asset-map.md) records primary-scene, companion and context coverage separately. The [Wave 5 plan](wave-5-plan.md) defines the migration order.

The campaign aims to improve anatomy where it changes what a learner can see, identify or measure in a specific sweep or exam chapter. AssetKit owns reusable 3D exports, provenance and coordinate frames. The lesson owns acquisition, display, placement, saved poses and teaching claims. The ultrasound workbench owns the evidence for its task ratings. Gallery presents accepted work through its own maintained surfaces.

At the 2026-11-29 closeout, the disposable pretrial and Wave 0–3A staging, delivery and capture trees were pruned. Filesystem free space increased by 24.6 GB. The [Wave 0 audit](../../records/campaigns/ultrasound-refinement/wave-0/README.md#historical-replay), downloaded breast atlas and CT source caches passed before-and-after hash checks. Historical scratch paths in the receipts identify the original runs. Rebuild those trees from the recorded revisions and inputs for replay.

## Local liver pretrial

The learner task was to distinguish the broad right lobe from the narrower left extension. The experiment asked whether the superior dome could lose its stepped appearance while preserving the inferior cleft. The source was the pinned TotalSegmentator s1233 liver mask on its 1.5 mm grid. The comparison used the half-label surface, three neighboring axial slices through the visible cleft, and the actual imaged sectors at liver sweep frames 12 and 13. The axial mark identifies a surface indentation. There is no separate structure label for it. [Owning package](../../models/liver_s1233/README.md) · [Decision and tolerances fixed before shaping](../../records/campaigns/ultrasound-refinement/pretrial/decision-before-candidate.md)

| Measurement | Active r01 | Candidate | Decision |
| --- | ---: | ---: | --- |
| Dome roughness, RMS height residual | 0.357 mm | 0.123 mm | 66% reduction, above the 20% target. Terraces softened under matched lighting. |
| Worst contour error across the three cleft slices | 1.115 mm | 1.115 mm | Both p95 and maximum held on each slice. |
| Imaged sector p95 / maximum, frame 12 | 1.590 / 7.870 mm | 1.590 / 7.870 mm | Within the relative tolerance. |
| Imaged sector p95 / maximum, frame 13 | 1.595 / 9.105 mm | 1.595 / 9.105 mm | Existing local discrepancy remains. |
| Whole surface, sampled bidirectional p95 / maximum | 0.661 / 3.236 mm | 0.872 / 3.236 mm | p95 rose 0.212 mm, within the predeclared 0.30 mm margin. |
| Newly reversed triangle normals | 0 | 42 | Failed the zero-reversal gate. Connectivity and triangle count matched. |
| Largest vertex displacement | 0 mm | 1.000008 mm | Serialized coordinates also narrowly exceeded the 1.0 mm cap. |

The original recipe reproduced the active bytes. A disposable native revision reproduced the candidate bytes and passed AssetKit identity verification. Each built player fetched its intended liver mesh once. Both decoded the B-mode and tissue overlay at frames 12 and 13 and the acquired comparison at frame 12. All 49 poses, 49 scan images and 49 tissue overlays matched across deliveries. The player samples the case CT and masks for these images. A new mesh can improve the 3D view while those images legitimately stay identical. The acquired comparison is a different case. It cannot establish millimetre agreement for s1233.

**Disposition · Keep r01 at its existing 3/3/4/4 for this task.** The failed candidate earns no new rating or consumer pin. A future attempt should first locate the reversed faces and address local folding, then repeat the same comparison. A smoother dome alone does not establish better lobe identification. The two worst section errors lie about 59 mm inside the sector and persist on the unclipped planes. Their anatomical significance is open. [Measurements, identities and matched views](../../records/campaigns/ultrasound-refinement/pretrial/README.md)

## Regional pretrial baseline

At source revision `199d2836`, the local assembly from the retained regional staging tree emitted **17 standalone sweep entries, 32 case tours with 410 chapters, and 34 teaching tours including two composed tours**. The 17 are the sweeps present in this delivery. Standalone tracks supplied by other staging inputs need their own recorded inventory. Detailed geometry tracing in this pretrial covered the liver only. [Emitted sweep IDs and review audit](../../records/campaigns/ultrasound-refinement/pretrial/audit.json)

| Retained review family | Authored rows | Four evidenced top scores in retained rows | Rows matching this delivery | Matching rows with four top scores |
| --- | ---: | ---: | ---: | ---: |
| CT originals | 7 | 1 | 7 | 1 |
| Echo | 1 | 0 | 1 | 0 |
| Organs | 19 | 1 | 0 | 0 |
| Vascular | 26 | 0 | 0 | 0 |
| Pregnancy | 18 | 13 | 0 | 0 |
| **Total** | **71** | **15** | **8** | **1** |

At Wave 0, seven original reviews matched emitted mesh digests and echo matched its family recipe. The other 63 rows retained earlier family recipe hashes. Eleven organ rows lacked a readability observation. Organ and vascular reviews also listed 45 and 35 additional uses respectively. Wave 3A refreshed those 11 assessments across 56 uses in 14 worked chapters using exact worked-recipe and part bindings. Count each authored assessment once, then report uses separately. A prior review can guide inspection. A new claim requires the emitted geometry or recipe, task, witnesses and applicable rubric to agree. Refresh an observation against the current delivery before changing its fingerprint. [Review loader](../../src/med_assets/ultrasound/review.py) · [Workbench reader](../../sites/workbench/ultrasound/frontend/assets.js)

## Phase 0 · Audit before dispatch

The final local assembly contains 28 standalone sweeps, 32 case tours with 410 chapters, and the separate bilateral carotid survey. **All 71 authored reviews match the emitted identities.** Fifteen have four evidenced top scores, 44 are fully scored below that target, and 12 have an unrated axis. The 17-sweep pretrial matched eight reviews. Restoring the pregnancy sweeps raised that to 26. Restoring the bilateral survey brought the organ and vascular family fingerprints back into date while the 410 chapter bindings and standalone mesh digests stayed identical. The bilateral survey is a dependency of those fingerprints and adds zero standalone sweeps to this count. [Assembly and review evidence](https://github.com/qianyizhang/med-assets/blob/470bbfe4c5cadde2954a7f9d920600e84323c57a/records/campaigns/ultrasound-refinement/wave-0/assembly.json) · [Wave 0 ledger](../../records/campaigns/ultrasound-refinement/wave-0/README.md)

To repeat the audit, reconcile the expected sweep IDs with the emitted IDs: 17 regional sweeps plus 11 early, first-, mid- and late-pregnancy sweeps. Reconcile the 32 case tour IDs and their 410 chapter IDs independently. Record source revision, staging inputs, inventory digest and every missing or unexpected ID. Report a partial audit if any expected route is absent. Trace each proposed packet from the learner task through its chapter or standalone sweep, runtime geometry source, rendered part and review binding. The [abdominal](../../sites/workbench/ultrasound/frontend/assets-abdomen.js) and [exam](../../sites/workbench/ultrasound/frontend/assets-exams.js) workbench lists supply leads. Confirm each one against the current reader. The pretrial count alone cannot establish chapter coverage.

The lead owns the campaign ledger under `records/campaigns/ultrasound-refinement/`. Key each use by case and chapter (or standalone sweep), part and task. Keep the deterministic generator (`audit.mjs`), compact decision/summary ledger, assembly receipt and the full audit's SHA-256 and byte count in Git; keep multi-megabyte raw per-frame occurrence dumps in ignored `.artifacts/` per [retention](../WORKFLOW.md#retention) unless a named offline reader requires the raw file directly. Retain the following independent facts so a governed mesh with a stale review and a procedural acquisition state both have clear dispositions.

| Ledger field | Record |
| --- | --- |
| Geometry and source | Actual renderer, part and source identity. Record primitive or coarse voxel explicitly, alongside case-derived mesh, reusable external mesh, other procedural geometry, volume-derived image, acquisition state and missing structure. Name the reader for each claim. One chapter may use several representations. |
| Consumer and placement | Exact native export key and emitted digest where present, or the recipe-backed reader. Record subject, coordinate frame, registration evidence and saved frame. |
| Review currency | Current, earlier identity, missing evidence or unrated. Record task, rubric, identity, observations, witnesses and any additional uses. |
| Decision and owner | Keep, refine, reuse with evidenced placement, source/rebuild, or hold. Give the blocker, owner and the observation that would resolve it. |

Before authoring, query `uv run assetkit find <structure>`, inspect `uv run assetkit gaps --prefix ultrasound:`, and check the owning workbench and actual scene. An empty gap query can coexist with declared workbench gaps. Use the delivered slot inventory for structural gaps and scoped exception decisions. [AssetKit migration and reader dispositions](../../records/campaigns/assetkit-migration.md)

### Wave 5 mesh preflight

Before dispatching a standalone mesh trial, run the preflight on the current packed mesh and captures from the saved scene. Use the [sweep Python environment](../../experiments/ultrasound-sweep/README.md#replay).

```sh
python experiments/ultrasound-sweep/survey_chapter_assets.py mesh-preflight "$PLAN" > "$REPORT"
```

The JSON plan has `schemaVersion: 1`, a `visibility` receipt pin (`path`, `sha256`, `bytes`), and a `uses` array. Paths in the plan resolve from the plan's directory. Each use names `sweep`, `part`, `frame`, `cameras`, the packed `mesh` path, `mmPerUnit`, and the expected `topology` (`components`, `euler`, `openEdges`). Choose the `budget` class `small-subpart` or `static-organ-or-context` using the named role. Set `economyTarget` to 4 to require a comparison even within budget (default 3). The `mode` is `default` or `optIn`. Specify a distinct visible `control` with its `part`, `frame` and `camera` on the same sweep.

Capture the scene canvas at the same camera, zoom, dimensions and viewer state with the part on and off. In the receipt, record the Gallery manifest identity in `candidate`. Each `views["<sweep>-<frame>"]` entry identifies `route`, `frame`, the served `meshes[part]` identities, `cameras[camera].default` and `hiddenRoleProbes[part][camera]`. A capture has `file`, `sha256` and `bytes`, with its PNG beside the receipt. For an exterior-hidden diagnostic, include `cameras[camera].optIn` and give the role-off probe separate `opaque` and `optIn` captures. With a default-only probe, supply its single role-off capture directly.

The report lists exact bytes, triangles, topology findings, and the count of pixels that change by at least 8 RGB levels in any channel. A valid positive control and visibility in every required camera are needed for either `fast-path` or `lighter-trial`. Exit 1 means at least one use is held. Exit 2 means an input or digest failed verification. A lighter-trial result calls for the bounded comparison in the [refinement guide](../guides/scan-surface-refinement.md#mesh-simplification). The report supports dispatch. Learner readability, protected geometry and formal qualification still need task-specific evidence.

## Qualification and acceptance

Use the [four-axis rubric](../guides/asset-quality.md) and [ultrasound review contract](../gallery/use-cases/ultrasound-anatomy.md#development-review). For Wave 5, a task is **Qualified** when fidelity, form, readability and economy each score at least 3 with current evidence on the exact part, geometry and task. Four evidenced 4s can be highlighted as an **Exemplar**. Keep zero distinct from unrated. An axis below 3 requires remediation or a defined exception to the AssetKit requirement. Missing, prior, or mismatched evidence leaves the task unqualified. The historic pancreas orientation adoption retains its exact scope and score. It earns no tracing or measurement approval. The workbench assessment filter and Gallery ultrasound progress counter use this rule with the retained review scores. The general Gallery teaching register keeps its own admission policy.

| Axis | Evidence for the packet |
| --- | --- |
| Fidelity | Pin the reference, units, protected landmarks, crop, poses, sampling method and tolerances before generating candidates. For a spatial surface, report bidirectional p95 and maximum globally and through each protected section. Check saved caliper positions and chord lengths where the task uses them. State the limits of the reference. |
| Form | Reimport the candidate and any prior delivered mesh it replaces. Compare their overview and decisive detail from two useful directions at fixed scale, camera and lighting. Inspect the delivered mesh for new degeneracy, reversed faces, pinching or lost detail. Verify the topology expected for the named anatomy. |
| Readability | Show the frozen learner action in the exact 3D scene and matching acquisition frame at teaching zoom, with probe contact, section, registered overlay and any saved calipers. For acquisition-only claims, test the maneuver, image or measurement with the owning reader. |
| Economy | Record triangles, delivered bytes and the consuming bundle. Compare the lightest candidate that preserves the protected feature. Use mesh budgets as guidance for the actual viewer. |

**Fast-path `economy = 3`.** Use the [mesh preflight](#wave-5-mesh-preflight) before authoring or polishing. A clean, visible and replayable export within its soft budget can skip decimation for economy 3. Reviewers still record the purpose of its connected components and the silhouette at teaching zoom along with its triangles and bytes.

The lead independently inspects the worker's measurements and witnesses before recording **adopt for the named task**, **keep baseline**, or **hold pending evidence**. Hold the candidate when the reference or placement cannot support the claim, a decisive gate fails, an identity mismatches, or a saved acquisition breaks. Keep the verified baseline where it still supports its named task. If the investigation calls for a different landmark, action, measurement meaning, or acquisition, return the result to the lead for a decision on the original claim. The lead must approve a new brief and its frozen gates before a changed claim proceeds. Keep the representation visible in the ledger. Grant a higher rating only with new axis-specific observations. [Scan-surface refinement](../guides/scan-surface-refinement.md#decide-whether-to-ship)

### CT-derived assets

Use the CT segmentation as the case reference for placement, proportion, orientation and key landmarks. The source spacing and observed anatomy bound what a refinement can claim. Raw `1.5 mm` marching-cubes meshes can carry visible axial terraces and `23k–123k` triangles. Use the [visual quality target](../guides/visual-quality-target.md) to judge whether a lighter surface improves the actual learner view.

Choose shaping and mesh operations based on the expected anatomy and the defect visible in the delivery. Smoothing, local sculpting, and polygon reduction are options for a terraced solid exterior. Remove a component or fill a cavity only when the case evidence identifies it as an artifact. Preserve anatomical openings, lumina, thin walls and branches. Verify the expected boundaries, components and patency for the intended anatomy, along with orientation, absence of new degeneracy or self-intersections, and protected-section contours on the clean-reimported export. For a blunt pole, use a protected cap region and span where the source supports them. Locate worst section errors on the full plane and check them in the imaged field. Keep operation parameters and their anatomical rationale with the package recipe. [Scan-derived surface refinement](../guides/scan-surface-refinement.md)

### Modeled, schematic and atlas-adapted assets

- **Leverage established repository assets first.** Before authoring or repackaging procedural ultrasound geometry, run `uv run assetkit find <structure>` and inspect canonical packages under `models/` (for example `models/breasts_hra`, `models/lymph_node`, `models/placenta`, `models/heart`, `models/uterus`). Prefer adapting, scaling, placing or sculpting an established anatomical mesh — declaring its upstream `sourceIds` and placement evidence — over decimation-only repackaging of schematic ellipsoids or blobs. Retain a schematic shape only when no stage-appropriate anatomical source exists (for example, early embryonic stages), and label it as schematic.
- **Separate governance packaging from anatomical upgrades.** Locking to `≤ 1.5 mm` of an existing procedural field with byte-identical scan rasters is appropriate *only* for governance migration or payload cleanup of an already-acceptable mesh. Do **not** treat a placeholder ellipsoid (such as a smooth oval lymph node, egg-shaped heart or pancake placenta) as anatomical ground truth: when upgrading a placeholder to established anatomy, evaluate against the anatomical reference and intentionally regenerate matched B-mode and overlay frames if the imaged section changes.
- **Avoid metric Goodharting and brittle micro-patches.** Do not introduce ad-hoc per-vertex coordinate-patch tables (moving a handful of vertices by `< 0.5 mm`) or spend repeated retry loops chasing `≤ 1.0 px` 2D turning-mask margins on complex multi-branch overlapping trees (such as multi-shell breast ducts) when the difference is invisible at teaching zoom. Either sculpt/simplify cleanly for the actual learner view or hold cleanly and move to higher-value anatomical work. [Visual quality target](../guides/visual-quality-target.md#examples-of-surface-form)

### Clinical pathology and internal anatomy (Wave 4 delivery)

- **Historical coverage.** Wave 4 added governed anatomy companions for named orientation tasks. The existing modeled acquisitions retained their teaching exercises, including Doppler, calipers and limited-window retries. Wave 5 audits the anatomy behind those acquisitions across all chapters.
- **Authored pathology on governed normal bases.** Because the pinned `s1233` and `s1127` CTs represent normal anatomy, Wave 4 builds replayable Blender-sculpted pathology and missing internal structures **on top of** existing governed normal CT/HRA bases (for example `anatomy:s1233:gallbladder`, `anatomy:s1233:kidney-right`, `anatomy:s1233:aorta`, `anatomy:s1127:thyroid`, `anatomy:s1127:carotid-right`, `anatomy:hra:bladder`). Record the governed normal export in `sourceIds`, preserve its coordinate frame, and explicitly label the added lesion or internal structure as *authored teaching pathology* (no patient-specific clinical measurement claims).
- **Historical integration.** Wave 4 bound exact pathology exports to companions with `meshSha256` and `chapterSha256`. The primary players retained their existing acquisition engines.

### Wave 5 primary acquisition

A structural worked chapter uses one subject, anatomical frame and registered geometry for the primary 3D pose, simulated B-mode, tissue overlay and model-placed calipers. Use the existing pre-baked CT sweep when the case, plane, pose, field, side and task match. Record the exact frame range, source volume and AssetKit geometry in the chapter binding. A CT mesh can document the exterior while the registered CT voxels and labels supply B-mode. Verify their correspondence within tolerances set for the task.

For other structural acquisitions, use a shared runtime mesh-plane slicer on the exact pinned AssetKit geometry and case volumes where required. Derive the section mask, simulated signal and measurement endpoints in the same physical coordinate system. Retain distinct tissue labels for overlapping or nested structures. Preserve source labels and frame identity through oblique and grazing slices, failed intersections, limited windows and unavailable inputs. Keep the unaffected views usable when a required mesh fails. Report unavailable measurements in the affected chapter and linked impression.

- **Open-surface vs. closed-shell slicing.** Open-aperture exteriors (such as fitted body torsos that preserve boundary edges) stay `#pose` display and probe-contact context only. Apply closed-loop polygon filling in the runtime slicer strictly to closed anatomical shells.
- **Separate accuracy references.** Keep whole-contour `p95` error separate from individual saved caliper-endpoint checks. Compare CT-labeled structures and their saved caliper endpoints against the pinned CT masks; compare atlas-adapted or authored structures against independent geometric cuts through their authored reference meshes.
- **Runtime synthetic B-mode & reproducible latency bar.** Runtime-sliced B-mode frames must harmonize visually with matched CT acquisitions — deterministic ultrasound speckle, tissue-specific echogenicity, acoustic shadowing behind air/bone interfaces, and depth attenuation, not flat polygon fills — verified in both grayscale and tissue-overlay modes. Measure decisive per-frame slice + render timing on an **otherwise idle machine** in repo Playwright Chromium (`1280×800`, `1×` DPR, discarding one full warm-up sweep before timed scrubs); require **`p95 ≤ 16 ms`** and report `p50` and `max` (escalating if `max > 33 ms`).
- **Assembled-player packaging and digest binding.** Explicitly package shared slicer modules into tour assembly (`exam_tours.py`) and worked input fingerprinting (`ultrasound_worked.py`), serve a freshly assembled directory, reopen every saved evidence link there, and bind served mesh and chapter digests to review evidence before retiring redundant companion drawers.

A matched CT sweep from another subject remains a labeled comparison until the worked acquisition is explicitly reauthored and its chapter findings and measurements are reviewed for that subject. Update case measurements, saved evidence and report links only from the reauthored acquisition. Model-placed and manual calipers retain their distinct meanings.

Lesson recipes own rigid placement, view clipping, style, and composition. Geometry changes such as scaling that changes physical dimensions, nonrigid fitting, sculpting, windowed wall geometry, dilation, compression and gestational changes require independently replayable AssetKit variants with `sourceIds` to the established donor and exact export and part identities. Unit conversion preserves physical dimensions. Reuse isolated compatible parts across uses. [Ownership and exception rules](asset-map.md#assetkit-ownership-and-exceptions)

Dynamic Doppler, M-mode and kinematic signals can remain procedural on registered anatomy. Keep a companion after migration when it teaches a distinct subject or an alternative variant. Retire redundant companions after the primary scene and its review links pass the affected chapter checks.

### Review binding before parallel mesh work

The [workbench](../../sites/workbench/ultrasound/frontend/assets.js) matches standalone reviews to individual mesh digests and keeps the [family recipe](../../src/med_assets/ultrasound/review.py) for earlier modeled reviews. Changing only the liver in the disposable trial changed the organ-family fingerprint. The baseline mismatches alone cannot identify which input changed historically.

For an upgraded chapter, the emitted chapter evidence declares each reviewed part in `reviewMeshes`. The part's declaration carries the actual emitted `path`, applied `placement` and the delivered `inputs` that control the claim. Include the saved pose, acquisition, scan, overlay and render inputs when the claim depends on them. Assembly computes `meshSha256` from the packed file and `chapterSha256` from those scoped inputs, the saved frame, observation and measurement. The workbench checks both digests, the rubric and the served mesh bytes. An authored review applies to one case, chapter and part and keeps its own task and witnessed evidence. Earlier procedural and acquisition reviews retain their recipe binding until their observations are checked against a fresh delivery. [Wave 1 regression evidence](../../records/campaigns/ultrasound-refinement/wave-1/README.md#verification)

### Adopt an exterior for a narrower task

A failed frozen gate remains a failure for the original claim. The decision owner may accept the exact export for a separately stated 3D orientation task when the failed comparison measures a feature outside that task. Record the original result, the reference used for the exterior, the discrepancy and its location, the approved learner action and the excluded uses. Keep the original limits for 3D fidelity, protected landmarks, placement, topology, volume, silhouette, replay and served identity. Verify that the action works in the running chapter. Hold adoption if the discrepancy loses or misplaces a landmark the learner must identify.

For an exterior derived from a mask with enclosed gaps, compare both the raw half-label and the filled exterior. For a large section error, inspect adjacent cuts and measure the distance to the 3D surface at the worst point. Do not de-smooth an organic surface back toward raw voxel ridges solely to recapture a grazing 2D tangent loop whose nearest 3D surface distance is `≤ 1.5 mm`; treat such grazing-only 2D misses as diagnostic for exterior orientation while keeping the raw-section limit explicit for tracing or calipers ([scan-surface guide](../guides/scan-surface-refinement.md#decide-whether-to-ship)). Keep that distinction visible in the chapter, review and Gallery. The [s1233 pancreas r02 decision](../../records/campaigns/ultrasound-refinement/wave-2a/pancreas/orientation-r02/README.md) is scoped to one revision and task.

## AssetKit admission and retention

For an adopted reusable 3D asset, record its canonical package, three-segment asset ID, revision, export, path, SHA-256, bytes, triangles, parts, frame, source, license and replay inputs. A packed single-part mesh can identify its part without a named node selector. A CT voxel export needs its `voxelGrid.case`, `shape` and `rasMmFromVoxel` checked against the owning case. An `authored-sweep` frame identifies the modeled case, right-handed RAS axes, and millimetres per scene unit. When a route has its own placement, name that sweep on the export frame. Pin the analytical field or high-resolution authored recipe and record its limits in the package. [Record contract](../../src/assetkit/DESIGN.md#record-contract) · [Registration guide](../../src/assetkit/README.md#register-a-package)

Replay into a fresh output, obtain the expected identity independently, then prove that the owning consumer fetches those bytes. Bind mesh-backed observations to the emitted mesh digest and recipe-backed observations to their actual recipe. Pin decisive review images using the owning review format. Keep the accepted export, editable source or deterministic recipe, owner record, credit and decision evidence. Use ignored scratch for exploratory meshes, screenshots and staging trees. Preserve superseded bytes or evidence while a release, reader or rollback depends on them. Check `uv run python tools/verify.py retained <path>` before retirement. [Retention](../WORKFLOW.md#retention)

## Wave plan

The lead owns shared readers, track manifests, review registries, final ratings and integration. Each worker owns one scoped package and its candidate evidence. Wave 0 ends with an audited inventory and a brief. Starting any geometry comparison, changing the chapter renderer or building a Gallery progress card requires Wave 1 authorization.

### Worker brief

Freeze these fields in the packet before authoring or running candidate comparisons.

| Field | Record |
| --- | --- |
| Learner claim | Exact case, route, chapter or standalone sweep, part, acquisition and saved frame. State the learner action, what the learner must see or measure, and what the result means. Include the existing valid schematic use where applicable. |
| Delivered baseline and source | Pin the prior delivery, route, exact export, digest, bytes, and recipe for fresh recovery. When a prior route uses procedural geometry, pin its recipe and saved state. If the candidate also replaces an existing standalone export, pin that export as its geometry baseline. Identify the case reference separately and record its units, frame, placement, source rights and limitations. |
| Anatomy and intended operations | Identify the observed defect, protected structures, anticipated boundaries or openings, and the refinements justified by that anatomy. List the affected readers and uses. |
| Decisive gates | Name each required check, the protected feature, the algorithm and inputs, the limit and units, and the exact command. Include the frozen reference, clean-reimported mesh, comparison against the exact baseline and the observable saved learner action. Mark diagnostic measurements separately. |
| Receipt and stop condition | Record the replay revision and input identities, output digest, bytes and triangles, measurements and matched witnesses, each required gate result, limits and proposed disposition. Report a held candidate with the failing evidence and the still-valid baseline use. |

### Dispatch and exit decisions

| Wave | Scope | Exit decision |
| --- | --- | --- |
| 0 · Audit | Reconcile intended stages, reviews and chapter uses. Existing native curation already exposes the HRA, s1233 liver and echo pilots. Demonstrate an actual missing reader before extending it. | Lead presents an evidence-backed first brief, baseline and stop condition for approval. |
| 1 · First chapter replacement | Evaluate the sculpted s1233 right kidney for the named learner action in `abdomen-survey / abd-right-kidney`. For adoption, prove exact replay, AssetKit admission, per-chapter `meshSha256` review binding and the offline Gallery Development comparison. | The lead adopted the orientation use. The frozen long-axis measurement remains held. A chapter replacement requires a clear teaching and visual improvement for the approved action through the actual readers, with every decisive gate complete. |
| 2A · Existing abdominal exteriors | Five s1233 exterior trials against the previous sweep exports and raw CT labels. | Four adopted at wave close. Pancreas r01 stayed held. The subsequent r02 decision accepts only the 3D orientation task. [Lead receipt](../../records/campaigns/ultrasound-refinement/wave-2a/README.md) |
| 2B · Existing CT sweep exteriors | Seven TotalSegmentator structures across the remaining eight `s1233` and `s1127` sweeps. One source reconstruction can supply multiple display extents. | Complete (`14 / 14` CT sweeps native, `15 / 410` governed chapters), including smooth [thyroid r04](../../records/campaigns/ultrasound-refinement/wave-2b/thyroid/surface-r04/README.md). [Wave 2B decisions](../../records/campaigns/ultrasound-refinement/wave-2b/README.md) |
| 3A · Modeled sweeps and legacy retirement | Six modeled packages across 14 breast, axilla and pregnancy sweeps. Add scoped reference companions to the primary worked chapters. | Native coverage reached `28 / 28` and unpinned sweep discovery retired. Sixteen modeled companions bind served digests. The initial 15 got a new anterior-placenta companion after the anatomy upgrades. The 14 flagged breast chapters have refreshed observations. Both duct trials remain held. [Wave 3A decisions](../../records/campaigns/ultrasound-refinement/wave-3a/README.md) |
| 3B · Shared props and Gallery discovery | Surface admitted standalone sweeps and their exact reusable exports. Probe placement stays with the acquisition. | AG-GAL-032 complete locally at `ea61e0a3`. With the study server stopped, the Gallery verified 73 named keyframes across 28 sweeps and 41 exact exports across 19 owners. Governed chapter coverage remains `31 / 410`. [Gallery work item](https://github.com/qianyizhang/med-assets/blob/be45a4cb0c4635b818898196f8f45e5054edd6df/records/work-items/items/AG-GAL-032-ultrasound-asset-discovery.md) |
| 4A · Core clinical pathology and internal anatomy | Six replayable packages for gallbladder calculus, right renal dilation and bladder filling, hepatic veins at the cava, AAA mural thrombus, right carotid bifurcation and plaque, and an authored thyroid nodule variant. | The 14 locally bound chapters retain their acquisition exercises. Each companion pins the exact meshes and scoped chapter inputs. Gallery Development holds the associated reviews, witnesses and downloads. [Wave 4A receipt](../../records/campaigns/ultrasound-refinement/wave-4a/README.md) |
| 4B · Echo, abnormal pregnancy and worked-exam Gallery playback | The static mitral and tricuspid leaflets, right tubal ectopic complex and posterior fetal neck fluid add exact 3D teaching context to eight worked chapters. | The local Gallery plays all 32 worked visits through two digest-bound LFS archives and a Worker manifest. Restricted comparisons remain citation-only. [Wave 4B receipt](../../records/campaigns/ultrasound-refinement/wave-4b/README.md) |

The [Wave 4 follow-up](../../records/campaigns/ultrasound-refinement/wave-4-review/README.md) adds worked sibling views and admits all nine Wave 4 packages to the local Asset Library. The 4A and 4B rows above describe the original deliveries.

The [Wave 5 plan](wave-5-plan.md) owns the follow-up dispatch and exit decisions.

The [held and deferred 3D tasks](asset-map.md#held-and-deferred-3d-tasks) cover breast ducts, pancreas raw-section and right-kidney caliper evidence, left carotid/ECA/VA, cervical node levels and normal organ subdivisions. The worked acquisitions retain the bowel-gas shadow, cyst and omphalocele exercises.

For the hepatic-vein/IVC junction, the s1233 liver exterior cannot supply a separate vein label. Require an evidenced source and registration, or keep the junction open. HRA and other subjects can serve as anatomical references with their own provenance. For a mobile calculus, pre/postvoid state, ectopic pregnancy, nuchal translucency, Doppler or valve motion, first identify whether the evidence gap is geometry, state change, acquisition or a measurement. A static mesh covers only the claim its reader demonstrates.

## Visual progress and counters

Expose the matched overview and detail, protected section, saved acquisition and review on the workbench and Gallery Development view. The local Wave 1B card reflects the adopted pole and recess orientation task and the lead scores of 4/3/3/4. The saved view needs isolation or a reverse angle and the overlay to make the recess clear. Each card names the task, exact revisions, frame, observations and measured deltas. Retain a static witness for the built Gallery. An acquired comparison carries its source, rights and relationship to the study. Keep held trials visibly distinct from adopted work. [Gallery collection pages](../gallery/use-cases/README.md#collection-pages)

Generate counters from the same dated delivery and ledger. Gallery progress requires the frozen fingerprint of the exact worked chapter and part, including sweep-based chapters. The fingerprint binds the saved frame, task, placement and rendering inputs. Report native chapter coverage against audited chapters. For Gallery progress, count qualified current card tasks across all reviewed cards, including retained historical cards in the denominator. Track pending or prior reviews across all in-scope tasks. Publish the numerator, denominator and unaudited count. Track confirmed rebuilds and remaining description-only readers separately. The 15 historical top scores and the 410 emitted chapters are different populations.

## Verification gates

**Per packet receipt.** Run the packet's decisive gates against the final clean-replayed export and frozen inputs. Make machine-checkable decisive gates fail with a non-zero status when a limit is exceeded or required evidence is missing. Record results by gate with the observed value and frozen limit. Record manual teaching and anatomical decisions with the exact matched witnesses and reviewer disposition. Diagnostic values support interpretation. A failed or unrun decisive gate leaves the original claim held. See [narrower exterior tasks](#adopt-an-exterior-for-a-narrower-task) for a separately authorized use. The final receipt must bind the replayed export to the served bytes and the evidence used in the final decision.

**Per admitted export.** Use the package's clean replay command first. Preview record sync and inspect the plan. Applying a reviewed plan requires `--apply --expect-plan <planToken>`. Supply selector expectations for formats with named parts. Independently pinned identity inputs to the hydrated check are required.

```sh
uv run assetkit sync <package>/asset.record.json
uv run assetkit check-port <asset-id>@<rev>:<export> \
  --record <package>/asset.record.json --path <payload> \
  --sha256 <replay-sha> --bytes <replay-bytes> --triangles <replay-triangles>
uv run assetkit validate
uv run assetkit show <asset-id>@<rev>:<export>
uv run assetkit impact <asset-id>@<rev>:<export>
uv run assetkit economy
uv run assetkit bundle <consumer>
```

**Per affected lesson.** Rebuild from the named staging inputs. Validate the owning review package against the emitted identity. Exercise its family playable test, saved frames and actual browser requests. Use the registered AAA acquisition checks when AAA is in scope. `assetkit review check` validates the maintained teaching register and scorecard. The ultrasound workbench validator and delivery comparison establish ultrasound review currency.

**At an authorized wave close.** Run the repository checks below and the gates for each changed family. Supply the prepared staging tree to `verify_assembly.py`, the assembled delivery directory to the geometry check, and its served URL to browser tests. Record revision, staging coverage, failed or skipped checks and remaining blockers. Verify the built Gallery with the study server stopped when a packet changes Gallery discovery or evidence.

```sh
uv run ruff check src/assetkit
uv run ruff format --check src/assetkit
uv run ty check src/assetkit
uv run pytest src/assetkit/tests -q
uv run assetkit review check
uv run python tools/verify.py offline
uv run python tools/verify.py payload-integrity
python3.12 experiments/ultrasound-sweep/cases/verify_cases.py
python3.12 experiments/ultrasound-sweep/verify_assembly.py "$STUDY_STAGE"
node experiments/ultrasound-sweep/tours/verify-case-geometry.mjs "$STUDY_DELIVERY"
node experiments/ultrasound-sweep/tours/verify-case-tours.mjs "$STUDY_URL" "$EXAM_CAPTURES"
node experiments/ultrasound-sweep/cases/verify-browser.mjs "$STUDY_URL" "$REVIEW_CAPTURES"
```
