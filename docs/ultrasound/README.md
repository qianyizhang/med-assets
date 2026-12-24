# Ultrasound Anatomy v1.0 candidate

Use [Guides](../../sites/workbench/guides/README.md) to teach and [Scanner](../../sites/workbench/README.md) to inspect the same private regional study. Both use regional format v2. The product version, the file format and Gallery’s published version have independent lifecycles.

The [selection](../../packages/ultrasound-runtime/regional/guided-studies.json) pins the cardiac study, renderer, filling companion, reference records and ordered guide catalog. It covers nine regions, 44 guides and 123 stops using 116 standard presets. Only Scanner exposes the four experimental controls. The prior combined study differed at 13 fetal images and the two outflow paths. It has no role in daily startup or regional recovery.

## Make a change

1. Start with a fresh [restore](../../sites/workbench/README.md#prepare-a-guided-study) from the selected private package. Preserve the original archive and digest. Use Scanner’s explicit study override for a new acquisition. Keep exploratory views outside the [authored guide catalog](../../sites/workbench/guides/guides.js).
2. Name the learner action, expected landmark, failure case and acceptable difference before comparing. Hold the study, pose, seed, display window, console and phase fixed unless one of them is the variable under test. Keep visible limitations beside matched views. Follow [asset qualification](refinement-spec.md#qualification-and-acceptance) for changed anatomy.
3. Run the [repository gates](../WORKFLOW.md#verification) and [paired player checks](../../sites/workbench/README.md#check-both-launchers). A changed selection requires a deliberate pin update. Test missing or changed bytes. Check representative saved planes and the ordered 49-frame heart and 41-frame pelvis sequences. Inspect motion and anatomical fit separately from hash agreement.
4. Submit changes through the [promotion PR](../adr/0008-promote-ultrasound-guides-by-pr.md). Include the previous and proposed digests, scoped results, one reusable lesson, unresolved limits and only permitted evidence. Keep restricted reference images and private marks local. Build and restore a new private package before switching installations.

## Decision register

| Topic | Disposition | What would change it |
| --- | --- | --- |
| Teaching selection | Local candidate only. Existing technical checks support reproducibility. | Review the selected learner tasks and resolve material holds in the promotion PR. |
| RV inflow | The replacement matches the checked image with 85/85 ventricular and 16/16 tricuspid paths clear. The obstructed control remains separate. | Review landmark visibility for the current acquisition before relying on it for teaching. The earlier hold applies to its original acquisition. |
| Motion and measurements | Authored probe paths and discrete valve states. Continuous cardiac motion, flow and measurement qualification remain outside scope. | A new task needs independent evidence and acceptance criteria. |
| Reference media | 83 selected local images support 89 views. Attribution and image hashes are verified at startup. | Clear the distribution rights of the selected references before any public release. |
| Previous playback | The [frozen local snapshot](../../sites/workbench/README.md#development) owns old scans, Worked visits and coverage results. The Gallery candidate keeps exact [Library exports](../../sites/anatomy-gallery/README.md#ultrasound-anatomy). | Reopen only a named task that warrants a new acquisition. Historical deferred counts are not a release checklist. |
| Recovery | The verified installation and private recovery ZIP are on the same machine. | An independently verified second copy is needed for protection against loss of this machine. |

The [asset map](asset-map.md) and [decision ledger](../../records/campaigns/ultrasound-refinement/README.md) identify evidence retained for older acquisitions. The [Library record](../../reviews/ultrasound/README.md) preserves exact exports and assessment bindings independently of historical assembly. Keep the evaluated source and decisions while those readers remain. The regional player starts and restores without those archives.
