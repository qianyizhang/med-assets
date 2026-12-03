# Shared s1127 neck exterior

Both thyroid and carotid sweeps and the three registered thyroid Worked visits use this body in native s1127 voxel coordinates. The carotid registration supplies the head and posterior neck. The anterior blend fits the thyroid windows. Two local anterior corrections seat the Worked limited-window attempt and its lower retry. All acquisitions retain their original scan planes.

The packed body has 139,216 triangles and 2,526,632 bytes. Both thyroid center-ray maxima are 0.065 mm against a 0.5 mm limit. On the 35 × 15 deformed aperture across 49 frames per side, the carotid maxima are 0.621 mm on the right and 0.734 mm on the left against a 0.8 mm limit. The two Worked retries remain inside 0.463 mm over all 25 saved frames. The older independent assessments describe the exact thyroid-only or carotid-only meshes at their historical revisions.

The shared reducer reads the [carotid contraction settings](../s1127-carotid-fit-r01/inputs.json) and calls the [thyroid contraction implementation](../s1127-thyroid-bilateral-fit-r01/reduce.py), which loads its sibling `inputs.json`. Keep all three files when pruning old exports. The shared revision’s source records pin them by SHA-256.

Run from the repository root in the s1127 scientific environment using the [pinned case files, donors and Blender build](inputs.json).

```sh
PYTHONPATH=src:experiments/ultrasound-sweep python models/skin/recipes/s1127-shared-r01/rebuild.py \
  --case "$S1127_CASE" --blender "$BLENDER" --work "$FRESH_OUTPUT"
```

To replay the original Wave 5B limited-thyroid shadow witness, use its historical workflow and inputs. Checkout `8c11cd6c` contains the `thyroid-normal/visit.json` next to the reference program. The subsequent lesson move changed that path. The old witness records fitted distances for the earlier body. The shared recipe above verifies both current retry paths against the same center-contact limit.
