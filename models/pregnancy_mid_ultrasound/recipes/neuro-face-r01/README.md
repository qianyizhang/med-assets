# Display the modeled 20-week neuro and face landmarks

Replay the exact 20-week maternal RAS display meshes for the standalone Mid Brain sweep. The source fields, anatomical pose, saved planes, and original acquisition data use 1.5 mm scene units. The recipe uses the original authored extraction and a single topology-preserving reduction to 2,000 triangles on over-budget inputs. The nares and nasal bone use their original packed bytes.

| Saved frame | Review task |
| --- | --- |
| 12 · Transventricular head | Locate the paired ventricles and choroid beside the midline falx. |
| 20 · Transthalamic head | Locate the small midline cavum in relation to the paired thalami. |
| 28 · Posterior fossa | Locate the cerebellar lobes and the posterior midline cisterna magna. |
| 38 · Coronal nose and upper lip | Identify both nares and the continuous lip in the saved section. Use the orbit pair for 3D orientation above that section. |
| 48 · Midsagittal profile | Locate the short nasal bridge on the sagittal profile and confirm in oblique. |

Use the pinned study environment in the [owner README](../../README.md). Run from repository root with a fresh output directory.

```sh
PYTHONPATH="$PWD:$PWD/experiments/ultrasound-sweep:$PWD/src:$PWD/lib" OMP_NUM_THREADS=1 \
  python models/pregnancy_mid_ultrasound/recipes/neuro-face-r01/rebuild.py "$FRESH_OUTPUT"
```

[Inputs and identities](inputs.json) pins the authored fields, stock bodies and exact display exports. The paired thalami use their [separate guarded revision](../thalami-r01/README.md). Review the exports for static orientation in the named teaching views. Fetal biometry, clinical interpretation, patient anatomy and Worked grading have separate evidence.
