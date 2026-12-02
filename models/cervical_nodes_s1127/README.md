# Bilateral level III cervical teaching nodes in s1127

Use the right transverse saved section to measure the cortex's beam-depth short-axis chord. Use the left longitudinal section to find the enclosed fatty hilum. The central survey has no modeled node in the imaging field. The chapter contract is [placement.json](placement.json). It includes the frame-12 contacts, axes, field dimensions and right caliper line.

The generic male HRA v1.2 capsule contributes the asymmetric outline and efferent side. The recipe follows the [axillary r02 acoustic envelope](../axilla_ultrasound/README.md#atlas-adapted-r02), with three local closures, a 0.12 mm regularized field, and separate loadable ports for each side and modeled hilar envelope. The term **cortex** names the exterior of the closed acoustic envelope. The nested hilum is a contracted echo volume oriented toward the donor's efferent side. HRA paracortex and medulla remain separate reference tissues. See [HRA attribution](../lymph_node/ATTRIBUTION.md).

Both anchors sit beside their respective internal jugular veins at native axial slice 402. The caudal cricoid transition appears around slices 394–396 and the hyoid body enters the superior crop around slices 407–408. The protected shell interval of 397–407 lies between these landmarks. The local estimates use 1.5 mm slices. The node centers and contours are authored teaching placements. [CT nodal-level definitions, Table 3](https://doi.org/10.1016/j.radonc.2013.10.010) They retain the exact native affine and scene units. The lateral contacts use the same CT exterior method as the thyroid sweeps. The source masks supply registration and clearance evidence. The node shape, dimensions, placement and modeled echogenic hilum make no case-specific anatomy or diagnostic claim. Retain the [Workshop source credits and terms](../../body/anatomy-workshop-r1/docs/licenses/NOTICE.md).

## Replay and checks

Use the [study Python environment](../../experiments/ultrasound-sweep/README.md#replay) with PyMeshLab 2025.7.post1 and point-cloud-utils 0.34.0. The verifier also uses trimesh 5.2.0. Hydrate the HRA source and the chapter context meshes named in the trial's frozen inputs. Run from the repository root after setting `S1127_CASE` to the pinned contrast CT and mask directory and `TRIAL` to the isolated trial directory.

```sh
export PYTHONPATH="$PWD:$PWD/experiments/ultrasound-sweep${PYTHONPATH:+:$PYTHONPATH}"
python models/cervical_nodes_s1127/rebuild.py --case "$S1127_CASE" --work "$TRIAL/slice-2/replay-a" --references
python models/cervical_nodes_s1127/rebuild.py --case "$S1127_CASE" --work "$TRIAL/slice-2/replay-b" --references
python models/cervical_nodes_s1127/verify.py \
  --case "$S1127_CASE" --frozen "$TRIAL/frozen-inputs.json" \
  --first "$TRIAL/slice-2/replay-a" --second "$TRIAL/slice-2/replay-b" \
  --left-ijv "$LEFT_IJV_MESH" --left-ijv-sha256 "$LEFT_IJV_SHA256" \
  --report "$TRIAL/slice-2/replayed-geometry.json"
```

Use fresh output directories. Supply the separately pinned left IJV payload and SHA-256 for this check. The verifier compares both new replays to the four registered ports, then checks closed topology, nested tissue clearance, clearances against the named native s1127 neck structures and source bone labels, 24-view silhouettes at 3 px/mm, and cuts against the authored pre-decimation reference. The right-node endpoint and diameter comparisons use the same fixed depth chord in both cuts. A separate runtime benchmark checks the player slicer on those inputs.

| Part | Triangles | Packed bytes |
| --- | ---: | ---: |
| Right cortex exterior | 1,600 | 28,832 |
| Right fatty hilum | 750 | 13,532 |
| Left cortex exterior | 1,600 | 28,832 |
| Left fatty hilum | 750 | 13,532 |

The four ports total 4,700 triangles and 84,728 bytes. The bundle serves one `thyroid-normal` scene in the trial. The provisional record keeps review, adoption and publication pending.
