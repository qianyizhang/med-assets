# Authored right upper-outer breast mantle

This provisional surface tests whether extending the upper-outer glandular tissue can make a medial-to-lateral breast sweep traceable.

The [original mantle and torso](../breast_ultrasound/README.md) share the right, anterior, superior HRA teaching frame at 1.5 mm per unit. The original 5,200-triangle mantle supplies the topology. A smooth upper-outer deformation extends along a superolateral axis in the native x/z plane. It follows the anterior height of the exact supine torso and tapers the local depth with distance. The right node, vessels, deep muscle and chest wall keep their recorded positions. The extension models one plausible course. The source atlas has no separately identified tail. The shape has no patient-specific or duct-patency qualification. The general teaching relationship comes from [UCLA Radiology](https://www.uclahealth.org/departments/radiology/education/breast-imaging-teaching-resources/cases/case-accessory-breast-tissue). Original HRA credits and terms are in the [breast attribution](../breasts_hra/exports/source-candidate-02/ATTRIBUTION.md).

The [inputs](inputs.json) pin the exact mantle, torso and posed torso vertex bytes. Run from the hydrated repository with the Checkpoint B scientific Python, NumPy and SciPy, and AssetKit on the Python import path.

```sh
PYTHONPATH=src:.venv/lib/python3.12/site-packages "$BAKER_PYTHON" models/breast_axillary_tail_trial/rebuild.py "$fresh"
cmp "$fresh/extended-survey-mantle.mesh" models/breast_axillary_tail_trial/exports/r01/extended-survey-mantle.mesh
```
