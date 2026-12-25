# Ultrasound anatomy ownership and evidence

For new changes, follow the [regional selection](README.md) and [review method](refinement-spec.md). Source ownership and task approval are independent. Trace a mesh to its declared record, revision and export. A filename containing `trial` does not determine whether its geometry is active.

The selected study uses all six exports from the [left axilla package](../../models/breast_left_axilla_trial/README.md). Its inputs include the [authored mantle](../../models/breast_axillary_tail_trial/README.md) and [gland](../../models/breast_ultrasound/volumetric_poc/README.md). The earlier thyroid mesh is a reference control for the reviewed revisions. Keep those input chains with their reconstruction checks.

## AssetKit ownership and exceptions

Use AssetKit for every discrete structure, including contextual exteriors, ribs, vessels and lumina, ducts, cysts, nodes and fetal subparts. Look for compatible isolated parts first. Preserve the regional donor and frame wherever same-subject placement matters. Keep adjacent parts separable even when the renderer packages them together. Register each geometry-changing case adaptation with an exact revision, export and part, plus provenance through its revision `sourceIds`. Retain known fit, source and acquisition limits.

| Source region | Starting lineage |
| --- | --- |
| Abdomen and aorta | TotalSegmentator `s1233` and its registered subject-specific context |
| Thyroid and neck orientation | TotalSegmentator `s1127` with its own laterality, contact and source volumes |
| Bilateral duplex | Z-Anatomy cervical donor and current duplex frame. Reuse across worked carotid after case registration is evidenced. |
| Breast, axilla, pelvis and adult heart | Established HRA or governed regional atlas donors |
| Exteriors and skeleton | BodyParts3D where used, with independently registered regional fits |
| Pregnancy | The authored 7-, 12-, 20- and 32-week lineages and evidenced stage-specific donor parts |

Procedural exceptions cover diffuse layers or interfaces, acoustic effects, signal and measurement overlays, and kinematic deformation. A kinematic exception requires a separately governed static anatomy base. A layer or waveform exception carries its scope and reason in the chapter inventory. The modeled tracheal and vertebral surfaces and stage-specific gestational or amniotic cavity geometry require structural pins. Their acoustic effects and measurement overlays can have scoped exceptions. A missing binding is a structural gap. An exact pin with insufficient task evidence retains its binding and needs a task review. Exceptions approved for a named use can become candidates for a future procedural AssetKit record.

| Relation | Inventory meaning |
| --- | --- |
| `canonical` | The primary use resolves to an exact AssetKit export, possibly through an existing sweep pin. |
| `variant` | The primary use pins a case or pathology variant with recorded donor provenance. |
| `adapted-downstream` | An exact pin with a downstream operation limited to rigid placement, clipping, styling or composition. |
| `companion-only` | The exact export appears as a secondary anatomy view. The primary part has its own row. |
| `exception` | A recorded procedural use in one of the four allowed categories. Baseline classifications are candidates for Wave 5A confirmation. |
| `unmigrated-gap` | A current structural use lacks a conforming binding. A known donor or matching digest is recorded when available. |

## Inventory replay and checks

The [frozen study ledger](../../records/campaigns/ultrasound-refinement/README.md) describes the old denominator and exceptions. The [Library check](../../reviews/ultrasound/README.md) verifies admitted meshes and reviewed chapter identities directly. Run from the repository root.

```sh
uv run python -m assetkit.ultrasound.gallery
uv run python tools/verify.py offline
```

For the original CSV and playback rehearsal see the [historical instructions](https://github.com/qianyizhang/med-assets/blob/d93db10618e655842e2739984d81ef7f5ebada44/docs/ultrasound/asset-map.md#inventory-replay-and-checks). The Gallery candidate uses the [Library compiler](../../sites/anatomy-gallery/tools/compile_library.mjs) and [delivery verification](../../sites/anatomy-gallery/tools/verification/ultrasound.mjs). The regional screens load the [selected study](../../packages/ultrasound-runtime/regional/guided-studies.json) independently.

## Asset classes and where they live

| Asset class | What it is | Canonical location | Governed by |
| --- | --- | --- | --- |
| **1. CT-derived normal exteriors** | Refined TotalSegmentator `s1233` (abdomen/aorta) and `s1127` (neck) `.mesh` exports in voxel-index RAS frame (one source reconstruction can supply multiple display crops). | `models/{liver,kidney_right,kidney_left,spleen,gallbladder,pancreas,ivc,portal_vein}_s1233/`, `models/aorta/`, `models/{thyroid,trachea,carotid_right,carotid_left}_s1127/` | **AssetKit** (`asset.record.json` + LFS `.mesh` + exact workbench `meshSha256` reviews). |
| **2. Atlas-adapted models** | Reusable ultrasound exteriors adapted from canonical upstream repository donors (`models/breasts_hra`, `models/lymph_node`, `models/placenta`, `models/heart`) with explicit upstream `sourceIds`. | `models/breast_ultrasound/`, `models/axilla_ultrasound/` (`r02`), `models/pregnancy_late_ultrasound/` (`r04` placenta), `models/pregnancy_mid_ultrasound/` (`r02` heart) | **AssetKit** (linked to upstream donor lineage; verified in Asset Library). |
| **3. Project-authored modeled stages** | Deterministic multi-port meshes for gestational stages where no stage-calibrated patient CT/atlas exists (`7`, `12`, `20`, `32` weeks). | `models/pregnancy_{early,first,mid,late}_ultrasound/` + field recipes in `experiments/ultrasound-sweep/{build_early_pregnancy,pregnancy_anatomy,gestational_anatomy}.py` | **AssetKit** (`authored-sweep` frame + replayable recipes + scoped companion reviews). |
| **4. Clinical pathology & internal anatomy** | Replayable Blender/Python teaching geometry based on governed normal CT and HRA exports. The worked tours disclose the authored anatomy and the limits of the comparison. | Dedicated multi-part packages under `models/` + scoped `cases/*/consumer.json` companion bindings | **AssetKit** (`sourceIds` pinning the governed normal base + independent 4-axis review). |
| **5. Worked-case analytic exercises & acquisition states** | Live JS analytic raycasters (`tissue(...)` ellipsoids/tubes), Doppler gates, M-mode, calipers, limited-window retries, and clinical reports across 32 visits (410 chapters). | `experiments/ultrasound-sweep/cases/{organs,vascular,pregnancy,echo}/` (`cases.json`, `playable-*.js`, `consumer.json`) | Wave 5 migrates legacy structural primitives to AssetKit. Lesson recipes own acquisition, scoped signals, calipers and reports. The case, geometry and tour checks verify playback. |
| **6. Acquired comparisons and Gallery playback packs** | Licensed media, 28 frozen sweep archives, and a worked-exam layer with three digest-bound archives. | [Standalone packs](../../experiments/ultrasound-sweep/gallery-discovery/README.md) and [worked-exam packs](../../experiments/ultrasound-sweep/gallery-worked/README.md). | The [Library selection](../../reviews/ultrasound/README.md) governs current exports and figures. Retained ZIPs supply historical replay and named anatomy recipes. |

## Held and deferred 3D tasks

- **Breast ducts, pancreas and right kidney.** Independent review qualified two exact standalone duct exports at the scoped 12,000-triangle cap. The breast survey task locates the modeled duct beside the gland. The focused sweep task locates the branch beneath the right papilla. The Worked duct tasks remain held. The pancreas exterior is available for orientation. Its raw scan section failed review. The right-kidney pole-to-pole chord crosses the medial recess, so the continuous-tissue caliper task stays open. [Wave 5A breast and axilla checkpoint](../../records/campaigns/ultrasound-refinement/wave-5a/README.md#breast-and-axilla-checkpoint)
- **Carotids, cervical nodes and organ subdivisions.** The [opt-in thyroid pilot](../../records/campaigns/ultrasound-refinement/wave-5b-trial/README.md#independent-asset-ratings) verified bilateral level III node placement with separate cortex and hilum. Additional cervical node levels, left carotid, external carotid (ECA) and vertebral artery (VA) chapter-specific detail, and normal organ subparts still need suitable sources and reviewed placements.
- **Worked acquisitions.** The bowel-gas shadow and repeat window are acquisition effects. Wave 5B registered the governed left cyst in both saved planes. [Canonical decisions](../../records/campaigns/ultrasound-refinement/wave-5b/closeout.json) The omphalocele membrane, herniated bowel and altered cord require governed variants in Wave 5D.

The [independent follow-up](https://github.com/qianyizhang/med-assets/blob/d93db10618e655842e2739984d81ef7f5ebada44/records/campaigns/ultrasound-refinement/wave-4-review/README.md), [Wave 4A receipt](https://github.com/qianyizhang/med-assets/blob/d93db10618e655842e2739984d81ef7f5ebada44/records/campaigns/ultrasound-refinement/wave-4a/README.md) and [Wave 4B receipt](https://github.com/qianyizhang/med-assets/blob/d93db10618e655842e2739984d81ef7f5ebada44/records/campaigns/ultrasound-refinement/wave-4b/README.md) list the exact packages and chapter bindings. The worked cases supply acquisition, Doppler and measurement evidence.
