---
description: Two-batch follow-up asset reconciliation and LFS compaction wave extending ADR 0003 reuse, lean GLB unpinning, and staged consolidated Object Library backup.
scope: post-RGC-007 asset reconciliation, backup staging, and LFS compaction
status: stable
last_update: 2026-12-04
document_class: coordination
---

# Asset reconciliation wave 2 · Low-risk cleanup, ultrasound consolidation & staged backup

**Both batches' asset changes are integrated on local `main`.** The last asset change was Slice 2C at `5fa45cad`. The [consolidated Object Library backup](#slice-2d--consolidated-recovery-preparation) still requires approval of a plan pinned to the integrated commit. The rollback baseline is `c23d9e03`, which includes the Slice 1.1 replay repairs. [Batch 1 handoff](asset-reconciliation-wave-2-batch-1-handoff.md) · [Batch 2 handoff](asset-reconciliation-wave-2-batch-2-handoff.md)

## Destination and baseline

Reduce the number of maintained asset paths and the unique LFS bytes required by the current revision while preserving teaching views, rebuild inputs and recovery. Stage every retired LFS path locally, including Gallery-backed files. At closeout, submit one consolidated Object Library collection for approval. [Retention](../../docs/WORKFLOW.md#retention) · [Storage and delivery](../../transport/README.md)

| Inventory at `c23d9e03` | Value |
| --- | ---: |
| Tracked LFS paths | 2,684 |
| Unique LFS objects and bytes | 2,620 OIDs · 1,157,635,446 B |
| AssetKit assets / revisions / exports | 174 / 286 / 667 |
| Distinct export hashes | 657 |
| Exact duplicate mesh groups | 8 groups · 10 redundant paths · 1.37 MiB across those paths |

The earlier inventory at `21fe4134` has the same LFS totals. Count unique bytes once per OID at each revision. For each slice, report the net difference, paths removed, and the separate totals for backup members and distinct staged blobs. New replacement assets count toward the net footprint. Measure the wave total at closeout. Qualification and replay outcomes determine which candidates can retire.

## Decisions and execution order

1. **Batch split (Q1).** Batch 1 covers backup tooling, identical mesh exports, unused ultrasound exports and GLBs. Batch 2 qualifies HRA and CT replacements, audits pregnancy reuse and closes out the backup. Immutable [import-ledger paths](../../sources/imports/SHA256SUMS) remain under [AG-ATL-001](../work-items/items/AG-ATL-001-rehome-imported-atlases.md).
2. **GLB retirement (Q2, Q6).** Lane A candidates need a replacement assessed for the same teaching task and a disposition for every active reader. Keep both heart r01 exports. Static r01 supplies the r02 repack, and animated r01 supplies Gallery family media. Keep the bronchial r07 → r09 → r13 → r14 → r15 replay chain, the five sole-Gallery GLBs and active rebuild donors. Lane B may move an exact control to `GalleryRecovery` only after verified recovery and replay through its consuming application. Muscle and skeleton stay hydrated until Body Systems passes the Batch 1 clean-checkout test. [Heart repack](../../heart/exterior-presentation/README.md#static-repack-candidate) · [Gallery admissions](../../sites/anatomy-gallery/library-admission.json) · [Bronchial source chain](../../reviews/bronchial_tree/README.md#source-chain-and-technical-limits)
3. **Staging (Q3, Q8).** Implement `add`, `list`, `verify` and `plan-flush` using the tracked `transport/backup-stage.json` ledger and ignored `.local/recovery/backup-stage/blobs/<sha256>`. Verify each hydrated file against HEAD and the index before removing it. Preserve each original path, source commit, public rights evidence, size and digest. The offline gate validates the ledger in a clean checkout. Payload integrity verifies all required local blobs. Before any campaign retirement, prove that the real plan, approved apply, readback and restore paths work across committed deletions. [Archive implementation](../../transport/tools/archive_collection.py) · [Slice 1.0 acceptance test](asset-reconciliation-wave-2-batch-1-handoff.md#slice-10--backup-stage-cli)
4. **Closeout upload (Q4).** Use the staged source mode to build deterministic ZIP chunks of at most 32 MiB. Obtain independent review and explicit human approval of the exact plan hash before the single Object Library apply. Clear the covered entries only after verified readback, fresh restore of every original path and catalog update.
5. **Pregnancy reuse (Q7).** Audit general affine fits. Migrate only physically dimension-preserving placements that pass the current Worked validator and visit-specific teaching checks. Retain size-changing gestational or pathological geometry as independently replayable AssetKit variants. Zero new runtime JS. [Worked validator](../../src/assetkit/ultrasound/schema.py) · [Ultrasound ownership contract](../../docs/ultrasound/refinement-spec.md#wave-5-primary-acquisition) · [ADR 0003](../../docs/adr/0003-universal-atlas-base-and-reuse.md)
6. **Branch and authority (Q5).** Commit locally after independent `astra-high` review returns `Go`. Uploads, Gallery Site writes or deletions, pushing, re-sorting commits, and merging require their applicable explicit authorization.

| Slice | Work | Acceptance |
| --- | --- | --- |
| **1.0 · Backup stage** | Implement and exercise staging in an isolated fixture. | Real approved-plan reconstruction after deletion. Every original path restores. Only the remote service is faked. |
| **1.1 · Complete at baseline** | `c23d9e03` repaired renal and HRA Worked replay and pinned the verified controls. | Carry the repair and its regression coverage forward. |
| **1.2 · Exact duplicates** | Consolidate eight mesh groups onto one owner per digest. | Ten fewer paths, **0 B unique LFS savings**, identical served mesh bytes. |
| **1.3 · Unused meshes** | Check the named ultrasound candidates against every retained reader. | Exercise migrated readers and preserve active rebuild donors. |
| **1.4 · GLBs** | Qualify each Lane A and Lane B candidate separately. | Gallery teaching views pass. Body Systems replay passes for any migrated control. Record retained candidates. |
| **2A · HRA** | Qualify shared mammary lobes, breast fat and lactiferous ducts on both routes. Keep the nipple variant. | Preserve contact, cuts and outlines, rebuild Worked fat, review matched views and re-seal. |
| **2B · CT** | Qualify shared s1233 liver and ribs and s1127 trachea. | Preserve sections, shadows, Worked replay and cold-load limits. |
| **2C · Pregnancy** | Audit 12 Worked visits and migrate qualifying placements. | Pass schema, calipers, contours and playback. A documented zero-migration result is valid. |
| **2D · Backup** | Audit the exact staged plan, obtain approval and apply once. | Verify anonymous chunk readback, member-by-member fresh restore, catalog and empty ledger. |

## Required repository gates (every slice)

Run all six gates before committing any slice (record exact commit SHA, unique LFS byte delta, and staged backup count):

```sh
uv run python tools/verify.py offline
uv run python tools/verify.py payload-integrity
uv run pytest src/assetkit/tests -q
uv run assetkit validate
uv run assetkit review check
uv run pre-commit run --all-files
```

For ultrasound slices (1.2, 1.3, 2A–2C), also run:

```sh
npm --prefix packages/ultrasound-runtime test
```

## Batch 1 local closeout

The branch retired **20 LFS paths** and reduced its unique LFS footprint by **46,592,352 B (44.4 MiB)**. The tracked tree went from **2,684 paths, 2,620 OIDs and 1,157,635,446 B** at `c23d9e03` to **2,664 paths, 2,610 OIDs and 1,111,043,094 B** at the final asset commit. Those figures count the OIDs reachable from each tree once, before any Git LFS cache or history cleanup.

| Slice | Exact commit | LFS paths retired | Unique LFS bytes saved |
| --- | --- | ---: | ---: |
| 1.0 · Backup stage | `e307c691bd88fbfeb2e47dfc0b02cd3ebe39ebbd` | 0 | 0 |
| 1.1 · Completed replay repairs and rollback baseline | `c23d9e03276e786f892660d44db61506c58a54fd` | 0 | 0 |
| Pointer-only CI prerequisite | `21c5e9e46eb6c2ccc1720146dc79468c656279f0` | 0 | 0 |
| 1.2 · Exact mesh duplicates | `107e997c39b0d41fcc39a65ad1c3494a7d71a2ae` | 10 | 0 |
| 1.3 · Ultrasound stragglers | `ebc68d00656ec292fd8100eb40c567c817135abb` | 7 | 511,148 |
| 1.4a · Trachea metadata alternative | `d656454e167d8dc0b77ef024e220d4d9ec46c016` | 1 | 2,858,536 |
| 1.4b · Muscle and skeleton recovery controls | `846d30c86fb0e7da1c5dcde2dc74db5d4152ccd2` | 2 | 43,222,668 |

### Recovery and delivery

Every retired path matches its historical LFS pointer and a verified local blob. The [backup-stage ledger](../../transport/backup-stage.json) has **20 original paths, 18 distinct blobs and 47,931,496 unique staged bytes**. Its SHA-256 is `87f01350689079a8f7e46eaa4a29f2b3fe5a1eb6ab846c563deeda5b98521d75`. Three paths were in the Gallery delivery index when staged (**46,081,204 B**). The other 17 account for **1,850,292 B**. The eight mesh digests staged in Slice 1.2 remain reachable through the canonical owners.

The bytes remain in the checkout's ignored `.local/recovery/backup-stage/blobs/` cache. Batch 1 ran **zero production Object Library uploads, Gallery Site writes or Gallery Site deletions**. The fixture used a fake Object Library. Public Gallery checks were anonymous reads. Batch 2 can start its qualification work from this branch. The consolidated upload remains governed by the exact-plan approval in Slice 2D.

### Verification

- All six repository gates and independent Astra High Go passed for each executed slice on the local Mac with Python 3.12 and Node 24.21.0. The ultrasound runtime passed in Slices 1.2 and 1.3.
- Slice 1.0 exercised the real plan, apply, anonymous readback, member manifest and fresh restore with a fake remote after two committed removals. Three original names restored from two blobs. An interrupted readback and a retry before clearing the ledger preserved the approved plan. A matching legacy catalog row without a member manifest was refused before any request. The pointer-only CI repairs preserve the assembled echo pose-import and hydrated thyroid checks. The full offline gate passed in a depth-one checkout with a nonempty staging ledger and no blobs. Payload integrity identified the missing staged blob.
- Slice 1.2 resolved all eight duplicate groups. All 11,392 Gallery routes survived, with identical digest and size for all 1,061 ultrasound mesh routes, including 757 Worked routes. The seven-week torso has its own frame qualification and reads the same physical mesh as the first-pregnancy torso. The exact Worked reseal, Library and ultrasound browser checks, renal eight-chapter replay, and thyroid and nuchal witnesses passed.
- Slice 1.3 reproduced the current aortic, portal-vein, thyroid and trachea recipe outputs and the exact retired mid-heart mesh. The post-closeout review reconstructed all 14 inputs used by the [mid-heart comparison](../../models/pregnancy_mid_ultrasound/README.md) and reran the checker on two fresh r02 builds. Its full receipt matched the tracked SHA-256 `098eb39a10a4c2b265749a8745b394f6fbeeeff59db67f371a42664ca514c1cf`. This verifies the comparison inputs and output. The packed Gallery manifest remains `444880e1a4b392dc1e707df25cfb6598f5d74e925997f6cb749911c4fcea092b`, byte-identical to Slice 1.2.
- Slice 1.4a regenerated the exact retired trachea GLB from the original Workshop source and metadata patch. The local pack removed that one download and retained both accepted airway views. All 11,391 surviving routes and members matched. The original production address returned HTTP 200 with the expected size and digest header.
- Slice 1.4b recovered muscle (30,517,312 B) and skeleton (12,705,356 B) through their declared immutable Gallery routes with both original GLBs absent and an empty cache. An independent depth-one checkout also recovered both exact files. A separate depth-one fixture passed the full offline gate with neither original path, delivery cache nor backup-stage blobs. Missing and corrupt cache tests refused replay. Each economy recipe reproduced its accepted export. The two fresh Body Systems scenes produced four exact issued plates. The full display export matched all 132 issued WebPs using the fresh affected renders and the pinned receipts for other scenes. The Library and lesson browser checks passed. Final Gallery manifest `18abc90c02031198e696f02c9d6c66c5f3c24369b67c4304a7880bf1cb98cc9e` retains 11,391 routes. Two hash-addressed README evidence routes changed, and all common route metadata and model bytes matched.

The local verification logs and exact LFS accounting are under `.artifacts/wave2-batch1/`. The Slice 1.0 fixture and pointer-only prerequisite logs are under `.artifacts/asset-reconciliation-wave-2-batch-1/`.

### Post-closeout review for Batch 2

At `9f9b9666`, the 20 retired paths matched the difference between the baseline and closeout LFS trees. Each ledger entry matched its historical pointer, and all 18 staged blobs passed verification. An offline dry run reconstructed 20 archive members in two ZIP chunks. Slice 2D will generate a new plan after the Batch 2 retirements.

The review fixed two recovery cases. Staged planning and apply now require the complete ledger from the closeout commit and index. Gallery recovery resolves the issued filename and digest even after a package move, with the public-status and size checks in force. Regression tests cover an omitted ledger row, a stale index, a moved path and an ambiguous route.

### Qualified keeps

All 591 import-ledger members and the import ledger itself were checked against the baseline. The five sole-Gallery GLBs, Heart static and animated replay inputs, bronchial chain, skin and skeleton working donors, and HRA breast donors retain their baseline paths and bytes.

| Slice 1.3 candidates kept hydrated | Active reader |
| --- | --- |
| Liver s1233 r01 | Current Library alternative, exact Worked portal-vein scene and Workbench original. |
| Thyroid s1127 r01 and r03 | Exact inputs to the maintained r04 neighbor comparison. |
| Pancreas s1233 r01 | Exact input to the maintained r02 cut comparison. |
| IVC s1233 r01 | Typed screening-r01 source and issued Workbench comparison. |
| Carotid duplex r01 left and right ICA and ECA | Exact carotid-fork sources. Right ICA also supplies the plaque recipe. |
| Late-pregnancy r01 placenta and fetus | Placenta serves the exact native Worked view. Fetus supplies the maintained r03 correction recipe. |

| Slice 1.4 Lane A candidates kept hydrated | Active reader or qualification limit |
| --- | --- |
| Adrenal study r03 and r04 | r03 supplies exact reassessment and Library coverage. r04 supplies Gallery Compare and Body Systems refinements. |
| Bladder HRA female context r03 | Exact pelvic-selection input and maintained comparison. |
| Lymph-node HRA tissue layers r01 | Exact tissue-color repack source and accepted evidence. |
| Nose and sinuses NIH3D airspace r01 | Exact index-pack source and Body Systems input. |
| Parotid source candidate 02 | Maintained matched review scripts consume the exact prior envelopes. |
| Pharynx/larynx r03 | Economy replay, Body Systems job and One Breath need the original. |
| Salivary native scoped r02, both GLBs | Both supply exact shared-source comparisons. The isolated GLB also supplies Body Systems. |
| Spinal cord relationships r03 and roots r04 | r03 supplies the named static review. r04 supplies the economy recipe, assemblies and published comparison. |
| Stomach metadata-cleanup r01 | Exact teaching-economy r02 source and comparison evidence. |
| Thyroid s0189 illustrative exterior r01 | Exact input for illustrative exterior r02. |
| Tongue authored p11 | Exact economy-recipe and Body Systems input. |
| Trachea host-conforming C-bands r05 | Exact input to the maintained shared-shell and lumen checks. |
| Eye anterior segment HRA v1.3 r01 | Current detail comparison and verifier read its exact HRA geometry. |
| Prostate HRA v1.1 | Economy replay, atlas replay and Body Systems use the native input. |
| Small intestine source candidate v4 | Economy replay, digestive assembly and Body Systems use the exact input. |
| s1233 spleen metadata-cleanup r01 | Accepted evidence binds this exact asset. The maintained HRA spleen uses another source. |

The four optional Lane B donors stay hydrated. Workbench reads their local paths and omits a missing optional donor. Ovary-tubal r01 also supplies ectopic and teaching-ovoid builds. Pancreas HRA context r04 supplies regional and duct context and endocrine assembly. Placenta HRA r02 supplies the late-pregnancy replay. Vagina context r02 supplies female-pelvis styling and reproductive assembly.

## Non-scope future investigation

- **Cloudflare Worker R2-side incremental backup repackaging (out of scope for Wave 2):** Currently `archive_collection.py` builds 32 MiB ZIP archives locally and uploads whole chunks to Object Library. Investigate adding an authenticated, owner-scoped endpoint on the Object Library Cloudflare Worker (using its native R2 bucket binding) so future waves can upload only incremental content-addressed blobs and let the Worker assemble/repackage organized collection archives server-side inside R2 — saving local upload bandwidth while keeping R2 collections tidy and verifiable. Keep this strictly separate from Wave 2 execution.

## Batch 2 local execution

The reviewed starting commit was `1883ad43`. The Batch 1 ledger and all 18 blobs matched their pins. The complete local Gallery predecessor was `18abc90c02031198e696f02c9d6c66c5f3c24369b67c4304a7880bf1cb98cc9e` (1,426,020,265 bytes including the manifest). The assembled playback tree matched all 9,887 ultrasound routes. The HRA donor, skin, two Discovery archives and 13 retained comparison meshes were rehashed before the trials.

### Slice 2A · HRA breast

| Teaching surface | Decision and measured reason |
| --- | --- |
| Mammary lobes | One native 149,864-triangle mesh serves both routes. Excluding eight contractions near the two sets of protected cuts reduced frame 48 survey error from 0.149 mm to below 0.000004 mm. The 24 turning views per route kept every projected opening, with at most 0.25 px boundary departure. Worked supplemental screening selects the supine pose. Worked limited uses the native mesh. Both remain display-only. [Replay and comparison](../../models/breast_ultrasound/recipes/lobes-protected-r01/README.md) · [Matched views](../../experiments/ultrasound-sweep/development/asset-reviews/breast-lobes-shared-r01/reviews.json) |
| Breast fat | The dual-protected native candidate kept the four standalone cuts within 0.000028 mm, the 24-view outlines within 0.75 px, and the ten sectioned Worked stations within 0.467 mm. The cyst retained its 4.195 mm minimum clearance. The first dual-protected trial had passed the standalone cuts but moved one Worked contour by 7.35 mm. Replaying the survey contraction choices outside the focused guard preserved the Worked cuts. |
| Lactiferous ducts | Keep the two issued 12,000-triangle meshes. The shared trial kept 44 outward closed envelopes, zero detected intersections and section departure below 0.000002 mm. Its survey outline moved 1.25 px against the issued geometry, beyond the strict 1 px limit. The exploratory 18,000-face trial also missed the survey outline. Neither entered playback. [Issued ducts and scope](../../models/breast_ultrasound/recipes/ducts-protected-r01/README.md) |

The Worked fat recipe removed disconnected zero-volume cap pairs and small inward fragments found in independent review. Each shipped mesh has one outward component with closed, consistently wound edges and no duplicate triangles. At the affected focused station the runtime retained 11 loops and the visible contour was identical. Direct triangle cuts in that field changed by up to 0.153 mm. The unrestricted surfaces still contain self-intersections. The two left shells have 94 flagged faces each. The right shell has 423 against 415 previously, all outside the four saved right fields. Qualification covers the named saved fields. [Worked geometry and limits](../../models/breast_worked_fat/README.md)

The seven retired meshes added seven paths and blobs to the verified stage (27 paths, 25 blobs, 59,008,236 unique bytes). Mesh replacement saved 4,464,412 B. The nine comparison plates added 273,726 B, for a net reduction of 4,190,686 B across the complete Git LFS tree. Actual cold-load body sizes changed by +51,592 B on the survey, −112,929 B on the focused route and +436 B on axilla. Survey, axilla and focused maximum probe residuals were 0.184, 0.111 and 0.379 mm, respectively.

The local packed Gallery manifest is `aa5b5b36c2d731cc5947d6fd9a6707a3db2d726d3ff5bfc1490cacb5f9f253b8` (1,421,550,121 B, down 4,470,144 B). All 6,866 saved scan, section and pose routes retained their exact bytes. Two independent Worked seals produced receipt `8c60f8c6e3be584476e7ef5b3874f13e9376fc0eb4248b0eef96cab759d302f1`. The restored player passed all 12 affected chapters. The packed browser checks covered 32 Worked visits and the Library's exact downloads. The [Worked recovery guide](../../experiments/ultrasound-sweep/gallery-worked/README.md) identifies the predecessor. The resealer rejects changes to unrelated acquisition or declaration inputs before producing output.

The Wave 5 metadata lock still described the standalone release from before Batch 1. Batch 1 changed the anatomy references in `abdomen-tours.js`. Slice 2A refreshed the lock against the actual packed release. Among normalized runtime claims the only change from the Batch 1 Gallery was `pose-exports.json` (598 to 959 B), which qualifies the two new shared exports. The historical inventory CSV was reproduced byte-for-byte at `1a4b4f24` using the local Discovery and Worked packs (2,635,829 B, SHA-256 `73a99e566ba18111b72a0144f94e02200ad9474ee706fab302af527af3aa1af9`). Use the canonical Worked catalog for current checks. The historical Wave 5A gate retains its original Worked catalog pin.

### Slice 2B · Native CT liver, rib and trachea qualification

The rollback for this slice is the independently reviewed HRA commit `04270a5b`. The source CT volumes, the s1233 liver and 13 rib masks, and the s1127 trachea segmentation matched the owner pins.

| Target | Reader decision |
| --- | --- |
| s1127 trachea | Keep the thyroid and carotid crops. The thyroid crop has a 78-segment loop on its required inferior section at RAS z = 205.39 mm. The carotid crop must leave the intervening plane at z = 241.375 mm empty. Substitution introduced a 94-segment loop there and added loops to three required-empty carotid-right frame 48 planes. A connected native exterior cannot meet both crop requirements. [Frozen reference](ultrasound-refinement/wave-2b/trachea/reference.json) |
| s1233 ribs | Keep the four regional exports. In the saved views, the broader right cage adds inferior arcs across the gallbladder’s liver context and superior arcs at the right kidney. The extra superior left ribs cross the spleen landmark in the left-kidney view. The bilateral cage also introduces contralateral arcs. The measurement compares the displayed anatomy in the named tasks. The historical 1 px limit applies to contraction within a crop. [Regional uses](../../models/ribs_s1233/README.md) |

The same-side and bilateral rib trials preserved the 75 tested biliary runtime cuts and the three shadow witnesses. Maximum cold growth was 424,872 and 984,210 B, respectively. The original biliary witness reproduced against its historical torso. The current shared torso changes the three fitted-surface arrays, which were compared separately when qualifying the liver. Repeated rib trials also reproduced the current baseline proof.

**Liver retained.** The 12,000-triangle, 216,032-byte native trial `bd727496eeb47001baa9e0dee8ab780a79fb15091be6477984b11c86cd2287e6` passed the frozen standard liver and right-renal geometry checks. At the saved renal sector cuts it preserved both frame 12 components and all six frame 48 components. The upper-pole gap p95 was 0.855 mm versus 0.502 mm with the renal fit. The right-renal Worked contour had p95 departure 0.361 mm and a 3.538 mm maximum relative to the issued display. The hepatic-vein junction also rebuilt byte-for-byte with the trial as context. Biliary stone echoes, hidden shadow probes and calipers matched. The regenerated visible tissue shade samples changed within the existing teaching checks.

The [limited-pancreas reference](../../experiments/ultrasound-sweep/worked_slicer/visits/abdomen-limited-pancreas/reference.py) requires a maximum 0.5 mm center-ray residual on both the native and displayed surfaces. At the 25 saved `pancreas-retry` positions, the current shared torso missed by 1.691–1.704 mm, with both the issued and trial liver. The native maximum was 0.027 mm. Restoring the historical fitted pancreas torso in scratch reduced the displayed maximum to 0.406 mm and reproduced the full issued proof, SHA-256 `af53250a05201cfd820833699f42fea8b122398bfdeab30499b3f3569b56e3af`. The earlier [torso delivery](../work-items/items/RGC-007-canonical-body-exteriors-and-posture-transforms.md#slice-1-abdominal-delivery) already measured the larger residual in its final comparison.

The limited visit reads both `r02:liver` and `right-renal-r01:liver`. Moving the other readers alone would retain both files and add the trial's 216,032 bytes. All eight targeted CT exports therefore remain in their original jobs (two liver, four rib and two trachea). No CT mesh retired, net unique LFS bytes changed by zero, and no CT rows belong in the backup plan. The verified candidate, scoped migration drafts, replayed controls, matched Gallery and Worked views, and per-sweep cold comparisons are retained locally in `.artifacts/wave-2/2b/`.

Rebuilding the retained Gallery reproduced the complete Slice 2A manifest byte-for-byte. The 27-member recovery ledger also retained its Slice 2A identity.

### Slice 2C · Pregnancy Worked placement audit

Across 12 early, first-, mid- and late-pregnancy visits, 169 of 335 mesh bindings already match an exact standalone payload. The standalone stage exports supplied no new full rigid matches. The same-stage Worked comparison screened 280 distinct pairs with matching topology counts and found nine positive-determinant rigid pairs. Ten bindings across five visits move to governed sibling exports. The remaining 156 bindings use 124 distinct retained exports.

| Stage | Retained bindings | What the comparison found |
| --- | ---: | --- |
| Early | 18 | The normal embryo and cardiac region have a superior-axis scale of 0.93458. Their maximum rigid misses are 0.357 and 0.073 mm. The ectopic comparison converts the 1.0 mm donor to physical units before fitting. The wall and yolk rim still miss by 6.85 and 1.37 mm. The ectopic uterus matches only the outer component. The full source includes its original sac boundary. [Normal](../../models/pregnancy_early_normal_worked/README.md#wave-2-placement-audit) · [Ectopic](../../models/pregnancy_early_abnormal_ultrasound/README.md#wave-2-placement-audit) · [Limited](../../models/pregnancy_early_limited_ultrasound/README.md#wave-2-placement-audit) |
| First trimester | 47 | The 60/63, 62/63 and 59/63 case calibrations and local crown/rump tapers change dimensions. The normal nasal bone comes within 0.069 mm under a proper rigid fit. The affine reduces that to 0.000002 mm by shortening the superior axis. The existing cervical and amnion references already share their exact exports. [Normal](../../models/pregnancy_first_normal_worked/README.md#wave-2-placement-audit) · [Abnormal](../../models/pregnancy_first_abnormal_ultrasound/README.md#wave-2-placement-audit) · [Limited](../../models/pregnancy_first_limited_ultrasound/README.md#wave-2-placement-audit) · [Nuchal amnion](../../models/nuchal_translucency_ultrasound/README.md#wave-2-placement-audit) |
| Mid trimester | 57 | Fitted landmark axes extend by up to 17%. Their best rigid residuals reach 4.05 mm. Both hands and the right foot match their donor triangles after selecting one side. The governed exports contain both sides. The left foot additionally replaces a folded toe fan. The coarser pulmonary outflow misses the grazing 3VT cut, and the Worked cord uses different sampling and an altered attachment where required. [Biometry](../../models/pregnancy_mid_biometry_worked/README.md#wave-2-placement-audit) · [Outflow](../../models/pregnancy_mid_thorax_outflow/README.md#wave-2-placement-audit) · [Wall and cord](../../models/pregnancy_mid_wall_worked/README.md#wave-2-placement-audit) |
| Late trimester | 34 | The three sets of calibrated landmarks use physical axis scales from 0.8601 to 1.0531. Their largest proper rigid residual is 3.75 mm. The closed measurement shells and isolated free-loop lumens have separate topology from their contextual stage exports. [Normal](../../models/pregnancy_late_normal_worked/README.md#wave-2-placement-audit) · [Abnormal](../../models/pregnancy_late_abnormal_worked/README.md#wave-2-placement-audit) · [Limited](../../models/pregnancy_late_limited_biometry/README.md#wave-2-placement-audit) · [Free-loop lumens](../../models/pregnancy_late_free_loop_artery/README.md#wave-2-placement-audit) |

The three early donor pairs preserve the complete adnexal meshes with a 78 mm rightward translation and maximum vertex residual of 0.000003 mm. The first-normal stomach and cardiac ellipsoids match their two sibling visits after case-specific translation, with the exact oriented faces and physical dimensions. The affected abnormal saved cuts move by at most 0.000007 mm. The limited saved cardiac trace still measures three cycles in 1.20 seconds, or 150 bpm. Part IDs, saved poses, acquisition rasters, marks, original-path recovery and the held findings retain their existing identities. The seven redundant Git LFS paths account for 191,048 unique bytes. The staged ledger covers 34 original paths and 30 blobs because two retired payloads already have staged aliases.

Every Worked binding uses the authored maternal RAS frame with 1.5 mm scene units and 1.5 mm voxels. The audit verifies the pinned payloads, oriented topology, units and registration before fitting in millimetres. It records the full proper-rigid and affine maximum residuals, determinant and principal scales when the full topology corresponds. It records why the fit is undefined for separate fields and topology mismatches. The exact per-binding evidence is `.artifacts/wave-2/pregnancy-affine-audit.json`.

The existing Worked validator accepts its documented native-unit conversion. A control on the pinned normal nasal-bone geometry used that numerical scale on a donor whose physical units already matched the voxels. The placement passed schema validation and failed the physical eligibility check. A reflected control also passed schema validation and was rejected by the audit. Proper rigid reindexing and the existing exact stage reuse passed both checks. The actual calibrated nasal-bone affine failed the Worked schema, and its proper-rigid approximation still moved the geometry.

All 14 retained owners replayed their exact mesh identities. The early-limited owner still pinned the rebuild script from before the Batch 1 sharing change in `107e997c`. Updating that source pin reproduced its three owned and four reused meshes exactly through the normal entry point. The nuchal donor’s rebuild and witness pins also lagged the Batch 1 sharing change. The pinned Blender replay reproduced the exact governed meshes, and the witness read them successfully before the pins were refreshed. These pin repairs affect the owner records. The Worked reseal binds the selected placements while retaining all 195 registered chapter rows and their 31 measurement mark objects. The existing left-foot verifier reproduced zero intersecting faces and all 15 saved and adjacent runtime cuts, with a worst contour p95 of 0.094 mm. The saved evidence and its signed history remain available at their original identities.

The original Wave 5B authoring release was rebuilt from `7f6ccef1` using the locally verified packs and embedded cardiac textures. Its manifest reproduced `18ec1207cd34654a1fbc279b304881554bb21e7a632129e85e56a0d49bc486c0`. All five affected visit builders ran with their original inputs. The first-abnormal builder recalculated the M-mode depth 0.000000067 mm deeper than its issued value. The delivered chapter retained the exact signed depth. The final Worked receipt is `13d77e5651bd7cbe89696d8794300f0d7de11cd816486fe695518f4dc072ebee`. The two seals matched byte-for-byte. In the fresh restore, all ten replaced aliases supplied the qualified donor bytes and all five affected pages supplied the intended placement matrices. Actual browser playback matched every pixel in 98 sampled frames, including the donor controls. The ectopic sac caliper remained 18.0 mm, and both affected first-trimester M-modes retained 150 bpm over three cycles in 1.20 s. The final Gallery manifest `9e0c209677303e702396121a6986e74cb0da1c630cbcbd319a25a7ad80bbbcf0` covers all 11,389 previous routes. Fifteen changed. Across the seven retired meshes, Git LFS usage fell by 191,048 B. The packed release fell by 192,464 B. The complete per-binding table, original controls, paired browser frames, replay comparisons and negative tests are retained in `.artifacts/wave-2/`.

### Slice 2D · Consolidated recovery preparation

The local preflight reconciled the committed ledger, Git index and staged blobs at `5fa45cad`. The upload decision is pending. The per-member receipt is retained locally at `.artifacts/wave-2/2d/preflight.json`.

All 34 retired LFS paths match their historical Git pointers and their staged copies. The 30 distinct blobs total 59,130,076 bytes. The 34 named archive members total 59,291,556 payload bytes before ZIP overhead. The ledger SHA-256 is `fb04693a0d8ed26e8e4958531e18392ea5d2e1a02a62acbdbbf3d659fbe36140`.

| Retirement | Source | Removal | Original paths |
| --- | --- | --- | ---: |
| Exact duplicate meshes | `21c5e9e4` | `107e997c` | 10 |
| Ultrasound stragglers | `107e997c` | `ebc68d00` | 7 |
| Trachea metadata edition | `ebc68d00` | `d656454e` | 1 |
| Muscle and skeleton controls | `d656454e` | `846d30c8` | 2 |
| HRA lobes and fat | `1883ad43` | `04270a5b` | 7 |
| Rigid pregnancy placements | `90e3c581` | `5fa45cad` | 7 |

The 34 paths and digests have no matches in the protected import or documented restricted inventories at their source commits or the audited tip. All 591 import paths retain their exact entries. Historical owner records bind each staged export. The ten duplicate paths match the source-era canonical pointers and exact baseline Gallery routes. The two canonical copies later retired in Slice 2C have separate staged recovery entries. All seven Slice 2C rights notes match the exact public Worked routes in the checked Slice 2A Gallery. Three GLBs had exact public Gallery delivery entries at staging. The HRA entries retain the pinned source attribution. The collection includes project-authored meshes whose notes declare no separate public reuse license. Those exact copies are included for an owner-controlled backup after approval of the exact plan. Existing reuse terms and credits apply.

Unique LFS reachability fell from **1,157,635,446 B** at `c23d9e03` to **1,106,661,360 B** at `5fa45cad`, saving **50,974,086 B**. These totals count each reachable OID once and exclude cache cleanup. The verified local Gallery changed from `68f6f712a48b573c3569327539bcb4669928479a9916086a27afc0a34645841f` (11,392 routes, 1,673 packs, 1,428,881,318 B) to `9e0c209677303e702396121a6986e74cb0da1c630cbcbd319a25a7ad80bbbcf0` (11,389 routes, 1,663 packs, 1,421,357,657 B). The complete local release including its manifest saved **7,523,661 B**. All 6,866 checked poses, scans and sections retained identical hashes and sizes.

The destination is Object Library, collection `asset-reconciliation-wave-2`, under `library/med-assets/collections/`. Obtain independent Astra review and explicit approval of the exact plan hash before applying it. After approval, anonymously read back every chunk and restore every historical path to a fresh directory. Verify the pinned archive catalog and empty stage before local closeout.
