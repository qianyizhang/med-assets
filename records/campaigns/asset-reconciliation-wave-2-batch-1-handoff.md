---
description: Orchestrator execution handoff for Wave 2 Batch 1 (low-risk cleanup, backup-stage CLI, exact duplicate reconciliation, straggler retirement, and two-lane lean GLB unpinning).
scope: multi-agent orchestration handoff — Batch 1
status: stable
last_update: 2026-12-03
document_class: coordination
---

# Orchestrator handoff · Wave 2 Batch 1 (Low-risk cleanup & backup staging)

Own local execution of **Batch 1 (Slices 1.0–1.4)** on branch **`codex/assetkit-v2-finish`** with execution and rollback baseline **`c23d9e03`**. Delegate implementation to **`sol-high`** and strictly read-only independent verification to **`astra-high`**. Read [asset-reconciliation-wave-2.md](asset-reconciliation-wave-2.md) for the settled Q1–Q8 decisions and baseline accounting.

> [!IMPORTANT]
> **Batch 1 permits local fixture apply tests only.** Production upload waits for approval in Slice 2D. Every retired LFS file must be staged locally with the Slice 1.0 backup-stage CLI (`transport/backup-stage.json` + `.local/recovery/backup-stage/blobs/<sha256>`) and held for the single consolidated Object Library flush at the end of [Batch 2](asset-reconciliation-wave-2-batch-2-handoff.md).

## Role contract & boundaries

| Role | Owns | Boundaries |
| --- | --- | --- |
| **Orchestrator** | Branch hygiene (`codex/assetkit-v2-finish`), slice dispatch, staging accounting, campaign doc updates, and one scoped commit per slice after `astra-high` returns `Go`. | Never pushes, uploads to Object Library or Gallery Site R2, rewrites history, or merges to `main`. Commits will be re-sorted later by the lead. |
| **`sol-high`** *(builder / fixer)* | Implements one bounded slice at a time, runs all slice and repository gates, stages retiring LFS payloads before `git rm`, and fixes `astra-high` findings (max 2 review–fix cycles). | Uses disposable Git commits and a fake Object Library only in the Slice 1.0 test repository. The orchestrator owns campaign commits. |
| **`astra-high`** *(independent judge)* | Strictly read-only review of the live working tree, `git diff`, `tools/verify.py retained`, test outputs, negative controls, staged blob integrity, and rights checks. | Never edits files. Emits **`Go`**, **`Conditional`**, or **`No-Go`** with exact evidence. |

## First dispatch & resume

1. Confirm checkout state on `codex/assetkit-v2-finish`:
   ```sh
   git status --short --branch
   git log -5 --oneline
   ```
   Confirm `git merge-base --is-ancestor c23d9e03 HEAD` succeeds. Review intervening changes for effects on the selected slice. Preserve the landed replay repairs.
2. Follow [docs/WORKFLOW.md](../../docs/WORKFLOW.md) and [transport/README.md](../../transport/README.md) for gates, retention, and formatting (`uv run python tools/format_governance.py --write` after editing `library-admission.json`, `current-assessments.json`, or `delivery-index.json`).
3. Dispatch **1.0 → 1.2 → 1.3 → 1.4**. Slice 1.1 is complete. The first asset retirement waits for a committed Slice 1.0 and independent `Go`.

---

## Ordered slices

### Slice 1.0 · Backup-stage CLI

- **Goal:** Give Batch 1 and Batch 2 a single, safe, repeatable interface to stage retiring LFS files for deferred Object Library upload and delete them from Git LFS immediately.
- **Deliverables:**
  1. Implement `transport/tools/stage_backup.py` as the staging entry point and share the existing [archive planner and apply implementation](../../transport/tools/archive_collection.py).
     - `add --batch <id> --reason <text> --rights-evidence <path:...|note:...> [--paths-file <file> | --path <p> ...]`:
       - Verifies each path exists, is hydrated (not an unhydrated pointer), matches Git `HEAD`/index bytes, and is **not** in `sources/imports/SHA256SUMS` or documented restricted/local-only media.
       - Copies (using APFS clone where supported, falling back to exclusive copy) exact bytes into ignored `.local/recovery/backup-stage/blobs/<sha256>` and verifies SHA-256 + byte length after write.
       - Appends/updates a deterministic sorted entry in tracked `transport/backup-stage.json` (versioned object with `schemaVersion: 1` and a sorted `entries` array): `path`, `sha256`, `bytes`, `sourceCommit`, `batch`, `reason`, `rights`, `inDeliveryIndex` (bool from `delivery-index.json`).
       - Refuses conflicting duplicate paths or digest mismatches.
     - `list`: prints summary counts, unique staged bytes, breakdown by batch, and `inDeliveryIndex` vs non-Gallery-R2 totals.
     - `verify`: checks `transport/backup-stage.json` schema, uniqueness, rights/restriction rules, and (when `--blobs` is passed or locally present) re-hashes every blob in `.local/recovery/backup-stage/blobs/`.
     - `plan-flush --collection <name>` emits the normal `plan.json` and `plan.md` under `.artifacts/r2-backup-plans/<collection>/`. Bind the staged source mode, exact ledger contents, closeout HEAD, original paths, source-commit identities and per-member rights to the approved plan hash. Reconstruct the same plan at apply time from historical Git pointers and verified staged blobs. Keep the existing HEAD/index checks for ordinary collection plans.
     - Pack and restore every original member name, including aliases sharing a staged blob. Reject ledger, rights, source identity or blob drift before network access. Clear the approved entries only after complete anonymous readback, fresh restore and durable catalog/member-manifest update. A failed or interrupted apply must preserve the ledger and allow a verified retry.
  2. Wire lightweight checks into [tools/verify.py](../../tools/verify.py):
     - `offline`: validates `transport/backup-stage.json` schema, uniqueness, and restriction/import-ledger rejection (passes in clean CI without `.local/`).
     - `payload-integrity`: additionally verifies every staged blob in `.local/recovery/backup-stage/blobs/` exists and matches its pinned `sha256` & `bytes` when `transport/backup-stage.json` is non-empty.
  3. Document the staging workflow in [transport/README.md](../../transport/README.md).
  4. **Exercise the production path before retirement.** In a disposable Git/LFS repository, stage and commit the removal of files in two successive slices with different source commits. Include two different paths with the same digest. At closeout HEAD verify that the original paths are absent from both the index and working tree. Run the real `plan-flush`, the emitted hash-pinned `apply`, catalog/member-manifest update, and fresh restore. Fake only the remote Object Library. Compare the restored path set, sizes and hashes with the original fixture. Check that a shared blob restores to both names and the versioned ledger ends with an empty `entries` array.
  5. Cover copy fallback, conflicting entries, protected imports, private/restricted bytes, missing/corrupt blobs and drift after approval. Exercise interrupted readback and retry against the same approved plan. Verify offline validation in a clean checkout with a nonempty ledger and no local blobs, and payload-integrity failure for missing staged bytes.
- **Exit gate:** The end-to-end test, negative controls, six repository gates and independent `Go` must all pass before the first asset retirement.

---

### Slice 1.1 · Completed replay repairs

`c23d9e03` repaired the renal slicer query and HRA Worked replay scripts, updated the replay instructions and captions, and pinned the verified controls. Preserve the [Worked replay procedure](../../experiments/ultrasound-sweep/gallery-worked/README.md) and [regression coverage](../../tests/test_worked_portable.py). This slice needs no new dispatch or commit.

---

### Slice 1.2 · Reconcile all 8 exact SHA-256 duplicate `.mesh` groups *(10 fewer paths, 0 B unique LFS savings)*

- **Goal:** Drive `uv run assetkit inventory --dupes` exact hash duplicates from **8 groups → 0** with identical geometry. The 1.37 MiB counts redundant export paths. One canonical copy keeps each of the eight LFS OIDs reachable.
- **Target groups (verify every reader with `uv run python tools/verify.py retained PATH` before removal):**
  1. `pregnancy-early@r02:torso` == `pregnancy-first@r03:torso` (`39f34ff00f`, 843.8 KiB) → choose one canonical owner (recommend `anatomy:authored:pregnancy-early@r02:torso` or `pregnancy-first@r03:torso` — check which has fewer consumer edits), repoint standalone tracks, `catalog.json`, Worked `visit.json`s, `wave-5-metadata.json`, `library-admission.json`, and Workbench reviews; stage & `git rm` the duplicate.
  2. `nuchal-translucency@r01:fetal-profile` == `pregnancy-first@r01:fetus` (`f4d9ccac10`, 140.7 KiB) → repoint `nuchal-translucency` consumers to canonical `anatomy:authored:pregnancy-first@r01:fetus`; stage & `git rm` the duplicate.
  3. `s1127-thyroid-nodule@r01:thyroid-lobe-shell` == `s1127:thyroid@r04:thyroid` (`ae8733964a`, 103.7 KiB) → repoint `thyroid_nodule_s1127` consumers to canonical `anatomy:s1127:thyroid@r04:thyroid`; stage & `git rm` the duplicate.
  4. `s1233-renal-obstruction@renal-r01:kidney-cortex-shell` == `s1233:kidney-right@r01:kidney-right` (`1b6ac9eed1`, 84.4 KiB) → repoint `renal_obstruction_s1233` consumers to canonical `anatomy:s1233:kidney-right@r01:kidney-right`; stage & `git rm` the duplicate.
  5. `pregnancy-early-{abnormal,limited,normal-worked}` identical `right-follicles` (3× 45.1 KiB), `left-follicles` (3× 45.1 KiB), `right-ovary` (2× 22.5 KiB), `left-ovary` (2× 22.5 KiB) → designate `pregnancy-early-normal-worked` (or `pregnancy-early`) as canonical owner, repoint the `limited`/`abnormal` Worked visits & receipts, stage & `git rm` duplicates.
- **Rules:**
  - Verify the canonical export supports the frame, units, sweep scope and teaching use of each reader. Compare the two committed LFS inventories by OID and count retired paths separately.
  - Preserve bit-identical served mesh SHA-256s in standalone and Worked playback (re-seal `gallery-worked` receipt only where visit declarations/refs change; confirm delivered bytes are identical).
  - Stage every removed `.mesh` via `stage_backup.py add --batch wave2-b1-dupes` before `git rm`.
- **Exit gate:** `uv run assetkit inventory --dupes` reports **0 exact hash duplicates** + `npm --prefix packages/ultrasound-runtime test` + 6 repository gates + `astra-high` `Go`.

---

### Slice 1.3 · Retire unused & superseded ultrasound `.mesh` stragglers *(estimate about 2.9 MiB if the candidates qualify)*

- **Goal:** Remove zero-use / superseded `.mesh` revisions that remain hydrated in LFS with no active teaching need.
- **Candidate list (run `tools/verify.py retained` on every path and verify no active Worked/Workbench/recipe reader depends on it):**
  - `models/liver_s1233/exports/r01/liver.mesh` (`2.11 MiB` — legacy unreduced liver; verify its single `gallery:candidate` Library listing can be unpinned cleanly in favor of `r02` / `right-renal-r01`)
  - `models/thyroid_s1127/exports/{r01,r02,r03}/thyroid_gland.mesh` (`317 KiB`, verify readers; keep `r04`)
  - `models/pancreas_s1233/exports/r01/pancreas.mesh` (`102 KiB`, verify readers; keep `r02`)
  - `models/portal_vein_s1233/exports/r01/portal_vein_and_splenic_vein.mesh` (`105.5 KiB`, verify readers; keep `r02`)
  - `models/aorta/exports/ultrasound-r01/aorta.mesh` (`105.3 KiB`, verify readers; keep `aorta-abdomen` & `aorta-screening`)
  - `models/ivc_s1233/exports/r01/ivc.mesh` (`101.9 KiB`, verify readers; keep `abdominal` & `screening`)
  - `models/trachea_s1127/exports/r01/trachea.mesh` (`66.8 KiB`, verify readers; `thyroid`/`carotid` unified in Batch 2B)
  - `models/carotid_duplex_z_anatomy/exports/r01/{left,right}-{ica,eca}.mesh` (`163.8 KiB`, verify readers; superseded by `models/carotid_fork_z_anatomy`)
  - `models/axilla_ultrasound/exports/r01/{axillary-node,fatty-hilum}.mesh` (`56.4 KiB`, verify readers; superseded by `r02`)
  - `models/pregnancy_late_ultrasound/exports/r01/{placenta,fetus}.mesh` (`281.4 KiB`, verify readers; superseded by `r03`/`r04`)
  - `models/pregnancy_mid_ultrasound/exports/r01/heart.mesh` (`61.6 KiB`, verify readers; superseded by `r02`)
- **Rules:**
  - If `tools/verify.py retained` reports an active recipe/assessment/comparison reader for any candidate, either migrate/unpin that reader cleanly in this slice (if historical-only) or leave that specific file in place with a brief note in the slice summary.
  - Stage every removed file via `stage_backup.py add --batch wave2-b1-stragglers` before `git rm`.
- **Exit gate:** 6 repository gates + `npm --prefix packages/ultrasound-runtime test` + `astra-high` `Go`.

---

### Slice 1.4 · Two-lane lean GLB unpinning & `GalleryRecovery` migration *(measure net unique bytes after qualification)*

- **Goal:** Apply the settled **Q6 Option A two-lane lean rule** across non-import heavy GLBs while preserving all active teaching views, sole-Gallery organs, and Batch 2 rebuild donors.
- **Hard exclusions (DO NOT TOUCH):**
  - Every path in `sources/imports/SHA256SUMS` (`body/anatomy-workshop-r1/`, `body/breathing/`, `heart/Cardiac_Atlas/`, `heart/Cardiac_Atlas_Animated/`).
  - **5 sole-Gallery `metadata-cleanup-r01` GLBs** with no newer maintained replacement (keep hydrated): `models/aorta`, `models/gallbladder`, `models/lung_right`, `models/pulmonary_vein`, `models/vertebrae_L3`.
  - **Active rebuild donors needed in LFS:** `models/skin/exports/bp3d-envelope-r01/skin_source_frame.glb`, `models/skeleton/exports/teaching-economy-r01/skeleton_source_frame.glb`, and any donor actively opened by Batch 2 recipes (check `models/breasts_hra/` and `ultrasound:recipe:gallery-reference-assets`).
  - **Heart:** Keep `static-r01` for the exact static r02 rebuild and keep `animated-source-r01` for the animated teaching view and r02 family media. Preserve both reader and assessment bindings. [Repack recipe](../../heart/exterior-presentation/README.md#static-repack-candidate) · [Library family readers](../../sites/anatomy-gallery/library-admission.json)
  - **Bronchial tree:** Keep r07, r09, r13 and r14. The retained chain supplies r15, whose builder opens the exact r14 GLB. [Source chain](../../reviews/bronchial_tree/README.md#source-chain-and-technical-limits) · [r15 builder](../../models/bronchial_tree/recipes/first-fork-fairing-r15/build.py)
- **Lane A candidates.** Trace each path through `verify.py retained`, recipes, issued Gallery family media, public routes and assessments. Retire only after proving that each reader can move or retire and that the replacement is assessed for the same task. Stage bytes before removal. Update the asset, admission, issued-route and assessment records as applicable. Keep a candidate when evidence is incomplete.
  - Superseded `metadata-cleanup-r01` GLBs: `stomach` (`3.24 MiB`), `trachea` (`2.73 MiB`), `spleen` (`1.77 MiB`)
  - Superseded `source-candidate` / older GLB siblings (verify each replacement has its own accepted assessment before retiring the older assessment row):
    - `eye_anterior_segment@hra-v1-3-r01` (`9.59 MiB` → `eye-order-r01`)
    - `pharynx_larynx@r03` (`4.82 MiB` → `teaching-economy-r01`)
    - `tongue_authored_study@authored-p11` (`4.75 MiB` → `teaching-economy-r01`)
    - `nose_sinuses@nih3d-airspace-r01` (`4.54 MiB` → `index-pack-r02`)
    - `prostate@hra-v1-1` (`3.90 MiB` → `teaching-economy-r01`)
    - `lymph_node@hra-tissue-layers-r01` (`2.85 MiB` → `tissue-color-pack-r02`)
    - `bladder@hra-female-context-r03` (`2.34 MiB` → `pelvic-base-r01`)
    - `small-intestine@source-candidate-v4` (`2.26 MiB` → `teaching-economy-r01`)
    - `spinal_cord` (`authored-relationships-r03` `1.49 MiB`, `authored-roots-r04` `2.54 MiB` → `teaching-economy-r02`)
    - `trachea@host-conforming-cbands-r05` (`0.67 MiB`)
    - `adrenal-locator` older revisions (`r03`, `r04` → keep `r05`)
    - `salivary_glands@z-native-scoped-r02` (`0.85 MiB` → `z-native-shared-r01`, if fully covered)
    - `parotid_glands@source-candidate-02` (`0.06 MiB` → `source-shared-r01`)
    - `thyroid_ct_s0189@illustrative-exterior-r01` (`0.15 MiB` → `illustrative-exterior-r02`)
- **Lane B · Convert to external `GalleryRecovery` locator + stage for Object Library DR** *(for heavy rare-replay controls already in `delivery-index.json` that still have a maintained `body-systems:*:replay` or `ultrasound:recipe:gallery-reference-assets` consumer)*:
  - `models/muscle` (`z-anatomy-r02`, `29.10 MiB`)
  - `models/skeleton` (`source-candidate-03`, `12.12 MiB`)
  - **Body Systems acceptance:** Both native controls start hydrated. The [binding verifier](../../src/assetkit/body_systems.py) checks the original paths and the [render planner](../../lessons/body-systems/gallery_plan.py) discovers local files. Exercise a candidate migration in a clean checkout with both original GLBs absent and an empty delivery cache. Recover through the declared immutable Gallery routes, verify each digest and size, then run the actual binding and affected [display rebuild](../../lessons/body-systems/README.md#rebuild-and-verify-the-display). Check the resulting plates against the pinned replay evidence. A cache miss or corrupt download must not silently select a different file. Record the result separately for muscle and skeleton. Trace the other recipe, Gallery and assessment readers of each control and exercise any migrated reader. Keep each control hydrated unless its recovery and all affected readers pass. The backup stage is independent of this replay.
  - Any of `ovaries@hra-ovary-tubal-r01` (`0.65M`), `pancreas@hra-female-context-r04` (`1.31M`), `placenta@hra-v1-1-r02` (`4.69M`), `vagina@context-r02` (`2.59M`) if their recipe reader cleanly supports `GalleryRecovery` (otherwise keep hydrated and report in the slice ledger).
  - *Tip:* Split Slice 1.4 into 2 commits (e.g., `1.4a` Lane A full unpins, `1.4b` Lane B `GalleryRecovery` migrations) if the diff gets large — easier for `astra-high` to audit.
- **Verification:**
  - `uv run python tools/format_governance.py --write`
  - `uv run python transport/tools/stage_backup.py verify --blobs` and reconcile the original paths against the staged Git deletions
  - Build a local Gallery candidate (or run Gallery compiler + Library browser tests) to verify zero broken Library routes, zero broken assessments, and exact route reduction accounting.
  - All 6 repository gates + `astra-high` `Go`.

---

## Batch 1 Closeout Packet (before starting Batch 2)

Record in [asset-reconciliation-wave-2.md](asset-reconciliation-wave-2.md):
- Exact commit SHAs for executed slices and the completed 1.1 baseline
- Unique LFS byte count before (`1,157,635,446` B at `c23d9e03`) and after Batch 1
- `transport/backup-stage.json` summary (file count, unique staged bytes, verified local blobs)
- Any candidate intentionally kept hydrated (with reason)
- Confirmation that **zero remote uploads** ran during Batch 1 and Batch 2 is unblocked.
