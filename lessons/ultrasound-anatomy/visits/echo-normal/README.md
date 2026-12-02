# Normal Worked echo

The opt-in visit retains all 27 original chapter IDs and saved frames. Seventeen run through registered cardiac geometry and ten link to their exact ordinary acquisitions. The acquired impression requires the RV-focused and IVC preparations. Their own readouts come from loaded surfaces and open acoustic paths at the selected evidence frames.

- The RV-focused cut yields a modeled fractional area change of 54% from independently traced ED and ES areas of 12.21 and 5.57 cm². The IVC spans 16.98 and 6.99 mm at its two modeled respiratory extrema, yielding a rounded 59% collapse. The 0.98-second heartbeat and six-second respiration are separate inputs to the same moving geometry.
- Three color acquisitions show signed forward samples in the acquired mitral, aortic and pulmonary regions. The local ray projects the prescribed flow in each tile. The ±55 cm/s limit wraps over-range samples. The overlay excludes walls, papillary tissue, leaflet mid-surfaces and cage shadows. The grayscale view preserves the same sample evidence without drawing color.
- A4C retains regional anatomy. Its cage-limited LV outline supports no acquired biplane finding. The neighboring A2C measurement chapter stays on ordinary playback at frame 27. The continuous exact same-plane contact search found a blocked disk or landmark ray at every candidate seat within 42 mm of the saved contacts.
- The RV-inflow anatomy frame 27 and tricuspid color frame 30 hold their original saved frames because their required tissue or color rays hit the cage. The pericardial survey stays on ordinary frame 27 because the model has no apposed pericardial layers.
- All six original Doppler measurements retain frame 38 on ordinary playback. The exact mitral path has blocked and off-lumen sample points. The tricuspid E-wave gate leaves the blood pool. The three original outflow peaks differ from their local signed projections. The prescribed TR trace has no governed backwards jet.

## Reproduce

Use the accepted E2 candidate and the exact frozen ordinary evidence. The ray check uses NumPy and Point Cloud Utils. The generator writes a separate `visit.json` in the evidence bundle. The final callback check loads the lesson's approved declaration and scripts, the candidate’s meshes and the exact chest guard with a canvas test surface.

~~~sh
owner=experiments/ultrasound-sweep/worked_slicer/visits/wave-5e/echo-normal
wave=.artifacts/wave-5e-bundles
bundle="$wave/batch-3/bundle/echo-normal"
frozen="$wave/baseline/saved-echo.json"
candidate="$wave/batch-2/final-candidate"
node "$owner/audit.mjs" "$candidate" "$frozen" "$bundle/audit-meshes.json"
python "$owner/audit_rays.py" "$bundle/audit-meshes.json" \
  "$wave/pretrial/chest/windows.json" "$bundle/physics.json"
cp "$wave/batch-2/frame/alternate-contacts/result.json" "$bundle/apical-contact-proof.json"
node "$owner/build.mjs" "$bundle" "$frozen"
node "$owner/verify.mjs" "$candidate" "$bundle"
~~~

The declaration pins the contour, endpoint and cage evidence. The largest bidirectional named-contour p95 is 0.480 mm at the whole A5C aortic valve. Individual cusp identity at that phase remains outside the acquired claim. The callback test checks that missing or obstructed evidence withdraws the measured values.
