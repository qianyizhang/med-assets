---
description: Compact repository file count, JSON/script LOC, governance formats, and Git LFS footprint while preserving provenance and recovery.
scope: multi-session repository compaction and governance
status: draft
last_update: 2026-12-02
document_class: coordination
---

# Repository compaction and governance campaign

## Destination

Keep Git for compact, human-reviewable intent, canonical governance contracts, shared tooling, and active working assets. Keep cold witness sets, superseded revisions, and bulk measurement dumps in pinned [R2 Object Library](../../transport/README.md#artifact-backups) collections or verified Gallery hash recovery rather than live Git or Git LFS paths.

This campaign extends the Lean Hybrid storage policy established in [AG-GAL-034](../work-items/items/AG-GAL-034-compact-lfs-and-repo-hygiene.md) and [AG-GAL-035](../work-items/items/AG-GAL-035-retire-cold-masters-from-gallery-lfs.md) from binary guardrails to repository-wide file count, LOC, governance format, script reuse, and local scratch cloning.

## Baseline (2026-12-01)

Surveyed on `codex/ultrasound-anatomy-wave-5` at `1eab0080` (with Wave 5B Batch 2 unstaged):

| Metric | Baseline | Primary driver |
| --- | ---: | --- |
| Total tracked files | 6,158 | 3,777 plain Git + 2,381 Git LFS (core platform `src/`, `lib/`, `tools/`, `transport/`, `tests/`, `docs/` is 197 files / 3.2%) |
| Plain-Git text LOC | 854,624 | `.json` is **613,126 LOC** (71.7% across 1,389 files); `.py` is 112,831 LOC (847 files); `.md` is 26,884 LOC (677 files) |
| Plain-Git un-LFS'd binaries | 24.3 MB | 83 `.jpg` (9.93 MB), 337 `.svg` (10.65 MB, incl. 4 review SVGs = 4.4 MB), 6 `.gz`/`.br` (3.68 MB) |
| Git LFS inventory | 2,381 paths · 1,169.7 MiB | 2,322 distinct OIDs (59 duplicate-path pointers); **+400 paths (+98.3 MiB) vs `main`** (295 under `experiments/ultrasound-sweep/development/`) |
| Witness & review stills in LFS | 1,951 files · 275.0 MiB | 82% of LFS file count: 978 images under `experiments/ultrasound-sweep/development/` (46.5 MiB) + 401 asset-review stills (165.7 MiB, incl. 257 uncompressed `.png`) |
| Multi-revision model GLBs in LFS | 112 GLBs · 400.4 MiB | 43 of 61 model packages carry >1 GLB because historical intermediate exports chain as live `asset.record.json` sources |
| Per-asset / campaign Python scripts | ~700 files · ~90k LOC | 344 `.py` in `models/` (`67 build.py`, `67 rebuild.py`, `45 render.py`), 72 in `assemblies/`, 55 in `reviews/`, 38 in `records/` |
| Wave 5B local scratch duplication | ~11.6 GiB unique APFS | Wave 5B overlay runs omitted `--portable`, re-exporting ~560–630 MiB uncloned players per smoke/candidate/replay tree |

## Governance strategy

1. **Separate authored intent from telemetry and generated indexes.** Author compact declarative records in Git (`asset.record.json`, `library-admission.json`, compact teaching ledger, compact `visit.json`). Keep generated indexes (`delivery-index.json`, `current-assessments.json`) compact (1 entry per line or build-time derived) and archive bulk raw dumps (`frame-results.json`, per-vertex/per-frame QA dumps) to R2 with a compact summary + digest in Git per [audit-dump retention](../../docs/WORKFLOW.md#retention).
2. **Use compact, diffable encodings for dense structured data.** Hoist repeated per-chapter defaults and serialize dense arrays/rows compactly (inline vectors or JSONL/CSV) instead of 2-space pretty-printing every scalar across thousands of lines.
3. **Parameterize shared runners instead of cloning scripts.** Shared render, clay-plate, verification, and witness code belongs in `tools/` or `lib/med_assets/`, driven by small declarative package recipes. Keep `records/` strictly for decisions, status, and concise evidence links—no `.py` scripts.
4. **Decouple live Git LFS from cold witnesses and chained checkpoints.** Verify closed development/review witness sets against pinned R2 archive manifests rather than keeping ~1,000+ stills in live Git. Allow `asset.record.json` historical `sources` to pin verified R2 or Gallery hash locators so superseded GLB checkpoints can retire without breaking provenance.
5. **Clone by default in local scratch workflows.** Require APFS copy-on-write cloning (`--portable` / `copy_tree`) for local overlay and replay runs unless a clean-export check is explicitly under test.

## Work sequence

Each item is bounded, independently verifiable, and keeps its own acceptance criteria and status ledger.

| Wave | Focus | Work items | Target payoff |
| --- | --- | --- | --- |
| **1 · Guardrails & compact formats** | Prevent growth in Wave 5C and later work. Start with indexed guardrails, the verified clone cache, and forward-only compact authoring. | [RGC-001 · Repository bloat and hygiene guardrails](../work-items/items/RGC-001-repo-bloat-guardrails.md) · [RGC-002 · Compact visit and governance formats](../work-items/items/RGC-002-compact-visit-and-governance-formats.md) | Preserve Wave 5B source identities. Use compact declarations and a verified APFS clone by default for the new pilot. [Scoped decision and proof](ultrasound-refinement/wave-5c/pretrial.md#phase-0) |
| **2 · Cold witness & review compaction** | Archive closed witness floods, PNG review stills, and legacy raw JSON dumps to R2 | [RGC-003 · Archive ultrasound development witnesses](../work-items/items/RGC-003-archive-ultrasound-development-witnesses.md) · [RGC-004 · Compact review stills and legacy JSON audit dumps](../work-items/items/RGC-004-compact-review-stills-and-audit-dumps.md) | ~1,150–1,350 fewer LFS files (`-170–200 MiB`), ~180k+ fewer JSON LOC |
| **3 · Superseded LFS GLBs & script consolidation** | Break intermediate GLB source chains, consolidate `src/` libraries, and retire copied scripts | [RGC-005 · Unchain and prune superseded model GLBs in LFS](../work-items/items/RGC-005-unchain-and-prune-superseded-lfs-glbs.md) · [RGC-006 · Consolidate per-asset recipe and campaign scripts](../work-items/items/RGC-006-consolidate-recipe-and-campaign-scripts.md) · [RGC-008 · Consolidate `src/` library root and shared ultrasound contracts](../work-items/items/RGC-008-consolidate-src-libraries-and-ultrasound-contracts.md) | ~50–70 fewer LFS GLBs (`-150–250 MiB`), `-59` duplicate LFS paths, retire 38 `records/` scripts + unified `src/` libraries and shared ultrasound contracts |
| **4 · Canonical body exteriors (post-Wave-5)** | Replace posture-baked `torso` / `skin` copies with shared canonical exteriors + runtime transform/deformation | [RGC-007 · Shared canonical body exteriors and runtime posture transforms](../work-items/items/RGC-007-canonical-body-exteriors-and-posture-transforms.md) | Collapse `19` `torso.mesh` (`40.15 MiB`), `14` `models/skin/` (`37.12 MiB`), and supine/native breast exterior duplication (`-35–50 MiB` LFS) without re-authoring tiny organ meshes |

## Boundaries and authorization

- **No published Git history rewrite** (`main` remains untouched; pruning removes paths from `HEAD` and future checkouts).
- Preserve the [Wave 5B seal and rollback evidence](ultrasound-refinement/wave-5b/README.md), immutable [import provenance](../../docs/WORKFLOW.md#import-and-source-integrity), published Gallery URLs, and AssetKit and teaching review contracts.
- **Explicit gates before retirement:** Every LFS or archive retirement requires `uv run python tools/verify.py retained <path>`, verified full-byte recovery (R2 Object Library readback or Gallery hash readback), passing `offline` and `payload-integrity` gates, and explicit maintainer authorization for uploads, deletions, or merges.
