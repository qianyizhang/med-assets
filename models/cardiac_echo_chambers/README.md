# Registered echo chamber walls and lumens

The 35 provisional r01 ports come from the authored echo heart and vessel lofts pinned in [the asset record](asset.record.json). They include all four chamber walls and endocardial lumens, both ventricular outflows, the ascending, arch and descending aortic regions, the three arch branches, the main and right pulmonary arteries, both venae cavae and three papillary muscles. The left-handed echo millimetre frame has +X toward patient left, +Y from apex to base and +Z posterior.

## Motion and sectioning

[motion.mjs](motion.mjs) evaluates the same named topology from the frozen `heartFrame(phase)`. The portable bytes at phase 0 have the exact Float32 positions and Uint32 index order returned by this evaluator with default arguments. [pose.json](exports/r01/pose.json) records the native static IVC reference, triangle split and index hash for each port.

- Use `registeredEchoParts(frame, options)` to place the 3D anatomy, determine the physical section and supply measurement boundaries from the same vertex positions. `ringIndices` links the ordered source loft rows to those vertices. Preserve the indices when binding phase displacements to the fetched port.
- Each `*-wall` port encloses its outer boundary and each `*-lumen` port encloses its blood region separately. Resolve contiguous blood regions as a union for the grayscale interface. Read `lateralTriangleCount` to distinguish the right ventricular wall, vessel wall or other lateral surface from analytical closing triangles at a tube end or annulus, and keep those interior caps out of the displayed tissue interfaces.
- The source lofts provide the common topology. Collapsed tips are welded to their centroid. LVOT and RVOT use a fixed row count from deterministic linear interpolation between native rows, since contraction changes the number of native sampling rows. The tricuspid closure joins paired rim vertices with the same posterior coordinate, avoiding the self-intersections in the original single-vertex cap fan. It preserves the rim, the wall sides and the joined RA/RV blood-to-tissue boundary.
- `annularRings(frame)` exposes the exact native mitral and tricuspid lumen rims, and source semilunar hinge centers, tangents and cusp-root rows. Valve tissues remain in their own asset package. `diameterRing(frame, 'LVOT', 21)` identifies the historical abnormal 21 mm gate station and `{lvotDiameterMm: 21}` resizes the same moving outflow to match the frozen variant.
- Respiration reads `{respiratorySeconds, ivcProfile: 'worked' | 'standalone'}` independently of the heartbeat. Worked reproduces the frozen frame-index series at 0.3 seconds per acquired frame. Standalone uses the frozen six-second curve with a default 7 mm inspiration and optional `ivcMinimumMm` in the original 3–17 mm control range. Both deform actual wall and lumen around the frozen IVC axis. `diameterRing(frame, 'IVC', diameterMm)` returns the native midpoint station for the transverse ruler. With no profile, the evaluator returns the native static IVC.

## Replay and readouts

Use Node 24 and write into a fresh output location.

```sh
node models/cardiac_echo_chambers/rebuild.mjs .artifacts/echo-chambers-replay
node models/cardiac_echo_chambers/verify.mjs .artifacts/echo-chambers-evidence
python models/cardiac_echo_chambers/verify_topology.py .artifacts/echo-chambers-evidence
```

The verification checks byte replay, a single closed manifold shell per port, stable live indices at 101 phases, 68 standalone window/phase cuts, and all 37 frozen Worked chapter frames. The optional topology tool uses NumPy, Trimesh and PyMeshLab to check for intersecting faces independently at the four checkpoints. The contour verification compares bidirectional sampled continuous contours, each caliper endpoint, the common annular rims and both IVC clock controls. In the mitral short-axis section at phase .35, the two internal tricuspid caps differ individually. The union of the exposed right-heart lumen edges stays within 0.000002 mm of the frozen contour there.

The packed A4C/A2C endocardial rims and 20-disc endpoints recover 118 mL EDV, 50 mL ESV and 58% EF. The packed RV-focused contours recover 54% FAC. The Worked PLAX LVOT diameter measures 20.95 mm. The acquired IVC chord’s inner ends are at the observed vessel walls and span 16.98–6.99 mm in Worked and 17.98–6.99 mm in standalone. Probe obstruction, rendering and the negative visibility interlocks are stage-specific review obligations.

**Ordinary playback hold** · In `echo-normal/subcostal-4c-section`, saved frame 27 at phase .35, the source strokes an expanded chamber convex hull and supplies a separate pericardial diagram. The source has no two apposed pericardial layers to support the survey’s no-effusion assertion in a registered cut. Reopen with governed apposed layers and acquired evidence of their uninterrupted relationship, without an interposed fluid stripe, in the saved subcostal frame and a separate parasternal sweep.
