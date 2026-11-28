# Late-pregnancy ultrasound reference anatomy

One modeled singleton at about 32 weeks supplies the scene ports for the presentation, growth-plane and cord sweeps. Locate the lower presenting calvarium, recognize the upper anterior placental placement, or follow the free cord segment. The cavity port gives the outer extent of the modeled space. Gross orientation and landmark placement are the teaching scope. Clinical biometry, Doppler flow, fluid quantification and pathology require separate evidence.

| Port | Intended view |
| --- | --- |
| `fetus` | Head-to-trunk orientation in the pelvic window at frame 12 and whole-fetus context in the biometry and cord sweeps |
| `calvarium` | Focused vault outline in the axial growth-plane companion at frame 12 |
| `amniotic-cavity` | Orientation to the surrounding space in the presentation sweep at frame 48 |
| `placenta` | Anterior site and relation to the modeled uterine wall in the presentation sweep at frame 30 |
| `cord` | Course from the fetal insertion at frame 12 to the free segment at frame 48 |

The source is the project-authored [late gestation field](../../experiments/ultrasound-sweep/gestational_anatomy.py). Its maternal frame has right, anterior and superior positive axes. The recipe applies the same rigid fetal placement as the acquisition, then stores vertices at 1.5 mm per scene unit with the original model origin. [Reference pins](reference.json) identify the exact field code, shared shape primitives and scene scale. The field geometry is project-authored and has no separately declared public reuse license. Acquisition context and external references are credited in the [track declarations](../../experiments/ultrasound-sweep/gestational-tracks.json).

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
| Placenta | 8,000 | 0.42 mm | 0.50 px |
| Cord | 5,000 | 0.09 mm | 0.50 px |
| Fetus (r01, retained trial) | 8,000 | 1.48 mm | 1.52 px |
| Fetus (r03, adopted) | 8,000 | 1.48 mm | 1.00 px |

The r01 fetal exterior and the subsequent full-exterior trial both exceeded the turning limit at the flexed hand. The acquisition recipe retains its original fetal model. [Calvarium geometry and earlier full-exterior trial](calvarium-geometry.json)

## Full fetal exterior replay

Revision r03 moves 21 vertices near the flexed fingertips by at most 0.31 mm. Two clean r01 rebuilds yielded the same corrected bytes. The export is one closed, outward-wound shell with no intersecting or degenerate triangles. The frozen 24-view comparison and two independent sample phases each measure 1.00 px at 3 px/mm. Both saved cuts remain within 0.43 mm of the authored field. [Fetal geometry receipt](fetus-r03-geometry.json)

```sh
python models/pregnancy_late_ultrasound/rebuild_fetus.py "$REPLAY" --base-mesh "$R01_REPLAY/fetus.mesh"
```

The normal sweep builder loads r03 in all three late routes. The presentation companion uses the full exterior at frame 12. The biometry and cord companions retain their focused ports. All 299 pose, B-mode and overlay files matched the original late sweeps.

## Calvarium replay

Revision r02 isolates the modeled skull vault for two head-orientation views. Its basal rim and orbital openings remain part of one closed, outward-wound shell. The new port uses 8,000 triangles. It departs from the modeled boundary by up to 0.90 mm in 3D and from the dense faired turn by up to 0.79 px. The saved sections depart by up to 0.79 mm in the presentation view and 0.41 mm in the axial view. Two clean replays matched byte for byte.

The exact r02 calvarium stays pinned in the presentation and biometry scenes. The biometry chapter selects it for the saved head-plane companion. The r01 cavity, cord and placenta stay in their declared slots.

Use PyMeshLab `2025.7.post1` in the pinned sweep Python environment. Run from the repository root with `experiments/ultrasound-sweep` on `PYTHONPATH` and `OMP_NUM_THREADS=1`.

```sh
python models/pregnancy_late_ultrasound/rebuild_calvarium.py "$REPLAY"
python models/pregnancy_late_ultrasound/verify.py "$REPLAY" "$BASELINE_SWEEPS" "$REPORT" --only calvarium
```
