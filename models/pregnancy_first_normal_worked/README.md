# First-trimester normal worked surfaces

The normal 12-week [worked visit](../../lessons/ultrasound-anatomy/visits/pregnancy-first-normal/README.md) uses this package for the fitted fetal exterior, six governed fetal landmarks, and separate cardiac, stomach, nuchal and limb surfaces. The [owner record](asset.record.json) pins all inputs and 15 exact mesh identities. The native maternal origin and right, anterior and superior axes are preserved. One scene unit is 1.5 mm.

The standard case transform scales the fetal superior axis by `60/63`. The original exterior's intersections on the frozen crown–rump line are approximately −16.11 and +49.42 mm before scaling. Its saved worked landmarks were marked at −15.6 and +47.4 mm in the unscaled model. Local, monotone longitudinal tapers bring the donor intersections to the declared landmarks while preserving the central trunk. The companion analytical transform uses original field roots, independently of intersections on the exported donor triangles. Native maternal surfaces and the placental end of the cord retain their original positions.

The registered fluid patch measures 1.5 mm along the stored nuchal caliper. The posterior skin follows the authored tissue band and remains a separate shell. The visit reuses the independently governed [amnion window](../nuchal_translucency_ultrasound/README.md). The visible nuchal separation, calibration and cardiac motion are features of the modeled visit. The surfaces carry no qualification for clinical interpretation.

## Replay

Use Python 3.12, NumPy 2.2.6, SciPy 1.16.1, scikit-image 0.25.2 and Trimesh 5.2.0 in the repository ultrasound environment. The command verifies each input and regenerated output against its pinned identity.

```sh
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:${PYTHONPATH:-}"
python models/pregnancy_first_normal_worked/rebuild.py "$FRESH_MODEL_OUTPUT"
```

## Wave 2 placement audit

Keep the `r01` fetus and six fetal landmarks at the saved 60 mm crown–rump length. The calvarium, falx, choroid plexus, bladder, nasal bone and spinal echoes recover a 0.952381 axial scale. The closest rigid fit among these still misses the nasal bone by 0.069 mm. The whole fetus also needs the local crown and rump taper, leaving a 1.03 mm maximum fit residual even with a full affine. The separate nuchal and limb fields use their case recipes. The amnion and cervical canal already use exact shared exports. This owner supplies the governed `r01:model-heart` and `r01:stomach` ellipsoids for the abnormal and limited visits. Those visits retain their distinct translations, acquisition fields and signed timing.

## Draft spinal fit for the regional scanner

[spinal-fit-r01](spinal_echoes.py) refines the normal 60 mm case's eleven disconnected
components and moves the upper centers up to 1.86 mm anteriorly. The lower row stays
registered to the same donor. A rigid shift of the whole row would also move the lower
centers. The original r01 Worked selection and the separate abnormal and limited
donors remain pinned. The visual aim is to distinguish the upper echoes from skin and
nuchal fluid. The candidate supplies neither a whole-spine assessment nor a measurement.

The scratch reuse comparison against r01 found distinct geometry (view overlap 0.079).
At the native regional spacing, 35 voxels switch between the soft-tissue and bone
labels. The isolated study found no remaining surface crossings with the original skin
and fluid. The earlier [donor assessment](../../experiments/ultrasound-sweep/development/asset-reviews/pregnancy-first-fetal-landmarks-wave-5a/reviews.json)
applies only to its reviewed bytes and task.

[Rebuild the registered meshes and regional fields](../../experiments/ultrasound-sweep/volumetric/README.md).
