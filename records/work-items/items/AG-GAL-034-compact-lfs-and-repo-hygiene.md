---
description: Compact cold Git LFS payloads into R2 Object Library, add LFS/hygiene guardrails, perform bounded code/doc layout polish, and reclaim local scratch after AG-GAL-033 lands on main.
scope: storage governance and repository hygiene
status: stable
last_update: 2026-11-30
document_class: work_record
work_id: AG-GAL-034
work_status: wip
work_kind: build
added: 2026-11-29
tags: repository, transport, gallery
depends_on: AG-GAL-033
---

# AG-GAL-034 — Compact cold Git LFS, add hygiene guardrails, and polish code/doc layout

**Owner** · Repository maintainer, after [AG-GAL-033](AG-GAL-033-reconcile-asset-governance-branch.md) merged to `main` (`99f68a79`, PR #263).

Even after `AG-GAL-033` evicted the 30 derived ultrasound playback ZIPs (~154 MiB), `HEAD` Git LFS still carries 2,049 files (~1.12 GB) driven by two distinct sources: ~1,100 small (`< 200 KB`) historical/legacy review stills and a small set of cold heavy masters (`.blend` files, closed `reviews/*` media, and superseded `> 10 MB` model GLBs). Meanwhile, local `.artifacts/` holds ~36 GB of historical scratch.

This item executes the post-merge [Model A · Lean Hybrid storage policy](../../../transport/README.md#storage-policy), enforces the [Git LFS lifecycle governance rules](../../../transport/README.md#git-lfs-lifecycle-governance), and applies bounded non-breaking layout polish without rewriting published `main` history or moving load-bearing asset trees.

## Slice 34A · Completed on `main` (2026-11-30)

- **Automated LFS guardrails:** Added [transport/lfs-policy.json](../../../transport/lfs-policy.json) enforced by `tools/verify.py offline` (plus negative tests in `tests/test_lfs_governance.py`), rejecting new `*.zip` LFS entries, unexempted LFS files `>= 15 MiB`, size growth beyond exempted bounds, and stale exemptions.
- **Read-only local hygiene utility:** Added `tools/cleanup_local.py` (dry-run only; tested in `tests/test_cleanup_local.py`) reporting `.artifacts/` age/size, `sites/anatomy-gallery/.local/` builds, and optional `git lfs prune --dry-run --verify-remote`.
- **Bounded doc layout polish:** Grouped ultrasound campaign docs into [docs/ultrasound/asset-map.md](../../../docs/ultrasound/asset-map.md) and [docs/ultrasound/refinement-spec.md](../../../docs/ultrasound/refinement-spec.md) and updated all links.
- **Path-stability decision (`lib/med_assets/`):** Retained `lib/med_assets/` at its existing path because `experiments/ultrasound-sweep/gallery-worked/receipt.json`, `models/nuchal_translucency_ultrasound/asset.record.json`, `tools/verify_recipe_dependencies.py`, and 35+ scripts pin `lib/med_assets/` directly; moving it would violate path stability for purely cosmetic benefit.

## Scope Remaining (Slice 34B & Slice 34C)

### Slice 34B · Cold Git LFS compaction → R2 Object Library (`transport/collection-archives.json`)
Verify public-access rights and `uv run python tools/verify.py retained <path>` for every candidate, package into Object Library chunks (`<= 32 MiB` per archive), upload with verified SHA-256 readback (`r2-object-backup`), prove fresh `restore_collection.py` recovery, remove retired exemptions from `transport/lfs-policy.json`, and retire from live `HEAD` LFS (preserving published `main` commit history):

- **Closed historical `reviews/*` media** (~400–450 files / ~200 MB) → `historical-reviews-2026-*` archives (retain compact `.md`/`.json` ledgers and stills actively rendered by Gallery in live checkout).
- **Cold `.blend` masters** (7 files / 167 MB, including the four `>= 15 MiB` atlas masters) → `atlas-blend-sources-*` archives (verify each master's license allows public Object Library storage first).
- **Legacy ultrasound stills** (`experiments/ultrasound-sweep/development/asset-reviews/{pregnancy,vascular,organs,originals}`, `research/`, `carotid-survey/` — ~516 files / ~21 MB) → `ultrasound-legacy-reviews` archive (keep any still directly loaded by Gallery or tests).
- **Unconsumed superseded heavy `models/` exports (`> 10 MB`)** verified with `tools/verify.py retained` → `superseded-model-revisions-*` archives.

Target `HEAD` LFS footprint after Slice 34B: **~550–750 objects / ~450–550 MB**.

### Slice 34C · Local disk cleanup (deferred to last)
- Run after remote verification and merge: audit and prune obsolete `.artifacts/` staging trees (~36 GB) and superseded `sites/anatomy-gallery/.local/` builds (~550+ MB) using `tools/cleanup_local.py`, then run `git lfs prune --verify-remote` (~222 MB local LFS cache) and record space reclaimed.

## Acceptance
1. [x] `tools/verify.py offline` enforces `transport/lfs-policy.json` (`*.zip`, `>= 15 MiB`, and stale-exemption checks) with negative unit tests, `tools/cleanup_local.py` passes unit tests, and `docs/ultrasound/` links pass offline verification.
2. [ ] Every newly created R2 Object Library archive in `transport/collection-archives.json` is cleared for public access, passes full-byte readback, and restores cleanly into a fresh directory via `transport/tools/restore_collection.py`.
3. [ ] Every retired LFS path passes `uv run python tools/verify.py retained <path>`, removes its stale `transport/lfs-policy.json` exemption if present, and leaves no broken Gallery, AssetKit, or test readers.
4. [ ] All repository gates (`uv run pytest src/assetkit/tests -q`, `uv run assetkit validate`, `uv run assetkit review check`, `uv run python tools/verify.py offline`, `uv run python tools/verify.py payload-integrity`) pass after Slice 34B.
5. [ ] Local cleanup (Slice 34C) runs last only after remote recovery is confirmed, preserving active receipts and recovery bundles.
