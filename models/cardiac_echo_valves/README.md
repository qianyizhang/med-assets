# Echo-frame moving valves

The governed ports use the original illustrative echo coordinates in millimetres. Positive X points to the patient’s left, positive Y points from apex to base, and positive Z points posteriorly. The authored axes form a left-handed anatomical frame. Static normal ports represent end diastole at phase 0. The three restricted aortic cusp ports and three calcific deposit ports represent ejection at phase .20.

The four hinge centerlines follow exact authored LV and RV annular rings and the aortic and pulmonary cusp boundaries. A continuous sleeve attaches each group of leaflets to its root. The mitral and tricuspid ports each preserve two identifiable source sheets. The model supports leaflet apposition and motion teaching, with no three-leaflet anatomical tricuspid claim. The pulmonary and aortic roots each carry three distinct cusps. The aortic variant uses the original restricted displacement factor of .22, adds an eccentric bias near the free margin, and retains separately inspectable calcific deposits. The calibrated aperture is geometric. The continuity equation estimates a Doppler effective area separately.

`createValveParts(heartFrame(0))` returns a stable phase evaluator. Leaflet coordinates remain paired across the two solid faces through `midpagePairs`. Hinge cross-section indices are identified by `hingeVertexRings`. A renderer can derive both the B-mode section and the 3D geometry from the same loaded packed positions. The original timing and landmarks remain phase 0, .18–.20, .35, and .52. Packed positions and indices exactly match their reference evaluator samples. Calcific deposits are embedded in their own cusp and render as distinct tissue.

The original 0.98-second normal clock and published ordinary acquisitions are frozen. The published aortic waveform extends outside the original geometric opening clock. The [proposed AS clock](as-clock.mjs) maps the same 0.3577 seconds of ejection onto the patent geometry interval at phase .090–.265. It preserves both signed CW peaks and the original two-beat duration of 1.96 seconds. This teaching model does not establish a patient heart rate. The closed model retains narrow commissural seams, up to 0.25 mm in projected radius. The central finite jet is obstructed at closure. Residual seams support no regurgitation finding.

## Replay

Use Node 24, Python 3.12, NumPy, Trimesh, PyMeshLab 2025.7.post1, scikit-image, and Pillow. The owner of the chamber port supplies the optional registered lumen evaluator. The geometry witness records mesh cuts and motion; the flow witness records actual aperture and finite volume sampling, the calibrated PW gate, and independent grayscale sections. The grayscale sections use modeled intensities and require final rendered review when integrated.

```sh
package=models/cardiac_echo_valves
trial=.artifacts/wave-5e-bundles/pretrial/valves
mkdir -p "$trial/replay"
CARDIAC_CHAMBER_MOTION=../cardiac_echo_chambers/motion.mjs \
  node "$package/rebuild.mjs" "$trial/replay" "$trial/valve-fixtures.json" > "$trial/claims.json"
diff -qr "$package/exports/r01" "$trial/replay"
PYTHONPATH=experiments/ultrasound-sweep:sites/anatomy-gallery/tools \
  python "$package/verify_geometry.py" "$trial/valve-fixtures.json" "$trial/replay" "$trial/geometry.json"
PYTHONPATH=experiments/ultrasound-sweep:sites/anatomy-gallery/tools \
  python "$package/verify_flow.py" "$trial/valve-fixtures.json" \
    .artifacts/wave-5e-bundles/baseline/saved-echo.json "$trial/replay" "$trial"
node "$package/verify_flow_runtime.mjs" .artifacts/wave-5e-bundles/baseline/saved-echo.json "$trial/flow.json"
```

The project authored this teaching geometry from the [ordinary heart-frame source](../../experiments/ultrasound-sweep/cardiac/heart-geometry.js). The [atlas AV companion](../atrioventricular_leaflets/README.md) was used for orientation during the pre-dispatch comparison. Its mesh and its clinical scale do not enter these exports. This package contains no authorized release selection.
