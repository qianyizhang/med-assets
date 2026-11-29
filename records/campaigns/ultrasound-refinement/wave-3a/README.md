# Wave 3A · Modeled ultrasound reference anatomy

All 28 standalone sweeps resolve native AssetKit scene ports. This wave adds 16 worked-chapter companions, bringing scoped coverage to 31 of 410 audited chapters. Open **Modeled reference anatomy** from a bound worked chapter to inspect a registered view of the reference model. The worked exercise supplies its original acquisition, pose, observations, and measurements.

For example, **Embryonic crown–rump length** keeps its worked transvaginal acquisition. Its companion opens the seven-week transabdominal model at frame 29 to orient the embryo beside the yolk sac. At 32 weeks, the cephalic companion shows the full fetus and the head-plane companion selects the calvarium.

## Package decisions

| Package | Native display ports and uses |
| --- | --- |
| [Breast](../../../../models/breast_ultrasound/README.md) | The survey uses the faired fibroglandular mantle. The radial reference uses a closed HRA-derived papilla at the original right nipple placement. Both display revisions declare the existing HRA breast package upstream. |
| [Axilla](../../../../models/axilla_ultrasound/README.md) | An adapted HRA capsule retains an irregular outline and the hilar depression. A separate modeled fatty hilum stays enclosed. The long-axis companion and both saved section orientations use the new geometry. |
| [Seven weeks](../../../../models/pregnancy_early_ultrasound/README.md) | Uterus, sac, amnion, yolk sac, and embryo. Uterine orientation and embryonic poles have separate worked-chapter binds. |
| [Twelve weeks](../../../../models/pregnancy_first_ultrasound/README.md) | Fetus, placenta, uterus, and amniotic cavity. Both routes use the same stage geometry. Two chapters use the exact fetal profile for distinct orientation tasks. |
| [Twenty weeks](../../../../models/pregnancy_mid_ultrasound/README.md) | The scaled adult cardiac exterior adds a distinct apex and base to the heart sweep and companion. The posterior placental rim retains the modeled hook used to teach edge location. |
| [Thirty-two weeks](../../../../models/pregnancy_late_ultrasound/README.md) | The adapted HRA placental disc serves all three late sweeps and the anterior-placenta companion. The cephalic companion uses the r03 fetal exterior and the head-plane companion uses the r02 calvarium. |

These are agent reviews of exact exports for exterior orientation and landmark placement. Each adopted package includes matched neutral clay, source or recipe sections, and a served scene at a named frame. Gallery Development preserves the records, witnesses, scores, and exact downloadable meshes offline.

## Anatomical upgrades

The axilla, mid cardiac sweep and three late sweeps regenerate modeled B-mode and overlays from the exact adapted exports at their original probe poses. The worked chapters keep their separately authored acquisitions. The worked late-pregnancy scene loads the retained r01 placenta so its outline continues to match that exercise. The late r04 fit is documented in the placental package. Sweep volume totals remain controls for the authored stage fields. [Anatomical upgrade receipt](anatomy-upgrades.json)

The mid-trimester placenta already shows the curved posterior edge and its relation to the cervix at the saved view. The full-term donor could add surface relief, but reproducing that posterior edge and cord attachment needs a separate mid-stage fit. The reviewed posterior port continues to support its current task. [Matched mid-placenta surfaces](../../../../experiments/ultrasound-sweep/development/asset-reviews/pregnancy-mid-wave-3a/placenta-clay.webp)

## Worked breast review refresh

The 14 chapters flagged by the Wave 0 audit now have complete readability observations. The original replay and the current worked scenes agree across 56 uses of the 11 historical review rows, including positions, normals, indices, transforms, cut and measurement data. The workbench applies the refreshed observations to the exact worked recipe and rendered part. Browser tests changed the recipe, geometry and rubric hashes one at a time and confirmed that each change withheld the current score. [Worked review records](../../../../experiments/ultrasound-sweep/development/asset-reviews/organs/reviews.json)

## Held trials and coverage

- Both duct trials remain held. Within-budget trials exceeded 1.0 px. The best meshes that met 1.0 px across all 24 turning views used 10,438 triangles for the survey and 11,478 for the focused route, exceeding the 8,000 cap. The radial companion continues to support orientation to the modeled papilla.
- The 197 coarse-voxel pregnancy chapters are the historical audit population. The 13 new pregnancy companions extend the primary normal chapters. Each procedure, biometry exercise, and Doppler exercise retains its original teaching evidence.

## Replay and controls

Use the [study replay environment](../../../../experiments/ultrasound-sweep/README.md#replay) and the replay and geometry commands in each package. The modeled builders load pinned meshes into named scene slots. For the upgraded acquisitions, assembly also checks that the raster receipt pins those exact meshes. The four CT track manifests, the 15 earlier chapter digests, and the hash-pinned rubric stay byte-identical.

The [governance delivery receipt](delivery.json) records the initial verified pins, preserved files, and held duct trials. The pre-retirement check found zero extra sweep consumers from the unpinned path. AssetKit retains the [Body Systems reviewed-stop adapter](../../assetkit-migration.md#remaining-adapters-and-retirement-conditions).

The [updated refinement guide](../../../../docs/ULTRASOUND_REFINEMENT_SPEC.md#modeled-schematic-and-atlas-adapted-assets) ended further tuning of the overlapping duct surfaces. The already-verified fetal r03 recipe uses a vertex correction table that predates the updated guide. Use a surface recipe that follows the current guide for a future fetal geometry revision.

Exploratory geometry, logs, and browser captures are under the ignored `.artifacts/us-wave3a/` directory. Review scratch after 30 days. Package recipes, exact scene ports, and decisive review witnesses are retained by their owners.

Closeout at `747d6e12` rechecked the assembled scene and acquisition identities, the 15 earlier CT chapter bindings, and the protected worked r01 placenta against the [upgrade receipt](anatomy-upgrades.json). Exactly 366 image files changed across its five named modeled sweeps. All pose files matched. The migration commit `47776566` and its original pre-rebase identity `7636ab7a` have the same Git tree. The comparison baseline `7b57e7f9` shares its tree with `f4d65fac`.
