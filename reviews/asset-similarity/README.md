# Similar asset reviews

Open [Similar assets](http://127.0.0.1:8891/#similar) for all maintained shortlist pairs or the [maintenance plan](http://127.0.0.1:8891/#similar/maintenance) for explicit source commitments. Use [the three filters](../../sites/assetkit/README.md#similar-assets) to select a scope, review status and relationship. A saved review can resolve a historical question without adding an active maintenance commitment.

## Choose a maintenance strategy

Use the [similarity glossary](../../src/assetkit/GLOSSARY.md#similarity). Record the measured relationship separately from the maintenance decision. Check common source identity, anatomy, side, coordinate frame, rights, motion and the learner’s task before reusing geometry.

| Relationship | Default action | Keep separate when |
| --- | --- | --- |
| Duplicate file | **Consolidate** onto one path after [retention checks](../../docs/WORKFLOW.md#retention). | An issued route, independent recovery or replay needs a specific path. Two IDs already sharing a path cost no extra file. |
| Equivalent geometry | Use **Derivative** for a generated edition. Identify the editable input. | Packing, motion, material or placement has a distinct purpose. |
| Geometric subset | Use **Presentation** to isolate the subset on a loaded model. | A separate assessment or smaller download matters. An isolated diaphragm is about 36 times smaller than the muscle atlas. |
| Partial overlap | **Share components** once in the source. Preserve each selection and finish. | Merge whole assemblies only if one can serve every task, frame, interaction and delivery budget. |
| Near-duplicate geometry | Reproduce the difference from one source. Use **Variant** for a necessary pose, case fit or control. | The difference changes the exercise or exposes a regression. Check the original pose and landmarks. |

Choose **Alternative** for independent sources or tasks, **Unrelated** for a false lead, **Investigate** for a pending decision and **Retire** only after migrating readers and verifying recovery. A decision never rewrites an asset or route. A presentation preset requires a verified geometric subset.

## Shared source without a surface match

Use **Shared source** when a reproducible common input warrants joint maintenance despite **Unconfirmed** geometry. Pin the donor digest in both export records or identify the exact digest fields in two independent owner records. In AssetKit choose **Share components** or **Variant**. Use **Investigate** to reopen the question. Keep the original strict and near-match thresholds. A change in measured relationship requires another review.

- [Eye courses and muscle atlas](../../models/muscle/README.md#shared-regional-parts) share native positions across two eye scenes. Their stored coordinate encodings differ. Maintain the source parts and preserve the individual scene, shading and registration contracts.
- [Twenty-week biometry](../../models/pregnancy_mid_biometry_worked/README.md#replay) uses the same [falx donor](../../models/pregnancy_mid_ultrasound/exports/neuro-face-r01/falx.mesh) for distinct head fits. The normal and limited cases differ by up to 0.148 mm before alignment and 0.214% of span after alignment. The latter exceeds the 0.2% near-match screen. Keep both calibrations. Run [the falx check](../../models/pregnancy_mid_biometry_worked/recipes/check_falx.py) in the same scientific environment as the owner recipe. It checks all three case fits, an isolated edit and a truncated input. The third fit is a control outside the shortlisted pair.

## Audit and reopen

The review writer orders pairs by export key and uses [one line per decision](../../src/med_assets/governance.py). Keep the decision, notes and evidence together when reviewing a diff. Use the review command or the dashboard to save a change.

```sh
uv run assetkit similar --maintenance
uv run assetkit similar --maintenance --verify
uv run assetkit similar --verify
```

The first command checks [source contracts](sources.json) against the [decision ledger](decisions.json). An explicit `pairs` list selects the demonstrated edges within a group. Without it the group covers every two keys. Give separate groups to selections with different sources, checks or relationships. Input paths belong to the repository. Update the source group and rerun its owner check before reviewing a change. **Save decision** or `uv run assetkit curate submission.json` binds the two exports, reader and assessment metadata, source contract and input digests. Changed inputs reopen the decision. Missing inputs, changed lifecycle, unresolved decisions and failed measurements block a clean audit.

The second command requires hydrated exports. It measures static surfaces where supported and checks source-specific constraints. The [breathing pair](../../body/breathing/exports/dome-motion-r01/README.md#rebuild) has no static comparison. Its plan check verifies the scene identities and motion inputs. Run the separate Blender replay to measure motion. The third screens the whole library, including draft and retained revisions. Use `uv run assetkit similar <left-key> <right-key>` for a single comparison. The name groups in `inventory` are search leads. They do not measure surfaces or recoverable storage.

The [comparison](../../src/assetkit/comparison.py) fits one positive uniform scale and translation to the starting pose. It uses [source IDs](../../src/assetkit/components.py) before face counts. Exact coordinate sets can prove a face reordering by comparing oriented triangles and their multiplicities. Otherwise strict matches require unambiguous corresponding corners within one millionth of fitted span. Reversed winding and changed diagonals cannot authorize a preset. The 0.2% near-match flag is an exploratory threshold for equal-sized single surfaces in corresponding corner order. It can miss rotations, different tessellation or large pose changes.

## Source and variant checks

The December 2026 audit at local pre-PR checkpoint `6aeeca34` identified 108 additions to the 36 existing commitments. The plan covers 144 pairs on 146 export keys in 61 lineages. One pair can share an export with several others. These counts describe maintenance scope, not independent editable files.

| Group | What to check after a change |
| --- | --- |
| Two parotid selections and the early uterus | Recheck the [explicit gland aliases](../../src/assetkit/components.py) and [connected shells](packed-parts.json). Exact native matches require 3,408 and 5,448 oriented faces respectively, unit scale and zero translation. Keep the 1,552-face cavity separate. |
| 84 calibrated comparisons | Trace each supported fit to its exact donor through a named reference or pinned recipe member. Check the original vertex count and ordered face indices. Rebuild the affected cases and check each saved view. The 19 donors and 51 fitted outputs include 40 direct comparisons and 44 comparisons between fits. |
| 21 other dependencies | Verify the named parts, recipe and case-specific constraints. The Duplex contact and display surfaces share 4,324 faces with the same winding and 4,325 with opposite winding. The late head and tissue share 3,840 opposite faces. These are interfaces with different roles. |
| Workshop breathing within those 21 | Check the liver and two lung GLBs against [the input manifest](../../body/breathing/animation-manifest.json). Five lobes and the liver share geometry. The diaphragm is authored separately. Check both the [clip and assembly replay](../../body/breathing/README.md#replay-and-verify) and all 121 frames of the dome edition. |

The six additional historical parotid comparisons found by the alias check preserve their issued routes. Their decisions add no maintenance commitments. The remaining 383 weak leads stay in discovery. Revisit relationships when the named input, case, delivery or task changes.

## Historical and draft reviews

The 2026-12-27 review covered 24 maintained–retained pairs, ten retained–retained pairs and 11 draft pairs. See the [pair decisions](decisions.json) for the individual reasons. The 34 historical reviews preserve issued deliveries, comparison controls and rebuild inputs. Check the [retention rules](../../docs/WORKFLOW.md#retention) before removing any of them.

### Fetal heart development review

Choose **Draft** and search for `fetal heart development review`. The [guided case](../../models/pregnancy_mid_ultrasound/cardiac-parts.md) uses r02. Its [recipe](../../models/pregnancy_mid_ultrasound/recipes/cardiac_return.py) reads the r01 exports and verifies each source hash. Keep both revisions as drafts and compare the 11 shortlisted parts together.

All 11 pairs have identical vertex streams and identical oriented triangles by original vertex index. The septum is byte-identical at two pinned paths. The other ten have different index ordering. Exact coordinate comparison resolves the aortic outflow even though nearby vertices make tolerance-based matching ambiguous. The result covers these parts only. Other r02 structures changed, and the review grants no teaching qualification.

## Edit a shared source

- Use the [right-arm](../../models/joints/recipes/z-right-arm/README.md) and [right-leg](../../models/joints/recipes/z-right-leg/README.md) recipes for the common Z-Anatomy bones. Use the [pelvic assembly](../../assemblies/hra-female-pelvis/README.md) for the linked bladder and reproductive views.
- The [position projection tool](../../tools/rebuild_shared_parts.py) transfers named coordinates from a pinned master to the reviewed layouts. The source group identifies either a master export or a recipe whose source is the master. Hydrate each layout, recover the [full skeleton](../../models/skeleton/exports/teaching-economy-r01/README.md#rebuild) and [muscle atlas](../../models/muscle/exports/teaching-economy-r02/README.md#rebuild), and restore the [diaphragm control](../../models/diaphragm/exports/z-native-static-r01/README.md#evidence-and-source-boundary) for the full check.

```sh
uv run python tools/rebuild_shared_parts.py
uv run python tools/rebuild_shared_parts.py --group dentition --edited /path/to/edited-master.glb --output .artifacts/dental-proposal
```

The first command checks every registered projection. It reproduces each layout byte for byte, moves a shared vertex on each named part in memory and rejects an incompatible index stream. The second writes a fresh review candidate. Use the master’s original frame, vertex order and indices. Move seam copies together. Each target retains its selection, materials, index layout and normals. Recompute affected shading and repeat topology, registration and teaching checks before adopting a change. The projection requires the reviewed layouts and does not replace their independent rebuild or recovery paths.

For BodyParts3D use `uv run python tools/verify_bp3d_parts.py --isa /path/to/isa.zip --partof /path/to/partof.zip`. The [head](../../sources/datasets/bp3d-4.0-head-studies/external-source-map.json) and [body](../../sources/datasets/bp3d-4.0-body-studies/external-source-map.json) maps pin the original files. The checker accepts only an exact member or the observed publisher notice update when restoring the historical header in memory reproduces the pinned hash. It does not alter archives, license records or historical pins. Keep FJ1263 winding and FJ1275 topology specific to each assessed delivery until requalified.

The [dental contact check](../teeth_gums/2026-10-26-set-contact-checkpoint/README.md) limits this set to an exterior overview. Within each arch, 22 neighboring pairs cross and four have gaps. The [maintenance tests](../../src/assetkit/tests/test_maintenance.py) bind those observations to the issued file and check native placement in both layouts. Reassess contacts on edited teeth. Never infer bite accuracy from a successful replay.

## Existing controls

After the AssetKit recovery, the Clinical heartbeat and shared static Atlas both passed the [exterior visibility rule](../../heart/exterior-presentation/visibility-spec.json). Keep the assessed Workshop placement. The [Worked breast fat trial](../../models/breast_worked_fat/README.md#retired-r03-trial) records why its three comparisons left the queue.

Reuse the corrected Workshop surfaces. Generate [breathing clips](../../body/breathing/README.md#replay-and-verify) and [heart exteriors](../../heart/exterior-presentation/README.md#reproduce-and-check) only for replay. A resting match can hide motion or a different placement.

Keep a superseded input when a regression test needs its failure. The [mid-pregnancy check](../../models/pregnancy_mid_ultrasound/check_trunk_fit.py) uses r01 to reproduce crossings that r02 clears by moving one vertex per surface.
