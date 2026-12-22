# Diaphragm · gross static source study

One reviewed study with two explicitly different export roles:
- `diaphragm_z_native_static.glb`: isolated primary study.
- `diaphragm_z_context_static.glb`: auxiliary partial same-source skeletal context, not a second accepted candidate.

Reviewer-inspected acceptance is limited to **gross static shape and regional localization**. The earlier schematic diaphragm and its animation remain unchanged and need revision. This is not a finished detailed anatomy model, breathing animation, clinical validation or browser-runtime pass.

## Important limits
Smooth source surfaces do not differentiate central tendon or muscle fibres. Unnamed openings and unexplained narrow projections remain; four source boundary edges are retained. Partial ribs/sternum/spine context omits cartilage and much of the thorax. Free rib ends do not prove attachments. Native Z-Anatomy coordinates are not registered to other atlas or patient data.

## Evidence and source boundary

For local verification, [restore](../../../../transport/README.md#on-demand-gallery-revisions) `gallery-replay-and-wave5a-04`, then run `uv run --with pillow python models/diaphragm/recipes/verify_payload.py`.
See `reviews/diaphragm/2026-10-24-z-static-study/record.json` and `LIMITS.md` (repository-relative). The front and context PNGs come from the source-preserving Blender scene. The [historical inspection](https://github.com/qianyizhang/med-assets/pull/31/artifacts/1) includes six additional images. The comparison uses different framing. The source mesh, defects and limits remain unchanged.

The original package decision file preserves its historical awaiting-package-review wording; the additive current record documents subsequent package approval without broadening acceptance. Recorded export-repeatability/geometry-roundtrip evidence is retained, but this bounded package does not contain a portable complete source-to-export recipe or editable scene. No fresh full reconstruction or deterministic pixel replay is claimed.

The commit-pinned Z-Anatomy archive/member remains external with exact hashes. No full archive is included or automatically downloaded. CC BY-SA 4.0 applies to these derivatives and renders; retain the accompanying attribution and historical BP3D credits.
