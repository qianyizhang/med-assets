# Z-Anatomy duplex arteries

The `anatomy:z-anatomy:duplex-arteries@r01` package preserves the ten separable native atlas arteries in right–anterior–superior millimetres. Use the six CCA, vertebral and subclavian exports to identify the modeled artery on each side at the corresponding saved transverse and long-axis stations. The ICA and ECA exports preserve the source shapes for the separate [authored fork variant](../carotid_fork_z_anatomy/).

| Port suffix for each side | Source member | Ordinary duplex scene | Role |
| --- | --- | --- | --- |
| `cca` | `<side>-cca.npz` | `scenes/<side>-cca.mesh` | Exact source section geometry at the CCA stations and bulb. |
| `vertebral` | `<side>-vertebral.npz` | `scenes/<side>-vertebral.mesh` | Exact source section geometry at the vertebral station. |
| `subclavian` | `<side>-subclavian.npz` | `scenes/<side>-subclavian.mesh` | Exact source section geometry at the subclavian station. |
| `ica` | `<side>-ica.npz` | `scenes/<side>-ica.mesh` belongs to the authored fork variant | This port supplies a raw atlas donor. |
| `eca` | `<side>-eca.npz` | `scenes/<side>-eca.mesh` belongs to the authored fork variant | This port supplies a raw atlas donor. |

[Stage bindings](bindings.json) resolve the six served meshes to their digests and paths in the [owner record](asset.record.json). [Focused review](review.json) binds all ten export digests to their reviewed scope and views. The review covers atlas orientation and donor identity. The corrected fork, Doppler exercises, calipers and tracked lumen have their own checks.

The [duplex source manifest](../../experiments/ultrasound-sweep/carotid-survey/source-manifest.json) pins the archive, Blender member, extraction index and individual NPZ inputs. The acquisition closes each exported source tube by adding a fan to each end ring. The ten ports retain every source vertex and face and each adds 24 terminal cap faces for section fill. In the [AssetKit frame](asset.record.json), `authored-sweep` encodes the `z-anatomy-duplex` scene at one millimetre per unit. Each part has native atlas registration.

Model credit goes to **Z-Anatomy – The libre 3D atlas of anatomy** and **BodyParts3D – The Database Center for Life Science**. The exports carry CC BY-SA 4.0. The original BodyParts3D attribution carries CC BY-SA 2.1 Japan. [Original license and credits](../../sources/datasets/z-anatomy/salivary-region/License.txt)

## Replay

Use the [pinned ultrasound Python environment](../../experiments/ultrasound-sweep/README.md#replay) and the extraction directory from the [atlas replay](../../experiments/ultrasound-sweep/carotid-survey/README.md#replay). In the Wave 5C checkout, `CAROTID_ATLAS` can point to `.artifacts/ultrasound-wave5-gallbladder-torso/production/duplex-source/atlas`. Run from the repository root with a fresh output directory.

```sh
survey=experiments/ultrasound-sweep
PYTHONPATH="$PWD/$survey/carotid-survey:$PWD/$survey" \
  python models/carotid_duplex_z_anatomy/rebuild.py \
  --atlas "$CAROTID_ATLAS" --work "$ARTERY_OUTPUT"
```

The replay verifies the source manifest and extraction identities, then checks SHA-256, byte count and triangle count for each port before writing. The six served outputs also match the ordinary duplex scene bytes from the retained pretrial stage.
