# s1233 IVC and aortic-screening torso fits

This is the historical per-sweep fit. Replay it at `ea73309e`. The current ten-window export uses the [shared abdominal recipe](../s1233-shared-r01/README.md).

These two revisions contract the same rib-registered BodyParts3D torso used by the original s1233 sweeps. Each runs the skin owner's protected contraction on the exact full fitted control for its own saved pose path. The exports support static placement of the probe and orientation of the saved field at the named IVC and aortic-screening stops.

Use pinned NumPy, SciPy, scikit-image, Pillow and Blender versions from [inputs.json](inputs.json). From the repository root:

```bash
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/src"
for sweep in ivc aortic-screening; do
    python models/skin/recipes/s1233-ivc-screening-fits-r01/rebuild.py \
        --sweep "$sweep" --case "$S1233_CASE" --blender "$BLENDER" \
        --work "$RUN_OUTPUT/$sweep"
done
```

The replay verifies the original torso, all 49 poses, candidate digest, native bounds, 150,000 triangle and 4 MB hard limits, and 686 protected rays per sweep. The ordinary acquisition builders verify the corresponding section and scan bytes. Screening retains its exact saved AP mask chords.

The raw AAA lesson builder and installer resolve the original full screening torso and existing spine through the current frozen worked catalog. An exact staged stock surface can supply the shared inputs directly. When standalone supplies the reduced torso, restore the verified screening Discovery ZIP to replay the original worked torso. The Gallery worked release keeps the existing aliases and archived lesson media.
