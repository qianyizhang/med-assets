---
description: Unify posture-baked ultrasound torso/skin exteriors onto shared canonical body exterior meshes driven by runtime transforms or deformation fields.
scope: ultrasound exterior generalization and inventory compaction
status: stable
last_update: 2026-12-03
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

- [x] A documented, test-covered runtime contract binds a canonical exterior export with transform/deformation parameters and passes probe-contact, section-cut, and idle frame-timing gates (`<= 16 ms` p95).
- [ ] Pilot (`breast`, `breast-subareolar`, `axilla`) eliminates duplicate `torso` exports and posture-doubled breast shells while passing independent cut, contact, and browser checks.
- [ ] Remaining migrated sweep families reduce tracked `torso.mesh` / `models/skin/` exterior exports by `>= 50%` (targeting `-35–50 MiB` LFS) without breaking canonical Gallery or Workbench routes.
- [x] `uv run python tools/verify.py offline`, `uv run python tools/verify.py payload-integrity`, and `uv run pytest src/assetkit/tests -q` pass.

## Local pilot

The opt-in [Gallery pilot](../../../models/breast_ultrasound/recipes/exterior-bindings/README.md) runs the three standalone sweeps on one native torso and the two breast routes on five native shell exports. The baseline is `b72146ae`. The tested Gallery manifest is `d3032ed5f190f59dcd21e537fad6166c047f938795bcd027abd6c5eeaa014c37`. The local branch is `codex/rgc-007-exteriors`. Keep the baked exports available for exact download, reviews, compilation and historical Worked readers. Physical inventory reduction and the remaining sweep families are open.

### Correspondence and geometry

The three baseline apertures passed before selection. The focused breast torso has the atlas-native pose and the needed extent. After applying the survey fascia profile, 32,485 survey torso vertices lie within 0.00015 mm of a focused vertex. The axilla shares 44,653 vertices within that distance before articulation. Its distinct crop, arm pose and two-vertex count difference preclude passing the survey index stream through unchanged. With the sampled shoulder rotation, p95 nearest-anchor distances are 2.37 mm for the survey and 2.96 mm for axilla. These distances guide correspondence. The [field](../../../packages/ultrasound-runtime/README.md#canonical-exterior-binding) also restores the full displacement and each route's own triangle connectivity.

- All seven decoded mesh hashes match the original exports. All 49 poses per route passed the independent physical-aperture replay. Maximum residuals were 0.184 mm for survey, 0.379 mm for focused at both 0 and +3 mm, and 0.111 mm for axilla.
- Independent plane intersection across every declared part produced identical crossing coordinates on all 147 planes. Survey had 349,604 edge crossings, focused had 500,620 and axilla had 152,908. The scan and section image routes retained their original bytes.
- The Gallery canvas matched baseline pixels in nine comparisons. Each sweep used frame 12 oblique at 100% skin, frame 48 at 65% skin, and a frame 48 sagittal skin-hidden control. Frame 48 used axial for breast and coronal for axilla. Workbench opened all 13 affected torso and shell uses and served their exact saved witness images.
- Gallery and Workbench played the scans and overlays, used the canonical source and field requests and recovered the scan view with a missing field. The worst warmed p95 was 2.1 ms on both surfaces for scan update plus the locator's CPU render callback. Each surface measured 196 frame changes per sweep on local Chrome for Testing at 1280 × 800. Decode happens at scene load. The timing excludes initial loading, GPU completion and display refresh intervals.

### Byte accounting

The geometry columns count distinct source and field bytes across the three pilot sweeps. They include the reindexing, crop and per-vertex displacement data.

| Geometry | Baked exports | Canonical plus fields | Net saved |
| --- | ---: | ---: | ---: |
| Torso | 8,098,020 B | 5,084,841 B | 3,013,179 B |
| Five breast shells | 14,865,872 B | 9,807,897 B | 5,057,975 B |

The binding declarations and extra runtime code cost another 7,146 bytes across both groups, giving **8,064,008 bytes (7.69 MiB)** net distinct playback savings. With an empty browser cache, the survey needs 3.88 MiB more geometry and axilla needs 1.06 MiB more because each loads the native reference and its own fields. The focused route uses its existing downloads.

The complete local release grew from 1,461,823,919 to 1,466,177,258 bytes including its manifest and packs. The pilot keeps the old route bytes available, so its physical release costs **4.15 MiB more**, and tracked LFS savings are zero. Generated fields stay in local build outputs.

### Traceability and rollback

[Breast](../../../models/breast_ultrasound/asset.record.json) and [axilla](../../../models/axilla_ultrasound/asset.record.json) remain v1. The compiler resolves the discovery catalog's exact export references through the registry. On the baseline, the HRA breast declaration and attribution and the lymph-node declaration, attribution and selection evidence resolved at their cited paths and SHA-256. The pilot preserves those bytes and their reviewed source identities.

The retained-path check found a Gallery Library reader and a sweep reader for each of the seven baked targets. Breast Worked visits also reference exact exports. All seven targets have verified local LFS backing. The verified rollback is the ordinary candidate from `b72146ae`, manifest `7fce3641dfef26d953d8b9ca285186bb13b910e053b922d26b3b5ccaf008ab09`. Both packed releases passed full local verification. Select the baseline seal to restore original playback. Retirement requires an independent source for the fields, continued exact download and review resolution, and the repository's archive and restore checks. This pilot was local.

### Local gates

Offline verification passed with 303 Python tests and seven Gallery Node suites. Payload integrity verified 2,680 local LFS files and both embedded texture checks. All 202 AssetKit tests and all 17 ultrasound runtime tests passed. Checkpoint projection reproduced every baseline player route and rejected a missing or altered pilot field. The isolated Workbench build passed its review and playback gates.
