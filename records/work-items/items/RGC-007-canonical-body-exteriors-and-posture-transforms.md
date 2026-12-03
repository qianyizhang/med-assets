---
description: Replace per-sweep baked ultrasound body exteriors and posture-doubled breast shells with directly shared canonical meshes and lightweight runtime pose transforms under ADR 0003.
scope: ultrasound exterior consolidation and universal-atlas reuse
status: stable
last_update: 2026-12-03
document_class: work_record
work_id: RGC-007
work_status: done
work_kind: build
added: 2026-12-02
tags: repository, gallery, evidence
depends_on: RGC-005
---

# RGC-007 · Shared canonical body exteriors and lightweight runtime posture transforms

**Campaign** · [Repository compaction and governance](../../campaigns/repository-compaction.md)
**Policy** · [ADR 0003 · Build and reuse a native universal atlas before bespoke case variants](../../../docs/adr/0003-universal-atlas-base-and-reuse.md)

## Intent

The inventory covers 28 standalone Discovery sweeps. The original plan identified 17 standalone sweeps and 12 Worked visits. Replacing the focused torso also affects the two Worked visits listed in the Slice 2 evaluation. The 11 pregnancy sweeps provide context. Sharing candidates must preserve each acquisition’s reviewed anatomy and probe contact.

| Family | Current tracked exports | Size | Needs shape/pose difference? | RGC-007 target |
| --- | --- | ---: | --- | --- |
| **`s1233` abdomen** (10 tours + 7 Worked visits) | `10` unique `models/skin/exports/s1233-*-fit-r01/torso.mesh` | 25.04 MiB | **No** (same patient, same supine pose; `abdomen-survey` currently loads 8 separate torsos in one visit) | **1** unified `s1233` torso (`~2.5 MiB`, **saves ~22.5 MiB**, zero runtime code) |
| **`s1127` neck** (4 tours + 3 Worked visits) | `2` unique `models/skin/exports/s1127-*-fit-r01/torso.mesh` | 4.09 MiB | **No** (same patient, same neck, same BodyParts3D donor) | **1** unified `s1127` torso (`~2.0 MiB`, **saves ~2.1 MiB**, zero runtime code) |
| **HRA breast & axilla** (3 tours + 4 Worked visits) | `3` torsos (`7.72 MiB`) + `10` breast shells (`7.49 MiB` focused + `6.69 MiB` survey) | 21.90 MiB | **Partially** (`breast-subareolar` native; `breast` survey supine; `axilla` right arm abducted 36° to clear probe while contact patch stays native) | **1** shared HRA torso. Qualify the five focused breast shells individually for survey reuse (estimated saving with all five: ~11.8 MiB including torsos). |
| **Pregnancy** (11 tours) | `3` unique `torso.mesh` (`early`+`first`, `mid`, `late`) | 2.47 MiB | **Yes** (trimester progression is part of the lesson) | **Out of scope** — already shared across tours and compliant with ADR 0003 |

## Non-negotiable design rules (settled 2026-12-03)

1. **No byte-reconstruction shims (`EXT1` is discarded).** Do **not** build lossless binary diffs, anchor/offset `.raw` patches, or triangle-reindexing layers to mimic old Wave 5A `meshSha256` hashes. (The earlier `EXT1` pilot commits `72355c93` / `ff7ca09c` were discarded from the active tree and retained only as historical merge provenance via `9f177eec` because they cost `4.14 MiB` of patch files, worsened cold-cache downloads, and saved zero LFS bytes.)
2. **Migrate active readers and retire old baked files in the same slice (AssetKit v2-only).** Under [beta retention](../../../docs/WORKFLOW.md#retention), break superseded baked `meshSha256` hashes deliberately: update `catalog.json`, `library-admission.json`, `sites/anatomy-gallery/issued-source-rows.json`, `records/campaigns/ultrasound-refinement/wave-5-metadata.json`, v2 `asset.record.json` declarations (`schemaVersion: 2`, `assets: [...]`, package-relative paths — the v1 converter is retired), Workbench `reviews.json`, and Worked `visit.json` bindings (path-independent `(asset, revision, export)` refs only, no `record` path) directly to the shared canonical meshes, re-seal the Worked receipt, verify geometry/contact/section tolerances and visual comparisons, and **delete the superseded baked `.mesh` LFS files** in the same slice. Git history and the verified v2-only baseline (`df006f93` / `68780fee`) provide rollback.
3. **Every affected Worked torso is `displayOnly: true`.** In the original 12 Worked visits (`abdomen-survey`, `abdomen-limited-pancreas`, `abdomen-biliary-stone`, `abdomen-renal-obstruction`, `aaa-negative`, `aaa-positive`, `aaa-indeterminate`, `thyroid-normal`, `thyroid-nodule`, `thyroid-limited`, `breast-supplemental-screening`, `breast-axillary-node`), `torso` (plus `survey-papilla` and `survey-lobes`) is never sliced by `worked_slicer`. The focused torso is also display-only in `breast-limited` and `breast-retroareolar-cyst`. Migrate every binding to a superseded export and preserve each retained shell’s existing placement.
4. **Universal-atlas forward contract.** Slice 1 consolidates existing CT-fitted exteriors to 1 torso per CT patient (`s1233`, `s1127`) with zero pose reauthoring. Per [ADR 0003](../../../docs/adr/0003-universal-atlas-base-and-reuse.md), new sweeps and future reauthored acquisitions should reuse Tier 1 unmodified canonical atlas assets directly (with scene-level affine placement) unless a CT fit or posture difference is part of the teaching goal.

## Execution slices

The HRA migration proceeded first. Both pinned CT volumes were subsequently located in a local research checkout and matched by SHA-256. Qualify each subject independently. The original pregnancy budget record and the historical runtime checkpoint remain available. The approved RGC-007 successor runtime checkpoint applies the same role, request-count and byte limits.

### Slice 1 · Unified `s1233` (10→1) and `s1127` (2→1) subject torsos (`~24.6 MiB` LFS saved, zero runtime JS)

1. **Build one canonical `s1233` torso and one canonical `s1127` torso** in `models/skin/`:
   - Fit the BodyParts3D `FJ2810` donor across **all** `s1233` abdominal/flank/aortic probe windows simultaneously (10 tours) and decimate once while protecting all 10 contact windows (same approach for `s1127`: thyroid + carotid windows together).
   - Check the full pinned recipe inputs for the subject being migrated, including `ct.nii.gz`, required segmentations and donor inputs; if missing and a clean rebuild cannot run from pinned inputs, defer that subject and record the missing input.
   - Verify every saved frame against its acquisition’s contact gate. The ten `s1233` sweeps, including gallbladder, use the 1.0 mm first-hit center limit. Compare the reduced shared mesh to its own ten-window control with the 0.05 mm aperture reduction limit. Record the legacy gallbladder aperture difference separately. Confirm probe seating at gallbladder frames 12 and 48 and in Worked `abdomen-biliary-stone` and `abdomen-survey`. Both `s1127` thyroid sweeps use the 0.5 mm center limit. Both carotid sweeps use the 0.8 mm maximum over the deformed 35 × 15 lens aperture. Record undeformed carotid measurements as controls. The released right and left center residuals before deformation are 4.818 and 4.948 mm, respectively. Preserve the saved `sweep.js` poses and pre-rendered `.webp` B-mode/section frames.
2. **Migrate each subject’s active readers in its own slice.** The totals below cover both subjects:
   - Update `experiments/ultrasound-sweep/gallery-discovery/catalog.json` (`sceneAssets` and `meshSha256`) for all 10 `s1233` tours and all 4 `s1127` tours.
   - Update all 10 affected Worked `visit.json` files (`abdomen-survey` collapses its 8 duplicate `torso-*` entries to the single shared `s1233` torso; likewise `abdomen-limited-pancreas`, `abdomen-biliary-stone`, `abdomen-renal-obstruction`, `aaa-*`, `thyroid-*`) and re-seal the Worked receipt.
   - Migrate Workbench `reviews.json` witnesses, `sites/anatomy-gallery/library-admission.json`, `sites/anatomy-gallery/issued-source-rows.json`, `records/campaigns/ultrasound-refinement/wave-5-metadata.json`, and v2 `models/skin/asset.record.json` to the unified exports.
3. **Retire each subject’s superseded exports (12 total across the two subjects): `models/skin/exports/s1233-*-fit-r01/torso.mesh` and `s1127-*-fit-r01/torso.mesh` exports** (and superseded per-sweep recipes no longer needed for active rebuilds), running `uv run python tools/verify.py retained PATH [PATH ...]` on the exact retirement paths before removal. Inspect the reported reasons and verify the migrated readers through their normal entry points.

### Slice 2 · Direct native HRA sharing for breast & axilla (`~11.8 MiB` LFS saved, lightweight runtime pose)

1. **Share one canonical HRA torso and qualify the five focused shells for direct reuse** across `breast`, `breast-subareolar`, and `axilla`:
   - Canonical base exports: the native HRA female skin torso and the five focused breast export candidates (`breast_fat`, `areola`, `nipple`, `mammary_lobes`, `lactiferous_ducts`).
   - For each shell, compare the posed candidate with the existing survey contour, probe contact and named sections. Record the tested views, pressure states, thresholds, results and applicability for that shell. Retain a separate survey export only for a documented teaching or contact failure under ADR 0003. Optimize a shared mesh only when straightforward and verified in both sweeps. The focused papilla includes an authored closure.
   - Keep the qualified torso continuous, using the longer breast crop (all three triangle vertices at native scene `z > 112`). Introduce a modular breast-surface seam only when a named case needs a different external breast contour. Only add an axilla-specific display crop if frames 12 or 48 show a framing or occlusion problem.
   - Ensure the single canonical native HRA torso preserves adequate triangle fidelity at **both** the breast (survey + focused) and right-axilla `(110, 350)` contact windows so one mesh passes all three routes' physical-aperture contact checks cleanly.
   - `breast-subareolar`: loads the canonical native torso and five focused shells in their reviewed posture (Tier 1).
   - `breast` survey: loads the shared torso and each qualified shared shell and applies the 3-line closed-form supine profile from [breast_layers.py](../../../experiments/ultrasound-sweep/breast_layers.py#L105-L119) at load time in `packages/ultrasound-runtime/` (`0 bytes` of patch files; keeps existing survey poses and `.webp` media). A retained survey-specific export already carries its survey posture and must load without a second transform.
   - `axilla` loads the shared native torso and applies the [reviewed arm pose](../../../experiments/ultrasound-sweep/axilla_anatomy.py) around `[137, -55, 359]` in the authored HRA frame (1.5 mm per scene unit). Scale the rotation vector `[8, -36, 0]` in degrees by the per-vertex `right-arm` weight. The qualified weights hold the probe-contact patch fixed. The candidate evaluation below records the crease observed with the analytic hinge.
2. **Migrate all active readers and update dependent recipes:**
   - Update `catalog.json`, v2 `models/breast_ultrasound/asset.record.json`, v2 `models/axilla_ultrasound/asset.record.json`, `sites/anatomy-gallery/library-admission.json`, `sites/anatomy-gallery/issued-source-rows.json`, `records/campaigns/ultrasound-refinement/wave-5-metadata.json`, and Workbench `reviews.json` directly to the shared canonical meshes + explicit runtime pose declaration (no byte-reconstruction checks; verify the **loaded canonical mesh** SHA-256 before posing, then verify geometry/contact/section tolerances on the posed mesh).
   - Migrate the torso in all four Worked visits: survey pose in `breast-supplemental-screening`, axillary pose in `breast-axillary-node`, and native placement in `breast-limited` and `breast-retroareolar-cyst`. Preserve the separate survey papilla and lobes in their reviewed placement and re-seal the Worked receipt.
   - The survey fat export (`anatomy:authored:breast-ultrasound@r03:breast-fat`, package path `exports/r03/breast-fat.mesh`) remains the build input for the two sectioned survey fat parts in [breast_worked_fat](../../../models/breast_worked_fat/asset.record.json).
3. **Retire the three old torsos and the survey areola after migration.** The new torso replaces `torso-focused-r01`, `torso-survey-r01` and the axilla `torso-r01`. The reviewed focused areola replaces `areola-survey-r01`. Verify zero live readers for every retirement path. Keep the recipes needed to rebuild all retained exports.

### Per-part pose on a use

| Owner | Contract |
| --- | --- |
| Shared pose table in `packages/ultrasound-runtime/` | Python assembly and browser playback read the same lightweight table. Each versioned ID identifies the operation, its parameters, anatomical frame and units, and any required channel names. Arm abduction requires `right-arm`. The analytic supine pose uses geometry alone. |
| Exact asset export in `asset.record.json` | A base or derived export declares the pose IDs for which it has qualified. It owns its topology-bound channels. For `right-arm`, bind the channel to the exact torso mesh SHA-256 and declare the weights payload’s SHA-256, byte length and encoding (one uint8 per vertex in mesh order). Each export opts in independently. |
| Teaching use and Workbench review | The standalone or Worked part selects its [export reference](../../../docs/architecture/location-independent-packages-spec.md#repository-wide-migration) and an optional `pose` ID. Omission uses the stored placement. Workbench records the exact export pin and the pose selection it showed. |

| Standalone use | Parts selecting a pose | Other parts |
| --- | --- | --- |
| Breast survey (`breast`) | Shared torso and shared areola select the supine pose. | Omit `pose`, including on survey fat, papilla, lobes and ducts. |
| Focused breast (`breast-subareolar`) | None. | Omit `pose` on every part. |
| Axilla (`axilla`) | Shared torso selects arm abduction. | Omit `pose` on every other part. |

Apply the same selections to the corresponding parts that actually exist in each Worked visit. Workbench reviews identify the pose of the specific use under review. A review of a native use and one of a posed use can therefore name the same source export. An explicitly supplied unknown pose ID, missing required pose input or input whose digest differs from its pin must produce an explicit failure. Only omission selects stored placement.

A reviewed pose ID has fixed meaning. Changes to its formula or pivot require a new ID. An implementation that reproduces the same geometry may retain the ID. Changing weights for an already-reviewed export–pose pair requires a new pose ID and preservation of the original binding for that review. A newly decimated torso revision may qualify independently for the existing arm-abduction pose ID once its own weights are rebuilt, pinned to its mesh and verified.

Assembly and playback both enforce exact-export opt-in and channel binding. Reject a known pose on an undeclared export, including supine on the already-posed survey fat or arm abduction on a newly decimated torso awaiting qualification. Reject weights bound to a different mesh digest even if the two meshes have the same vertex count.

## Slice 2 candidate evaluation · 2026-12-03

The [shared torso recipe](../../../models/breast_ultrasound/recipes/torso-shared-r01/rebuild.py) produced one native torso from the pinned HRA skin. The mesh has 149,800 triangles, 75,145 vertices and 2,699,348 bytes. A fresh replay from the three pinned pose ZIP members reproduced the evaluation mesh and weights byte for byte. The torso SHA-256 is `cc5312ccdaee5bae3b8a78e271b7562eeeaa2e1a8f49f33a04eaa105188d8bce`. The coordinate-only arm blend creased the axillary fold. The selected blend uses one byte per native vertex (4,802 bytes gzipped) and retains the fixed contact patch.

With the shared areola and the other four established survey exports, the maximum probe errors across all 49 frames per route were 0.184 mm for survey (limit 0.400), 0.379 mm for focused at both 0 and +3 mm (limit 0.650), and 0.111 mm for axilla (limit 0.200). Gallery player views at 12 and 48 showed the axilla probe and node in the original framing. The longer inferior rim was visible in the isolated Workbench comparison and outside both teaching views. The full-torso axilla outline consequently differs from the shorter export by up to 55 px across 24 projections at 1 px/mm.

### Survey shell substitution criteria and results

The following gates apply when substituting a posed focused export for its survey counterpart. Use the pinned stock and the learner views from the shell recipe and Wave 5A review. Criteria added for this comparison belong to RGC-007.

| Shell | Required evidence | Result and disposition |
| --- | --- | --- |
| Fat | At standalone frames 12 and 48, turning outlines within 1 px and saved cuts within 0.1 mm. A passing standalone candidate must also yield closed manifold right and left Worked fat shells within 0.5 mm at the saved stations. | Outline passed at 0.56 px. Cuts moved 0.90 and 1.93 mm. Retain the current survey export and Worked input. Prioritize a future shared-base rebuild that protects both routes’ cuts. Worked substitution was unnecessary after the standalone failure. |
| Areola | Locate the ring at frames 12 and 48. Visible boundary displacement in each actual survey camera must be at most 1 px, with probe occlusion recorded. Maximum aperture residual across all 49 survey frames must be at most 0.400 mm. The recipe’s 0.015 mm midpoint refinement tolerance applies to construction. | Share the posed focused areola. Both saved-camera boundaries moved at most 0.25 px. The separate 24-view turning check also measured 0.25 px at 3 px/mm. Both saved imaging-field cuts exclude the ring in both exports. Maximum contact error was 0.184 mm. |
| Papilla | At frames 12 and 48, preserve the apex, anterior contour and turning outline within 1 px. Across all 49 frames keep contact within 0.400 mm. Preserve the positive frame 43 section, duct-anchor relation and display-only Worked orientation. | Keep `nipple-survey-r01` as an ADR 0003 geometry variant. The focused export closes the survey’s open surface. Its frame 43 section moved 5.25 mm and its turning contour moved 5.25 px. |
| Mammary lobes | Preserve openings and silhouettes across 24 views within 1 px, saved cuts at frames 12 and 48 within 0.100 mm, and display-only Worked orientation. | The current focused decimation missed the frame 48 cut limit by 0.049 mm (0.149 mm measured). Retain the current survey export. Prioritize a future shared-base rebuild protecting that cut. |
| Lactiferous ducts | Preserve the frame 12 duct beside the gland and frame 48 orientation. Retain all 44 closed envelopes without new self-intersections or collisions. Require at most 0.1 mm section/landmark departure and 1 px saved-view outline departure. Preserve the owner’s separate strict outline limit of less than 1 px over 24 frozen views. Its 0.10 mm surface union is a construction parameter. | The current focused decimation moved the frame 12 section by 0.205 mm and the maximum frozen outline by 4.37 px. Retain the current survey export. |

Fat, lobes and ducts remain separate because these particular focused decimations missed protected survey geometry. Only the papilla finding establishes a topology difference requiring a geometry variant here.

**Saved-camera areola measurement.** At source revision `692214d1`, the local Gallery player loaded the current survey assembly and the selected assembly (shared torso and areola, four retained survey shells) in fresh Chrome contexts. Both used the default survey camera, identical projection and world matrices, a 1021 × 1197 viewport and a roughly 958 × 445 CSS-pixel scene. With the authored contact shader, depth and transparency intact, paired dark/light fragment passes isolated the visible contribution of the right areola. At 4× linear raster resolution and half coverage, the maximum bidirectional distance between boundary samples was 0.25 CSS px at each frame. Hiding the probe and cable uncovered zero ring samples at either frame in either assembly. At quarter and three-quarter coverage the largest distance was 0.36 px (rounded up). Local masks, camera matrices, matched captures and measurements are in `.artifacts/rgc-007/slice2/areola-camera/`.

A local browser trial fetched the same native torso for all three routes, verified its digest and posed it after loading. Each comparison opened a fresh browser context and visited frames 12 and 48 with identical controls. Uncompressed response-body growth was 721,066 bytes for survey, 1,282 for focused and 76,451 for axilla. Each is within the 1 MiB allowance. This qualifies the candidate geometry for migration. The delivery section below records the subsequent reader migration, final measurements and retirement.

The local qualification bundle is `.artifacts/rgc-007/slice2/long-crop/`. It contains the clean native replay, the matched player and Workbench comparison images, the original-stock measurements, and cold-cache request inventories. The final recipe rejected an incorrect skin digest before creating output. Repository checks passed: offline (303 Python tests and seven Gallery Node suites), integrity (2,680 LFS payloads), AssetKit tests (196), AssetKit validation and review (130 assessments), runtime slicer tests (14), and pre-commit. These checks covered the candidate checkpoint and the existing readers.

Replay from the repository root using the package [scientific environment](../../../models/breast_ultrasound/requirements.txt):

```sh
PYTHONPATH=src:experiments/ultrasound-sweep uv run --with-requirements models/breast_ultrasound/requirements.txt \
  python models/breast_ultrasound/recipes/torso-shared-r01/rebuild.py "$HRA_SKIN" "$FRESH_OUTPUT"
```

## Slice 2 delivery

The active player and all four Worked visits use the shared torso. Only the survey areola qualified for shell retirement. Workbench uses the export pin and pose in its current-review check. Four baked files and the obsolete torso recipe records were retired after checking readers. The focused cyst recipe reproduced its lesion center, probe contact and gap with the new torso.

The local Gallery release `10387b04165d97e777ece7b78b6c00eead1cc3d376f2c83f4af5b109a39ec850` replaces baseline `7fce3641dfef26d953d8b9ca285186bb13b910e053b922d26b3b5ccaf008ab09` for this comparison. Unique LFS bytes in the indexed tree fell from 1,190,030,549 to 1,182,610,498 (7,420,051 saved). Complete release bytes including the manifest fell from 1,461,823,919 to 1,454,294,693 (7,529,226 saved). The four retained shells account for the shortfall from the original full-sharing target.

| Empty-cache route through frames 12 and 48 | Uncompressed byte delta |
| --- | ---: |
| Breast survey | +725,692 |
| Axilla | +81,077 |
| Focused breast and each of the other 25 standalone sweeps | +415 each |

Full-aperture worst errors were 0.184 mm for survey, 0.111 mm for axilla, and 0.379 mm for focused at both ordinary and +3 mm pressure. The six captured standalone views reproduced the qualified scene. All four Worked visits opened in the browser. Across 15 registered chapters, the largest p95 slice-and-redraw time was 6.7 ms and the maximum was 8.3 ms. Workbench exercised grouped review, saved poses, motion and recovery. Browser negative controls exercised unknown and unqualified poses, invalid parameters, a corrupt mesh, and missing and corrupt weights.

The [Worked package recovery instructions](../../../experiments/ultrasound-sweep/gallery-worked/README.md) describe the clean replay. The RGC-007 rollback point before the HRA migration is `7c8696fb`. Local comparison and timing evidence is under `.artifacts/rgc-007/migration/`.

The offline and payload-integrity gates passed (303 Python tests, seven Gallery Node suites and 2,680 local LFS payloads). AssetKit passed 197 tests, validated the registry without warnings and checked 130 assessments. All 18 runtime tests and all pre-commit hooks passed. The final browser negative controls also rejected a missing canonical mesh and a channel bound to the wrong mesh.

## Slice 1 abdominal delivery

The single native s1233 export has 146,762 triangles and 2,651,036 bytes. It serves all ten sweeps and seven Worked visits. The 49 center rays per sweep stayed within 0.507 mm. Contraction moved the protected aperture rays by less than 0.001 mm relative to the unified full-resolution control. The largest center residual for gallbladder was 0.327 mm. The old 0.05 mm reduction rule continues to apply to contraction of a given control.

Gallery showed seated probes at gallbladder frames 12 and 48, Worked biliary stone and the gallbladder chapters of the comprehensive survey. Both comprehensive survey and limited pancreas now bind one torso per visit. The shared fit also protects saved AAA repeat and iliac windows beyond the standalone path. The earlier left iliac short-axis Worked raster retains its preexisting 1.804 mm worst center distance. The accepted acquisition and media were preserved. The local [qualification recipe](../../../models/skin/recipes/s1233-shared-r01/README.md) and `.artifacts/rgc-007/ct/` contain the measurements and matched views.

From HRA rollback `ea73309e` to local Gallery manifest `eb83489f8cb909b77a055f58cd7c7309cb624d04ae6bcc831be1398d574ba781`, unique tracked LFS bytes fell from 1,182,610,498 to 1,159,249,800. Complete Gallery bytes fell from 1,454,294,693 to 1,430,644,898. The ten changed sweep cold-cache deltas in bytes were gallbladder +25,024, liver +25,780, portal vein +26,284, pancreas +25,204, spleen +30,316, right kidney +28,660, left kidney +29,164, aorta +22,792, IVC +26,248 and aortic screening +14,944. Other routes share the 68-byte descriptor reduction. Historical per-sweep recipes still supply pinned provenance for the CT fit. Ten redundant exterior exports were removed.

A subsequent [Wave 2 liver qualification](../../campaigns/asset-reconciliation-wave-2.md#slice-2b--native-ct-liver-rib-and-trachea-qualification) reproduced a separate limit in the Worked limited-pancreas retry. The shared display torso misses the 0.5 mm seating gate at all 25 saved positions (maximum 1.704 mm). The issued pancreas-specific torso gives 0.406 mm and reproduces the original reference byte-for-byte. The 49-frame standalone abdominal checks above cover different acquisitions. The active Worked retry remains open.

## Slice 1 neck delivery and final accounting

The 139,216-triangle, 2,526,632-byte shared s1127 export serves all four standalone sweeps and three registered Worked thyroid visits. At every saved frame, thyroid center residuals stayed below 0.065 mm on both sides. Maximum deformed lens error was 0.621 mm on the right and 0.734 mm on the left. The two limited Worked retry windows stayed below 0.463 mm. In opaque comparisons a preliminary blend introduced a posterior neck ridge. Restricting the fit to anterior skin removed it. Mild anterior shading remains. Opaque and axial witnesses and the exact export pin are in the [shared neck review](../../../experiments/ultrasound-sweep/development/asset-reviews/s1127-shared-exterior-r01/reviews.json).

From abdominal rollback `142bf30a` to final local Gallery manifest `68f6f712a48b573c3569327539bcb4669928479a9916086a27afc0a34645841f`, unique tracked LFS bytes fell from 1,159,249,800 to 1,157,635,446. Complete Gallery bytes fell from 1,430,644,898 to 1,428,881,318. On the neck slice, uncompressed cold loads changed by +444,056 bytes for each thyroid sweep, +322,052 bytes for each carotid sweep and −40 bytes for each of the other 24 sweeps. The two superseded bilateral exteriors were retired after the exact-path check and reader verification.

Together the CT slices removed 24,975,052 unique LFS bytes (23.82 MiB). Across HRA and CT, the maintained tree saved 32,395,103 unique LFS bytes and the complete local Gallery saved 32,942,601 bytes. Of 28 comparable empty-cache routes, breast survey had the largest cumulative increase, 725,584 bytes. The release kept the four documented survey-shell exceptions. All 6,866 player scan, section and saved sweep-script routes compared equal by SHA-256 and size to the pre-HRA release. Each assembled slice passed the offline, integrity, AssetKit, runtime, review and pre-commit gates. Final Workbench verified 79 review packages and 73 exact motion scan/reference pairs.

## Acceptance

- [x] **Slice 1 (`s1233` + `s1127`):** `10→1` `s1233` torso and `2→1` `s1127` torso qualified and retired independently (assess the combined `>= 22 MiB` savings gate after both land), zero runtime deformation code, all 14 standalone tours + 10 Worked visits migrated and passing contact/visual/playback checks, and superseded baked `torso.mesh` files deleted.
- [x] **Slice 2 (HRA breast & axilla):** `3→1` native HRA torso and five shell decisions recorded, with an ADR 0003 teaching/contact finding for each retained duplicate. Target `10→5` shells and `>= 10 MiB` net LFS reduction with full sharing. Report the actual saving and explained shortfall for qualified exceptions. Require **zero** binary vertex/index diff files, runtime supine (`breast`) and arm-abduction (`axilla`) poses verified on contact aperture (`verify_breast_contact.py`), section-cut tolerance (geometry/tolerance check, not legacy float32 byte identity), frame timing (`<= 16 ms` p95), visual comparison in Gallery & Workbench, and every superseded baked export deleted.
- [x] **Negative / failure checks:** Exercise an omitted pose on both a native and an already-posed survey export. Reject an unknown pose ID, a known pose on an unqualified export, a channel bound to the wrong mesh, invalid pose parameters, a missing or hash-mismatched canonical mesh, and missing or hash-mismatched required pose inputs (including axilla weights). Verify explicit failures in runtime tests (`npm --prefix packages/ultrasound-runtime test`) and browser checks.
- [x] **Repository gates pass on each slice:**
  - `uv run python tools/verify.py offline`
  - `uv run python tools/verify.py payload-integrity`
  - `uv run pytest src/assetkit/tests -q`
  - `uv run assetkit validate`
  - `uv run assetkit review check`
  - `uv run pre-commit run --all-files`
- [x] **Delivery accounting:** Report exact unique LFS bytes before/after, complete Gallery release payload bytes before/after, per-sweep cold-cache delta (sum uncompressed response-body bytes fetched for the same route, actions and cache-empty start; count each fetched resource including runtime and sidecars). A sweep consolidating onto canonical meshes may grow by at most 1,048,576 bytes (1.0 MiB); report compressed transfer and warm-cache reuse separately when measured. Record the tested commit SHA and rollback anchor (`df006f93` / `68780fee`).
