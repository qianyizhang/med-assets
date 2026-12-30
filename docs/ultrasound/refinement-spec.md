# Ultrasound anatomy review method

Start from the [current study](README.md) and name the learner task. Use the [asset map](asset-map.md) to locate a source or check a prior decision. The historical examples below have specific views and limits. Repeat the matched checks for any changed use.

## Before a mesh change

### Regional scan changes

**Minimize the blast radius.** Start with the smallest change that could correct the observed error. Count affected cases, teaching tasks and shared behavior. A new window can change one stop. Moving a structure outside the visible crop can cast a shadow across many others.

Skip a smaller intervention when a measurement rules it out. For example, zoom cannot recover a second valve sheet outside the plane. If the comparison fails, identify the failed assumption, freeze the next hypothesis and expand the controls with the scope. Within the authorized boundary this can extend to a new donor, a regional reconstruction or a replacement renderer. Keep original inputs recoverable. A larger experiment needs new evidence and an explicit rollback. A change of objective or publication still needs its own decision.

Slice the registered source surfaces for the exact case and variant before rebuilding a finer field. Compare the intended feature and a contrary section with the sampled cells. Check hidden structures separately. Distinguish a missing source feature, a sampling loss and a poor viewing plane. Record whether the source is an editable master or a derived display mesh. If the master is unavailable, limit the claim accordingly. Never infer a missing join from the desired picture.

Before editing a regional model, regenerate its **unchanged material field** in isolation. Trace the actual recipe through fitted surfaces, coordinate frame, grid, compositing order, seed and packing. Match the issued bytes for a pinned control. Check active patches and details, then reproduce the displayed scan and tissue map. Record the recipe revision, tool versions, case, digest and any difference. Test one representative high-risk region early and repeat for every affected case before attribution. A successful mesh export, repack of stored cells or reproduction of a different case leaves this check open. Investigate any drift while independent work continues on verified inputs.

Decide whether to reconstruct by **who uses the part and what can be retested**. Trace the part through shared fields, variants and patches to every dependent Protocol View, preset and guide stop. A single use still needs local before/after, neighboring cuts, the original retest and a protected control. For a bounded shared use, recheck every affected task and critical phase in the same session. Reject regressions. Resolve unknown dependencies first. When complete revalidation needs a wider session, defer that repair with its affected set, evidence and reopening check. Carry any unresolved misleading use forward as a [release blocker](README.md#known-issues-and-the-v11-target). The amount of geometry edited alone cannot determine risk.

For the registered Guides assembly, freeze the [affected relationships](../../records/campaigns/ultrasound-relationship-repairs.md) before a repair and [compare the private candidate](../../experiments/ultrasound-sweep/volumetric/README.md#compare-a-private-repair). Enforce each named pair and case independently across the whole model. A new or worse conflict, a lost required join or a verified loss of teaching identity blocks that trial. Preserve the original grid for comparison when sampling changes. Require review of relocated contacts, changed seams, new exposure and altered intentional overlaps. Keep missing or renamed parts unverified. Existing, unchanged violations stay on the list without blocking unrelated work.

Credit only a declared repair that meets its own geometric target and passes its dependent retests. Record remaining siblings, the parent problem and the teaching issue separately. No relationship result retires a teaching issue or changes release policy.

Use the [assembly checks](../../src/assetkit/README.md#propose-an-assembly-fit) at each relevant layer. Test open surfaces for crossings even if no occupied center is shared. For distinct channels with one material, check for a connected path in the **painted** volume as well as contact between their independent masks. For intended joins, protect both endpoint locations and the surrounding shapes. Check whether a thin foreground role erases the contents it is meant to surround. Repeat at the registered scale after a local sampling change.

Challenge the opening, every change of identity along the path, both directions and a shorter sequence that skips the strongest clue. Verify the marker direction, seated movement limits, side rays and the actual saved index in each player. Compare the visible cue and the stored acquisition purpose separately. A successful width comparison need not demonstrate a complete fork.

Before modifying a vessel course, test its fixed rings and endpoints against the full envelope of each neighbor. Recheck both the named lumen and the surrounding wall. A clearance measured in a resting pose can disappear during motion. [Screen the actual openings](protocol-benchmark.md#screen-before-expanding) as soon as a comparison field exists. For standalone packed sweep meshes also follow the preflight below.

### Wave 5 mesh preflight

Before dispatching a standalone mesh trial, run the preflight on the current packed mesh and captures from the saved scene. Use the [sweep Python environment](../../experiments/ultrasound-sweep/README.md#replay).

```sh
python experiments/ultrasound-sweep/mesh_preflight.py "$PLAN" > "$REPORT"
```

The JSON plan has `schemaVersion: 1`, a `visibility` receipt pin (`path`, `sha256`, `bytes`), and a `uses` array. Paths in the plan resolve from the plan's directory. Each use names `sweep`, `part`, `frame`, `cameras`, the packed `mesh` path, `mmPerUnit`, and the expected `topology` (`components`, `euler`, `openEdges`). Choose the `budget` class `small-subpart` or `static-organ-or-context` using the named role. Set `economyTarget` to 4 to require a comparison even within budget (default 3). The `mode` is `default` or `optIn`. Specify a distinct visible `control` with its `part`, `frame` and `camera` on the same sweep.

Capture the scene canvas at the same camera, zoom, dimensions and viewer state with the part on and off. In the receipt, record the Gallery manifest identity in `candidate`. Each `views["<sweep>-<frame>"]` entry identifies `route`, `frame`, the served `meshes[part]` identities, `cameras[camera].default` and `hiddenRoleProbes[part][camera]`. A capture has `file`, `sha256` and `bytes`, with its PNG beside the receipt. For an exterior-hidden diagnostic, include `cameras[camera].optIn` and give the role-off probe separate `opaque` and `optIn` captures. With a default-only probe, supply its single role-off capture directly.

The report lists exact bytes, triangles, topology findings, and the count of pixels that change by at least 8 RGB levels in any channel. A valid positive control and visibility in every required camera are needed for either `fast-path` or `lighter-trial`. Exit 1 means at least one use is held. Exit 2 means an input or digest failed verification. A lighter-trial result calls for the bounded comparison in the [refinement guide](../guides/scan-surface-refinement.md#mesh-simplification). The report supports dispatch. Learner readability, protected geometry and formal qualification still need task-specific evidence.

## Qualification and acceptance

Use the [four-axis rubric](../guides/asset-quality.md) and [ultrasound review contract](../gallery/use-cases/ultrasound-anatomy.md#development-review). For Wave 5, a task is **Qualified** when fidelity, form, readability and economy each score at least 3 with current evidence on the exact part, geometry and task. Four evidenced 4s can be highlighted as an **Exemplar**. Keep zero distinct from unrated. An axis below 3 requires remediation or a defined exception to the AssetKit requirement. Missing, prior, or mismatched evidence leaves the task unqualified. The historic pancreas orientation adoption retains its exact scope and score. It earns no tracing or measurement approval. The workbench assessment filter and frozen Workbench review use this rule with the retained review scores. The general Gallery teaching register keeps its own admission policy.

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
- **Historical playback.** Use the [frozen snapshot](../../sites/workbench/README.md#development) for the original chapter and its recorded holds. For a current Library change, check the [admitted mesh, chapter and figure](../../reviews/ultrasound/README.md) and exercise their exact routes in the [pinned Gallery preview](../../sites/anatomy-gallery/README.md#packed-ultrasound-checks).

A matched CT sweep from another subject remains a labeled comparison until the worked acquisition is explicitly reauthored and its chapter findings and measurements are reviewed for that subject. Update case measurements, saved evidence and report links only from the reauthored acquisition. Model-placed and manual calipers retain their distinct meanings.

Lesson recipes own rigid placement, view clipping, style, and composition. Geometry changes such as scaling that changes physical dimensions, nonrigid fitting, sculpting, windowed wall geometry, dilation, compression and gestational changes require independently replayable AssetKit variants with `sourceIds` to the established donor and exact export and part identities. Unit conversion preserves physical dimensions. Reuse isolated compatible parts across uses. [Ownership and exception rules](asset-map.md#assetkit-ownership-and-exceptions)

Dynamic Doppler, M-mode and kinematic signals can remain procedural on registered anatomy. Keep a companion after migration when it teaches a distinct subject or an alternative variant. Retire redundant companions after the primary scene and its review links pass the affected chapter checks.

### Review binding before parallel mesh work

The [frozen Workbench](../../sites/workbench/README.md#development) matched standalone reviews to individual mesh digests and keeps the [family recipe](../../src/med_assets/ultrasound/review.py) for earlier modeled reviews. Changing only the liver in the disposable trial changed the organ-family fingerprint. The baseline mismatches alone cannot identify which input changed historically.

For an upgraded chapter, the emitted chapter evidence declares each reviewed part in `reviewMeshes`. The part's declaration carries the actual emitted `path`, applied `placement` and the delivered `inputs` that control the claim. Include the saved pose, acquisition, scan, overlay and render inputs when the claim depends on them. Assembly computes `meshSha256` from the packed file and `chapterSha256` from those scoped inputs, the saved frame, observation and measurement. The workbench checks both digests, the rubric and the served mesh bytes. An authored review applies to one case, chapter and part and keeps its own task and witnessed evidence. Earlier procedural and acquisition reviews retain their recipe binding until their observations are checked against a fresh delivery. [Wave 1 regression evidence](https://github.com/qianyizhang/med-assets/blob/d93db10618e655842e2739984d81ef7f5ebada44/records/campaigns/ultrasound-refinement/wave-1/README.md#verification)

### Adopt an exterior for a narrower task

A failed frozen gate remains a failure for the original claim. The decision owner may accept the exact export for a separately stated 3D orientation task when the failed comparison measures a feature outside that task. Record the original result, the reference used for the exterior, the discrepancy and its location, the approved learner action and the excluded uses. Keep the original limits for 3D fidelity, protected landmarks, placement, topology, volume, silhouette, replay and served identity. Verify that the action works in the running chapter. Hold adoption if the discrepancy loses or misplaces a landmark the learner must identify.

For an exterior derived from a mask with enclosed gaps, compare both the raw half-label and the filled exterior. For a large section error, inspect adjacent cuts and measure the distance to the 3D surface at the worst point. Do not de-smooth an organic surface back toward raw voxel ridges solely to recapture a grazing 2D tangent loop whose nearest 3D surface distance is `≤ 1.5 mm`; treat such grazing-only 2D misses as diagnostic for exterior orientation while keeping the raw-section limit explicit for tracing or calipers ([scan-surface guide](../guides/scan-surface-refinement.md#decide-whether-to-ship)). Keep that distinction visible in the chapter, review and Gallery. The [s1233 pancreas r02 decision](../../records/campaigns/ultrasound-refinement/wave-2a/pancreas/orientation-r02/README.md) is scoped to one revision and task.

## AssetKit admission and retention

For an adopted reusable 3D asset, record its canonical package, three-segment asset ID, revision, export, path, SHA-256, bytes, triangles, parts, frame, source, license and replay inputs. A packed single-part mesh can identify its part without a named node selector. A CT voxel export needs its `voxelGrid.case`, `shape` and `rasMmFromVoxel` checked against the owning case. An `authored-sweep` frame identifies the modeled case, right-handed RAS axes, and millimetres per scene unit. When a route has its own placement, name that sweep on the export frame. Pin the analytical field or high-resolution authored recipe and record its limits in the package. [Record contract](../../src/assetkit/DESIGN.md#record-contract) · [Registration guide](../../src/assetkit/README.md#register-a-package)

Replay into a fresh output, obtain the expected identity independently, then prove that the owning consumer fetches those bytes. Bind mesh-backed observations to the emitted mesh digest and recipe-backed observations to their actual recipe. Pin decisive review images using the owning review format. Keep the accepted export, editable source or deterministic recipe, owner record, credit and decision evidence. Use ignored scratch for exploratory meshes, screenshots and staging trees. Preserve superseded bytes or evidence while a release, reader or rollback depends on them. Check `uv run python tools/verify.py retained <path>` before retirement. [Retention](../WORKFLOW.md#retention)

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

**Per affected lesson.** Use the [regional benchmark](README.md#make-a-change) for new scan work. Check exact export and figure identities with `uv run python -m assetkit.ultrasound.gallery`. For earlier acquisitions, reopen the saved frame in [Development](../../sites/workbench/README.md#development). Historical assembly and campaign checks are documented at [their source revision](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/docs/ultrasound/refinement-spec.md#verification-gates).

Follow the [repository verification gates](../WORKFLOW.md#verification) and [promotion decision](../adr/0008-promote-ultrasound-guides-by-pr.md). Keep unique contrary evidence and unresolved holds with the assessed export. Share permitted comparison captures on the PR at the tested commit.
