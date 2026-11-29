---
description: Compact cold Git LFS payloads into R2 Object Library, add LFS/hygiene guardrails, perform bounded code/doc layout polish, and reclaim local scratch after AG-GAL-033 lands on main.
scope: storage governance and repository hygiene
status: stable
last_update: 2026-11-29
document_class: work_record
work_id: AG-GAL-034
work_status: ready
work_kind: build
added: 2026-11-29
tags: repository, transport, gallery
depends_on: AG-GAL-033
---

# AG-GAL-034 — Compact cold Git LFS, add hygiene guardrails, and polish code/doc layout

**Owner** · Repository maintainer, after [AG-GAL-033](AG-GAL-033-reconcile-asset-governance-branch.md) merges to `main`.

Even after `AG-GAL-033` evicts the ~154 MB of derived ultrasound playback ZIPs, `HEAD` Git LFS still carries ~2,030 files (~1.1 GB) driven by two distinct sources: ~1,100 small (`< 200 KB`) historical/legacy review stills (4.7% of bytes, ~70% of object count) and a small set of cold heavy masters (`.blend` files, closed `reviews/*` media, and superseded `> 10 MB` model GLBs). Meanwhile, Python library code is split across `lib/med_assets/` and `src/assetkit/`, ultrasound docs sit loose at `docs/` root, and local `.artifacts/` holds ~36 GB of historical scratch.

This item executes the post-merge [Model A · Lean Hybrid storage policy](../../../transport/README.md#storage-policy), enforces the [Git LFS lifecycle governance rules](../../../transport/README.md#git-lfs-lifecycle-governance), and applies bounded non-breaking layout polish without rewriting published `main` history or moving load-bearing asset trees.

## Scope

### 1. Cold Git LFS compaction → R2 Object Library (`transport/collection-archives.json`)
Package, upload with verified SHA-256 readback (`r2-object-backup`), prove fresh `restore_collection.py` recovery, and retire from live `HEAD` LFS (preserving published `main` commit history):

- **Closed historical `reviews/*` media** (~400–450 files / ~200 MB) → `historical-reviews-2026` archive (retain compact `.md`/`.json` ledgers and stills actively rendered by Gallery in live checkout).
- **Cold `.blend` masters** (7 files / 167 MB, including the 40 MB `body/breathing` and `heart/Cardiac_Atlas*` masters) → `atlas-blend-sources` archive.
- **Legacy ultrasound stills** (`experiments/ultrasound-sweep/development/asset-reviews/{pregnancy,vascular,organs,originals}`, `research/`, `carotid-survey/` — ~516 files / ~21 MB) → `ultrasound-legacy-reviews` archive.
- **Unconsumed superseded heavy `models/` exports (`> 10 MB`)** verified with `uv run python tools/verify.py retained <path>` (for example superseded `source-candidate-*` / raw `z-anatomy` GLBs replaced by adopted `teaching-economy-*` exports) → `superseded-model-revisions` archive.

Target `HEAD` LFS footprint after compaction: **~550–750 objects / ~450–550 MB** (down ~65% in count and ~60% in bytes).

### 2. Automated LFS & local hygiene guardrails
- Add a check in `tools/verify.py offline` that fails if a change adds new `*.zip` entries to Git LFS or adds unexempted LFS files `>= 15 MB` outside an explicit allowlist.
- Add a dry-run local hygiene script (`tools/cleanup_local.py --dry-run`) reporting `.artifacts/` directories older than 14/30 days, superseded `sites/anatomy-gallery/.local/` builds, and `git lfs prune --dry-run` candidates.

### 3. Bounded code & documentation layout polish (no asset-tree moves)
- Consolidate `lib/med_assets/` → `src/med_assets/` and remove top-level `lib/` (update `pyproject.toml`, `ruff`, `ty`, and `.pre-commit-config.yaml`; keep Python import name `med_assets` unchanged).
- Group active ultrasound docs (`ULTRASOUND_ASSET_MAP.md`, `ULTRASOUND_REFINEMENT_SPEC.md`) under `docs/ultrasound/`, matching `docs/gallery/` and `docs/dental-atlas/`, and update all internal links.
- *(Optional, only when refreshing ultrasound delivery receipts)* Organize the ~70 loose root scripts in `experiments/ultrasound-sweep/` into `builders/`, `tracks/`, and `verifiers/`.
- Explicitly **keep** `body/`, `heart/`, flat `models/<package>/`, `reviews/`, and `experiments/ultrasound-sweep/` at their established paths (see [AG-ATL-001](AG-ATL-001-rehome-imported-atlases.md)).

### 4. Local disk cleanup (deferred to last)
- Run after remote verification and merge: audit and prune obsolete `.artifacts/` staging trees (~36 GB) and superseded `sites/anatomy-gallery/.local/` builds (~550+ MB), then run `git lfs prune --verify-remote` (~222 MB local LFS cache) and record space reclaimed.

## Acceptance
1. Every newly created R2 Object Library archive in `transport/collection-archives.json` passes full-byte readback and fresh-directory restore via `transport/tools/restore_collection.py`.
2. Every retired LFS path passes `uv run python tools/verify.py retained <path>` and leaves no broken Gallery, AssetKit, or test readers.
3. `tools/verify.py offline` enforces the new `*.zip` and `>= 15 MB` LFS guardrails (verified with negative unit tests).
4. `src/med_assets` consolidation and `docs/ultrasound/` links pass `uv run python tests/test_study_navigation.py`, `uv run ruff check src/`, `uv run ty check src/`, `uv run pytest src/assetkit/tests -q`, `uv run python tools/verify.py offline`, and `uv run python tools/verify.py payload-integrity`.
5. Local cleanup runs last only after remote recovery is confirmed, preserving active receipts and recovery bundles.
