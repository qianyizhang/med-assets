# Posterior fetal neck fluid and amnion

Inspect the modeled posterior neck in the `pregnancy-first-abnormal / nt` companion. In the lateral view, isolate the nuchal fluid and the amnion to see their positions relative to the fetal skin. The amber pocket represents fluid beneath the posterior skin. The blue-green window represents a distinct section of the amnion outside the fetus. These surfaces support 3D orientation. The worked acquisition supplies the nuchal view and calipers.

| Surface | Construction |
| --- | --- |
| Shared `fetal-profile` | Exact 12-week fetal exterior read from the governed [first-trimester package](../pregnancy_first_ultrasound/README.md). |
| `posterior-neck-fluid` | Authored tapered fluid pocket bounded just beneath the exact donor's posterior nape. |
| `amnion-window` | Authored thin display window sampled along the posterior boundary of the same donor's amniotic cavity. |

All three ports use the modeled donor's maternal RAS origin, axes and 1.5 mm scene unit. The revised subject identifies the teaching variant. The fluid profile follows posterior ray hits on the exact fetal mesh. Two layers taper to the same rim and create a continuous subcutaneous envelope. The amnion window follows the exact cavity mesh in a larger surrounding footprint. Its thickened surface and edge are display choices.

Exact upstream inputs are `anatomy:authored:pregnancy-first@r01:fetus` and `anatomy:authored:pregnancy-first@r01:amniotic-fluid`. The donor and this package contain project-authored geometry. The [ISUOG practice guideline](https://www.isuog.org/resource/updated-isuog-practice-guidelines-performance-of-11-14-week-ultrasound-scan.html) identifies the midsagittal profile and the separation of skin and amnion as acquisition requirements. The annotations, window placement and thickness here are illustrative. The model carries no caliper calibration, estimated risk, diagnosis or patient anatomy.

## Replay and verify

Run from the repository root with hydrated donor meshes and Blender 5.2.3 LTS Release Candidate `fab76e95306d`. Use two fresh replay directories and a fresh witness directory.

```sh
"$BLENDER" --background --factory-startup --disable-autoexec --threads 2 \
  --python-exit-code 1 --python models/nuchal_translucency_ultrasound/rebuild.py -- "$REPLAY_A"
"$BLENDER" --background --factory-startup --disable-autoexec --threads 2 \
  --python-exit-code 1 --python models/nuchal_translucency_ultrasound/rebuild.py -- "$REPLAY_B"
diff -qr "$REPLAY_A" "$REPLAY_B"
cmp models/pregnancy_first_ultrasound/exports/r01/fetus.mesh "$REPLAY_A/fetal-profile.mesh"
"$BLENDER" --background --factory-startup --disable-autoexec --threads 2 \
  --python-exit-code 1 --python models/nuchal_translucency_ultrasound/witness.py -- "$REPLAY_A" "$WITNESSES"
```

Compare each rendered input with the corresponding AssetKit export or donor. The recipe checks directed edges, Euler characteristic, volume, degenerate triangles, nonadjacent intersections and contact between the exact surfaces. All three are closed shells. The smallest sampled distance is about 0.32 mm between the authored pocket and skin and 3.9 mm between the window and fetus. The sampled window departs from the donor posterior cavity by at most 0.14 mm in the anterior–posterior direction. These are checks on the model, with no clinical interpretation.

## Wave 2 placement audit

The Worked bindings already reference `r01:amnion-window` directly. Keep it as the local thickened posterior window. Pinned Blender reproduced its 3,456 oriented triangles and a maximum posterior departure of 0.140 mm relative to the full cavity. The current owner record pins the replay and witness scripts that read the governed fetal-profile donor directly.
