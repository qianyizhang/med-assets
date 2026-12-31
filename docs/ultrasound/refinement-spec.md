# Ultrasound anatomy review method

Start from the [current study](README.md) and name the learner task. Use the [asset map](asset-map.md) to locate a source or check a prior decision. The historical examples below have specific views and limits. Repeat the matched checks for any changed use.

## Acquisition modeling standard

A learner should be able to point to the probe’s contact, follow its imaging plane into the patient and identify the structure responsible for the current B-mode finding. The primary assets for a modeled acquisition are the case’s 3D anatomy and its B-mode renderer. Apply these checks to the selected regional study and to matching [historical acquisitions](frozen-tours.md). Calipers and report links belong to the frozen tours.

### Choose and build the anatomy

1. **Check the closest acquisition.** Match the task, case, side, plane and protected landmarks. Record the gap before changing anatomy, acquisition or fit. Inspect one delivered stop or chapter before applying a change across a batch.
2. **Follow the [reuse hierarchy](../adr/0003-universal-atlas-base-and-reuse.md).** Prefer unchanged parts, then a reversible pose. Swap only the part requiring a different shape. Use same-case anatomy or document registration and its limits. Record a borrowed exterior’s source and fit separately. Contact and orientation alone establish no internal fidelity.
3. **Support procedural shapes with evidence.** Supply an editable recipe and anatomical reference. Label inferred construction and generated references. Compare anatomy with its source and appearance with independently acquired ultrasound. Withhold a finding or measurement if a required landmark or boundary lacks evidence.

| What the model must show | How to build and review it |
| --- | --- |
| A recognizable patient and case anatomy | Use a fitted, attributed exterior and internal surfaces that preserve the relevant side, stage, pathology and spatial relationships. Check the task-critical shape in the assembled scene and the labeled scan plane. |
| The physical probe and its field | Seat the appropriate curved, linear, phased-array or endocavitary probe at the authored external or internal contact. Transform the footprint, image-width direction and beam together. Show the sampled field at its physical depth and width or sector angle. Outline a magnified or cropped raster within that plane. |
| One acquisition frame | For simulated B-mode, use the same case, transform and time for the 3D scene and calibrated section. Derive the grayscale image, tissue overlay and calipers from that section. Keep the overlay registered during playback. Apply case changes to the geometry that both views use. Draw a caliper at its saved frame in its acquisition plane. A recorded acquisition retains its own tracked frames and calibration. |
| A readable 3D view | Include a shaded exterior, internal surfaces, a physical transducer, orientation axes and an identifiable field in one orbitable scene. The default oblique view should expose both contact and anatomy. Camera presets, orbit, zoom and skin opacity are inspection controls. They preserve the sampled plane and B-mode frame. Diagrams, waveforms and acquired images can sit alongside the scene. |

### Record and review the acquisition

- **Pin the source and recipe.** Record the subject and anatomy revisions or case recipe, selected parts, spatial axes, transforms and units, probe poses, field dimensions, section palette, orbit target and keyframe names and frame numbers. For acquired comparisons, retain the author, source, reuse terms, edits and case differences. Cross-case references support visual comparison. Claims of pixel alignment or measured anatomical agreement need matched acquisitions. [Source records](../../experiments/ultrasound-sweep/research/README.md)
- **Review anatomy and acquisition together.** Replay the pinned inputs. For new or changed task-critical anatomy, retain a representative scene, the corresponding B-mode and overlay, the source comparison, and the result of checking the protected structure or measured boundary in its scan plane at teaching scale. Use a matched baseline when replacing geometry. Inspect a second angle, check the actual probe contact at the authored windows, and ensure the target and named endpoint relationships are visible. Reopen a saved plane in [Guides and Scanner](../../sites/workbench/README.md#check-both-launchers) and check the neighboring frame. For a frozen finding, verify the same pose, scan and calipers in both original players, then scrub a neighboring frame. Exercise the relevant direct route, inspection controls, playback, sources and missing-media paths.
- **Record each review result.** Use the [regional benchmark](protocol-benchmark.md) for new work and [Development review](frozen-tours.md#development-review) for the original qualification, motion and rendering evidence. Playback and geometry checks establish the behavior they exercise. The anatomy assessment establishes fitness for the named task. Independent clinical review is required for claims about scanning technique or sonographic fidelity.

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

Before modifying a vessel course, test its fixed rings and endpoints against the full envelope of each neighbor. Recheck both the named lumen and the surrounding wall. A clearance measured in a resting pose can disappear during motion. [Screen the actual openings](protocol-benchmark.md#screen-before-expanding) as soon as a comparison field exists.

For completed standalone packed sweep trials, interpret the original visibility receipts with the [Wave 5 preflight](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/docs/ultrasound/refinement-spec.md#wave-5-mesh-preflight) in that checkout. Regional scan changes use the saved views and controls above.

## Qualification and acceptance

Use the [four-axis rubric](../guides/asset-quality.md) with the [acquisition modeling standard](#acquisition-modeling-standard). For [Wave 5 in frozen Development](frozen-tours.md#development-review), a task is **Qualified** when fidelity, form, readability and economy each score at least 3 with current evidence on the exact part, geometry and task. Four evidenced 4s can be highlighted as an **Exemplar**. Keep zero distinct from unrated. An axis below 3 requires remediation or a defined exception to the AssetKit requirement. Missing, prior, or mismatched evidence leaves the task unqualified. The historic pancreas orientation adoption retains its exact scope and score. It earns no tracing or measurement approval. The workbench assessment filter and frozen Workbench review use this rule with the retained review scores. The general Gallery teaching register keeps its own admission policy.

| Axis | Evidence for the packet |
| --- | --- |
| Fidelity | Pin the reference, units, protected landmarks, crop, poses, sampling method and tolerances before generating candidates. For a spatial surface, report bidirectional p95 and maximum globally and through each protected section. Check saved caliper positions and chord lengths where the task uses them. State the limits of the reference. |
| Form | Reimport the candidate and any prior delivered mesh it replaces. Compare their overview and decisive detail from two useful directions at fixed scale, camera and lighting. Inspect the delivered mesh for new degeneracy, reversed faces, pinching or lost detail. Verify the topology expected for the named anatomy. |
| Readability | Show the frozen learner action in the exact 3D scene and matching acquisition frame at teaching zoom, with probe contact, section, registered overlay and any saved calipers. For acquisition-only claims, test the maneuver, image or measurement with the owning reader. |
| Economy | Record triangles, delivered bytes and the consuming bundle. Compare the lightest candidate that preserves the protected feature. Use mesh budgets as guidance for the actual viewer. |

**Fast-path `economy = 3`.** Before authoring or polishing, [verify topology, budget and visibility](../guides/scan-surface-refinement.md#mesh-simplification) in the saved views, with the target hidden and a positive control visible in matched captures. A clean, visible and replayable export within its soft budget can skip decimation for economy 3. Reviewers still record the purpose of its connected components and the silhouette at teaching zoom along with its triangles and bytes.

The lead independently inspects the worker's measurements and witnesses before recording **adopt for the named task**, **keep baseline**, or **hold pending evidence**. Hold the candidate when the reference or placement cannot support the claim, a decisive gate fails, an identity mismatches, or a saved acquisition breaks. Keep the verified baseline where it still supports its named task. If the investigation calls for a different landmark, action, measurement meaning, or acquisition, return the result to the lead for a decision on the original claim. The lead must approve a new brief and its frozen gates before a changed claim proceeds. Keep the representation visible in the ledger. Grant a higher rating only with new axis-specific observations. [Scan-surface refinement](../guides/scan-surface-refinement.md#decide-whether-to-ship)

### CT-derived assets

Use the CT segmentation as the case reference for placement, proportion, orientation and key landmarks. The source spacing and observed anatomy bound what a refinement can claim. Raw `1.5 mm` marching-cubes meshes can carry visible axial terraces and `23k–123k` triangles. Use the [visual quality target](../guides/visual-quality-target.md) to judge whether a lighter surface improves the actual learner view.

Choose shaping and mesh operations based on the expected anatomy and the defect visible in the delivery. Smoothing, local sculpting, and polygon reduction are options for a terraced solid exterior. Remove a component or fill a cavity only when the case evidence identifies it as an artifact. Preserve anatomical openings, lumina, thin walls and branches. Verify the expected boundaries, components and patency for the intended anatomy, along with orientation, absence of new degeneracy or self-intersections, and protected-section contours on the clean-reimported export. For a blunt pole, use a protected cap region and span where the source supports them. Locate worst section errors on the full plane and check them in the imaged field. Keep operation parameters and their anatomical rationale with the package recipe. [Scan-derived surface refinement](../guides/scan-surface-refinement.md)

### Modeled, schematic and atlas-adapted assets

- **Leverage established repository assets first.** Before authoring or repackaging procedural ultrasound geometry, run `uv run assetkit find <structure>` and inspect canonical packages under `models/` (for example `models/breasts_hra`, `models/lymph_node`, `models/placenta`, `models/heart`, `models/uterus`). Prefer adapting, scaling, placing or sculpting an established anatomical mesh — declaring its upstream `sourceIds` and placement evidence — over decimation-only repackaging of schematic ellipsoids or blobs. Retain a schematic shape only when no stage-appropriate anatomical source exists (for example, early embryonic stages), and label it as schematic.
- **Separate governance packaging from anatomical upgrades.** Locking to `≤ 1.5 mm` of an existing procedural field with byte-identical scan rasters is appropriate *only* for governance migration or payload cleanup of an already-acceptable mesh. Do **not** treat a placeholder ellipsoid (such as a smooth oval lymph node, egg-shaped heart or pancake placenta) as anatomical ground truth: when upgrading a placeholder to established anatomy, evaluate against the anatomical reference and intentionally regenerate matched B-mode and overlay frames if the imaged section changes.
- **Avoid metric Goodharting and brittle micro-patches.** Do not introduce ad-hoc per-vertex coordinate-patch tables (moving a handful of vertices by `< 0.5 mm`) or spend repeated retry loops chasing `≤ 1.0 px` 2D turning-mask margins on complex multi-branch overlapping trees (such as multi-shell breast ducts) when the difference is invisible at teaching zoom. Either sculpt/simplify cleanly for the actual learner view or hold cleanly and move to higher-value anatomical work. [Visual quality target](../guides/visual-quality-target.md#examples-of-surface-form)

### Case adaptations

Keep rigid placement, clipping, style and composition in the lesson. Unit conversion preserves physical dimensions. A change of size, fit or shape needs a [replayable variant](asset-map.md#assetkit-ownership-and-exceptions) with the donor in `sourceIds` and exact export and part identities. Preserve the donor frame and label added pathology as authored teaching material. Keep cross-subject references separate from measurements of the modeled case.

### Wave 5 primary acquisition

For the frozen player, use the [Wave 4 companion and Wave 5 acquisition contracts](https://github.com/qianyizhang/med-assets/blob/feee3108c137302d22b7cad2d86c9b5ae851bbeb/docs/ultrasound/refinement-spec.md#clinical-pathology-and-internal-anatomy-wave-4-delivery). The mesh renderer timing target, caliper checks and chapter bindings apply to that playback. For a current Library change, verify the [mesh, chapter and figure identities](../../reviews/ultrasound/README.md) and their [Gallery routes](../../sites/anatomy-gallery/README.md#packed-ultrasound-checks). For regional changes, follow the [Protocol View benchmark](protocol-benchmark.md).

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
