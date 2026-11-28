# Modeled mid-trimester ultrasound anatomy

Use these 20-week stage ports to locate the fetus inside the maternal cavity and relate the calvarium, heart exterior, segmented spine, posterior placenta, and femoral shafts to saved study poses. The five standalone mid-trimester sweeps share a single subject. The worked visits have their own acquisitions, calipers and grading.

| Port | Preserved landmark | Reference sweep frame |
| --- | --- | --- |
| `fetus` | Head, flexed trunk, hands and feet, and distinct digit silhouettes | Mid brain 48 and mid abdomen 10 |
| `calvarium` | Vault outline and basal rim with orbital notches | Mid brain 20 |
| `heart` | Left-anterior apex and position within the thorax | Mid heart 8 |
| `spine` | Curved course and gaps between authored ossification centers | Mid spine and limbs 10 |
| `placenta` | Posterior edge and surface toward the cord insertion | Mid placenta 12 and 48 |
| `femur` | Both ossified femoral shafts and their modeled orientation | Mid spine and limbs 24 |

The [authored zero surfaces](../../experiments/ultrasound-sweep/gestational_anatomy.py) and [shared field primitives](../../experiments/ultrasound-sweep/pregnancy_anatomy.py) are the reference. The [owner record](asset.record.json) pins their exact identities. The mesh stores 1.5 mm per scene unit with the authored maternal origin and right, anterior, superior positive XYZ axes. The recipe evaluates fields in their native sampling spaces and applies the same template transform and pose as the acquisition. The heart exterior supports situs and apex orientation. Chamber walls, flow, measured biometry, pathology and patient-specific fidelity fall outside the scope of these exports.

The replay samples the field at 0.25–0.60 mm, preserves intended shells and apertures, and reduces the extracted meshes using topology-preserving quadric error metrics. Two light fairing passes clean sampling relief on the calvarium, heart and femora. Local simplification weights preserve the digits, face and the thin placental rim. The spine recipe gives more weight to triangle aspect ratio around its separate ossification centers. The acquisition poses and B-mode and overlay samplers continue to use the original stage geometry.

## Replay and verification

Use the repository package and pinned study environment with Python 3.12, NumPy 2.2.6, SciPy 1.16.1, scikit-image 0.25.2, Pillow 11.3.0 and PyMeshLab 2025.7.post1. The checked-in `.mesh` files use Git LFS. Run from repository root in that environment.

```sh
export PYTHONPATH="$PWD/experiments/ultrasound-sweep"
export OMP_NUM_THREADS=1
python models/pregnancy_mid_ultrasound/rebuild.py .artifacts/us-wave3a/mid/replay-1 --reference
python models/pregnancy_mid_ultrasound/rebuild.py .artifacts/us-wave3a/mid/replay-2
python models/pregnancy_mid_ultrasound/check_geometry.py \
  .artifacts/us-wave3a/mid/replay-1 "$BASELINE_SWEEPS" .artifacts/us-wave3a/mid/geometry
```

`BASELINE_SWEEPS` is the standalone output directory at the pre-wave revision `7b57e7f9`. The checker decodes the new exports and records the previous identities, watertight topology, winding, intersection counts, 24-view silhouettes, 3D deviation, extent, volume, and saved-plane diagnostics. The ±1.5 mm adjacent cuts distinguish a grazing-plane change from displacement of a persistent feature. The acquisition and worked-chapter reviews have their own evidence bindings.

The [geometry receipt](geometry.json) records two byte-identical clean replays, between 3,000 and 8,000 triangles per port, and a largest 24-view silhouette departure of 1 pixel at 3 px/mm. The worst conservative 3D bound is 0.94 mm and the largest sampled displacement in the saved and adjacent planes is 0.38 mm. All six exports have outward winding and no open or nonmanifold edges, degenerate triangles, or intersecting nonincident pairs. The higher-resolution placental rim removes visible coarse-grid perforations and keeps the hook at its modeled margin.
