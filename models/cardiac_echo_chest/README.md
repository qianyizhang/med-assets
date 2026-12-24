# Cardiac echo chest contact and obstacles

Use the r01 BodyParts3D surfaces to locate the probe center and follow the center ray from skin to its modeled aim. In the ordinary torso view, keep the contact fixed when rotating the fan and use the orientation marker to identify image-right. Hide the interior to see the skin seat, then reveal the cage to see the same ray in relation to the ribs, sternum and costal cartilage. [Matched ordinary placements](../../experiments/ultrasound-sweep/cardiac/torso/placement.webp)

## Selected ports

| Export | Role | Triangles | Bytes |
| --- | --- | ---: | ---: |
| `skin` | Upper-body exterior and skin seat | 71,081 | 1,290,068 |
| `bones` | Obstacle triangles from 24 ribs, three sternal components and two clavicles | 50,892 | 900,800 |
| `cartilage` | Obstacle triangles from 14 costal cartilages | 7,014 | 124,820 |

The three payloads are byte-identical to the original packed torso buffers. The asset record and port list bind each native mesh, digest, triangle count, delivery path and role. The selected skin reflects the source's upper-body crop and retains the original inner and outer triangles. The cage derives from source grouping and the existing 2.8 mm clustering. The resulting bone and cartilage have over-shared indexed edges. Skin is the only export with open boundary edges. Use the exact triangles as contact, obstacle and display surfaces. [Asset record](asset.record.json) · [Exact port pins](ports.json) · [Source recipe](../../experiments/ultrasound-sweep/cardiac/torso/build_torso.py)

BodyParts3D © DBCLS, CC BY 4.0. The adult male skin envelope and skeleton share the native right-handed atlas frame. The exported positions use millimetres with +X atlas left, +Y superior, and +Z anterior. The body transform maps echo coordinates and probe rays into that frame once. Its determinant is −1. Use the transformed right vector for marker placement and account for the reflection when deriving face normals or making a right-handed probe basis. [Skin source](../skin/exports/bp3d-envelope-r01/README.md) · [Skeleton source](../skeleton/exports/teaching-economy-r01/README.md) · [Coordinate transform](../../experiments/ultrasound-sweep/cardiac/torso/registration.js)

## Replay and checks

Hydrate both source GLBs and the three governed meshes. Use the [ultrasound replay environment](../../experiments/ultrasound-sweep/README.md#replay) from the repository root. The rebuild verifies the source recipe against the asset record. The window check compares each result with the governed mesh and needs the original Wave 5E baseline and signed reference directories. Set `BASELINE` and `SIGNED` to those directories if available.

```sh
python models/cardiac_echo_chest/rebuild.py "$CHEST_OUTPUT"
node models/cardiac_echo_chest/verify-windows.mjs \
  "$BASELINE" "$SIGNED" "$CHEST_OUTPUT" "$CHEST_OUTPUT/windows.json"
```

The window replay checks the exact declared payloads on disk. It verifies all 17 nominal windows and every saved acquisition across the 18 distinct Worked windows, including right parasternal. The matrix records the contact faces, pre-target cage intersection, fan arc in body coordinates, signed marker and roll, and registered source cut at the saved phase. It uses the original acquisition sample for each saved beam, including steered Doppler and diameter beams. Separate samples check the normal source actor at ED, ejection, ES and early filling. The depth and center beam evidence supports Doppler placement in the model. The dropout control for each limited CW beam verifies that the peak is missing from the ordinary illustrative envelope at frame 38.

The full finite lens perimeter and fan are outside the central-ray qualification. Some sampled off-axis rays intersect bone or cartilage before the same radial aim distance, and rim samples pierce or stand off from the skin. The ordinary view uses a translucent fan for placement and shows the heart overlapping the projected cage in some orientations. Use this package for those spatial observations. Physical coupling, acoustic propagation, rib shadow and clinical correspondence require separate evidence. [Original torso scope](../../experiments/ultrasound-sweep/cardiac/torso/README.md)
