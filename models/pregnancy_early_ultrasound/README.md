# Modeled early-pregnancy ultrasound anatomy

Use the seven-week stage model to identify the anteverted uterus and locate the gestational sac, amnion, embryo and yolk sac in the saved transabdominal sweep. The fetal and maternal ports share the 1.5 mm scene-unit scale and the authored maternal origin with right, anterior and superior positive XYZ axes.

| Port | Protected feature | Separate reference frame |
| --- | --- | --- |
| `uterus` | Anteverted corpus, cervix and cavity that contains the gestational sac | 12 |
| `gestational-sac` | Outer boundary of the modeled chorionic cavity | 12, 29 and 48 |
| `amnion` | Thin amniotic membrane surrounding the embryo | 29 |
| `yolk-sac` | Outer wall and lumen, outside the amnion and within the gestational sac | 29 |
| `embryo` | Flexed contour with preserved crown and rump landmarks | 29 and 48 |

The [analytical fields](../../experiments/ultrasound-sweep/build_early_pregnancy.py) and their [shared primitives](../../experiments/ultrasound-sweep/pregnancy_anatomy.py) define the reference. The [owner record](asset.record.json) pins their identities and coordinate evidence. The refined ports preserve the separate inner and outer surfaces of the uterus, yolk sac and amnion. Material winding faces outward on each exterior and toward the enclosed cavity on each interior. The existing acquisition continues to sample its original fields.

The static exterior supports orientation and comparison with the saved transabdominal slice. The [first-trimester package](../pregnancy_first_ultrasound/asset.record.json) owns its exact torso bytes and the `early-torso-r02` qualification for this seven-week frame. The worked transvaginal exercise owns its acquisition, crown–rump calipers and interpretation. Dating, cardiac activity, pathology and clinical qualification are outside this export's scope.

## Replay and verification

Run from the repository root in the study environment with Python 3.12, NumPy 2.2.6, SciPy 1.16.1, scikit-image 0.25.2, Pillow 11.3.0 and PyMeshLab 2025.7.post1. `BASELINE_SWEEP` names the pre-wave `pregnancy-early` directory with its `sweep.js` and `scenes` payloads.

```sh
export PYTHONPATH="$PWD/experiments/ultrasound-sweep"
export OMP_NUM_THREADS=1
python models/pregnancy_early_ultrasound/rebuild.py .artifacts/us-wave3a/early/replay-1 --reference
python models/pregnancy_early_ultrasound/rebuild.py .artifacts/us-wave3a/early/replay-2
python models/pregnancy_early_ultrasound/check_geometry.py \
  .artifacts/us-wave3a/early/replay-1 "$BASELINE_SWEEP" .artifacts/us-wave3a/early/geometry.json
```

The replay samples the authored field at 0.055–0.35 mm and reduces each mesh with topology-preserving quadric error metrics. Two light fairing passes soften sampling relief on the uterine corpus. The [geometry receipt](geometry.json) binds the checked ports to two byte-identical clean replays. The ports use between 1,800 and 7,000 triangles. The worst 24-view silhouette departure was 0.50 px at 3 px/mm, the conservative 3D upper bound was 0.78 mm and the largest measured saved or adjacent cut difference was 0.063 mm. The three saved full-size and magnified sections passed comparison with the authored scan sampler. The minimum mesh-to-section Dice was 0.988.
