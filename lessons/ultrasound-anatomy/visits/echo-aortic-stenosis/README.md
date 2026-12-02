# Aortic stenosis across two Doppler windows

Run the offline authoring commands below from revision `23465228` with the recorded input bundles.

This opt-in Worked visit retains the six original saved chapter frames. The ordinary case, findings and media remain frozen. The registered visit loads the governed echo millimetre ports and the restricted cusp and calcific variant. The original echocardiographic shapes and the registered eccentric model remain separately traceable.

| Saved evidence | Registered scope |
| --- | --- |
| PSAX frame 24 | The saved systolic cut reaches all three cusps and a calcific deposit. The matched mobile and restricted models both use phase .20. Their projected geometric apertures are 277.1 and 58.3 mm². |
| PLAX frame 27 | The end-systolic plane shows two cusp edges and their calcific tissue. The matched systolic comparison establishes reduced excursion. |
| LVOT diameter frame 24 | Separate visible inner-edge tips reproduce a 20.952 mm chord. Each tip is within 0.025 mm of the independent 21 mm reference. B-mode and 3D use the same tips. |
| Proximal PW frame 38 | The 2.2 mm long, 0.7 mm radius LVOT sample lies proximal to acceleration. Its modeled peak is below Nyquist. The complete settled trace yields 18.8 cm VTI. |
| Apical and right parasternal CW frame 38 | Two physical beams sample the same finite eccentric corridor at distinct sites. The signed peaks are −3.59 and +4.54 m/s toward-positive. The best envelope gives 109.4 cm VTI and a mean gradient of 45 mmHg. |

The proposed AS clock maps geometric phase .090–.265 to 0.0343–0.3920 seconds and keeps the original 0.98-second beat. The first beat shows beam alignment. The second beat admits each nonzero sample only after the loaded valve and vessel geometry and exact chest rays support it. The report depends on the visible saved anatomy, the two independent CW windows, the real LVOT diameter, and the complete PW trace. The modeled effective valve area is 0.59 cm².

The separate [E1 valve package](../../../../models/cardiac_echo_valves/README.md) owns the phase correspondence, plateau geometry and native calibration. Its eccentric restriction deliberately differs from the ordinary illustrative cusps. The matched registered aperture and continuity area describe separate measurements.

## Replay

Run from the repository root with Node 24, Python 3.12 and the study on `PYTHONPATH`. The retained bundle contains `check-cage.mjs` for the six exact pose checks and `check-dynamic.mjs` for replay from the actual packed geometry. The latter checks the complete measured streams and rejects missing vessel or chest inputs, a closed corridor, an incorrect cardiac phase, an aliased PW signal, a perpendicular or reversed beam, a repeated CW site, and an incomplete source envelope.

```sh
bundle=.artifacts/wave-5e-bundles/batch-3/bundle/echo-aortic-stenosis
visit=experiments/ultrasound-sweep/worked_slicer/visits/wave-5e/echo-aortic-stenosis
node "$bundle/check-cage.mjs" > "$bundle/cage-preflight.next"
node "$bundle/check-dynamic.mjs" > "$bundle/dynamic-signal.next"
cmp "$bundle/cage-preflight.json" "$bundle/cage-preflight.next"
cmp "$bundle/dynamic-signal.json" "$bundle/dynamic-signal.next"
python "$visit/build.py" "$bundle" --visit "$bundle/replayed-visit.json"
cmp "$visit/visit.json" "$bundle/replayed-visit.json"
```
