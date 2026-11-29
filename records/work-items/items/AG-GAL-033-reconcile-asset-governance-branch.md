---
description: Squash and rebase asset-governance-v1 into fewer than 10 milestone commits before merging to main.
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

# AG-GAL-033 — Squash and reconcile `asset-governance-v1` into `main`

**Owner** · Repository maintainer, in coordination with the AssetKit and Anatomy Gallery campaigns.

`asset-governance-v1` currently carries 185+ incremental development commits ahead of `main` across the AssetKit migration, Ultrasound Refinement Waves 0–4, and Gallery Discovery (`AG-GAL-032`). Before merging into `main`, condense the branch history into **fewer than 10 cohesive milestone commits** while keeping the final repository tree, LFS pointers, and verification gates byte-identical.

## Proposed milestone commit groupings (< 10 commits)

1. AssetKit foundation, registry/delivery graph, and canonical model package migration.
2. Ultrasound refinement specification, visual quality / scan-refinement guides, and Wave 0 audit ledger.
3. Waves 1B–2B: CT-derived abdominal and neck sweep exteriors (`s1233` + `s1127`, 14 sweeps, 15 chapter bindings).
4. Wave 3A: Modeled and atlas-adapted breast, axilla, and pregnancy sweeps (`28 / 28` native sweeps) + legacy unpinned sweep projection retirement.
5. Wave 3B (`AG-GAL-032`): Offline Gallery Discovery and Asset Library integration (`73` keyframes, `41` exports across `19` owners).
6. Wave 4A: Clinical pathology and missing internal-anatomy packages (abdomen, vascular, neck) + canonical Ultrasound Asset Map.
7. Wave 4B: Echo/pregnancy abnormal anatomy + offline worked-exam Gallery promotion.

## Acceptance

1. Create a backup tag or ref for the full un-squashed `asset-governance-v1` history before rewriting.
2. Rebase/squash onto current `origin/main` into **< 10 commits** whose final `git diff` against the pre-squash branch tip is empty (except any intentional conflict resolution against `main`).
3. Run `uv run assetkit validate`, `uv run assetkit review check`, `uv run pytest src/assetkit/tests -q`, `uv run python tools/verify.py offline`, and `uv run python tools/verify.py payload-integrity` on the rebased tip.
4. Confirm LFS objects for all indexed exports and `gallery-discovery/*.zip` packs are pushed and verified before merging into `main`.
