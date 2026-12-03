# Bilateral Duplex cervical context and skin

Locate the native cervical vessels and surrounding landmarks in the modeled bilateral carotid duplex acquisition. This package supplies 27 separate packed exports. Sixteen are side-specific. The same nine midline exports serve both left and right scene aliases. Two separate skins share the native atlas frame.

| Port | Use and limit |
| --- | --- |
| Internal jugular veins, sternocleidomastoids, anterior scalenes, omohyoids and sternohyoids | Regional orientation and section context. The jugular termini and scalene borders preserve their source openings. |
| Clavicles, first ribs, temporal bones, mandible and C3–C7 | Regional orientation and source bone-shadow inputs. Some structures enter only tracked frames. |
| Thyroid, trachea and thyroid cartilage | Anterior cervical orientation and sampled tissue interfaces. The tracheal terminus preserves its source opening. |
| `skin-contact` | Exact sealed regional analysis body. This is the first-intersection authority. It retains native overlapping patch seams and has no open indexed edges. |
| `skin-display` | Learner-facing external surface. The existing face recipe selects source exterior triangles and corrects mirrored patch winding. It retains open regional margins. |

The standalone player draws the display exterior and reconstructed lumen in 3D. The other ports contribute to the stored modeled acquisition and support isolated geometry inspection. The packed coordinates use native Z-Anatomy RAS millimetres. AssetKit expresses the frame as a one-millimetre-per-unit sweep frame with no placement transform. There is no verified subject-to-subject registration to s1127 CT. [Owner record](asset.record.json) · [Exact candidate review](review.json) · [Duplex replay and reader](../../experiments/ultrasound-sweep/carotid-survey/README.md)

## Source and replay

Credit **Z-Anatomy – The libre 3D atlas of anatomy** and **BodyParts3D – The Database Center for Life Science**. The exports carry CC BY-SA 4.0. Original BodyParts3D attribution is CC BY-SA 2.1 Japan. Native context and contact exports preserve the extracted triangles and positions when packed. The display export selects and reindexes the outward surface and corrects mirrored winding. [Pinned source manifest](../../experiments/ultrasound-sweep/carotid-survey/source-manifest.json) · [Original license and credits](../../sources/datasets/z-anatomy/salivary-region/License.txt) · [Display face selection](../../experiments/ultrasound-sweep/carotid-survey/skin-display-faces.json)

Use the [Duplex extraction recipe](../../experiments/ultrasound-sweep/carotid-survey/README.md#replay) to obtain `atlas.json` and the pinned NPZ files. Run from the repository root in the scientific sweep environment with the repository package installed. Set `CAROTID_ATLAS` to the extracted directory and `NECK_REPLAY` to a fresh output directory.

```sh
PYTHONPATH=experiments/ultrasound-sweep python models/duplex_neck_z_anatomy/rebuild.py \
  --atlas "$CAROTID_ATLAS/atlas.json" --work "$NECK_REPLAY"
```

The builder verifies the atlas manifest, inputs, and every output identity before installing the replay directory. Use the independent staged scene pins with `assetkit check-port` to verify the owned copies. The full Wave 5C-2 evidence remains in the local ignored bundle, including route bindings, every surface check, all 297 contact comparisons and matched visual diagnostics. [Lane evidence](../../.artifacts/wave-5c-bundles/batch-2/neck/README.md)

The signed [review](review.json) covers the declaration at commit `ff7ca09c`. Its [offline copy](../../records/package-evidence/ff7ca09c/models--duplex_neck_z_anatomy--asset.record.json.original) matches the review’s owner-record digest and byte count. Current recipes resolve the v2 declaration in this package.
