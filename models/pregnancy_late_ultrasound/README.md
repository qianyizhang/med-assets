# Late-pregnancy ultrasound reference anatomy

One modeled singleton at about 32 weeks supplies the scene ports for the presentation, growth-plane and cord sweeps. Locate the lower presenting calvarium, recognize the upper anterior placental placement, or follow the free cord segment. The cavity port gives the outer extent of the modeled space. Gross orientation and landmark placement are the teaching scope. Clinical biometry, Doppler flow, fluid quantification and pathology require separate evidence.

| Port | Intended view |
| --- | --- |
| `fetus` | Head-to-trunk orientation in the pelvic window at frame 12 and whole-fetus context in the biometry and cord sweeps |
| `calvarium` | Focused vault outline in the axial growth-plane companion at frame 12 |
| `amniotic-cavity` | Orientation to the surrounding space in the presentation sweep at frame 48 |
| `placenta` | Anterior site, maternal lobulation and the relation to the modeled uterine wall in the presentation sweep at frame 30 |
| `cord` | Course from the fetal insertion at frame 12 to the free segment at frame 48 |

The source is the project-authored [late gestation field](../../experiments/ultrasound-sweep/gestational_anatomy.py). Its maternal frame has right, anterior and superior positive axes. The recipe applies the same rigid fetal placement as the acquisition, then stores vertices at 1.5 mm per scene unit with the original model origin. [Reference pins](reference.json) identify the exact field code, shared shape primitives and scene scale. The field geometry is project-authored and has no separately declared public reuse license. Acquisition context and external references are credited in the [track declarations](../../experiments/ultrasound-sweep/gestational-tracks.json).

## Late-trimester context ports

The maintained r05 revision preserves seven exact meshes delivered in the standalone sweeps. Its teaching evidence covers the listed orientation tasks only. The [replay and source ledger](recipes/late-context-r05/README.md) records their native frame and recovery inputs. The [scoped teaching reviews](../../experiments/ultrasound-sweep/development/asset-reviews/pregnancy-late-context-wave-5a/reviews.json) record eight exact static orientation uses.

| Port | Saved orientation task |
| --- | --- |
| `cavum`, `thalami` | Locate the midline cavum beside the paired thalami and recognize the two thalamic outlines in the oblique head view and full section at Biometry 12 |
| `stomach`, `umbilical-vein` | Distinguish the rounded stomach from the curved venous profile in the full section at Biometry 30. Use oblique stomach context and the axial bend |
| `spine` | Locate the posterior spinal landmark in the full section at Biometry 30 and its segmented course in the sagittal scene at Biometry 48 |
| `umbilical-vein` | Locate the modeled fetal abdominal entry in the full section and sagittal context at Cord 12 |
| `cervical-canal`, `maternal-bladder` | Locate the short canal and shallow bladder beside the presenting head at Presentation 12. Use the full section first for the canal |

## Falx and femur display

The [fetal display recipe](recipes/fetal-tail-r01/README.md) supplies the falx at Biometry frame 12 and the paired femoral shafts at frame 48. The [accepted orientation review](../../experiments/ultrasound-sweep/development/asset-reviews/pregnancy-fetal-landmarks-wave-5a/reviews.json) uses sagittal 3D and the full frame-48 section to locate the shafts. The saved acquisition has no caliper or magnifier for this task.

## Replay and measure

Use the pinned [sweep Python environment](../../experiments/ultrasound-sweep/README.md#replay) and Blender 5.2.3 LTS Release Candidate `fab76e95306d`. From the repository root, add `experiments/ultrasound-sweep` to `PYTHONPATH`. Use a fresh scratch output directory.

```sh
python models/pregnancy_late_ultrasound/rebuild.py "$REPLAY" --blender "$BLENDER"
python models/pregnancy_late_ultrasound/verify.py "$REPLAY" "$BASELINE_SWEEPS" "$REPORT"
```

The rebuild samples both the authored zero surface and a lightly faired field, then uses quadric edge collapse on the faired surface. The verifier reimports packed meshes, checks topology and triangle counts, measures bidirectional distance to the unfaired reference at 0.5 mm sample spacing, and compares turning silhouettes against the dense faired surface at 3 px/mm. Saved-cut distances diagnose changes in the plane without substituting for the 3D distance gate. The baseline needs the three previously built late sweeps with their original poses.

The exact export identities and source limits are in the [package record](asset.record.json). Each taught port needs an independent review of its exact served mesh and learner action before adoption.

## Geometry qualification

Both clean replays matched all four packed exports. All four ports met the topology and 1.5 mm bidirectional distance limits. The [geometry receipt](geometry.json) records the exact identities and baseline cuts.

| Port | Triangles | Maximum 3D distance | Turning silhouette |
| --- | ---: | ---: | ---: |
| Amniotic cavity | 7,998 | 0.33 mm | 0.56 px |
| Placenta (r01, earlier schematic) | 8,000 | 0.42 mm | 0.50 px |
| Cord | 5,000 | 0.09 mm | 0.50 px |
| Fetus (r01, correction baseline) | 8,000 | 1.48 mm | 1.52 px |
| Fetus (r03, adopted) | 8,000 | 1.48 mm | 1.00 px |

Revision r01 remains maintained. The cavity and cord still serve the sweeps, the original placental schematic supports frozen playback and the [r03 correction](fetus-corrections.json) consumes the exact r01 fetal exterior. The r01 fetal exterior and the subsequent full-exterior trial both exceeded the turning limit at the flexed hand. The r03 display uses the authored fetal field as its acquisition reference. [Calvarium geometry and earlier full-exterior trial](calvarium-geometry.json)

## Full fetal exterior replay

Revision r03 moves 21 vertices near the flexed fingertips by at most 0.31 mm. Two clean r01 rebuilds yielded the same corrected bytes. The export is one closed, outward-wound shell with no intersecting or degenerate triangles. The frozen 24-view comparison and two independent sample phases each measure 1.00 px at 3 px/mm. Both saved cuts remain within 0.43 mm of the authored field. [Fetal geometry receipt](fetus-r03-geometry.json)

```sh
python models/pregnancy_late_ultrasound/rebuild_fetus.py "$REPLAY" --base-mesh "$R01_REPLAY/fetus.mesh"
```

The normal sweep builder loads r03 in all three late routes. The presentation companion uses the full exterior at frame 12. The biometry and cord companions retain their focused ports. The r03 fetal migration reproduced all 299 original pose, B-mode and overlay files before the later placental adaptation.

## Calvarium replay

Revision r02 isolates the modeled skull vault for two head-orientation views. Its basal rim and orbital openings remain part of one closed, outward-wound shell. The new port uses 8,000 triangles. It departs from the modeled boundary by up to 0.90 mm in 3D and from the dense faired turn by up to 0.79 px. The saved sections depart by up to 0.79 mm in the presentation view and 0.41 mm in the axial view. Two clean replays matched byte for byte.

The exact r02 calvarium stays pinned in the presentation and biometry scenes. The biometry chapter selects it for the saved head-plane companion. The cavity and cord continue to use r01.

Use PyMeshLab `2025.7.post1` in the pinned sweep Python environment. Run from the repository root with `experiments/ultrasound-sweep` on `PYTHONPATH` and `OMP_NUM_THREADS=1`.

```sh
python models/pregnancy_late_ultrasound/rebuild_calvarium.py "$REPLAY"
python models/pregnancy_late_ultrasound/verify.py "$REPLAY" "$BASELINE_SWEEPS" "$REPORT" --only calvarium
```

## Atlas-derived placental replay

Revision r04 preserves the HRA [full-term basal and chorionic plates](../placenta/README.md) as one shell. It joins the plates along 233 coincident rim vertices and retains the basal lobulation and irregular disc margin. The recipe turns the maternal face toward the case’s anterior uterine wall, fits the disc in that coordinate frame and compresses thickness near fetal contact. The [fit declaration](placenta-fit.json) pins the exact donor, maternal-stage source and transform. The full-term atlas remains the morphology source. The adaptation represents a modeled 32-week placement and keeps the study’s separate cord. Clinical thickness, fetal growth, perfusion and pathology remain outside this scope. [HRA credit and license](../placenta/ATTRIBUTION.md)

The reimported shell uses 7,600 triangles and stays within 0.17 mm of the dense HRA fit. The packed shell has outward winding and zero detected open edges, intersections or degenerate faces. Its closest sampled fetal and outer uterine margins are 2.23 and 3.64 field mm. The existing cord endpoint lies 6.69 mm inside the shell along the maternal anterior ray. The fit changes the imaged placental contours, so the late sweep builder regenerates the modeled B-mode and overlays from the same packed mesh. The saved presentation still shows the anterior disc at frame 30. The cord route’s free-loop frame 48 remains clear of placental tissue. [Fit and section receipt](placenta-geometry.json)

Use the pinned sweep Python environment and PyMeshLab `2025.7.post1` with `experiments/ultrasound-sweep` on `PYTHONPATH` and `OMP_NUM_THREADS=1`. Supply the three original late sweep directories through `BASELINE_SWEEPS`.

```sh
python models/pregnancy_late_ultrasound/rebuild_placenta.py "$REPLAY"
python models/pregnancy_late_ultrasound/verify_placenta.py "$REPLAY" "$BASELINE_SWEEPS" "$REPORT"
```

## Draft maternal bladder fit for the regional scanner

[bladder-fit-r01](maternal_bladder.py) fits a schematic shallow bladder to the actual
maternal-context-r01 uterine wall and r06 torso. The smooth fit follows the varying wall
depth. A rigid shift cannot follow both envelopes while preserving this contour. The
recipe retains the native RAS origin and 1.5 mm units. The [r05 orientation review](../../experiments/ultrasound-sweep/development/asset-reviews/pregnancy-late-context-wave-5a/reviews.json)
and issued presentation sweep keep their original export.

The scratch reuse comparison against r05 found distinct geometry (view overlap 0.818).
The isolated candidate clears both uterine wall and cavity and restores 926 wall
samples previously labeled fluid. Treat the bladder as a supplemental maternal cue.
The presenting pole, canal and spine still need their own evidence.

[Rebuild the registered meshes and regional fields](../../experiments/ultrasound-sweep/volumetric/README.md).
