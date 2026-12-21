# Provisional left breast and axillary anatomy

These six [governed surfaces](asset.record.json) support the regional Workbench breast and axillary simulations. They use the unposed HRA torso frame at 1.5 mm per stored unit, with +X right, +Y anterior and +Z superior. [HRA source credit and terms](../breasts_hra/exports/source-candidate-02/ATTRIBUTION.md).

The left PoC gland supplies the mantle topology. The extension follows the anterior skin and tapers through the upper-outer breast, using the worked fat bounds and the right-tail trial as placement references. The modeled left vein, artery and deep muscle adapt the closed right-side donors to the unposed left fold. The abnormal node adds focal anterior cortical thickness and a posteriorly displaced, contracted hilum at the same station as the original left normal node. These are provisional teaching placements.

Rebuild into a fresh directory with Python 3.12, NumPy 2.5.5 and SciPy 1.18.1 from the repository root.

```sh
python models/breast_left_axilla_trial/rebuild.py "$fresh"
for mesh in models/breast_left_axilla_trial/exports/r01/*.mesh; do
  cmp "$mesh" "$fresh/${mesh##*/}" || exit 1
done
blender --background --factory-startup --python-exit-code 1 \
  --python models/breast_left_axilla_trial/verify.py -- "$fresh"
```

Run AssetKit's closed-slicer check for each export against its individually pinned identity. The Blender verification checks the normal and abnormal assemblies separately. It checks skin and hilar containment, tests for intersecting faces, and counts vertices inside another closed gland, vessel, capsule or deep muscle. A fully nested part can have positive surface clearance while still overlapping the other solid.
