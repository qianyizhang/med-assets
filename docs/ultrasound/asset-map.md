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

The frozen inventory uses the following relations. Read each against its recorded acquisition and wave.

| Relation | Inventory meaning |
| --- | --- |
| `canonical` | The primary use resolves to an exact AssetKit export, possibly through an existing sweep pin. |
| `variant` | The primary use pins a case or pathology variant with recorded donor provenance. |
| `adapted-downstream` | An exact pin with a downstream operation limited to rigid placement, clipping, styling or composition. |
| `companion-only` | The exact export appears as a secondary anatomy view. The primary part has its own row. |
| `exception` | Procedural use in one of the four categories above. Check the recorded disposition before relying on it. |
| `unmigrated-gap` | A structural use lacked a conforming binding at review. A known donor or matching digest may still be recorded. |

## Inventory replay and checks

The [frozen study ledger](../../records/campaigns/ultrasound-refinement/README.md) describes the old denominator and exceptions. The [Library check](../../reviews/ultrasound/README.md) verifies admitted meshes and reviewed chapter identities directly. Run from the repository root.

```sh
uv run python -m assetkit.ultrasound.gallery
uv run python tools/verify.py offline
```

For the original CSV and playback rehearsal see the [historical instructions](https://github.com/qianyizhang/med-assets/blob/d93db10618e655842e2739984d81ef7f5ebada44/docs/ultrasound/asset-map.md#inventory-replay-and-checks). Gallery uses the [Library compiler](../../sites/anatomy-gallery/tools/compile_library.mjs) and [delivery verification](../../sites/anatomy-gallery/tools/verification/ultrasound.mjs). The regional screens load the [selected study](../../packages/ultrasound-runtime/regional/guided-studies.json) independently.

## Asset classes and where they live

| Looking for | Start with |
| --- | --- |
| CT exteriors | [Abdominal](../../models/liver_s1233/) and [neck](../../models/thyroid_s1127/) packages. Follow the voxel frame, export pin and mesh-specific review. |
| Atlas adaptations | Trace `sourceIds` in [breast](../../models/breast_ultrasound/), [axilla](../../models/axilla_ultrasound/), [placenta](../../models/pregnancy_late_ultrasound/) and [heart](../../models/pregnancy_mid_ultrasound/) revisions. |
| Authored pregnancy stages | [Stage recipes](../../experiments/ultrasound-sweep/) and the corresponding `models/pregnancy_*_ultrasound/` owners. Match the stage and teaching task. |
| Pathology, internal anatomy and acquisition state | [Case records](../../experiments/ultrasound-sweep/cases/README.md) and [frozen visits](../../lessons/ultrasound-anatomy/README.md#worked-visits). Distinguish governed geometry from modeled signals, overlays and measurement exercises. |
| Historical playback and comparisons | [Standalone sweeps](../../experiments/ultrasound-sweep/gallery-discovery/README.md) and [Worked exams](../../experiments/ultrasound-sweep/gallery-worked/README.md) retain source and playback identities. Current Gallery builds omit both players. |

## Held and deferred 3D tasks

These decisions apply to the original acquisitions. Use the [regional issue list](README.md#known-issues-and-the-v11-target) for released Guides.

- **Breast ducts, pancreas and right kidney.** Independent review qualified two exact standalone duct exports at the scoped 12,000-triangle cap. The breast survey task locates the modeled duct beside the gland. The focused sweep task locates the branch beneath the right papilla. The Worked duct tasks remain held. The pancreas exterior is available for orientation. Its raw scan section failed review. The right-kidney pole-to-pole chord crosses the medial recess, so the continuous-tissue caliper task stays open. [Wave 5A breast and axilla checkpoint](../../records/campaigns/ultrasound-refinement/wave-5a/README.md#breast-and-axilla-checkpoint)
- **Carotids, cervical nodes and organ subdivisions.** The [opt-in thyroid pilot](../../records/campaigns/ultrasound-refinement/wave-5b-trial/README.md#independent-asset-ratings) verified bilateral level III node placement with separate cortex and hilum. Additional cervical node levels, left carotid, external carotid (ECA) and vertebral artery (VA) chapter-specific detail, and normal organ subparts still need suitable sources and reviewed placements.
- **Worked acquisitions.** The bowel-gas shadow and repeat window are acquisition effects. Wave 5B registered the governed left cyst in both saved planes. [Canonical decisions](../../records/campaigns/ultrasound-refinement/wave-5b/closeout.json) The omphalocele membrane, herniated bowel and altered cord were recorded as needing governed variants for Wave 5D.

The [independent follow-up](https://github.com/qianyizhang/med-assets/blob/d93db10618e655842e2739984d81ef7f5ebada44/records/campaigns/ultrasound-refinement/wave-4-review/README.md), [Wave 4A receipt](https://github.com/qianyizhang/med-assets/blob/d93db10618e655842e2739984d81ef7f5ebada44/records/campaigns/ultrasound-refinement/wave-4a/README.md) and [Wave 4B receipt](https://github.com/qianyizhang/med-assets/blob/d93db10618e655842e2739984d81ef7f5ebada44/records/campaigns/ultrasound-refinement/wave-4b/README.md) list the exact packages and chapter bindings. The worked cases supply acquisition, Doppler and measurement evidence.
