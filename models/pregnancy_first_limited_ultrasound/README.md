# Limited first-trimester fetal and cervical anatomy

The [first-trimester limited visit](../../lessons/ultrasound-anatomy/visits/pregnancy-first-limited/README.md) uses these meshes to measure CRL in a neutral sagittal plane, compare two failed nuchal views, and identify selected fetal and maternal landmarks. All parts share the native maternal RAS frame at 1.5 mm per scene unit.

The [governed first-trimester donor](../pregnancy_first_ultrasound/README.md) supplies seven fetal mesh ports. The replay scales their longitudinal coordinates by 59/63 and fits the crown and rump to the frozen dating plane. Longitudinal calibration leaves the torso, placenta, amniotic cavity, uterus, and cord on their original frames and exact ports. Eight local meshes supply the posterior skin, nuchal fluid, amnion fold, four external limb surfaces, and cervical canal. The limb ports preserve the original resting poses and separate the right and left extremities. The cervical canal identifies the modeled internal os near the cavity boundary.

The [asset record](asset.record.json) pins 15 local exports and their inputs. The visit places the [normal case’s heart and stomach](../pregnancy_first_normal_worked/asset.record.json) at the limited case’s own centers. Run from the repository root with Python 3.12 and a fresh output directory.

```sh
export PYTHONPATH="$PWD/experiments/ultrasound-sweep"
export OMP_NUM_THREADS=1
uv run --with numpy==2.2.6 --with scipy==1.16.1 --with scikit-image==0.25.2 \
  --with trimesh==5.2.0 --with pymeshlab==2025.7.post1 --with pillow==11.3.0 \
  python models/pregnancy_first_limited_ultrasound/rebuild.py "$FRESH_EXPORT_DIRECTORY"
```

The recipe verifies source bytes, mesh closure and winding, and exact export identities. The visit replay checks measured contour agreement, CRL endpoints, cardiac motion, and the two distinct nuchal windows. The fetal poses, cardiac motion and contact landmarks represent modeled teaching anatomy.

## Wave 2 placement audit

Keep the `r01` calibrated fetus and six landmarks for the 59 mm dating measurement. The nasal bone, fetal bladder, choroid plexus and spinal echoes recover a 0.936508 axial scale. The tapered whole fetus leaves 1.38 mm maximum affine and 4.29 mm maximum rigid residuals. The other `r01` exports retain the separate limb, cervical and nuchal fields. The cardiac interface and stomach use the [normal owner’s exact ellipsoids](../pregnancy_first_normal_worked/asset.record.json) at the 59 mm case’s authored centers. The existing limited probe, shadow, CRL and M-mode authoring checks qualify these translations.
