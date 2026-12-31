# Worked echo with interrupted CW acquisitions

The declaration and runtime scripts here are current. Use the recorded runtime and bundles for the replay below.

The four chapters retain their original stops. The short-axis ejection view at frame 24 shows the registered eccentric opening and calcific leaflet tissue. The long-axis end-systolic view at frame 27 shows thickened, apposed tissue. The ejection view supplies the restriction finding. Both anatomical observations require an unobstructed ray to a valve and a separate calcific witness in the visible fan. [Visit declaration](visit.json)

The apical and right parasternal CW attempts retain their own original poses at frame 38. Their center rays cross the same finite eccentric aortic corridor with opposite signed velocity projections. The display leaves the first beat for settling, then draws the physically supported shoulders on each side of the original 0.1274–0.294 second loss within the settled 0.98-second beat. The waveform breaks across the loss. The report withholds maximum velocity, mean gradient, valve VTI, continuity valve area and a hemodynamic severity grade. [Acquisition callback](https://github.com/qianyizhang/med-assets/blob/eed6ba363f311c3c174aa8b9a89660e1f0bfe80c/lessons/ultrasound-anatomy/visits/echo-limited/acquisition.js)

The shared [AS flow evaluator](https://github.com/qianyizhang/med-assets/blob/eed6ba363f311c3c174aa8b9a89660e1f0bfe80c/lessons/ultrasound-anatomy/visits/echo-aortic-stenosis/wave5e-as-signal.js) uses the exact loaded LVOT and aortic lumens, moving cusps, calcific occupancy and registered cage checks for each retained sample. The two CW panels use fixed saved acquisition beams for their measured histories. Their cursors follow the shared physical time and the current section follows the displayed mechanical phase. The local cache retains one result per saved beam and reload revision. The limited report requires both anatomical observations and both interrupted spectra.

## Replay

Run from the repository root with Node 24, the repository Python environment, and the exact Wave 5E source inputs hydrated. The optional arguments are the evidence output directory and the path to the generated compact v2 visit. The default writes a generated `visit.json` inside the Wave 5E-3 evidence bundle.

```sh
node experiments/ultrasound-sweep/worked_slicer/visits/wave-5e/echo-limited/replay.mjs
```

Replay checks the four saved planes against the unchanged ordinary case, resolves the selected port bytes, binds the moving geometry, and computes separate contour and cage-ray checks. It then runs the actual signal evaluator and local drawing callback against the hydrated native geometry. The probe checks withheld ink while the probe settles, detached shoulders during the stable beat, and same-frame recovery when ray support fails. The disposable callback harness bypasses the browser shell. The integrated Worked browser and parent report have a separate gate.
