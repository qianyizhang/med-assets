# Mitral and tricuspid leaflets

The mitral set shows the anterior leaflet and the broader posterior attachment. The tricuspid set separates anterior, posterior and septal leaflets. In the superior view, use the commissures to trace each leaflet to its own annulus. Orbit to an oblique or coronal view to see how far the free margins descend toward the ventricular side.

| Valve | Selectable parts | Teaching detail |
| --- | --- | --- |
| Mitral | Annulus, anterior leaflet, posterior leaflet | The longer anterior leaflet lies toward the donor aortic annulus. Two shallow posterior notches separate three illustrative scallops. |
| Tricuspid | Annulus, anterior leaflet, posterior leaflet, septal leaflet | The broad anterior leaflet, shorter posterior leaflet and shallow septal leaflet open on different parts of the right annulus. |

The [AssetKit record](asset.record.json) pins the exact [Cardiac Atlas static ED full export](../../heart/Cardiac_Atlas/asset.record.json). The source is a project-authored analytic atlas. Its two annular paths, annular tilt, five numbered leaflet shells, and aortic landmark provide the reference. The recipe rebuilds the annuli as continuous tubes on their original centerlines to remove coincident cap fans. It authors unequal leaflet spans, lengths and margins in the same atlas model frame. The aortic landmark identifies the aortic-facing mitral attachment, and the septal label identifies the medial tricuspid attachment. [Atlas frame and limitations](../../heart/Cardiac_Atlas/docs/README.md) · [Visible Heart Laboratories valve nomenclature](https://www.vhlab.umn.edu/atlas/anatomy-tutorial/cardiac-valve-nomenclature.shtml) · [Echocardiographic tricuspid leaflet nomenclature](https://www.jacc.org/doi/full/10.1016/j.jcmg.2021.01.012)

The seven packed exports use the right-handed Cardiac Atlas RAS model frame in millimetres, with the original atlas origin. They form an illustrative open static pose for orientation. The small hinge clearances and commissure gaps separate the selectable structures. Chordae, leaflet tissue layers, chamber attachment, annular offset, motion, hemodynamics and clinical measurements fall outside this companion. The worked echo retains its own acquisition, subject and scale.

## Replay and verification

Run from the repository root with the source GLB hydrated and Blender 5.2.3 LTS release candidate (`fab76e95306d`). The replay checks the source GLB digest, writes distinct meshes, reimports them for geometry checks, and compares the output bytes to the package record. Use a fresh directory for each replay.

```sh
blender=/Applications/Blender.app/Contents/MacOS/Blender
package=models/atrioventricular_leaflets
scratch=.artifacts/us-wave4b/valves/replay-check

"$blender" --background --factory-startup --disable-autoexec --python-exit-code 1 \
  --python "$package/rebuild.py" -- --work "$scratch/a"
"$blender" --background --factory-startup --disable-autoexec --python-exit-code 1 \
  --python "$package/rebuild.py" -- --work "$scratch/b"
diff -qr "$scratch/a" "$scratch/b"

"$blender" --background --factory-startup --disable-autoexec --python-exit-code 1 \
  --python "$package/witness.py" -- --output "$scratch/witness"
python3.12 "$package/section_plate.py" "$scratch/witness"
```

Each rebuilt annulus has 2,560 triangles and each leaflet has 2,660. The seven reimported parts are closed, connected, consistently wound meshes with zero nonadjacent self-intersections and zero intersecting triangle pairs between parts. Both exterior annulus surfaces match sampled donor boundary vertices within 0.07 model mm after excluding the internal cap-center vertices. All sampled leaflet hinge lines remain within 0.19 model mm of their corresponding annulus. These distances document mesh construction at the model scale. The clay and section witnesses bind the exact donor and delivered digests. The matched atrial view shows the commissures and the colored oblique and coronal sectional views show hinge clearance and leaflet depth.
