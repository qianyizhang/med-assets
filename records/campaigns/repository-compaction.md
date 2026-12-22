---
description: Compact repository file count, JSON/script LOC, governance formats, and Git LFS footprint while preserving provenance and recovery.
scope: multi-session repository compaction and governance
status: stable
last_update: 2026-12-22
document_class: coordination
---

# Repository compaction and governance campaign

Phases A–C closed on `refactor/repository-compaction`. See the [slice results](#local-slice-results) and [final review](#final-human-review). [RGC-007](../work-items/items/RGC-007-canonical-body-exteriors-and-posture-transforms.md) records the subsequent shared exterior work.

## Execution authorization

The December 2 authorization covered only the completed campaign. Follow the [current storage and approval rules](../../transport/README.md#artifact-backups) for new work.

## Baseline (`main@23465228`, 2026-12-02)

Refreshed on `refactor/repository-compaction` at `23465228` after Wave 5 landed on `main` (with [RGC-001](https://github.com/qianyizhang/med-assets/blob/be45a4cb0c4635b818898196f8f45e5054edd6df/records/work-items/items/RGC-001-repo-bloat-guardrails.md) already `done` and `transport/repo-hygiene.json` active):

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

The [hygiene checks](https://github.com/qianyizhang/med-assets/blob/be45a4cb0c4635b818898196f8f45e5054edd6df/records/work-items/items/RGC-001-repo-bloat-guardrails.md) preceded this campaign. The [original decisions](https://github.com/qianyizhang/med-assets/blob/be45a4cb0c4635b818898196f8f45e5054edd6df/records/campaigns/repository-compaction.md#settled-decisions-2026-12-02) record the scope and rationale for each slice.

## Retention decisions

Keep the evidence that explains a decision. A matched pair can establish a static comparison. Motion and ordering claims need their sequence. The [original review rules](https://github.com/qianyizhang/med-assets/blob/be45a4cb0c4635b818898196f8f45e5054edd6df/records/campaigns/repository-compaction.md#retention-decisions) applied to this campaign. Follow the [current retention policy](../../docs/WORKFLOW.md#retention) for new work.

The [original sequence](https://github.com/qianyizhang/med-assets/blob/be45a4cb0c4635b818898196f8f45e5054edd6df/records/campaigns/repository-compaction.md#execution-sequence) records the phase boundaries and acceptance criteria.

## Local slice results

RGC-001 established the [repository limits](../../transport/repo-hygiene.json). Check consumers and verify recovery before cutting an oversized payload. The [shared body exterior review](../work-items/items/RGC-007-canonical-body-exteriors-and-posture-transforms.md) retains its acquisition and placement evidence.

- **RGC-008 · Go.** `src/med_assets/` now owns the shared toolkit and its ultrasound contracts. The current Worked receipt changed only input identities. A fresh replay verified all baseline routes and archive members. The separate FDI31 workflow retirement at `4a49a0c5` left three required runtime checks for this slice. [Slice results](https://github.com/qianyizhang/med-assets/blob/be45a4cb0c4635b818898196f8f45e5054edd6df/records/work-items/items/RGC-008-consolidate-src-libraries-and-ultrasound-contracts.md#local-delivery)

- **RGC-002 · Go.** The 11 Wave 5B visits use `v2`. Expanded inputs, served acquisition payloads and all canonical Worked route and archive identities matched `23465228`. The three compact ledgers preserve parsed content and array order. The formatter and maintained writers enforce the same format. [Slice results](https://github.com/qianyizhang/med-assets/blob/be45a4cb0c4635b818898196f8f45e5054edd6df/records/work-items/items/RGC-002-compact-visit-and-governance-formats.md#local-delivery)

- **RGC-009 · Go.** The Object Library scaffold emits deterministic, hash-pinned plans and verifies anonymous readback and fresh recovery before recording a collection. Checked with real repository dry runs and mocked uploads. [Slice results](https://github.com/qianyizhang/med-assets/blob/be45a4cb0c4635b818898196f8f45e5054edd6df/records/work-items/items/RGC-009-r2-collection-backup-scaffold.md#local-delivery)

- **RGC-003 · Go.** Verified anonymous recovery for seven Development trial renders and retired eleven obsolete witnesses. The shared review assembly, Gallery and Workbench preserved the surviving payloads and addresses. The full inventory accounts for the remaining named, restricted and unresolved witnesses. [Slice results](https://github.com/qianyizhang/med-assets/blob/be45a4cb0c4635b818898196f8f45e5054edd6df/records/work-items/items/RGC-003-archive-ultrasound-development-witnesses.md#local-delivery)

- **RGC-004 · Go.** Replaced 64 PNG masters with pixel-identical WebPs, moved 83 JPEGs and four SVGs to same-byte LFS, and archived the original heart and lymph frame ledger after verified anonymous recovery. All published routes and protected imports retained their identities. The net reduction is about 8.4 MiB of unique LFS checkout bytes. [Slice results](https://github.com/qianyizhang/med-assets/blob/be45a4cb0c4635b818898196f8f45e5054edd6df/records/work-items/items/RGC-004-compact-review-stills-and-audit-dumps.md#local-delivery)

- **RGC-005 · Go.** Seven historical GLBs now use exact Gallery recovery, two redundant pregnancy witness paths share verified bytes, and AssetKit validates source-only archive and Gallery locators. The slice saved about 14.5 MiB of unique LFS checkout bytes. [Slice results](https://github.com/qianyizhang/med-assets/blob/be45a4cb0c4635b818898196f8f45e5054edd6df/records/work-items/items/RGC-005-unchain-and-prune-superseded-lfs-glbs.md#local-delivery)

- **RGC-006 · Go.** Moved or consolidated 12 maintained script inputs, retired 26 historical scripts and cleared all 38 Python exemptions. Both owner recipes reproduced exact maternal meshes through the shared runner. The final Gallery candidate retained all 11,718 current route identities. [Slice results](https://github.com/qianyizhang/med-assets/blob/be45a4cb0c4635b818898196f8f45e5054edd6df/records/work-items/items/RGC-006-consolidate-recipe-and-campaign-scripts.md#local-delivery)

### Phase A · Lead Go recorded

Both slices passed independent review and the repository gates. The lead approved the boundary at `eaec3a53`. Phase B started with RGC-009.

| Measure | Baseline `23465228` | After Phase A |
| --- | ---: | ---: |
| Wave 5B visit lines | 32,374 | 6,429 |
| Governance ledger lines | 24,190 | 1,773 |
| Legacy text exemptions | 46 | 41 |
| Unique LFS checkout bytes | 1,240,852,993 | 1,240,852,993 |
| Tracked Python files under `records/` | 38 | 38 |

Phase A retained the delivered playback bytes and all import-ledger paths. Archive and script decisions remain in their own phases. [Phase A metrics and commit identities](../../.artifacts/repository-compaction/phase-a-metrics.json)

The campaign preserved the [Wave 5B seal and rollback evidence](ultrasound-refinement/wave-5b/README.md), import records and published routes. The [retention policy](../../docs/WORKFLOW.md#retention) governs new retirements.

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

### Scratch closeout · 2026-12-22

The five historical Gallery builds replayed against the sealed RGC-006 control.
Retired their recovery map, two build archives and the superseded player, replay
and dependency copies. Test runs had left their own `current` links. Check which
launcher or receipt actually uses a build before keeping it. The active Workbench,
its reference baseline and both Wave 5B delivery controls remain available.
Use the [scratch policy](../../docs/WORKFLOW.md#scratch-workspaces) for the next run.

### Gallery history and recovery · 2026-12-22

The candidate retires the [Survey planning report and kidney trial](../../docs/gallery/use-cases/archive.md#retired-gallery-pages).
Use [Earlier revisions](../../docs/gallery/asset-library.md#browsing) for 22 superseded
revisions across 18 families. The blood cell edition still exposes its editable master.
Keep review and model identities separate from search visibility. Changing a
filename search must leave exact evidence, recipe inputs and downloads intact.

- **Checkout** · A fresh GitHub LFS fetch matched 24 original GLBs (146,711,872
  bytes). [On-demand hydration](../../transport/README.md#on-demand-gallery-revisions)
  restored all 24. That checkpoint retained the original pointers. The
  [next change](#tracked-assets-and-comparison-retirement--2026-12-22) replaced
  them with verified Object Library recovery.
- **Rollback** · Replaced the source adapter with the [frozen v10 rehearsal](../../sites/anatomy-gallery/README.md#replay-frozen-v10).
  The restored app passed Worker and Chrome checks on both test origins. All
  1,246 indexed assets resolved locally. The archive depends on the delivery
  and LFS caches.
- **Verification** · Base `f0993fdd`, implementation diff SHA-256
  `95c2c1a59250222ddb3665f1f344761113224e095f9b639e21d7ad8c3cdd186a`
  before this closeout. Payload integrity, AssetKit and the Gallery Library,
  collection and bronchial checks passed locally. After removing 771 MB of
  superseded pack cache entries, two compact builds agreed on HTML and manifest
  `c48c13cf9753c581f08259f873505f9396a52393b010ef1ba2bde4029d711835`.
  Replay with the [candidate builder and browser checks](../../sites/anatomy-gallery/README.md#restore-and-build-locally).
  No deployment or new teaching acceptance.

### Tracked assets and comparison retirement · 2026-12-22

Compared with `df449728`, `3feeb801` and the import update `0469ab43` remove
398 tracked files net and about 203 MB from a hydrated checkout. Git history
and remote LFS storage remain intact. No deployment or teaching decision changed.

- **Recover** · Seven [Object Library collections](../../transport/collection-archives.json)
  under `gallery-replay-and-wave5a` passed anonymous readback and restoration
  of 24 GLBs and 313 images. Plan SHA-256
  `8b1f3c14ef60e99efa81a224d2a61b93d7de9e0e9aab3650a8148fe54ce2e4c6`.
  [Model replay](../../transport/README.md#on-demand-gallery-revisions)
  reproduced the accepted liver GLB. [Heart export](../../heart/synthetic-imaging/beating-heart/imaging/README.md#files-and-reproducibility)
  matched all nine import hashes and the registration check.
- **Retire** · The [comparison audit](ultrasound-refinement/wave-5a/README.md#comparison-retirement)
  separates current tasks and recorded failures from 29 superseded comparisons.
  Workbench staged 268 Wave 5A images and omitted all 80 retired images. Keep
  the historical commits for the old Survey tools and [Worked migrations](../../experiments/ultrasound-sweep/gallery-worked/README.md#rebuild-the-canonical-local-packs).
  Use PR artifacts for supporting inspection media tied to a tested revision.
  A review link alone does not justify a runtime reader.
- **Verify** · Payload integrity and AssetKit passed, including the optional
  geometry test after restore. Two offline [Gallery builds](../../sites/anatomy-gallery/README.md#restore-and-build-locally)
  matched on HTML and manifest
  `d080664e0b010613ffeb7a7770f35cef4e6a9cf8dae81eecddcbfeb569578414`.
  Local Chrome covered Library downloads, teaching views, Worked exams,
  recovery and the frozen v10 rehearsal.
  Workbench Review, Playback and Assets passed with the comparison selector scoped
  to the approved revision and acquisition. Check the shared s1127 torso as
  one shape with distinct acquisition links. Expecting separate carotid and
  thyroid geometry would reinstate the retired fits.

### Historical review retirement

On 2026-12-22 the [PR #263 review](https://github.com/qianyizhang/med-assets/pull/263/artifacts)
took over 236 comparison images for 81 historical tasks. The current player no longer matches
the recorded recipes. The four findings files preserve 39 records and 167 images for defects,
incomplete ratings, exemplars, licensing and the earlier echo observation. They carry no
current qualification. Workbench now loads only mesh-bound reviews. The earlier pancreas
and thyroid cards left Gallery Development while the survey still checks their failures.

| Historical evidence | Verified PR artifacts |
| --- | --- |
| Vascular | [1](https://github.com/qianyizhang/med-assets/pull/263/artifacts/3) · [2](https://github.com/qianyizhang/med-assets/pull/263/artifacts/2) · [3](https://github.com/qianyizhang/med-assets/pull/263/artifacts/4) · [4](https://github.com/qianyizhang/med-assets/pull/263/artifacts/6) · [5](https://github.com/qianyizhang/med-assets/pull/263/artifacts/1) |
| Pregnancy | [1](https://github.com/qianyizhang/med-assets/pull/263/artifacts/5) · [2](https://github.com/qianyizhang/med-assets/pull/263/artifacts/7) · [3](https://github.com/qianyizhang/med-assets/pull/263/artifacts/9) · [4](https://github.com/qianyizhang/med-assets/pull/263/artifacts/8) · [5](https://github.com/qianyizhang/med-assets/pull/263/artifacts/10) · [6](https://github.com/qianyizhang/med-assets/pull/263/artifacts/12) · [7](https://github.com/qianyizhang/med-assets/pull/263/artifacts/11) · [8](https://github.com/qianyizhang/med-assets/pull/263/artifacts/13) · [9](https://github.com/qianyizhang/med-assets/pull/263/artifacts/15) · [10](https://github.com/qianyizhang/med-assets/pull/263/artifacts/14) |
| Organs | [1](https://github.com/qianyizhang/med-assets/pull/263/artifacts/16) |
| Inspection sheets | [#155](https://github.com/qianyizhang/med-assets/pull/155/artifacts/1) · [#158](https://github.com/qianyizhang/med-assets/pull/158/artifacts/1) · [#161](https://github.com/qianyizhang/med-assets/pull/161/artifacts/1) · [#163](https://github.com/qianyizhang/med-assets/pull/163/artifacts/1) · [#165](https://github.com/qianyizhang/med-assets/pull/165/artifacts/1) · [#167](https://github.com/qianyizhang/med-assets/pull/167/artifacts/1) · [#172](https://github.com/qianyizhang/med-assets/pull/172/artifacts/1) |

The seven inspection PRs hold 54 render files. The saved reports matched their source
PR heads and all 290 downloads matched the local SHA-256 digests before removal.
The packages retain teaching sheets, attribution and geometry checks.

The [earlier tree](https://github.com/qianyizhang/med-assets/tree/470bbfe4c5cadde2954a7f9d920600e84323c57a)
preserves the retired Wave 5C–5E inventory scripts, FDI31 viewer subset, kidney prototype
and Body Systems comparison definitions. [Worked playback](ultrasound-refinement/wave-5-closeout.md)
retains its current verification and holds. Only current Workbench part IDs resolve.

## Retiring batch review tools and per-sweep fits · 2026-12-22

GitHub accepted 11 historical inspection views (6.4 MB) on their original PR heads.
The [diaphragm study](https://github.com/qianyizhang/med-assets/pull/31/artifacts/1)
holds six, the [nasal cast](https://github.com/qianyizhang/med-assets/pull/71/artifacts/1)
holds two and the [pituitary baseline](https://github.com/qianyizhang/med-assets/pull/154/artifacts/1)
holds three. Current teaching views, source attribution and defect records remain in Git.

Use `uv run assetkit review check` for current teaching and `tours/` for local visit links.
The [earlier tree](https://github.com/qianyizhang/med-assets/tree/470bbfe4c5cadde2954a7f9d920600e84323c57a)
retains the campaign comparison tools, Wave 0 replay, optional Workbench batch viewer
and seven former skin fits. The shared [neck](../../models/skin/recipes/s1127-shared-r01/README.md)
and [abdomen](../../models/skin/recipes/s1233-shared-r01/README.md) recipes own current replay.
The neck reduction reproduced the accepted mesh and all six contact measurements.
Removing 33 local forwarding pages left the other 98 generated tour files unchanged.

## Assessment replay and inspection images · 2026-12-22

The [November review snapshot](https://github.com/qianyizhang/med-assets/tree/470bbfe4c5cadde2954a7f9d920600e84323c57a/reviews/teaching-assessments)
holds the original batch scripts. The accepted plates, measurements and decisions
stay with their owners. Active recipes share [camera framing](../../reviews/teaching-assessments/cameras.py)
and use the existing mesh operations directly.

The [Body Systems](../../reviews/body-systems/2026-11-20-surface-quality/README.md)
and [adrenal r04](../../reviews/endocrine-locator/adrenal-study-r04/README.md)
inspection views came from direct commits. Their original Git revision preserves
17 superseded views. The [r05 review](../../reviews/endocrine-locator/adrenal-study-r05/README.md)
uses the five pixel-identical lossless WebPs. Keep the original masters for lossy portraits.

## Imported originals · 2026-12-22

At `354559ad`, 100 LFS files matched the [original import hashes](../../sources/imports/SHA256SUMS).
The owner approved public backup plan `f8f9cf96820263fe9ebecf4045745b54943d4953f49354f305be8a14e9000658`
for the four unchanged [Blender sources](../../transport/README.md#editable-blender-sources).
The scope includes the animated atlas and grants no additional reuse rights.
Four independent ZIPs (78 MB) restored all four original paths and hashes from anonymous
Object Library downloads. A second sync reused every object. This removes 145 MB from
a hydrated checkout. Original import records and Gallery download identities stay fixed.

Of the remaining 96 imports (108.6 MB), 36 already ship through Gallery.
After retiring the historical sheets and reproducing every UV diagram, 60 imports
(102.3 MB) remain in LFS. The [original import](https://github.com/qianyizhang/med-assets/tree/82bc1c6bb32aae9da3392c995df212b7edb098fc/body/2d-v4/whole-body-anatomy-v4-spatial)
preserves the complete validation report and checksum list. A fresh GitHub LFS
fetch verified all 18 sheets against the import ledger.

| Files | MB | Use and decision |
| ---: | ---: | --- |
| 22 | 86.86 | Workshop, diaphragm and atlas meshes. Keep active Gallery and replay inputs. |
| 10 | 7.41 | Cardiac Atlas RAS-mm STLs. Retain issued downloads. |
| 4 | 0.99 | Two breathing end phases and two synthetic heart views. Retain issued downloads. |
| 18 | 2.90 | Workshop and heart roughness maps. Keep for baked materials. |
| 18 | 2.25 | [UV diagrams](../../transport/README.md#uv-layouts). Regenerate on demand from the frozen meshes. All 18 matched the original PNG hashes. |
| 18 | 4.00 | [Spatial review](../../body/2d-v4/whole-body-anatomy-v4-spatial/README.md#review-and-historical-identities). Retired the sheets and file inventory. Kept the dated findings and geometry checks. |
| 6 | 4.20 | [Synthetic heart imaging](../../heart/synthetic-imaging/beating-heart/imaging/README.md). Keep the NPZ for volume replay and five teaching comparison PNGs. |
