---
description: Establish src/ as the single canonical Python library root and organize narrow shared ultrasound contracts under src/med_assets/ultrasound/ while preserving frozen release receipts and runtime boundaries.
scope: post-Wave-5 Python library layout and shared ultrasound contract consolidation
status: stable
last_update: 2026-12-02
document_class: work_record
work_id: RGC-008
work_status: done
work_kind: build
added: 2026-12-02
tags: repository
depends_on: RGC-001
---

# RGC-008 · Consolidate `src/` library root and shared ultrasound contracts

**Campaign** · [Repository compaction and governance](../../campaigns/repository-compaction.md)

## Intent

At `23465228`, shared Python libraries were split across `src/assetkit/` and `lib/med_assets/`, while maintained consumers ([`sites/workbench/`](../../../sites/workbench/), [`sites/anatomy-gallery/`](../../../sites/anatomy-gallery/), [`src/assetkit/`](../../../src/assetkit/), and root tests) share ultrasound catalog, publication, and review contracts alongside experiment-local scripts.

Execute this consolidation first in **Phase A** on `refactor/repository-compaction` (before `RGC-002` and `RGC-006`) so `src/` paths settle once before format compaction and shared runner extraction:

- Make `src/` the single canonical Python library root with **two top-level packages**: `src/med_assets/` and `src/assetkit/`. Retire `lib/` completely without compatibility shims.
- Group the narrow bottom-layer shared ultrasound contract modules (`ultrasound_worked_catalog`, `ultrasound_publication`, `ultrasound_review`) into a dedicated subpackage **`src/med_assets/ultrasound/`** strictly below both `assetkit` and `experiments/ultrasound-sweep/` (`src/med_assets/` has zero `assetkit` or `pydantic` imports).
- Re-seal the canonical Worked receipt in place after relocating path-keyed `lib/med_assets/*` inputs, proving bit-identical delivered routes and playback member hashes against `main@23465228` (retaining `main@23465228` and Wave 5 commit `bc7685d4` as the rollback anchors).
- **Defer splitting `med_assets` further** and leave shared mesh/render runner design to [RGC-006](https://github.com/qianyizhang/med-assets/blob/be45a4cb0c4635b818898196f8f45e5054edd6df/records/work-items/items/RGC-006-consolidate-recipe-and-campaign-scripts.md).

## Scope

1. **Receipt, record, and runtime baselines (prerequisite before moving files):**
   - Inventory every path-keyed pin referencing `lib/med_assets/*`, including the frozen Worked receipt checked in [sites/anatomy-gallery/tools/ultrasound_worked.py](../../../sites/anatomy-gallery/tools/ultrasound_worked.py), the Wave 5 closeout inputs in [records/campaigns/ultrasound-refinement/wave-5-closeout.json](../../../records/campaigns/ultrasound-refinement/wave-5-closeout.json), model `asset.record.json` helper pins (such as `lib/med_assets/rendering.py` in [models/nuchal_translucency_ultrasound/asset.record.json](../../../models/nuchal_translucency_ultrasound/asset.record.json)), [tools/verify_recipe_dependencies.py](../../../tools/verify_recipe_dependencies.py), [sites/workbench/checkpoint.py](../../../sites/workbench/checkpoint.py), and [tests/test_model_survey_framework.py](../../../tests/test_model_survey_framework.py) (`.github/workflows/fdi31-source-verification.yml` was retired separately).
   - Record the baseline delivered routes and playback member hashes from `main@23465228` so the re-sealed Worked receipt proves bit-identical delivery before and after the move.
2. **Relocate `lib/med_assets` → `src/med_assets` (retire `lib/` with no shims):**
   - Move `lib/med_assets/` to `src/med_assets/` and update [pyproject.toml](../../../pyproject.toml) (`[tool.setuptools.package-dir]` and `[tool.ty.environment]`), recipe/workflow/test path references, affected receipts/records, and the ownership table in [docs/WORKFLOW.md](../../../docs/WORKFLOW.md#target-layout).
   - Keep `med_assets` together as one shared toolkit with zero imports of `assetkit` or `pydantic`. Keep lightweight `teaching.py` register reading and locking in `src/med_assets/` so Gallery's isolated build fixture ([tests/test_model_survey_framework.py](../../../tests/test_model_survey_framework.py)) stays free of `assetkit`/Pydantic. Preserve promotion, stale-plan rejection, and interrupted-write recovery across both teaching CLI entry points (`tools/maintained_teaching.py` and `src/assetkit/cli.py`).
3. **Organize narrow shared ultrasound contracts under `src/med_assets/ultrasound/`:**
   - Move the three bottom-layer contract modules (`ultrasound_worked_catalog.py`, `ultrasound_publication.py`, `ultrasound_review.py`) into `src/med_assets/ultrasound/` (`catalog.py`, `publication.py`, `review.py` with clean re-exports from `med_assets.ultrasound`), migrating all maintained callers (`src/assetkit/`, `sites/anatomy-gallery/`, `sites/workbench/`, `experiments/ultrasound-sweep/`, and tests) directly without leaving duplicate top-level shims.
   - Keep Wave 5 policy, release orchestration, case loading, evidence generation, and donor assembly with their current owners in `experiments/ultrasound-sweep/`. Removing Workbench's `PYTHONPATH` entry into `experiments/ultrasound-sweep/` stays a later milestone.
4. **Explicitly deferred:**
   - Splitting `med_assets` into multiple top-level packages.
   - Moving case-specific ultrasound assembly, replay, or Wave 5 orchestration out of `experiments/ultrasound-sweep/`.
   - Designing shared mesh/render recipe runners (owned by [RGC-006](https://github.com/qianyizhang/med-assets/blob/be45a4cb0c4635b818898196f8f45e5054edd6df/records/work-items/items/RGC-006-consolidate-recipe-and-campaign-scripts.md)).

## Acceptance

- [x] **Re-sealed Worked receipt & pinned records:** Candidate Worked receipt and migrated model `asset.record.json` pins verify with bit-identical delivered routes and member hashes against `main@23465228`, preserving `main@23465228` / Wave 5 commit `bc7685d4` as documented rollback references; a negative test confirms mutating a real input still fails.
- [x] **Canonical `src/` root & independent runtime checks:** `lib/` is deleted with no shims; `pyproject.toml` declares exactly two top-level packages (`med_assets`, `assetkit`) under `src/`; `docs/WORKFLOW.md` reflects `src/`. Verify all three distinct runtimes independently:
  1. clean wheel build and install outside the checkout (`setuptools` package discovery includes `med_assets.ultrasound`),
  2. Gallery's isolated build fixture ([tests/test_model_survey_framework.py](../../../tests/test_model_survey_framework.py)) without loading `assetkit`/Pydantic, and
  3. a representative headless Blender recipe (plus `mesh_topology` SciPy callers).
- [x] **Narrow ultrasound contracts & acyclic dependencies:** `src/med_assets/ultrasound/` owns catalog I/O, publication rules, and review validation with zero `assetkit`/`pydantic` imports, used by all maintained callers without relocating case-specific assembly out of `experiments/`.
- [x] **Teaching contract preserved:** Lightweight register reading/locking stays free of `assetkit`/Pydantic; promotion, stale-plan rejection, and interrupted-write recovery pass across both entry points.
- [x] **Repository gates:** `uv run python tools/verify.py offline`, `uv run pytest src/assetkit/tests -q`, and `uv run pre-commit run` pass.

## Local delivery

Independent Astra High review returned **Go** on staged patch `94dd9038` over `4a49a0c5`. The current Worked receipt is `5421bc98a5dfda970cc66d872c039353f24d4d01b9296ba7f55195687e4da20b`. Fresh assembly and restore matched all 9,901 routes and 2,700 archive members against `23465228`. The restore rejected a modified shared contract before creating output. The exact Wave 5B receipt, catalog and two archives were rebuilt from `23465228`. Both campaign rollback anchors remain available.

The external wheel, isolated Gallery build fixture, pinned Blender nuchal recipe and witnesses, SciPy mesh preflight and both teaching entry points passed. Pre-commit required an import-order correction with a fresh Ruff cache. The current acceptance uses three runtimes after `4a49a0c5` retired the FDI31 workflow and tests. The former sparse runtime also passed locally against retained objects from the verified Gallery release.

[Independent review](../../../.artifacts/repository-compaction/RGC-008/independent/README.md) · [Builder evidence and repaired documentation](../../../.artifacts/repository-compaction/RGC-008/builder/README.md) · [Final staged gate receipt](../../../.artifacts/repository-compaction/RGC-008/closeout-gates/receipt.json)
