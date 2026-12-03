# s1127 bilateral carotid display fit

This is the historical bilateral fit. Replay it at `142bf30a`. The [shared neck recipe](../s1127-shared-r01/README.md) owns the current four-sweep exterior.

This shared skin export reproduces the original BodyParts3D carotid fit registered to the same s1127 cervical and upper thoracic landmarks. It contracts only the display mesh. The normal carotid builder continues to seat the probe and form both acquisitions on its full-precision original fit. The fit is scoped to locating the anterior probe seat and orienting the saved field at frames 12 and 48 of each common carotid sweep.

From the repository root, use the scientific versions and Blender identity in [inputs.json](inputs.json):

```bash
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/src"
python models/skin/recipes/s1127-carotid-fit-r01/rebuild.py \
  --case "$S1127_CASE" --blender "$BLENDER" --work "$CAROTID_REPLAY"
```

The recipe verifies the stock display bytes and both authored pose paths before applying the protected contraction. It checks that the emitted mesh retains bounds, economy and 185,220 undeformed and deformed saved probe samples. For ordinary staging, run the carotid builder then verifier on a fresh sweep tree. They distinguish the full source fit and the governed display digest in each stage receipt.

The two worked readers share the original `carotid-right` torso alias. Its exact former standalone Geometry member remains backed by the existing verified `carotid-right.zip`.
