---
description: Orchestrator execution handoff for Wave 2 Batch 2 (heavy ultrasound geometry consolidations for HRA shells, s1233 liver/ribs, s1127 trachea, pregnancy Worked placement audit, and final consolidated Object Library backup flush).
scope: multi-agent orchestration handoff — Batch 2
status: stable
last_update: 2026-12-04
document_class: coordination
---

# Orchestrator handoff · Wave 2 Batch 2 (Heavy rebuild, reconciliation & backup flush)

The execution plan below is historical. See the [Batch 2 results](asset-reconciliation-wave-2.md#batch-2-local-execution) and the [pending archive approval](asset-reconciliation-wave-2.md#slice-2d--consolidated-recovery-preparation) for the current state.

Own local execution of **Batch 2 (Slices 2A–2D)** on branch **`codex/assetkit-v2-finish`** after [Batch 1](asset-reconciliation-wave-2-batch-1-handoff.md) has completed and passed independent `Go`. Delegate rebuilds and migrations to **`sol-high`** and strictly read-only independent verification to **`astra-high`**. Read [asset-reconciliation-wave-2.md](asset-reconciliation-wave-2.md) for the settled Q1–Q8 decisions and [RGC-007](../work-items/items/RGC-007-canonical-body-exteriors-and-posture-transforms.md) for the proven ultrasound qualification pattern.

## Prerequisites before starting Slice 2A

1. Start from the reviewed tip of `codex/assetkit-v2-finish` containing Batch 1 closeout `9f9b9666`. Check `git status --short --branch` and read the [retained-reader decisions and measured LFS delta](asset-reconciliation-wave-2.md#batch-1-local-closeout). The whole-wave rollback baseline is `c23d9e03`.
2. Verify the 20 Batch 1 member paths and 18 local blobs before adding Batch 2 entries:
   ```sh
   uv run python transport/tools/stage_backup.py verify --blobs
   ```
   At Batch 1 closeout the ledger SHA-256 was `87f01350689079a8f7e46eaa4a29f2b3fe5a1eb6ab846c563deeda5b98521d75`.
3. Confirm required local rebuild inputs are hydrated/available before starting each slice:
   - **Slice 2A:** Pinned HRA breast/skin inputs (`models/breasts_hra/`, `3d-vh-f-skin.glb`, Discovery `breast.zip` & `breast-subareolar.zip`) and `models/breast_ultrasound/requirements.txt`. The local RGC-007 skin copy is `.artifacts/rgc-007/slice2/3d-vh-f-skin.glb`. Check it against the [breast reference](../../models/breast_ultrasound/reference.json) and both Discovery ZIPs against the [pack receipt](../../experiments/ultrasound-sweep/gallery-discovery/receipt.json).
   - **Slice 2B:** Pinned `s1233` and `s1127` CT volumes/segmentations (same verified local paths used in RGC-007) and pinned Blender commit `fab76e95306d` (if decimation uses Blender).
   - **Slice 2C:** Hydrated pregnancy standalone and Worked `.mesh` exports + Worked replay bundle.
   - If any pinned external input is unavailable for a slice, defer that sub-slice explicitly rather than substituting unverified inputs.

## Non-negotiable engineering rules (carried forward from ADR 0003 & RGC-007)

- **Zero byte-reconstruction shims** (`EXT1`-style diffs are prohibited).
- **Zero new runtime JS** across all of Batch 2:
  - Slice 2A reuses the existing `breast-supine-r01` runtime pose in [packages/ultrasound-runtime/anatomy-poses.json](../../packages/ultrasound-runtime/anatomy-poses.json).
  - Slice 2B uses native `s1233` / `s1127` coordinates (zero runtime deformation).
  - Slice 2C uses the existing 4×4 `part.meshToVoxel` only for validated rigid placements with physical dimensions preserved in [packages/ultrasound-runtime/worked_slicer/slicer-registered.js](../../packages/ultrasound-runtime/worked_slicer/slicer-registered.js).
- **Stage every retired LFS file before `git rm`:** Use the [staging command](../../transport/README.md#stage-retired-git-lfs-payloads-for-a-later-collection) with the slice batch ID, reason, public rights evidence and exact path list. Run `verify --blobs` before removing the staged paths.
- **Preserve saved acquisitions & media:** Keep all saved `sweep.js` poses and pre-rendered `.webp` B-mode/section frames bit-identical, and enforce the `<= 1.0 MiB` empty-cache cold-load growth limit per sweep.

---

## Ordered slices

### Slice 2A · HRA breast remaining 3 shells (`mammary-lobes`, `breast-fat`, `lactiferous-ducts`) *(estimate about 4.5 MiB if all three qualify)*

- **Context:** In RGC-007, `torso` and `areola` were consolidated onto shared native bases with runtime `breast-supine-r01`, while `nipple` stayed a Tier 3 geometry variant (open vs closed topology). The other three shells only failed survey substitution because their focused decimations had not protected survey cuts:
  - `breast-fat`: `r03` (`1.63 MiB`) + `r04` (`1.79 MiB`) — focused cut moved `0.90` and `1.93 mm` (`> 0.1 mm` limit). Note: `r03` is also the build input to `models/breast_worked_fat`.
  - `mammary-lobes`: `lobes-survey-r01` (`2.57 MiB`) + `lobes-focused-r01` (`2.57 MiB`) — focused missed frame 48 cut by `0.049 mm` (`0.149 mm` vs `0.100 mm` limit).
  - `lactiferous-ducts`: `ducts-survey-r01` (`212 KiB`) + `ducts-focused-r01` (`212 KiB`) — focused moved frame 12 section by `0.205 mm` and frozen outline by `4.37 px`.
- **Implementation:**
  1. For each of the 3 structures independently, build a shared native base export in [models/breast_ultrasound/](../../models/breast_ultrasound/) whose decimation protects **both** the focused contact/section cuts and the supine-posed survey cuts & frozen outlines simultaneously.
  2. Qualify each passing shared export for `breast-supine-r01` in `models/breast_ultrasound/asset.record.json` (`qualifiedPoses: {"breast-supine-r01": {}}`).
  3. Check each shell against the exact RGC-007 substitution thresholds ([RGC-007 table](../work-items/items/RGC-007-canonical-body-exteriors-and-posture-transforms.md#survey-shell-substitution-criteria-and-results)):
     - **`breast-fat`:** turning outlines `<= 1 px`, saved cuts `<= 0.1 mm` on both routes, AND rebuilding `models/breast_worked_fat` from the supine-posed shared base produces closed manifold right & left Worked fat shells within `0.5 mm` at saved stations. (If `breast-fat` cannot cleanly satisfy both without hurting `breast_worked_fat`, record the measurement and retain separate fat as an explicit exception.)
     - **`mammary-lobes`:** 24-view silhouettes `<= 1 px`, openings preserved, saved cuts at frames 12 & 48 `<= 0.100 mm`, display-only Worked orientation preserved (`breast-supplemental-screening`).
     - **`lactiferous-ducts`:** 44 closed envelopes with zero new self-intersections/collisions, section/landmark departure `<= 0.1 mm`, saved-view outlines `<= 1 px` and 24-frozen-view outlines `< 1 px`. Preserve the frame 12 duct beside the gland and the frame 48 orientation.
  4. Keep the existing exports for each shell that fails its gates and record the measured reason. For passing shells, migrate `breast-track.json`, `gallery-discovery/catalog.json`, Worked `visit.json`s (`breast-supplemental-screening`, `breast-limited`, `breast-retroareolar-cyst`), `library-admission.json`, `issued-source-rows.json`, `wave-5-metadata.json`, and Workbench `reviews.json` (with matched `.webp` comparison plates); re-seal `gallery-worked`.
  5. Stage superseded exports via `stage_backup.py add --batch wave2-b2-hra-shells` and `git rm` them in the same commit.
- **Exit gate:** Contact (`verify_breast_contact.py`), section/outline measurements, Gallery & Workbench matched views, negative pose controls, `npm --prefix packages/ultrasound-runtime test`, 6 repository gates, and `astra-high` `Go`.

---

### Slice 2B · `s1233` liver & ribs + `s1127` trachea consolidation *(estimate 2–3 MiB, subject to qualification)*

- **Targets:**
  1. **`s1233` liver (`r02` `211 KiB` + `right-renal-r01` `738 KiB` → 1 unified `s1233` liver):**
     - Build one shared native `s1233` liver mesh protecting both the standard abdominal sweeps (`liver`, `gallbladder`, `portal-vein`, `pancreas`, `ivc`) and the `kidney-right` window.
     - Collapse `liver` and `liver-kidney-right` into one shared `liver` part in `abdomen-survey` and `abdomen-limited-pancreas`.
  2. **`s1233` ribs (4 per-sweep crops `1.89 MiB` → 1 unified bilateral cage or 2 left/right cages):**
     - Consolidate `gallbladder-right-6-10` (224 KiB), `spleen-left-7-12` (850 KiB), `kidney-right-9-12` (421 KiB), and `kidney-left-9-12` (435 KiB) in [models/ribs_s1233/](../../models/ribs_s1233/).
     - Check whether `ribs` is `displayOnly: true` or sliced (`biliary-ribs` in `abdomen-biliary-stone` is `displayOnly: false` — keep closed manifold geometry and verify rib shadow/section contours stay within CT tolerances!).
     - Collapse per-sweep `ribs-<tour>` entries in `abdomen-survey` and `abdomen-limited-pancreas`.
  3. **`s1127` trachea (`thyroid` `51 KiB` + `carotid` `35 KiB` → 1 unified `s1127` trachea):**
     - Verify thyroid and carotid sweeps + Worked thyroid visits share one native `s1127` trachea mesh within existing section/outline limits.
- **Migration & retirement:**
  - Update track JSONs, `gallery-discovery/catalog.json`, affected Worked `visit.json`s & `build.py`/`reference.py` scripts, `library-admission.json`, `wave-5-metadata.json`, `asset.record.json`s, and Workbench `reviews.json` (with matched comparison `.webp`s).
  - Re-seal `gallery-worked` and verify cold-cache deltas (`<= 1 MiB` per sweep) and section/shadow checks (`abdomen-biliary-stone`, `abdomen-survey`, `thyroid-*`).
  - Stage all superseded `.mesh` files via `stage_backup.py add --batch wave2-b2-ct-organs` and `git rm`.
- **Exit gate:** Geometry/section/shadow verification, Gallery & Workbench matched views, `npm --prefix packages/ultrasound-runtime test`, 6 repository gates, and `astra-high` `Go`.

---

### Slice 2C · Pregnancy Worked placement audit

1. Compare all 12 early, first, mid and late pregnancy Worked visits with their stage base exports. For each part record the donor and variant pins, frame, units, topology, maximum vertex residual and fit. A general affine fit can identify a size change even when its residual is zero.
2. **Migration eligibility.** Require matching topology and a dimension-preserving rigid placement with positive determinant and correct winding. The existing Worked validator requires orthogonal axes of unit length, or the declared native-unit conversion (`1 / voxelMm`), and identity placement for native-grid bindings where required. Verify unit conversion from the declared frames. Validate each actual visit declaration before changing its reader. [Worked placement and binding checks](../../src/assetkit/ultrasound/schema.py)
3. **Retained variants.** Keep biometry scaling that changes physical dimensions (including uniform scaling), shear, reflection, changed anatomy/topology, and cases that fail geometry or teaching tolerances. Keep size-changing gestational and pathological anatomy under independently replayable AssetKit variants with source IDs and exact part/export pins. Record the measured reason for each retained variant in the audit and the relevant owner record. [Ultrasound ownership contract](../../docs/ultrasound/refinement-spec.md#wave-5-primary-acquisition)
4. For eligible parts, update the Worked declaration and its build/reference scripts together. Verify regenerated declarations, saved chapter contours, calipers, winding, biometry and browser playback for every changed visit. Include a negative control with size-changing scale that the migration rejects. Re-seal the Worked receipt and stage superseded bytes before retirement. Retire an empty package only after tracing all its readers.
5. Keep the detailed fit table in `.artifacts/wave-2/pregnancy-affine-audit.json` and record counts, measured bounds and durable variant references in the campaign. Zero eligible parts is a valid completion. Credit only measured net unique bytes. Run the ultrasound and repository gates and obtain independent `Go`.

---

### Slice 2D · Consolidated Object Library `plan-flush` & Wave 2 Closeout *(human-gated upload)*

- **Goal:** Upload **one consolidated Object Library collection** containing every retired LFS file staged across Batch 1 and Batch 2, verify independent anonymous readback and fresh restore, and clear the staging ledger.
- **Step-by-step protocol:**
  1. **Pre-flush integrity check:**
     ```sh
     uv run python transport/tools/stage_backup.py list
     uv run python transport/tools/stage_backup.py verify --blobs
     ```
     Reconcile every original path and source commit against the slice retirement lists, including all ten duplicate paths even though Slice 1.2 saved zero unique LFS bytes. Verify the size and hash of each required blob.
  2. **Generate consolidated dry-run plan (read-only, zero network):**
     ```sh
     uv run python transport/tools/stage_backup.py plan-flush --collection asset-reconciliation-wave-2
     ```
     Inspect `.artifacts/r2-backup-plans/asset-reconciliation-wave-2/plan.md` and `plan.json` (total members, 32 MiB chunk count, exact `planSha256`, rights evidence, and zero restricted/import paths).
  3. **Independent pre-upload audit:** Dispatch `astra-high` to verify `plan.md`, `planSha256`, every member's rights/public provenance, and zero leakage of restricted or `SHA256SUMS` paths. Obtain `astra-high` pre-upload `Go`.
  4. **STOP — Human approval gate:** Present `plan.md`, exact `planSha256`, chunk count, total MiB, and `astra-high`'s pre-upload `Go` to the user and **wait for explicit sign-off** before running `apply`.
  5. **Execute authorized upload (`apply`):**
     - Read `OBJECT_LIBRARY_UPLOAD_PASSWORD` from `.env.local` per [transport/README.md](../../transport/README.md#credentials-and-envlocal) (never echo/log secrets).
     - Run the exact hash-pinned staged-source `apply` command emitted in `plan.md`. It must reconstruct the approved plan from the ledger, historical source pins and staged blobs using the path proven in Slice 1.0.
     - Confirm anonymous readback of every uploaded chunk, fresh `restore_collection.py` restore into a temporary directory matching every original member path, size and SHA-256 (including shared-digest aliases), updated `transport/collection-archives.json` + `transport/collection-members/`, and cleared `transport/backup-stage.json` (versioned ledger with an empty `entries` array).
  6. **Final closeout verification & commit:**
     - Run all 6 repository gates + `npm --prefix packages/ultrasound-runtime test`.
     - Update [asset-reconciliation-wave-2.md](asset-reconciliation-wave-2.md) with final commit SHAs, total unique LFS bytes before (`1,157,635,446` B at `c23d9e03`) and after Wave 2, Gallery release manifest delta, and Object Library collection archive receipt.
     - Commit locally on `codex/assetkit-v2-finish` after `astra-high` final `Go`.
     - **STOP:** Do **not** run `git push`, commit re-sorting/rebase, Gallery Site R2 writes/deletions, or merge to `main` — hand the closeout packet to the lead for review and authorization.
