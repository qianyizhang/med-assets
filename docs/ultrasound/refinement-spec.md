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

1. **Locate the defect.** Slice the exact source variant at the target and a contrary plane. Compare visible and hidden structures with sampled cells. Distinguish missing geometry, sampling loss and a poor plane. Identify the editable master or state the limits of a display mesh. Never infer a join from the desired picture.
2. **Trace the affected uses.** Follow shared fields, variants and patches to each Protocol View, preset and stop. An offscreen part can cast a shadow. Resolve unknown dependencies first. If complete revalidation must wait, record the affected set, evidence and reopening check. Misleading uses remain [release blockers](README.md#known-issues-and-the-v11-target).
3. **Reproduce the unchanged field.** In isolation, replay the fitted surfaces, frame, grid, paint order, seed, patches, detail and packing. Match pinned bytes, scan and tissue map. Record the recipe revision, tools, case, hashes and differences. Start with a high-risk region and repeat for every affected case before attribution. Repacking stored cells cannot verify reconstruction.
4. **Test the smallest plausible change.** Measurements can rule out a smaller fix. Zoom cannot recover a valve outside the plane. Compare before and after, the original retest, neighboring cuts and a protected control. Recheck all dependent tasks and critical phases together. Reject regressions.
5. **Expand only with evidence.** When a comparison fails, record the failed assumption, next hypothesis, wider controls and rollback before changing the donor, reconstruction or renderer. Preserve original inputs. A new objective or publication needs a separate decision.

For the registered Guides assembly, freeze the [affected relationships](../../records/campaigns/ultrasound-relationship-repairs.md) before a repair and [compare the private candidate](../../sites/workbench/validation/README.md#compare-a-private-repair). Enforce each named pair and case independently across the whole model. A new or worse conflict, a lost required join or a verified loss of teaching identity blocks that trial. Preserve the original grid for comparison when sampling changes. Require review of relocated contacts, changed seams, new exposure and altered intentional overlaps. Keep missing or renamed parts unverified. Existing, unchanged violations stay on the list without blocking unrelated work.

Credit only a declared repair that meets its own geometric target and passes its dependent retests. Record remaining siblings, the parent problem and the teaching issue separately. No relationship result retires a teaching issue or changes release policy.

Use the [assembly checks](../../src/assetkit/README.md#propose-an-assembly-fit) at each relevant layer. Test open surfaces for crossings even if no occupied center is shared. For distinct channels with one material, check for a connected path in the **painted** volume as well as contact between their independent masks. For intended joins, protect both endpoint locations and the surrounding shapes. Check whether a thin foreground role erases the contents it is meant to surround. Repeat at the registered scale after a local sampling change.

Challenge the opening, every change of identity along the path, both directions and a shorter sequence that skips the strongest clue. Verify the marker direction, seated movement limits, side rays and the actual saved index in each player. Compare the visible cue and the stored acquisition purpose separately. A successful width comparison need not demonstrate a complete fork.

Before modifying a vessel course, test its fixed rings and endpoints against the full envelope of each neighbor. Recheck both the named lumen and the surrounding wall. A clearance measured in a resting pose can disappear during motion. [Screen the actual openings](protocol-benchmark.md#screen-before-expanding) as soon as a comparison field exists.

For completed standalone packed sweep trials, interpret the original visibility receipts with the [Wave 5 preflight](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/docs/ultrasound/refinement-spec.md#wave-5-mesh-preflight) in that checkout. Regional scan changes use the saved views and controls above.

## Qualification and acceptance

Apply the [four-axis rubric](../guides/asset-quality.md) to the exact part, export and learner action. For [frozen Wave 5 reviews](frozen-tours.md#development-review), **Qualified** requires current evidence and at least 3 on every axis. Four evidenced 4s merit **Exemplar**. A lower score requires remediation or a documented exception. Keep zero distinct from unrated. Missing, prior or mismatched evidence leaves the use unqualified. The [Gallery register](../gallery/asset-library.md#review-coverage) has its own admission rules.

| Axis | Evidence for the packet |
| --- | --- |
| Fidelity | Pin the reference, units, protected landmarks, crop, poses, sampling method and tolerances before generating candidates. For a spatial surface, report bidirectional p95 and maximum globally and through each protected section. Check saved caliper positions and chord lengths where the task uses them. State the limits of the reference. |
| Form | Reimport the candidate and any prior delivered mesh it replaces. Compare their overview and decisive detail from two useful directions at fixed scale, camera and lighting. Inspect the delivered mesh for new degeneracy, reversed faces, pinching or lost detail. Verify the topology expected for the named anatomy. |
| Readability | Show the frozen learner action in the exact 3D scene and matching acquisition frame at teaching zoom, with probe contact, section, registered overlay and any saved calipers. For acquisition-only claims, test the maneuver, image or measurement with the owning reader. |
| Economy | Record triangles, delivered bytes and the consuming bundle. Compare the lightest candidate that preserves the protected feature. Use mesh budgets as guidance for the actual viewer. |

**Fast-path `economy = 3`.** Before authoring or polishing, [verify topology, budget and visibility](../guides/scan-surface-refinement.md#mesh-simplification) in the saved views, with the target hidden and a positive control visible in matched captures. A clean, visible and replayable export within its soft budget can skip decimation for economy 3. Reviewers still record the purpose of its connected components and the silhouette at teaching zoom along with its triangles and bytes.

The lead independently reviews measurements and witnesses. Record **adopt for the named task**, **keep baseline** or **hold pending evidence**. Hold on insufficient references or placement, failed checks, mismatched identity or broken acquisitions. Keep supported baseline uses. A different landmark, action, measurement or acquisition needs the lead’s approval of a new brief and checks. Retain the representation in the ledger. Raise a rating only with new evidence for that axis.

### CT-derived assets

Use the segmentation for placement, proportions, orientation and landmarks. Source spacing bounds the claim. Follow [scan-derived surface refinement](../guides/scan-surface-refinement.md) for terracing and [visual quality](../guides/visual-quality-target.md) for teaching views. Record operations and rationale in the recipe. Remove components or fill cavities only with evidence of an artifact.

On clean reimport check boundaries, components, orientation, patency, degeneracy, intersections and protected contours. Preserve openings, thin walls, lumina and branches. Protect a supported pole with a cap and span. Locate the worst errors on the full plane and check the portion in the imaging field.

### Modeled, schematic and atlas-adapted assets

Search first with `uv run assetkit find <structure>`. Use a stage-appropriate anatomical source when available. Label schematic substitutes and explain the gap. Compare upgrades against the anatomical reference and rerender matching scans and overlays when the section changes.

A match within 1.5 mm of a procedural field with identical rasters can support repackaging an already accepted mesh. It cannot validate the shape of a placeholder. Avoid ad hoc vertex patches and repeated subpixel tuning invisible at teaching scale. Improve the [visible form](../guides/visual-quality-target.md#examples-of-surface-form) or hold the change.

### Case adaptations

Keep rigid placement, clipping, style and composition in the lesson. Unit conversion preserves physical dimensions. A change of size, fit or shape needs a [replayable variant](asset-map.md#assetkit-ownership-and-exceptions) with the donor in `sourceIds` and exact export and part identities. Preserve the donor frame and label added pathology as authored teaching material. Keep cross-subject references separate from measurements of the modeled case.

### Wave 5 primary acquisition

For the frozen player, use the [Wave 4 companion and Wave 5 acquisition contracts](https://github.com/qianyizhang/med-assets/blob/feee3108c137302d22b7cad2d86c9b5ae851bbeb/docs/ultrasound/refinement-spec.md#clinical-pathology-and-internal-anatomy-wave-4-delivery). The mesh renderer timing target, caliper checks and chapter bindings apply to that playback. For a current Library change, verify the [mesh, chapter and figure identities](../../reviews/ultrasound/README.md) and their [Gallery routes](../../sites/anatomy-gallery/README.md#packed-ultrasound-checks). For regional changes, follow the [Protocol View benchmark](protocol-benchmark.md).

### Adopt an exterior for a narrower task

A failed frozen gate remains a failure for the original claim. The decision owner may accept the exact export for a separately stated 3D orientation task when the failed comparison measures a feature outside that task. Record the original result, the reference used for the exterior, the discrepancy and its location, the approved learner action and the excluded uses. Keep the original limits for 3D fidelity, protected landmarks, placement, topology, volume, silhouette, replay and served identity. Verify that the action works in the running chapter. Hold adoption if the discrepancy loses or misplaces a landmark the learner must identify.

For an exterior derived from a mask with enclosed gaps, compare both the raw half-label and the filled exterior. For a large section error, inspect adjacent cuts and measure the distance to the 3D surface at the worst point. Do not de-smooth an organic surface back toward raw voxel ridges solely to recapture a grazing 2D tangent loop whose nearest 3D surface distance is `≤ 1.5 mm`; treat such grazing-only 2D misses as diagnostic for exterior orientation while keeping the raw-section limit explicit for tracing or calipers ([scan-surface guide](../guides/scan-surface-refinement.md#decide-whether-to-ship)). Keep that distinction visible in the chapter, review and Gallery. The [s1233 pancreas r02 decision](../../records/campaigns/ultrasound-refinement/wave-2a/pancreas/orientation-r02/README.md) is scoped to one revision and task.

## AssetKit admission and retention

Follow the [record contract](../../src/assetkit/DESIGN.md#record-contract) and [registration guide](../../src/assetkit/README.md#register-a-package). Bind exact exports, parts, geometry counts, source, license and replay inputs to the package. A single-part mesh can identify its part without a node selector.

For CT voxels check `voxelGrid.case`, `shape` and `rasMmFromVoxel` against the case. For an `authored-sweep` frame record the case, right-handed RAS axes, millimetres per scene unit and any sweep-specific placement. Pin the reference field or high-resolution recipe and its limits.

Bind observations to the emitted mesh or actual recipe. Pin decisive images and follow [retention](../WORKFLOW.md#retention) for masters, evidence and rollback. Use private scratch for trials.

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
