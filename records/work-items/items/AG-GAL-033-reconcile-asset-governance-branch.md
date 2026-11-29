---
description: Evict derived ultrasound playback ZIPs from Git LFS to R2 Object Library, then squash and rebase asset-governance-v1 into fewer than 10 milestone commits before merging to main.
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

# AG-GAL-033 — Reconcile `asset-governance-v1` into `main` (Model A pack eviction + squash)

**Owner** · Repository maintainer, in coordination with the AssetKit and Anatomy Gallery campaigns.

`asset-governance-v1` carries 188+ incremental development commits ahead of `origin/main` across the AssetKit migration, Ultrasound Refinement Waves 0–4 (`59 / 410` governed chapters, `74` ultrasound Library exports across `28` owners), and Gallery Discovery (`AG-GAL-032`). On this branch, **~154 MB (~72%)** of the net-new Git LFS payload consists of derived Gallery playback ZIPs (`gallery-discovery/*.zip` ~127.5 MB; `gallery-worked/*.zip` ~26.6 MB, not yet pushed to GitHub LFS), whereas all canonical `.mesh` files in the repository total under 10 MB.

Under the [Model A · Lean Hybrid storage policy](../../../transport/README.md#storage-policy), evict those derived playback ZIP packs from Git LFS into the **R2 Object Library** (`transport/collection-archives.json`) **before** squashing onto `main`, then condense the branch history into **fewer than 10 cohesive milestone commits** while keeping all canonical assets, receipts, and verification gates intact.

## Stage 1 · Pre-squash eviction of derived playback ZIPs (Model A)

Run before rewriting history onto `main`:

1. **Package and upload to R2 Object Library** (following `transport/README.md` and `r2-object-backup`):
   - Move `experiments/ultrasound-sweep/gallery-discovery/*.zip` (~127.5 MB) and `experiments/ultrasound-sweep/gallery-worked/*.zip` (~26.6 MB) — and optionally `experiments/ultrasound-sweep/cardiac/reference/*.zip` (~11.5 MB) — into pinned collection archives in `transport/collection-archives.json` (checking current Object Library per-object size limits and splitting if needed).
   - Upload only missing archives, verify full-byte readback, and prove clean restoration into an empty directory with `transport/tools/restore_collection.py`.
2. **Remove derived ZIPs from Git LFS tracking:**
   - Remove the `gallery-discovery/*.zip` and `gallery-worked/*.zip` (and `cardiac/reference/*.zip`, if migrated) rules from `.gitattributes`, remove their Git LFS pointers, and ignore the restored local ZIP paths in `.gitignore` while keeping `catalog.json` and `receipt.json` in Git.
   - Update `sites/anatomy-gallery/tools/ultrasound_discovery.py`, `ultrasound_worked.py`, and `sites/anatomy-gallery/README.md` so Gallery builds verify restored packs cleanly and fail closed with exact restore commands when absent.
   - Expected result: net-new branch LFS shrinks by ~154 MB (-72%), and `gallery-worked/*.zip` never enters GitHub LFS.

## Stage 2 · Milestone commit groupings (< 10 commits)

1. AssetKit foundation, registry/delivery graph, and canonical model package migration.
2. Ultrasound refinement specification, visual quality / scan-refinement guides, and Wave 0 audit ledger.
3. Waves 1B–2B: CT-derived abdominal and neck sweep exteriors (`s1233` + `s1127`, 14 sweeps, 15 chapter bindings).
4. Wave 3A: Modeled and atlas-adapted breast, axilla, and pregnancy sweeps (`28 / 28` native sweeps) + legacy unpinned sweep projection retirement.
5. Wave 3B (`AG-GAL-032`): Offline Gallery Discovery and Asset Library integration (`73` keyframes; playback ZIPs externalized to R2 Object Library).
6. Wave 4A: Clinical pathology and missing internal-anatomy packages (abdomen, vascular, neck) + canonical Ultrasound Asset Map.
7. Wave 4B + final Wave 4 review/fixup: Echo/pregnancy abnormal anatomy, sibling bindings (`59 / 410` chapters, `74` Library exports), offline worked-exam Gallery playback (R2-backed packs), and Model A storage policy consolidation.

## Acceptance

1. Create a local backup tag/ref (`backup/asset-governance-v1-<date>`) for the full un-squashed `asset-governance-v1` history before rewriting.
2. Verify R2 Object Library readback and fresh-directory `restore_collection.py` recovery for the evicted ultrasound playback packs, plus a clean offline Gallery build from restored packs.
3. Rebase/squash onto current `origin/main` into **< 10 commits** whose final `git diff` against the post-Stage-1 branch tip is empty (except any intentional conflict resolution against `main`).
4. Push and verify LFS objects for all surviving canonical exports on the rebased tip (confirming zero `gallery-discovery/*.zip` or `gallery-worked/*.zip` pointers remain in Git LFS).
5. Run `uv run assetkit validate`, `uv run assetkit review check`, `uv run pytest src/assetkit/tests -q`, `uv run python tools/verify.py offline`, and `uv run python tools/verify.py payload-integrity` on the rebased tip, and confirm hosted PR CI passes before merging into `main`.

## Explicitly deferred (post-merge follow-ups)

Tracked in [AG-GAL-034](AG-GAL-034-compact-lfs-and-repo-hygiene.md) after `main` reconciliation:

- **Cold LFS compaction & hygiene guardrails:** Moving cold heavy LFS files (closed `reviews/*` media, `.blend` masters, legacy ultrasound stills, superseded `> 10 MB` GLBs) into `collection-archives.json`, adding a `verify.py offline` guardrail against new `.zip`/oversized LFS additions, and adding a dry-run local hygiene helper (`tools/cleanup_local.py`).
- **Bounded layout polish:** Merging `lib/med_assets/` → `src/med_assets/` and grouping active ultrasound docs under `docs/ultrasound/` without moving load-bearing asset roots.
- **Local disk cleanup (deferred to last):** Reclaiming `.artifacts/` (~36 GB), superseded `sites/anatomy-gallery/.local/` builds (~550+ MB), and running `git lfs prune --verify-remote` (~222 MB local cache) once remote recovery is confirmed.
