---
description: Compact repository file count, JSON/script LOC, governance formats, and Git LFS footprint while preserving provenance and recovery.
scope: multi-session repository compaction and governance
status: stable
last_update: 2026-12-02
document_class: coordination
---

# Repository compaction and governance campaign

**Active branch** · `refactor/repository-compaction` (branched from `main@23465228`) · **Orchestrator handoff** · [repository-compaction-handoff.md](repository-compaction-handoff.md)

## Destination

Keep Git for compact, human-reviewable intent, canonical governance contracts, shared tooling under `src/`, and active working assets. Use pinned [Object Library](../../transport/README.md#artifact-backups) collections or verified Gallery recovery for cold material with a named use.

This campaign extends the Lean Hybrid storage policy established in [AG-GAL-034](../work-items/items/AG-GAL-034-compact-lfs-and-repo-hygiene.md) and [AG-GAL-035](../work-items/items/AG-GAL-035-retire-cold-masters-from-gallery-lfs.md) from binary guardrails to repository-wide library layout, file count, LOC, governance format, script reuse, and repeatable dry-run R2 archival.

## Execution authorization

On 2026-12-02 the lead opened Phase B and moved human review to campaign closeout. The orchestrator can advance through the approved slices after independent verification, apply independently approved exact Object Library plans, and retire independently approved tracked paths under the retention policy. Record each decision and present the evidence together at closeout. Escalate unresolved rights, source, recovery, tolerance or scope conflicts. Git pushes, merges, Gallery Site writes, remote object deletion and history rewrites remain outside this authorization.

## Baseline (`main@23465228`, 2026-12-02)

Refreshed on `refactor/repository-compaction` at `23465228` after Wave 5 landed on `main` (with [RGC-001](../work-items/items/RGC-001-repo-bloat-guardrails.md) already `done` and `transport/repo-hygiene.json` active):

| Metric | Baseline (`23465228`) | Notes |
| --- | ---: | --- |
| Total tracked files | 6,718 | 4,092 plain Git + 2,626 Git LFS (all 2,626 LFS paths locally hydrated) |
| Legacy hygiene exemptions (`transport/repo-hygiene.json`) | 509 entries | `legacyText`: 46 (10 in immutable `sources/imports/SHA256SUMS`), `legacySvg`: 9 (4 in `reviews/`), `legacyRecordsPython`: 38, `legacyReviewPng`: 333, `legacyJpeg`: 83 (0 in `SHA256SUMS`, 9.7 MB) |
| `worked_slicer` visit declarations | 32 visits | 11 Wave 5B visits still `v=1` (`32,374` LOC); 21 Wave 5C–5E visits already `v=2` |
| Large governance ledgers | 24,190 LOC | `delivery-index.json` (11,409 LOC), `library-admission.json` (7,136 LOC), `current-assessments.json` (5,645 LOC) |
| Ultrasound development witness tree | 1,199 files | Tracked under `experiments/ultrasound-sweep/development/` |
| `reviews/` LFS stills | 616 files | `257` uncompressed `.png` + `359` `.webp` |
| Duplicate LFS OIDs | 56 OIDs | `68` extra paths (many inside `experiments/ultrasound-sweep/development/`) |
| Python scripts in `records/` | 38 files | `37` Wave 1–2B and Wave 4 ultrasound scripts + `1` teaching coverage command at baseline |
| Shared Python library roots | 2 roots | `src/assetkit/` + `lib/med_assets/` (22 modules, 0 `assetkit`/`pydantic` imports) |

## Settled decisions (2026-12-02)

1. **Behavior-preserving scope on `refactor/repository-compaction`:** Execute Phases A–C (`RGC-008`, `RGC-002`, `RGC-009`, `RGC-003`, `RGC-004`, `RGC-005`, `RGC-006`). Defer [RGC-007](../work-items/items/RGC-007-canonical-body-exteriors-and-posture-transforms.md) (runtime canonical body exteriors and posture deformation) to its own dedicated follow-up branch/campaign.
2. **Canonical `src/` root without shims (`RGC-008`):** Relocate `lib/med_assets/` → `src/med_assets/`, retire `lib/` with no shims, and group the three narrow ultrasound contracts under `src/med_assets/ultrasound/` (two top-level packages: `med_assets` and `assetkit`).
3. **Wave 5B `v1` → `v2` & Worked receipt re-seal (`RGC-008`, `RGC-002`):** Convert all 11 Wave 5B `visit.json` files to `v2` and re-seal the canonical Worked receipt in place, proving bit-identical delivered routes and playback member hashes against `main@23465228` (retaining `main@23465228` and Wave 5 commit `bc7685d4` as rollback anchors).
4. **Sorted 1-entry-per-line valid `.json` (`RGC-002`):** Standardize `delivery-index.json`, `current-assessments.json`, and `library-admission.json` on valid sorted 1-entry-per-line `.json` (no `.jsonl`, no filename/parser churn).
5. **Dual-format dry-run gated R2 archival (`RGC-009` + Phase B):** Build `transport/tools/archive_collection.py` (`plan` read-only JSON + Markdown dry-run → `astra-high` audit → hash-pinned `apply` upload, anonymous readback, and fresh `restore_collection.py` restore). The campaign authorization above covers independently approved plans. Human review follows at closeout.
6. **Immutable import ledger & lossless active review plates (`RGC-004`):** Preserve every path in `sources/imports/SHA256SUMS` in place (591 at baseline, including 10 legacy text exemptions). Transcode active retained review `.png` plates to lossless `.webp`. Classify closed plain-Git `.jpg` files by retention need and LFS-migrate remaining active `.jpg` files so `legacyJpeg` drops to `0`.
7. **Bounded `models/` script consolidation (`RGC-006`):** Drive `records/` `.py` to `0`, prune `r01..rN-1` recipe scripts whose exports were archived in `RGC-005`, extract up to 3 shared parameterized runners under `src/med_assets/` + `tools/` proven on 2–3 representative active packages, and leave frozen working legacy recipes untouched.

## Retention decisions

Apply the [repository retention policy](../../docs/WORKFLOW.md#retention) to each review finding, checkpoint or group of related trials. Name the current use or the specific future work that needs it. A teaching claim, published route, required rebuild, rollback commitment or source obligation qualifies. A work-item number is optional. Workbench links and directory scans identify readers to inspect.

| Decision | What to keep or change |
| --- | --- |
| Keep in the checkout | Keep the evidence needed for the named use. For a static comparison this may be the finding, exact revision and one before/after pair. Keep the sequence when the finding depends on motion, ordering or variation. |
| Keep recoverable | If a named use needs the bytes only occasionally, keep their identity, provenance and verified recovery route. Public cold backups follow the Object Library gate. |
| Dispose without a new backup | When the use has ended, list the exact paths by group, why the use ended and which links or readers must change. Obtain independent Go on the exact list before removal. Migrate or retire their readers in the same change. |

Phase B savings are forecasts. Report tracked paths removed, the net reduction in unique LFS bytes needed by a fresh checkout (count each OID once per revision), and why each retained group is needed. Phase B can pass below forecast once every eligible group is accounted for and the functional and recovery checks pass.

## Execution sequence

Run independent verification and commit each approved slice locally. For Phase B archive batches, record a pre-upload Go bound to the exact dry-run `plan.md` and `planSha256`.

| Phase | Slice order | Status | Target payoff & gate |
| --- | --- | --- | --- |
| **Prerequisite** | [RGC-001 · Repository bloat and hygiene guardrails](../work-items/items/RGC-001-repo-bloat-guardrails.md) | `done` | Automated hygiene policy (`transport/repo-hygiene.json`) & APFS clone cache live on `main@23465228` |
| **Phase A · Code & format foundation** *(zero uploads)* | 1. [RGC-008 · Consolidate `src/` library root and shared ultrasound contracts](../work-items/items/RGC-008-consolidate-src-libraries-and-ultrasound-contracts.md)<br>2. [RGC-002 · Compact visit and governance formats](../work-items/items/RGC-002-compact-visit-and-governance-formats.md) | `done` | Retire `lib/`, establish `src/med_assets/ultrasound/`, convert 11 Wave 5B visits to `v2`, compact 3 governance ledgers, re-seal Worked receipt against `23465228`. **Lead Go recorded.** |
| **Phase B · Dry-run gated R2 archival & LFS compaction** | B.0 [RGC-009 · Reusable R2 Object Library backup scaffold](../work-items/items/RGC-009-r2-collection-backup-scaffold.md)<br>B.1 [RGC-003 · Archive ultrasound development witnesses](../work-items/items/RGC-003-archive-ultrasound-development-witnesses.md)<br>B.2 [RGC-004 · Compact review stills and legacy JSON audit dumps](../work-items/items/RGC-004-compact-review-stills-and-audit-dumps.md)<br>B.3 [RGC-005 · Unchain and prune superseded model GLBs in LFS](../work-items/items/RGC-005-unchain-and-prune-superseded-lfs-glbs.md) | `done` | Repeatable `archive_collection.py` (`plan` JSON+MD → independent audit → `apply`), forecast of 1,150 fewer LFS paths and 300 MiB saved, `legacyJpeg` → `0`, schema-validated external AssetKit recovery pins. **Independent Go per backup batch and slice.** |
| **Phase C · Script retirement & shared runners** | [RGC-006 · Consolidate per-asset recipe and campaign scripts](../work-items/items/RGC-006-consolidate-recipe-and-campaign-scripts.md) | `done` | Zero `.py` under `records/` (`legacyRecordsPython` → `0`), prune `RGC-005`-archived revision scripts, extract <= 3 shared runners under `src/med_assets/` + `tools/` proven on 2–3 active packages. **Independent Go and final human review.** |
| **Deferred (separate branch/campaign)** | [RGC-007 · Shared canonical body exteriors and runtime posture transforms](../work-items/items/RGC-007-canonical-body-exteriors-and-posture-transforms.md) | `deferred` | Runtime exterior transform/deformation architecture across breast/axilla/pregnancy/adult sweeps — intentionally separated from behavior-preserving compaction. |

## Local slice results

- **RGC-008 · Go.** `src/med_assets/` now owns the shared toolkit and its ultrasound contracts. The current Worked receipt changed only input identities. A fresh replay verified all baseline routes and archive members. The separate FDI31 workflow retirement at `4a49a0c5` left three required runtime checks for this slice. [Slice results](../work-items/items/RGC-008-consolidate-src-libraries-and-ultrasound-contracts.md#local-delivery)

- **RGC-002 · Go.** The 11 Wave 5B visits use `v2`. Expanded inputs, served acquisition payloads and all canonical Worked route and archive identities matched `23465228`. The three compact ledgers preserve parsed content and array order. The formatter and maintained writers enforce the same format. [Slice results](../work-items/items/RGC-002-compact-visit-and-governance-formats.md#local-delivery)

- **RGC-009 · Go.** The Object Library scaffold emits deterministic, hash-pinned plans and verifies anonymous readback and fresh recovery before recording a collection. Checked with real repository dry runs and mocked uploads. [Slice results](../work-items/items/RGC-009-r2-collection-backup-scaffold.md#local-delivery)

- **RGC-003 · Go.** Verified anonymous recovery for seven Development trial renders and retired eleven obsolete witnesses. The shared review assembly, Gallery and Workbench preserved the surviving payloads and addresses. The full inventory accounts for the remaining named, restricted and unresolved witnesses. [Slice results](../work-items/items/RGC-003-archive-ultrasound-development-witnesses.md#local-delivery)

- **RGC-004 · Go.** Replaced 64 PNG masters with pixel-identical WebPs, moved 83 JPEGs and four SVGs to same-byte LFS, and archived the original heart and lymph frame ledger after verified anonymous recovery. All published routes and protected imports retained their identities. The net reduction is about 8.4 MiB of unique LFS checkout bytes. [Slice results](../work-items/items/RGC-004-compact-review-stills-and-audit-dumps.md#local-delivery)

- **RGC-005 · Go.** Seven historical GLBs now use exact Gallery recovery, two redundant pregnancy witness paths share verified bytes, and AssetKit validates source-only archive and Gallery locators. The slice saved about 14.5 MiB of unique LFS checkout bytes. [Slice results](../work-items/items/RGC-005-unchain-and-prune-superseded-lfs-glbs.md#local-delivery)

- **RGC-006 · Go.** Moved or consolidated 12 maintained script inputs, retired 26 historical scripts and cleared all 38 Python exemptions. Both owner recipes reproduced exact maternal meshes through the shared runner. The final Gallery candidate retained all 11,718 current route identities. [Slice results](../work-items/items/RGC-006-consolidate-recipe-and-campaign-scripts.md#local-delivery)

### Phase A · Lead Go recorded

Both slices passed independent review and the repository gates. The lead approved the boundary at `eaec3a53`. Phase B starts with RGC-009.

| Measure | Baseline `23465228` | After Phase A |
| --- | ---: | ---: |
| Wave 5B visit lines | 32,374 | 6,429 |
| Governance ledger lines | 24,190 | 1,773 |
| Legacy text exemptions | 46 | 41 |
| Unique LFS checkout bytes | 1,240,852,993 | 1,240,852,993 |
| Tracked Python files under `records/` | 38 | 38 |

Phase A retained the delivered playback bytes and all import-ledger paths. Archive and script decisions remain in their own phases. [Phase A metrics and commit identities](../../.artifacts/repository-compaction/phase-a-metrics.json)

## Boundaries and authorization

- **No published Git history rewrite** (`main` and `codex/ultrasound-anatomy-wave-5` remain untouched; pruning removes paths from `HEAD` on `refactor/repository-compaction`).
- Preserve the [Wave 5B seal and rollback evidence](ultrasound-refinement/wave-5b/README.md), immutable [import provenance](../../docs/WORKFLOW.md#import-and-source-integrity) (`sources/imports/SHA256SUMS`), published Gallery URLs, and AssetKit and teaching review contracts.
- **Object Library checks:** Every backup requires `archive_collection.py plan` (`plan.json` + `plan.md`), independent pre-upload Go on `planSha256`, verified anonymous readback, and fresh `restore_collection.py` restore before tracked path retirement. `git push`, Gallery Site R2 writes, and merge to `main` always require separate human authorization.

## Final human review

All seven scoped slices passed independent review. The [local campaign packet](../../.artifacts/repository-compaction/campaign-closeout.md) binds the checkout metrics and final gates to each commit. It links the exact archive and retirement approvals, the Gallery and Workbench checks, and the retained evidence. The branch is ready for final human review.

### Post-closeout route audit and archive repair

The seven-slice packet ends at `f8e059ac`. The integration tip `23805077`
passed offline and hydrated payload verification. At that tip, 157 indexed
Gallery routes had source paths, all absent from Git, and no `deliveryOnly`
flag. The audit covered that entire set because the proposed 69-row selection
had no accompanying path list.

A local release omitted 34 standalone Workshop base-color and normal PNG
downloads. The 17 source GLBs recover all 34 PNGs at their original hashes.
The finished trial saved **21.7 MiB** across the packs including offline HTML.
All 11,684 surviving route records, the study catalog and compiled Library
matched the control. Both local previews and the Worker delivery module
exercised the removed URLs and the 18 retained Workshop GLB downloads.
The candidate passed the Library browser suite. This first trial at
`101ec00c` changed only the local build overlay.

The first trial retained 123 other routes, including 64 original PNG addresses required by
display-master restoration, 14 display derivatives, two documented direct
downloads, 37 archive-backed review or replay inputs, four Cardiac Atlas
files and two dental replay fonts. See the [row-level audit and verification](../../.artifacts/compaction-followup/README.md).

New archive plans identify digest-bound ultrasound witnesses and keep their
chunks separate from general recovery files. The current Worked receipt
records the reader change. Fresh freeze and restore matched the previous
catalog, all three ZIPs and 9,901 playback routes. The original closeout
and rollback receipts retain their historical revisions.

### Canonical Gallery route reduction

The next local candidate removes 307 download addresses from the source
delivery index. Compared with the sealed RGC-006 control, the finished
release saves **195.7 MiB (12.2%)** in packs including the offline HTML.
The 11,411 surviving routes match their original metadata. All 938 indexed
downloads served the original bytes. The generated Worker returned 404 for
GET, HEAD and PUT at each removed address.

| Downloads retired | Count | Recovery or remaining use |
| --- | ---: | --- |
| Workshop base-color and normal maps | 34 | The 17 source models embed the exact PNGs. |
| Formerly held downloads with absent Git paths | 34 | HRA and historical review collections restore the original bytes. Cardiac Atlas geometry and textures recover from gzip and GLB. Dental replay reads the shared fonts. |
| Downloads with tracked sources | 239 | Keep the package files for replay and evidence. The largest groups are local review witnesses, synthetic cardiac imaging files, and the dental replay soundtrack. |

The candidate keeps all 64 original PNG download addresses required by
display restoration, the four dynamically addressed dental films, and
the two adrenal fallback portraits. Three other native grayscale PNGs
retain their original encodings and package paths. RGC-004 preserved their
Gallery addresses for its migration. This later selection retires those addresses.

The [dental V3 README](../../models/dental-root-support/v3/README.md)
describes the original private PR. Build 14 and 16 source indexes subsequently
admitted its matched V2/V3 comparison PNG. The candidate removes that
address while preserving the review package. The [Heart Slice route
guide](../../docs/gallery/routes-and-api.md#page-links) clarifies the former
viewer described by the pinned synthetic-imaging import.

The previous 269-row estimate came without a path list. This audit covered
all 773 indexed rows with a tracked source and distinguished dynamic reads
from local file dependencies. The exact route decisions, release identities
and verification are in the [local follow-up evidence](../../.artifacts/compaction-expanded/README.md).
The source change applies to ordinary candidate builds. Hosted releases and
previously published packs retain their separate publication and recovery records.

Five historical build directories were retired after full reconstruction
from the sealed RGC-006 control and a 215 MiB recovery bundle. Net historical
scratch directory usage fell about 8.4 GiB. The [recovery map](../../.artifacts/compaction-expanded/scratch/README.md)
supersedes the earlier duplicate-build locations and includes verified restore
commands. The control and Worked replay inputs remain available.
