---
description: Evict derived ultrasound playback ZIPs from Git LFS to R2 Object Library, then assemble fewer than 10 milestone commits on a fresh branch from origin/main while keeping asset-governance-v1 untouched as reference.
scope: repository reconciliation
status: stable
last_update: 2026-11-29
document_class: work_record
work_id: AG-GAL-033
work_status: ready
work_kind: build
added: 2026-11-29
tags: repository, gallery, transport
depends_on: AG-GAL-032
---

# AG-GAL-033 — Reconcile `asset-governance-v1` into `main` (Model A pack eviction + fresh branch)

**Owner** · Repository maintainer, in coordination with the AssetKit and Anatomy Gallery campaigns.

`asset-governance-v1` carries 190+ incremental development commits ahead of `origin/main` across the AssetKit migration, Ultrasound Refinement Waves 0–4 (`59 / 410` governed chapters, `74` ultrasound Library exports across `28` owners), and Gallery Discovery (`AG-GAL-032`). On this branch, **~154 MB (~72%)** of the net-new Git LFS payload consists of derived Gallery playback ZIPs (`gallery-discovery/*.zip` ~127.5 MB; `gallery-worked/*.zip` ~26.6 MB, not yet pushed to GitHub LFS), whereas all canonical `.mesh` files in the repository total under 10 MB.

Under the [Model A · Lean Hybrid storage policy](../../../transport/README.md#storage-policy), keep `asset-governance-v1` **untouched as a read-only reference** (do **not** force-push or push the unpushed local commits containing `gallery-worked/*.zip` to `origin/asset-governance-v1`). Instead, evict the derived playback ZIP packs from Git LFS into **R2 Object Library** (`transport/collection-archives.json`) and assemble **fewer than 10 cohesive milestone commits** on a **fresh branch created from `origin/main`** (for example `reconcile/asset-governance-v1`), proving a byte-identical final tree against the post-Stage-1 reference tip.

## Stage 1 · Evict derived playback ZIPs (Model A)

Run on a working branch branched from `asset-governance-v1` (e.g. `work/ag-gal-033-stage1`) so `asset-governance-v1` itself stays unmodified:

1. **Package and upload to R2 Object Library** (following `transport/README.md` and `r2-object-backup`):
   - Move `experiments/ultrasound-sweep/gallery-discovery/*.zip` (~127.5 MB) and `experiments/ultrasound-sweep/gallery-worked/*.zip` (~26.6 MB) — and optionally `experiments/ultrasound-sweep/cardiac/reference/*.zip` (~11.5 MB) — into pinned collection archives in `transport/collection-archives.json` (checking current Object Library per-object size limits and splitting if needed).
   - Upload only missing archives, verify full-byte readback, and prove clean restoration into an empty directory with `transport/tools/restore_collection.py`.
2. **Remove derived ZIPs from Git LFS tracking:**
   - Remove the `gallery-discovery/*.zip` and `gallery-worked/*.zip` (and `cardiac/reference/*.zip`, if migrated) rules from `.gitattributes`, remove their Git LFS pointers, and ignore the restored local ZIP paths in `.gitignore` while keeping `catalog.json` and `receipt.json` in Git.
   - Update `sites/anatomy-gallery/tools/ultrasound_discovery.py`, `ultrasound_worked.py`, and `sites/anatomy-gallery/README.md` so Gallery builds verify restored packs cleanly and fail closed with exact restore commands when absent.
   - Expected result: net-new branch LFS shrinks by ~154 MB (-72%), and `gallery-worked/*.zip` never enters GitHub LFS.

## Stage 2 · Fresh branch from `origin/main` (< 10 milestone commits)

Create `reconcile/asset-governance-v1` directly from `origin/main` and assemble cohesive milestone commits by staging exact file groups from the verified Stage 1 tip (`git checkout <stage1-tip> -- <paths>`):

1. AssetKit foundation, registry/delivery graph, and canonical model package migration.
2. Ultrasound refinement specification, visual quality / scan-refinement guides, and Wave 0 audit ledger.
3. Waves 1B–2B: CT-derived abdominal and neck sweep exteriors (`s1233` + `s1127`, 14 sweeps, 15 chapter bindings).
4. Wave 3A: Modeled and atlas-adapted breast, axilla, and pregnancy sweeps (`28 / 28` native sweeps) + legacy unpinned sweep projection retirement.
5. Wave 3B (`AG-GAL-032`): Offline Gallery Discovery and Asset Library integration (`73` keyframes; playback ZIPs externalized to R2 Object Library).
6. Wave 4A: Clinical pathology and missing internal-anatomy packages (abdomen, vascular, neck) + canonical Ultrasound Asset Map.
7. Wave 4B + final Wave 4 review/fixup: Echo/pregnancy abnormal anatomy, sibling bindings (`59 / 410` chapters, `74` Library exports), offline worked-exam Gallery playback (R2-backed packs), and Model A storage policy consolidation.

## Acceptance

1. Leave `asset-governance-v1` unmodified as local reference (optionally tag `archive/asset-governance-v1-2026-11-29`), and do **not** push the remaining local commits on `asset-governance-v1` to `origin`.
2. Verify R2 Object Library readback and fresh-directory `restore_collection.py` recovery for the evicted ultrasound playback packs, plus a clean offline Gallery build from restored packs.
3. Assemble **< 10 commits** on `reconcile/asset-governance-v1` starting from current `origin/main`, confirming `git diff <stage1-tip>..reconcile/asset-governance-v1` is empty (aside from any intentional conflict resolution against `origin/main`).
4. Verify `git lfs ls-files` and `git lfs status` on `reconcile/asset-governance-v1` contain **zero** `gallery-discovery/*.zip` or `gallery-worked/*.zip` pointers, then push only `reconcile/asset-governance-v1` and its surviving canonical LFS objects.
5. Run `uv run assetkit validate`, `uv run assetkit review check`, `uv run pytest src/assetkit/tests -q`, `uv run python tools/verify.py offline`, and `uv run python tools/verify.py payload-integrity` on `reconcile/asset-governance-v1`, confirm hosted PR CI passes, and merge into `main`. (After merge, delete the old remote `origin/asset-governance-v1` branch and temporary `work/ag-gal-033-stage1` branch.)

## Explicitly deferred (post-merge follow-ups)

Tracked in [AG-GAL-034](AG-GAL-034-compact-lfs-and-repo-hygiene.md) after `main` reconciliation:

- **Cold LFS compaction & hygiene guardrails:** Moving cold heavy LFS files (closed `reviews/*` media, `.blend` masters, legacy ultrasound stills, superseded `> 10 MB` GLBs) into `collection-archives.json`, adding a `verify.py offline` guardrail against new `.zip`/oversized LFS additions, and adding a dry-run local hygiene helper (`tools/cleanup_local.py`).
- **Bounded layout polish:** Merging `lib/med_assets/` → `src/med_assets/` and grouping active ultrasound docs under `docs/ultrasound/` without moving load-bearing asset roots.
- **Local disk cleanup (deferred to last):** Reclaiming `.artifacts/` (~36 GB), superseded `sites/anatomy-gallery/.local/` builds (~550+ MB), and running `git lfs prune --verify-remote` (~222 MB local cache) once remote recovery is confirmed.
