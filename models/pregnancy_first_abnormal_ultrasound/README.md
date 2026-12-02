# First-trimester worked fetus with increased nuchal translucency

Use the saved first-trimester abnormal visit to trace the fetal midsagittal outline, separate the posterior fetal skin from the amnion, and measure the subcutaneous nuchal space. The model uses the native 12-week maternal frame with 1.5 mm scene units and positive X, Y and Z pointing right, anterior and superior.

The [donor pins](inputs.json) bind the fetal profile, fluid concept and separate amnion to the governed [r01 nuchal companion](../nuchal_translucency_ultrasound/README.md). The companion and this visit's fitted ports depict the same modeled anatomy and use separate measurement obligations.

- The fetus and fetal landmarks start with a longitudinal scale of 62/63. A monotone local fit places the exact crown and rump at the frozen landmarks for the 62 mm dating line. It leaves the neck, trunk and insertion levels on the global scale.
- A closed nuchal fluid pocket and a separate skin layer follow the frozen 4.5 mm midsagittal space and its authored transverse taper. The existing r01 amnion adds a separate orientation window outside the skin.
- Four isolated limb envelopes retain the original right and left tapered limb fields and each proximal, joint and distal landmark. They share the visit’s longitudinal fit.
- The heart interface follows the frozen sampler's modeled chamber and saved interface position. The stomach uses its independent authored stage field.
- Native maternal context, cord, and amnion use their existing AssetKit identities. The visit also reuses the unscaled cervical canal from the first-trimester limited package in the exact same maternal frame. The worked recipe’s saved crop and beam govern the external transducer pose.

## Replay

Run from the repository root in the Wave 5 Python 3.12 ultrasound environment.

```sh
python models/pregnancy_first_abnormal_ultrasound/rebuild.py "$FRESH_EXPORTS"
```

The recipe checks all pinned inputs before writing and emits the mesh identities and triangle counts. Compare each result with the exact [owner record](asset.record.json), then replay the [worked declarations and checks](../../experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/pregnancy-first-abnormal/README.md). The fitted exports are provisional until the composed acquisitions pass independent review.
