---
description: Replace per-sweep baked ultrasound body exteriors and posture-doubled breast shells with directly shared canonical meshes and lightweight runtime pose transforms under ADR 0003.
scope: ultrasound exterior consolidation and universal-atlas reuse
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

# RGC-007 · Shared canonical body exteriors and lightweight runtime posture transforms

**Campaign** · [Repository compaction and governance](../../campaigns/repository-compaction.md)
**Policy** · [ADR 0003 · Build and reuse a native universal atlas before bespoke case variants](../../../docs/adr/0003-universal-atlas-base-and-reuse.md)

## Intent

The inventory covers 28 standalone Discovery sweeps. The planned migrations cover 17 of those sweeps and 12 Worked visits. The 11 pregnancy sweeps provide context. Sharing candidates must preserve each acquisition’s reviewed anatomy and probe contact.

| Family | Current tracked exports | Size | Needs shape/pose difference? | RGC-007 target |
| --- | --- | ---: | --- | --- |
| **`s1233` abdomen** (10 tours + 7 Worked visits) | `10` unique `models/skin/exports/s1233-*-fit-r01/torso.mesh` | 25.04 MiB | **No** (same patient, same supine pose; `abdomen-survey` currently loads 8 separate torsos in one visit) | **1** unified `s1233` torso (`~2.5 MiB`, **saves ~22.5 MiB**, zero runtime code) |
| **`s1127` neck** (4 tours + 3 Worked visits) | `2` unique `models/skin/exports/s1127-*-fit-r01/torso.mesh` | 4.09 MiB | **No** (same patient, same neck, same BodyParts3D donor) | **1** unified `s1127` torso (`~2.0 MiB`, **saves ~2.1 MiB**, zero runtime code) |
| **HRA breast & axilla** (3 tours + 2 Worked visits) | `3` torsos (`7.72 MiB`) + `10` breast shells (`7.49 MiB` focused + `6.69 MiB` survey) | 21.90 MiB | **Partially** (`breast-subareolar` native; `breast` survey supine; `axilla` right arm abducted 36° to clear probe while contact patch stays native) | **1** shared HRA torso. Qualify the five focused breast shells individually for survey reuse (estimated saving with all five: ~11.8 MiB including torsos). |
| **Pregnancy** (11 tours) | `3` unique `torso.mesh` (`early`+`first`, `mid`, `late`) | 2.47 MiB | **Yes** (trimester progression is part of the lesson) | **Out of scope** — already shared across tours and compliant with ADR 0003 |

## Non-negotiable design rules (settled 2026-12-03)

1. **No byte-reconstruction shims (`EXT1` is discarded).** Do **not** build lossless binary diffs, anchor/offset `.raw` patches, or triangle-reindexing layers to mimic old Wave 5A `meshSha256` hashes. (The earlier `EXT1` pilot commits `72355c93` / `ff7ca09c` were discarded from the active tree and retained only as historical merge provenance via `9f177eec` because they cost `4.14 MiB` of patch files, worsened cold-cache downloads, and saved zero LFS bytes.)
2. **Migrate active readers and retire old baked files in the same slice (AssetKit v2-only).** Under [beta retention](../../../docs/WORKFLOW.md#retention), break superseded baked `meshSha256` hashes deliberately: update `catalog.json`, `library-admission.json`, `sites/anatomy-gallery/issued-source-rows.json`, `records/campaigns/ultrasound-refinement/wave-5-metadata.json`, v2 `asset.record.json` declarations (`schemaVersion: 2`, `assets: [...]`, package-relative paths — the v1 converter is retired), Workbench `reviews.json`, and Worked `visit.json` bindings (path-independent `(asset, revision, export)` refs only, no `record` path) directly to the shared canonical meshes, re-seal the Worked receipt, verify geometry/contact/section tolerances and visual comparisons, and **delete the superseded baked `.mesh` LFS files** in the same slice. Git history and the verified v2-only baseline (`df006f93` / `68780fee`) provide rollback.
3. **Every affected Worked torso is `displayOnly: true`.** In all 12 affected Worked visits (`abdomen-survey`, `abdomen-limited-pancreas`, `abdomen-biliary-stone`, `abdomen-renal-obstruction`, `aaa-negative`, `aaa-positive`, `aaa-indeterminate`, `thyroid-normal`, `thyroid-nodule`, `thyroid-limited`, `breast-supplemental-screening`, `breast-axillary-node`), `torso` (plus `survey-papilla` and `survey-lobes`) is never sliced by `worked_slicer`. Migrate those `displayOnly` parts in the same slice so superseded baked exports reach zero active readers immediately.
4. **Universal-atlas forward contract.** Slice 1 consolidates existing CT-fitted exteriors to 1 torso per CT patient (`s1233`, `s1127`) with zero pose reauthoring. Per [ADR 0003](../../../docs/adr/0003-universal-atlas-base-and-reuse.md), new sweeps and future reauthored acquisitions should reuse Tier 1 unmodified canonical atlas assets directly (with scene-level affine placement) unless a CT fit or posture difference is part of the teaching goal.

## Execution slices

Start from the reconciled AssetKit v2-only branch (`codex/assetkit-v2-finish`, baseline `df006f93` / `68780fee` or later). Start with Slice 2. Neither pinned CT volume is present in this checkout. Qualify, migrate, retire and commit each CT subject independently when its full inputs are available. Apply the verification gates to each delivery. Leave `src/assetkit/sweep_loads.py` (`standalone-load-budgets.json`, pregnancy-only) untouched and passing.

### Slice 1 · Unified `s1233` (10→1) and `s1127` (2→1) subject torsos (`~24.6 MiB` LFS saved, zero runtime JS)

1. **Build one canonical `s1233` torso and one canonical `s1127` torso** in `models/skin/`:
   - Fit the BodyParts3D `FJ2810` donor across **all** `s1233` abdominal/flank/aortic probe windows simultaneously (10 tours) and decimate once while protecting all 10 contact windows (same approach for `s1127`: thyroid + carotid windows together).
   - Check the full pinned recipe inputs for the subject being migrated, including `ct.nii.gz`, required segmentations and donor inputs; if missing and a clean rebuild cannot run from pinned inputs, defer that subject and record the missing input.
   - Verify contact ray residuals across **every** saved frame of all 10 `s1233` tours and all 4 `s1127` tours within existing `CONTACT_TOLERANCE_MM` limits, keeping all existing `sweep.js` poses and pre-rendered `.webp` B-mode/section frames unchanged.
2. **Migrate each subject’s active readers in its own slice.** The totals below cover both subjects:
   - Update `experiments/ultrasound-sweep/gallery-discovery/catalog.json` (`sceneAssets` and `meshSha256`) for all 10 `s1233` tours and all 4 `s1127` tours.
   - Update all 10 affected Worked `visit.json` files (`abdomen-survey` collapses its 8 duplicate `torso-*` entries to the single shared `s1233` torso; likewise `abdomen-limited-pancreas`, `abdomen-biliary-stone`, `abdomen-renal-obstruction`, `aaa-*`, `thyroid-*`) and re-seal the Worked receipt.
   - Migrate Workbench `reviews.json` witnesses, `sites/anatomy-gallery/library-admission.json`, `sites/anatomy-gallery/issued-source-rows.json`, `records/campaigns/ultrasound-refinement/wave-5-metadata.json`, and v2 `models/skin/asset.record.json` to the unified exports.
3. **Retire each subject’s superseded exports (12 total across the two subjects): `models/skin/exports/s1233-*-fit-r01/torso.mesh` and `s1127-*-fit-r01/torso.mesh` exports** (and superseded per-sweep recipes no longer needed for active rebuilds), running `uv run python tools/verify.py retained PATH [PATH ...]` on the exact retirement paths before removal. Inspect the reported reasons and verify the migrated readers through their normal entry points.

### Slice 2 · Direct native HRA sharing for breast & axilla (`~11.8 MiB` LFS saved, lightweight runtime pose)

1. **Share one canonical HRA torso and qualify the five focused shells for direct reuse** across `breast`, `breast-subareolar`, and `axilla`:
   - Canonical base exports: the native HRA female skin torso and the five focused breast export candidates (`breast_fat`, `areola`, `nipple`, `mammary_lobes`, `lactiferous_ducts`).
   - For each shell, compare the posed candidate with the existing survey contour, probe contact and named sections. Record the tested views, pressure states, thresholds, results and applicability for that shell. Retain a separate survey export only for a documented teaching or contact failure under ADR 0003. Optimize a shared mesh only when straightforward and verified in both sweeps. The focused papilla includes an authored closure.
   - Ensure the single canonical native HRA torso preserves adequate triangle fidelity at **both** the breast (survey + focused) and right-axilla `(110, 350)` contact windows so one mesh passes all three routes' physical-aperture contact checks cleanly.
   - `breast-subareolar`: loads the canonical native torso and five focused shells in their reviewed posture (Tier 1).
   - `breast` survey: loads the shared torso and each qualified shared shell and applies the 3-line closed-form supine profile from [breast_layers.py](../../../experiments/ultrasound-sweep/breast_layers.py#L105-L119) at load time in `packages/ultrasound-runtime/` (`0 bytes` of patch files; keeps existing survey poses and `.webp` media). A retained survey-specific export already carries its survey posture and must load without a second transform.
   - Pose reference: [axilla_anatomy.py](../../../experiments/ultrasound-sweep/axilla_anatomy.py) applies a rotation vector with degree components `[8, -36, 0]` scaled by each vertex’s weight. The weights distinguish arm from trunk using mesh connectivity and taper to zero near contact. Compare any simplified rule against this posture and the saved probe aperture.
   - `axilla`: loads the **exact same canonical native torso** and applies the 36° right-arm abduction around `[137, -55, 359]` at load time while keeping the native axillary probe-contact patch fixed:
     1. Try a **pure analytic shoulder-hinge rule in JS** first (`0` sidecar bytes).
     2. Only if visual review shows armpit-crease pinching where the arm hangs close to the trunk, allow a **tiny rig-weight-only sidecar** (`uint8` weight per vertex, `~15–25 KB` gzipped — strictly a skeletal blend weight on the shared native mesh, **never** per-vertex displacement residuals or triangle index streams).
2. **Migrate all active readers and update dependent recipes:**
   - Update `catalog.json`, v2 `models/breast_ultrasound/asset.record.json`, v2 `models/axilla_ultrasound/asset.record.json`, `sites/anatomy-gallery/library-admission.json`, `sites/anatomy-gallery/issued-source-rows.json`, `records/campaigns/ultrasound-refinement/wave-5-metadata.json`, and Workbench `reviews.json` directly to the shared canonical meshes + explicit runtime pose declaration (no byte-reconstruction checks; verify the **loaded canonical mesh** SHA-256 before posing, then verify geometry/contact/section tolerances on the posed mesh).
   - Migrate `lessons/ultrasound-anatomy/visits/breast-supplemental-screening/visit.json` (`torso-survey`, `survey-papilla`, `survey-lobes` are `displayOnly: true`) and `lessons/ultrasound-anatomy/visits/breast-axillary-node/visit.json` (`torso` is `displayOnly: true`) to load the shared canonical meshes with the same lightweight runtime pose, and re-seal the Worked receipt.
   - Update [models/breast_worked_fat/asset.record.json](../../../models/breast_worked_fat/asset.record.json) and its compiler after fat qualifies, to derive `right-survey-fat` / `left-survey-fat` from the shared native `breast_fat` + the 3-line supine formula instead of the retired survey fat export (`anatomy:authored:breast-ultrasound@r03:breast-fat`, package path `exports/r03/breast-fat.mesh`). Both survey fat parts are sectioned in the Worked visit (`displayOnly: false`), so verify their cuts after rebuilding.
3. **Retire only superseded exports (up to seven)** (`torso-survey-r01`, `axilla/torso-r01`, and the 5 survey breast shells `r03:breast-fat`, `areola-survey-r01`, `nipple-survey-r01`, `lobes-survey-r01`, `ducts-survey-r01`) and retire recipes only when all their outputs and active rebuild dependencies are superseded. Verify zero remaining readers for each retirement path.

## Acceptance

- [ ] **Slice 1 (`s1233` + `s1127`):** `10→1` `s1233` torso and `2→1` `s1127` torso qualified and retired independently (assess the combined `>= 22 MiB` savings gate after both land), zero runtime deformation code, all 14 standalone tours + 10 Worked visits migrated and passing contact/visual/playback checks, and superseded baked `torso.mesh` files deleted.
- [ ] **Slice 2 (HRA breast & axilla):** `3→1` native HRA torso and five shell decisions recorded, with an ADR 0003 teaching/contact finding for each retained duplicate. Target `10→5` shells and `>= 10 MiB` net LFS reduction with full sharing. Report the actual saving and explained shortfall for qualified exceptions. Require **zero** binary vertex/index diff files, runtime supine (`breast`) and arm-abduction (`axilla`) poses verified on contact aperture (`verify_breast_contact.py`), section-cut tolerance (geometry/tolerance check, not legacy float32 byte identity), frame timing (`<= 16 ms` p95), visual comparison in Gallery & Workbench, and every superseded baked export deleted.
- [ ] **Negative / failure checks:** Missing or hash-mismatched canonical mesh or invalid pose parameters fail explicitly in runtime tests (`npm --prefix packages/ultrasound-runtime test`) and browser checks.
- [ ] **Repository gates pass on each slice:**
  - `uv run python tools/verify.py offline`
  - `uv run python tools/verify.py payload-integrity`
  - `uv run pytest src/assetkit/tests -q`
  - `uv run assetkit validate`
  - `uv run assetkit review check`
  - `uv run pre-commit run --all-files`
- [ ] **Delivery accounting:** Report exact unique LFS bytes before/after, complete Gallery release payload bytes before/after, per-sweep cold-cache delta (sum uncompressed response-body bytes fetched for the same route, actions and cache-empty start; count each fetched resource including runtime and sidecars). A sweep consolidating onto canonical meshes may grow by at most 1,048,576 bytes (1.0 MiB); report compressed transfer and warm-cache reuse separately when measured. Record the tested commit SHA and rollback anchor (`df006f93` / `68780fee`).
