---
description: Establish src/ as the single canonical Python library root and extract narrow shared ultrasound contracts while preserving frozen release receipts and runtime boundaries.
scope: post-Wave-5 Python library layout and shared ultrasound contract consolidation
status: stable
last_update: 2026-12-02
document_class: work_record
work_id: RGC-008
work_status: ready
work_kind: build
added: 2026-12-02
tags: repository
depends_on: RGC-001
---

# RGC-008 · Consolidate `src/` library root and shared ultrasound contracts

**Campaign** · [Repository compaction and governance](../../campaigns/repository-compaction.md)

## Intent

Shared Python libraries are currently split across two roots ([`src/assetkit/`](../../../src/assetkit/) and [`lib/med_assets/`](../../../lib/med_assets/)), while maintained consumers ([`sites/workbench/`](../../../sites/workbench/), [`sites/anatomy-gallery/`](../../../sites/anatomy-gallery/), [`src/assetkit/`](../../../src/assetkit/), and root tests) share ultrasound catalog, publication, and review contracts alongside experiment-local scripts.

Execute this consolidation **after Wave 5 lands**. The Workbench already owns the inventory joins in [`project_snapshot`](../../../sites/workbench/ultrasound/snapshot.py).

- Make `src/` the single canonical Python library root.
- Extract a **narrow bottom-layer shared ultrasound contract library** under `src/` (catalog I/O, publication rules, review validation) without creating a dependency cycle with AssetKit or prematurely relocating Wave 5 policy and case assembly out of [`experiments/ultrasound-sweep/`](../../../experiments/ultrasound-sweep/).
- **Defer splitting `med_assets` further** and leave shared mesh/render runner design to [RGC-006](RGC-006-consolidate-recipe-and-campaign-scripts.md), where real model recipes can prove the interface.

## Scope

1. **Receipt, record, and runtime baselines (prerequisite before moving files):**
   - Inventory every path-keyed pin referencing `lib/med_assets/*`, including the frozen Worked receipt checked in [sites/anatomy-gallery/tools/ultrasound_worked.py](../../../sites/anatomy-gallery/tools/ultrasound_worked.py), the Wave 5 closeout inputs in [records/campaigns/ultrasound-refinement/wave-5-closeout.json](../../../records/campaigns/ultrasound-refinement/wave-5-closeout.json), model `asset.record.json` helper pins (such as `lib/med_assets/rendering.py` in [models/nuchal_translucency_ultrasound/asset.record.json](../../../models/nuchal_translucency_ultrasound/asset.record.json)), [tools/verify_recipe_dependencies.py](../../../tools/verify_recipe_dependencies.py), [.github/workflows/fdi31-source-verification.yml](../../../.github/workflows/fdi31-source-verification.yml), [sites/workbench/checkpoint.py](../../../sites/workbench/checkpoint.py), and [tests/test_model_survey_framework.py](../../../tests/test_model_survey_framework.py).
   - Define how the existing frozen Worked seal remains replayable and how the candidate Worked receipt and migrated model records will be re-sealed and verified (matching delivered routes and member hashes, plus confirming that mutating a real input still fails).
2. **Relocate `lib/med_assets` → `src/med_assets` (preserving import names):**
   - Move `lib/med_assets/` to `src/med_assets/` and update [pyproject.toml](../../../pyproject.toml) (`[tool.setuptools.package-dir]` and `[tool.ty.environment]`), recipe/workflow/test path references, affected receipts/records, the ownership table in [docs/WORKFLOW.md](../../../docs/WORKFLOW.md#target-layout), and the runner destination in [RGC-006](RGC-006-consolidate-recipe-and-campaign-scripts.md).
   - Keep `med_assets` together as one shared toolkit. Decide teaching ownership by operation rather than moving `teaching.py` wholesale under `assetkit`: keep the lightweight register reader and locking helpers free of `assetkit.__init__` / Pydantic so Gallery's isolated build fixture ([tests/test_model_survey_framework.py](../../../tests/test_model_survey_framework.py)) stays lightweight. Move CLI/orchestration code only where callers and runtime requirements support it, preserving promotion, stale-plan rejection, and interrupted-write recovery across both command entry points and migrating [records/campaigns/teaching-asset-review/coverage.py](../../../records/campaigns/teaching-asset-review/coverage.py) with other callers.
3. **Extract a narrow shared ultrasound contract library under `src/`:**
   - Extract only the bottom contract layer — catalog I/O, publication rules, and review validation (`ultrasound_worked_catalog`, `ultrasound_publication`, `ultrasound_review`) — into a focused package under `src/` sitting strictly below both [src/assetkit/ultrasound_reviews.py](../../../src/assetkit/ultrasound_reviews.py) and [experiments/ultrasound-sweep/survey_chapter_assets.py](../../../experiments/ultrasound-sweep/survey_chapter_assets.py) (which loads AssetKit, imports Gallery's freezer at runtime, and applies Wave 5 decisions).
   - Keep Wave 5 policy, release orchestration, case loading, evidence generation, and donor assembly with their current owners in `experiments/ultrasound-sweep/`. Migrate Workbench operations incrementally only where a shared contract seam is established; removing Workbench's `PYTHONPATH` entry into `experiments/ultrasound-sweep/` is a later milestone, not a requirement of this item.
4. **Explicitly deferred:**
   - Splitting `med_assets` into multiple smaller packages.
   - Moving case-specific ultrasound assembly, replay, or Wave 5 orchestration out of `experiments/ultrasound-sweep/`.
   - Designing shared mesh/render recipe runners (owned by [RGC-006](RGC-006-consolidate-recipe-and-campaign-scripts.md)).

## Acceptance

- [ ] **Frozen Worked receipt & pinned records:** Replay continuity for the existing seal is preserved/documented; the candidate Worked receipt and migrated model `asset.record.json` artifact pins verify with identical delivered routes and member hashes, and a negative test confirms changing a real input still fails.
- [ ] **Canonical `src/` root & independent runtime checks:** `lib/` is retired and `pyproject.toml`, `docs/WORKFLOW.md`, and `RGC-006` reference `src/`. Every distinct runtime is verified independently (recognizing that `med_assets` includes SciPy in `mesh_topology.py` and `bpy` in `rendering.py`, not stdlib-only code):
  1. clean wheel build and install outside the checkout (verifying explicit `setuptools` package configuration),
  2. sparse checkout check matching [.github/workflows/fdi31-source-verification.yml](../../../.github/workflows/fdi31-source-verification.yml),
  3. Gallery's isolated build fixture ([tests/test_model_survey_framework.py](../../../tests/test_model_survey_framework.py)) without loading `assetkit`/Pydantic, and
  4. a representative headless Blender recipe (plus `mesh_topology` SciPy callers).
- [ ] **Narrow ultrasound contracts & acyclic dependencies:** Catalog I/O, publication rules, and review validation live in a focused `src/` package below both `assetkit` and `experiments/ultrasound-sweep/`. Maintained callers (`assetkit`, Gallery, Workbench, and experiment verification entry points) use the shared contracts, without forcing case-specific assembly or replay code out of `experiments/`.
- [ ] **Teaching contract preserved:** Lightweight register reading/locking remains decoupled from `assetkit`/Pydantic; any migrated teaching command preserves promotion, stale-plan rejection, and interrupted-write recovery across both entry points and updates `records/campaigns/teaching-asset-review/coverage.py`.
- [ ] **Repository gates:** `uv run python tools/verify.py offline`, `uv run pytest src/assetkit/tests -q`, and `uv run pre-commit run` pass.
