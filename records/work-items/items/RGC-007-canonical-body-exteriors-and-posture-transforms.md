---
description: Unify posture-baked ultrasound torso/skin exteriors onto shared canonical body exterior meshes driven by runtime transforms or deformation fields.
scope: ultrasound exterior generalization and inventory compaction
status: stable
last_update: 2026-12-02
document_class: work_record
work_id: RGC-007
work_status: ready
work_kind: build
added: 2026-12-02
tags: repository, gallery, evidence
depends_on: RGC-005
---

# RGC-007 · Shared canonical body exteriors and runtime posture transforms

**Campaign** · [Repository compaction and governance](../../campaigns/repository-compaction.md) *(deferred outside `refactor/repository-compaction` to its own follow-up branch/campaign)*

## Intent

Across the Wave 5 ultrasound inventory (`115` model packages / `845` `.mesh` and `.glb` exports), most binary and Workbench-review repetition concentrates in posture- and aperture-baked body exteriors rather than small organ meshes:

- **`19` `torso.mesh` exports (`40.15 MiB`)** across `axilla_ultrasound`, `breast_ultrasound`, `pregnancy_*_ultrasound`, and related sweeps (`18` unique hashes).
- **`14` `models/skin/` exports (`37.12 MiB`)** storing per-region or per-sweep exterior slices/crops.
- **`models/breast_ultrasound/` (`15` exports, `19.87 MiB`)**, where supine breast flattening was baked directly into `breast` survey vertices while `breast-subareolar` kept atlas-native placement—doubling `torso` (`~150k` faces each), `breast-fat`, `areola`, `nipple`, `mammary-lobes`, and `lactiferous-ducts`.

Unify body exteriors onto a small set of canonical exterior meshes driven by explicit runtime rigid transforms and/or parameterized posture/compression deformation fields so new sweeps and clinical cases stop cloning multi-megabyte exteriors.

## Scope

1. **Architecture & contract design (Wave 6 / post-Wave-5 landing):**
   - Define a compact exterior-binding contract for standalone sweeps and `worked_slicer` visits referencing a canonical body exterior export plus an explicit coordinate transform, optional crop/visibility mask, and optional deterministic posture/compression deformation (preserving probe-contact ray intersection and 3D locator rendering).
   - Keep small case-specific organ, lesion, and gestational-age meshes **out of scope** (they are `0.3–1.0 MiB` per family and clinically distinct; exact byte-identical `.mesh` duplicates belong in [RGC-005](RGC-005-unchain-and-prune-superseded-lfs-glbs.md)).
2. **Pilot unification (`breast_ultrasound` + `axilla_ultrasound`):**
   - Re-express `breast` (supine), `breast-subareolar` (native), and `axilla` on one canonical HRA female skin exterior (and shared supine/native deformation or unified posture), collapsing the doubled `torso` and posture-baked duplicates in [models/breast_ultrasound/asset.record.json](../../../models/breast_ultrasound/asset.record.json) and [models/axilla_ultrasound/asset.record.json](../../../models/axilla_ultrasound/asset.record.json).
   - Re-verify all saved probe contacts, B-mode section cuts, and Workbench review witnesses within tolerance before retiring superseded baked exterior exports.
3. **Generalized rollout across remaining exterior-cloning sweeps:**
   - Migrate `models/skin/` and remaining repeated `torso.mesh` consumers (e.g., `pregnancy_*` maternal exteriors and adult abdomen/thyroid/cardiac torso copies) onto the shared exterior + transform/deformation contract in bounded, independently verified family batches.
   - Archive retired baked exteriors under the [retention policy](../../../docs/WORKFLOW.md#retention) and verify Gallery/Workbench playback and rollback.

## Acceptance

**Pilot baseline at `23805077`.** The axilla, focused breast and survey breast
torso exports occupy 7.7 MiB in three unique LFS objects. All have 149,800
faces, but their triangle index streams differ and the axilla mesh has two
fewer vertices. Establish surface correspondence and replay the 49 saved
contacts per sweep before choosing a shared mesh. Keeping one mesh near its
current size would save about 5.1 MiB before adding crop or deformation
data. Measure that net result separately from changes to the breast shells.

- [ ] A documented, test-covered runtime contract binds a canonical exterior export with transform/deformation parameters and passes probe-contact, section-cut, and idle frame-timing gates (`<= 16 ms` p95).
- [ ] Pilot (`breast`, `breast-subareolar`, `axilla`) eliminates duplicate `torso` exports and posture-doubled breast shells while passing independent cut, contact, and browser checks.
- [ ] Remaining migrated sweep families reduce tracked `torso.mesh` / `models/skin/` exterior exports by `>= 50%` (targeting `-35–50 MiB` LFS) without breaking canonical Gallery or Workbench routes.
- [ ] `uv run python tools/verify.py offline`, `uv run python tools/verify.py payload-integrity`, and `uv run pytest src/assetkit/tests -q` pass.
