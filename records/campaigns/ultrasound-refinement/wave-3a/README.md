# Wave 3A · Modeled ultrasound reference anatomy

All 28 standalone sweeps resolve native AssetKit scene ports. This wave adds 15 worked-chapter companions, bringing scoped coverage to 30 of 410 audited chapters. Open **Modeled reference anatomy** from a bound worked chapter to inspect a registered view of the reference model. The worked exercise supplies its original acquisition, pose, observations, and measurements.

For example, **Embryonic crown–rump length** keeps its worked transvaginal acquisition. Its companion opens the seven-week transabdominal model at frame 29 to orient the embryo beside the yolk sac. The same companion mechanism opens the 32-week calvarium at the saved cephalic and head orientations.

## Package decisions

| Package | Native display ports and uses |
| --- | --- |
| [Breast](../../../../models/breast_ultrasound/README.md) | The survey uses the faired fibroglandular mantle. The radial reference uses a closed HRA-derived papilla at the original right nipple placement. Both display revisions declare the existing HRA breast package upstream. |
| [Axilla](../../../../models/axilla_ultrasound/README.md) | The cortex and enclosed fatty hilum retain the long-axis endpoints and saved longitudinal and transverse sections. The long-axis chapter uses the cortex companion. |
| [Seven weeks](../../../../models/pregnancy_early_ultrasound/README.md) | Uterus, sac, amnion, yolk sac, and embryo. Uterine orientation and embryonic poles have separate worked-chapter binds. |
| [Twelve weeks](../../../../models/pregnancy_first_ultrasound/README.md) | Fetus, placenta, uterus, and amniotic cavity. Both routes use the same stage geometry. Two chapters use the exact fetal profile for distinct orientation tasks. |
| [Twenty weeks](../../../../models/pregnancy_mid_ultrasound/README.md) | Fetus, calvarium, heart exterior, spine, placenta, and femoral shafts across five sweeps. The posterior placental rim loses coarse-grid holes while preserving its modeled hook. |
| [Thirty-two weeks](../../../../models/pregnancy_late_ultrasound/README.md) | Cavity, placenta, and cord on r01. The cephalic and head-plane companions select the r02 calvarium. The fetal exterior remains on the original model. |

These are agent reviews of exact exports for exterior orientation and landmark placement. Each adopted package includes matched neutral clay, authored-field or recipe sections, and a served scene at a named frame. The Gallery Development view compiles six package cards and preserves the record, witnesses, scores, and exact downloadable meshes offline.

## Held trials and prior assessments

- Both duct trials remain held. Their best full-outline departures were about 4.5 px for the survey and 4.6 px for the focused route against the 1 px limit. The radial companion supports orientation to the modeled papilla.
- The full late fetal exterior remains held. The measured retry reached 1.12 px against the 1 px turning limit and 1.64 mm against the 1.5 mm field-distance limit. The accepted skull vault supports gross head placement. The broad fetal context stays on its prior procedural mesh.
- The Wave 0 audit flagged incomplete breast assessments across 14 worked chapters. The refreshed delivery has exact reviews for the three new breast and axilla companions. The historical readability gaps remain on the old worked geometry assessments, whose family recipe fingerprint already differed at the pre-wave delivery. Revising those scores requires evidence for their particular worked parts and placements.
- The 197 coarse-voxel pregnancy chapters are the historical audit population. The 12 new pregnancy companions extend the primary normal chapters. Each procedure, biometry exercise, and Doppler exercise retains its original teaching evidence.

## Replay and controls

Use the [study replay environment](../../../../experiments/ultrasound-sweep/README.md#replay) and the replay and geometry commands in each package. The five modeled builders use the original acquisition geometry and load the pinned display bytes into separate scene slots. Assembly compares the staged mesh against the same native export. The four CT track manifests, the 15 earlier chapter digests, and the hash-pinned rubric stay byte-identical.

The [delivery receipt](delivery.json) identifies the verification run, the preserved files, exact export and chapter digests, and remaining limitations. The pre-retirement check found zero extra sweep consumers from the unpinned path. AssetKit retains the [Body Systems reviewed-stop adapter](../../assetkit-migration.md#remaining-adapters-and-retirement-conditions).

Exploratory geometry, logs, and browser captures are under the ignored `.artifacts/us-wave3a/` directory. Review scratch after 30 days. Package recipes, exact scene ports, and decisive review witnesses are retained by their owners.
