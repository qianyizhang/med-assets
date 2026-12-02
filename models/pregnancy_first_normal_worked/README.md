# First-trimester normal worked surfaces

The normal 12-week [worked visit](../../experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/pregnancy-first-normal/README.md) uses this package for the fitted fetal exterior, six governed fetal landmarks, and separate cardiac, stomach, nuchal and limb surfaces. The [owner record](asset.record.json) pins all inputs and 15 exact mesh identities. The native maternal origin and right, anterior and superior axes are preserved. One scene unit is 1.5 mm.

The standard case transform scales the fetal superior axis by `60/63`. The original exterior's intersections on the frozen crown–rump line are approximately −16.11 and +49.42 mm before scaling. Its saved worked landmarks were marked at −15.6 and +47.4 mm in the unscaled model. Local, monotone longitudinal tapers bring the donor intersections to the declared landmarks while preserving the central trunk. The companion analytical transform uses original field roots, independently of intersections on the exported donor triangles. Native maternal surfaces and the placental end of the cord retain their original positions.

The registered fluid patch measures 1.5 mm along the stored nuchal caliper. The posterior skin follows the authored tissue band and remains a separate shell. The visit reuses the independently governed [amnion window](../nuchal_translucency_ultrasound/README.md). The visible nuchal separation, calibration and cardiac motion are features of the modeled visit. The surfaces carry no qualification for clinical interpretation.

## Replay

Use Python 3.12, NumPy 2.2.6, SciPy 1.16.1, scikit-image 0.25.2 and Trimesh 5.2.0 in the repository ultrasound environment. The command verifies each input and regenerated output against its pinned identity.

```sh
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:${PYTHONPATH:-}"
python models/pregnancy_first_normal_worked/rebuild.py "$FRESH_MODEL_OUTPUT"
```
