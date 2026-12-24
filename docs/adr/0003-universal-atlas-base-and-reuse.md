# Build and reuse a universal atlas of base assets before bespoke variants

**Decision approved · 2026-12-03.** The long-term goal of `med-assets` is a shared **universal atlas** of canonical **base assets** in documented anatomical frames that sweeps, tours, lessons and clinical cases reuse directly — or compose and adapt explicitly for bespoke cases — rather than cloning per-sweep or per-view baked meshes.

## Three-tier reuse hierarchy

Every new or migrated teaching asset, sweep, tour chapter or clinical case follows this order of preference:

1. **Tier 1 · Unmodified base asset (default).** Load and reuse the canonical **base asset** (and its **named parts**) as-is, with at most a scene-level rigid or affine placement transform. Do not bake a separate mesh copy when the teaching goal does not require a geometric difference.
2. **Tier 2 · Explicit pose or physiological adaptation.** Permitted only when the learner task specifically requires a posture or physiological difference from the base asset (for example, arm abduction to clear an axillary ultrasound window, supine breast flattening, or gestational trimester progression). Express reversible posture changes as a **pose** driven parametrically from the base asset (lightweight runtime transforms, analytic formulas or rig weights); store a derived **geometry variant** only when a pose cannot express the required shape.
3. **Tier 3 · Scoped case or pathology geometry variant (explicit exception).** Permitted only when the learner task depends on subject-specific or pathological anatomy that cannot be expressed from the universal base (for example, a focal lesion, aneurysm sac or case-specific CT organ segmentation). Swap or attach only the affected **named part** while keeping the rest of the base asset shared, and record the closest base asset and exact teaching gap at [asset admission](../WORKFLOW.md#asset-admission).

## Superset and modular base assets

Design **base assets** to serve multiple teaching consumers without cloning the whole body or organ system:

- **Superset extent:** Prefer one canonical base covering the union of regions and contact windows needed across its consumers (for example, one female trunk covering both breast and axilla windows) rather than per-sweep crops.
- **Modular / swappable named parts:** Where a region has recurring anatomical or clinical variations (for example, a torso whose breast surface is separated or left open so different breast contours, densities or pathologies plug in cleanly), keep the shared trunk as one base asset and swap only the smaller regional **geometry variant**.
- **Manifold boundary rule:** An open regional seam is acceptable on a `displayOnly` exterior when seam vertices and normals meet cleanly with its attached part; any **named part** consumed by a live section slicer (`displayOnly: false`) must remain closed manifold geometry.

## Prohibited pattern: historical byte-reconstruction shims

Do **not** ship lossless binary diffs, vertex/index delta patches or runtime reconstruction formats (such as the discarded `EXT1` pilot) solely to reproduce superseded per-sweep baked `.mesh` SHA-256 hashes. Under the [beta retention policy](../WORKFLOW.md#retention), migrate active readers (`catalog.json`, `visit.json`, Workbench reviews and Gallery admission) directly to the shared base asset, verify teaching fitness by geometry, contact, section and visual tolerances, and physically retire the superseded baked LFS exports in the same slice. Git history and verified release seals provide rollback.

## Transition rule for existing CT-fitted exteriors

Existing CT-derived sweeps whose saved probe tracks sit on a patient's CT habitus (`s1233`, `s1127`) may consolidate first to one shared torso per CT subject (zero runtime transforms, zero pose reauthoring) under [RGC-007](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/RGC-007-canonical-body-exteriors-and-posture-transforms.md). New sweeps and future reauthored acquisitions should target Tier 1 unmodified universal-atlas base exteriors directly unless a CT-specific exterior fit is itself required for the teaching goal.
