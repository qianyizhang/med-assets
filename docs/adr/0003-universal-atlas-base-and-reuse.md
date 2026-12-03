# Build and reuse a native universal atlas before bespoke case variants

**Decision approved · 2026-12-03.** The long-term goal of `med-assets` is a shared, native **universal atlas** of canonical anatomical assets that sweeps, tours, lessons and clinical cases reuse directly — or adapt explicitly as a base for bespoke cases — rather than cloning per-sweep or per-view baked meshes.

## Three-tier reuse hierarchy

Every new or migrated teaching asset, sweep, tour chapter or clinical case follows this order of preference:

1. **Tier 1 · Unmodified canonical atlas asset (default).** Load and reuse the canonical native mesh as-is, with at most a scene-level rigid or affine placement transform. Do not bake a separate mesh copy when the teaching goal does not require a geometric difference.
2. **Tier 2 · Explicit parametric adaptation (pose or physiological state only).** Permitted only when the learner task specifically requires a posture or physiological difference from the canonical base (for example, arm abduction to clear an axillary ultrasound window, supine breast flattening, or gestational trimester progression). Express the adaptation parametrically from the canonical base — via lightweight runtime transforms, analytic formulas or rig weights, or a documented derived variant when runtime posing is impractical.
3. **Tier 3 · Bespoke case or pathology geometry (explicit exception).** Permitted only when the learner task depends on subject-specific or pathological anatomy that cannot be expressed from the universal base (for example, a focal lesion, aneurysm sac or case-specific CT organ segmentation). Record the closest canonical asset and the exact teaching gap at [asset admission](../WORKFLOW.md#asset-admission).

## Prohibited pattern: historical byte-reconstruction shims

Do **not** ship lossless binary diffs, vertex/index delta patches or runtime reconstruction formats (such as the discarded `EXT1` pilot) solely to reproduce superseded per-sweep baked `.mesh` SHA-256 hashes. Under the [beta retention policy](../WORKFLOW.md#retention), migrate active readers (`catalog.json`, `visit.json`, Workbench reviews and Gallery admission) directly to the shared canonical asset, verify teaching fitness by geometry, contact, section and visual tolerances, and physically retire the superseded baked LFS exports in the same slice. Git history and verified release seals provide rollback.

## Transition rule for existing CT-fitted exteriors

Existing CT-derived sweeps whose saved probe tracks sit on a patient's CT habitus (`s1233`, `s1127`) may consolidate first to one shared torso per CT subject (zero runtime transforms, zero pose reauthoring) under [RGC-007](../../records/work-items/items/RGC-007-canonical-body-exteriors-and-posture-transforms.md). New sweeps and future reauthored acquisitions should target Tier 1 unmodified canonical atlas exteriors directly unless a CT-specific exterior fit is itself required for the teaching goal.
