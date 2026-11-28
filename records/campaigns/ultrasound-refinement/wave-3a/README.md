# Wave 3A · Modeled ultrasound reference anatomy

All 28 standalone sweeps resolve native AssetKit scene ports. This wave adds 15 worked-chapter companions, bringing scoped coverage to 30 of 410 audited chapters. Open **Modeled reference anatomy** from a bound worked chapter to inspect a registered view of the reference model. The worked exercise supplies its original acquisition, pose, observations, and measurements.

For example, **Embryonic crown–rump length** keeps its worked transvaginal acquisition. Its companion opens the seven-week transabdominal model at frame 29 to orient the embryo beside the yolk sac. At 32 weeks, the cephalic companion shows the full fetus and the head-plane companion selects the calvarium.

## Package decisions

| Package | Native display ports and uses |
| --- | --- |
| [Breast](../../../../models/breast_ultrasound/README.md) | The survey uses the faired fibroglandular mantle. The radial reference uses a closed HRA-derived papilla at the original right nipple placement. Both display revisions declare the existing HRA breast package upstream. |
| [Axilla](../../../../models/axilla_ultrasound/README.md) | The cortex and enclosed fatty hilum retain the long-axis endpoints and saved longitudinal and transverse sections. The long-axis chapter uses the cortex companion. |
| [Seven weeks](../../../../models/pregnancy_early_ultrasound/README.md) | Uterus, sac, amnion, yolk sac, and embryo. Uterine orientation and embryonic poles have separate worked-chapter binds. |
| [Twelve weeks](../../../../models/pregnancy_first_ultrasound/README.md) | Fetus, placenta, uterus, and amniotic cavity. Both routes use the same stage geometry. Two chapters use the exact fetal profile for distinct orientation tasks. |
| [Twenty weeks](../../../../models/pregnancy_mid_ultrasound/README.md) | Fetus, calvarium, heart exterior, spine, placenta, and femoral shafts across five sweeps. The posterior placental rim loses coarse-grid holes while preserving its modeled hook. |
| [Thirty-two weeks](../../../../models/pregnancy_late_ultrasound/README.md) | Cavity, placenta, and cord on r01. All three sweeps and the cephalic companion use the r03 fetal exterior. The head-plane companion selects the r02 calvarium. |

These are agent reviews of exact exports for exterior orientation and landmark placement. Each adopted package includes matched neutral clay, authored-field or recipe sections, and a served scene at a named frame. The Gallery Development view compiles six package cards and preserves the record, witnesses, scores, and exact downloadable meshes offline.

## Worked breast review refresh

The 14 chapters flagged by the Wave 0 audit now have complete readability observations. The original replay and the current worked scenes agree across 56 uses of the 11 historical review rows, including positions, normals, indices, transforms, cut and measurement data. The workbench applies the refreshed observations to the exact worked recipe and rendered part. Browser tests changed the recipe, geometry and rubric hashes one at a time and confirmed that each change withheld the current score. [Worked review records](../../../../experiments/ultrasound-sweep/development/asset-reviews/organs/reviews.json)

## Held trials and coverage

- Both duct trials remain held. Within-budget trials exceeded 1.0 px. The best meshes that met 1.0 px across all 24 turning views used 10,438 triangles for the survey and 11,478 for the focused route, exceeding the 8,000 cap. The radial companion continues to support orientation to the modeled papilla.
- The 197 coarse-voxel pregnancy chapters are the historical audit population. The 12 new pregnancy companions extend the primary normal chapters. Each procedure, biometry exercise, and Doppler exercise retains its original teaching evidence.

## Replay and controls

Use the [study replay environment](../../../../experiments/ultrasound-sweep/README.md#replay) and the replay and geometry commands in each package. The five modeled builders use the original acquisition geometry and load the pinned display bytes into separate scene slots. Assembly compares the staged mesh against the same native export. The four CT track manifests, the 15 earlier chapter digests, and the hash-pinned rubric stay byte-identical.

The [delivery receipt](delivery.json) identifies the verification run, the preserved files, exact export and chapter digests, and remaining limitations. The pre-retirement check found zero extra sweep consumers from the unpinned path. AssetKit retains the [Body Systems reviewed-stop adapter](../../assetkit-migration.md#remaining-adapters-and-retirement-conditions).

The [updated refinement guide](../../../../docs/ULTRASOUND_REFINEMENT_SPEC.md#modeled-schematic-and-atlas-adapted-assets) ended further tuning of the overlapping duct surfaces. The already-verified fetal r03 recipe uses a vertex correction table that predates the updated guide. Use a surface recipe that follows the current guide for a future fetal geometry revision.

Exploratory geometry, logs, and browser captures are under the ignored `.artifacts/us-wave3a/` directory. Review scratch after 30 days. Package recipes, exact scene ports, and decisive review witnesses are retained by their owners.
