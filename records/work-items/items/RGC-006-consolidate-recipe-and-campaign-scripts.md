---
description: Retire closed one-off campaign Python scripts under records/ and consolidate repeated per-asset model recipe boilerplate into shared parameterized runners.
scope: repository compaction and maintainability
status: stable
last_update: 2026-12-01
document_class: work_record
work_id: RGC-006
work_status: ready
work_kind: build
added: 2026-12-01
tags: repository
depends_on: RGC-001
---

# RGC-006 · Consolidate per-asset recipe and campaign scripts

**Campaign** · [Repository compaction and governance](../../campaigns/repository-compaction.md)

## Intent

Of the `847` tracked Python files (`112,831` LOC), only `98` (`22.2k` LOC) belong to shared platform/site/transport packages (`src/`, `lib/`, `tools/`, `transport/`, `sites/`). The remaining ~700 scripts are largely per-asset or per-wave copies (`344` in `models/`, including `67 build.py`, `67 rebuild.py`, `45 render.py`, `19 check.py`, `17 plates.py`; `72` in `assemblies/`; `55` in `reviews/`; `38` inside `records/campaigns/`). Consolidate shared mechanics so new assets declare parameters instead of cloning scripts.

## Scope

1. **Retire closed scripts in `records/` (`38` `.py` files, `7,446` LOC):**
   - Audit every `.py` file under `records/campaigns/` for active callers/tests (e.g., move `records/campaigns/teaching-asset-review/coverage.py` to `tools/` or `src/assetkit/` and update `tests/test_teaching_review_coverage.py`).
   - Retire closed Wave 1–2a one-off `measure.py`, `witnesses.py`, `render_clay.py`, and trial scripts whose outcomes are already recorded in their campaign ledgers (Git history preserves exact historical replay).
2. **Consolidate repeated model/review recipe boilerplate:**
   - Identify the highest-frequency repeated patterns across `models/` (`render.py`, `plates.py`, `check.py`, `reduce.py`, `rebuild.py`) and extract parameterized shared runners under `tools/` / `lib/med_assets/` (building on existing `tools/rebuild_asset.py` and `tools/rebuild_mesh.py`).
   - Retire superseded `r01..rN-1` scripts whose exports were archived under `RGC-005`, keeping active package recipes small and declarative.

## Acceptance

- [ ] Zero `.py` files remain under `records/`, with active tested utilities migrated to their owning code package and `RGC-001` exemptions removed.
- [ ] Shared parameterized runner(s) cover common clay-render / check / decimation / export flows for new revisions, documented in [docs/WORKFLOW.md](../../../docs/WORKFLOW.md#maintaining-an-asset).
- [ ] Migrated active recipes reproduce exact outputs or declared geometry/pixel tolerances; `tools/verify_recipe_dependencies.py`, `uv run python tools/verify.py offline`, and `uv run pytest src/assetkit/tests -q` pass.
