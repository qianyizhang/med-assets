# Adult transthoracic echocardiography

Use the [echo cases](../cases/echo/cases.json) for the baseline, two-window
and incomplete-envelope examples. The [case adapter](../cases/echo/playable.js)
uses the moving surfaces, calibrated scan planes and spectral calculations here.
The standalone study and its reference browser are retired.

| Window | Views | What to inspect or measure |
| --- | --- | --- |
| Parasternal | Long axis, RV inflow, RV outflow, short axis at the aortic valve, mitral valve, papillary muscles and apex | LV walls and cavity, mitral and aortic motion, LVOT diameter, right-sided valves and flow |
| Apical | Four chamber, RV-focused, five chamber, two chamber and three chamber | Biplane volume and EF, longitudinal motion, RV area change, TAPSE, mitral inflow, tissue velocities and outflow |
| Subcostal | Four chamber, IVC, short-axis RV outflow and abdominal aorta | Septum, venous entry into the right atrium, respiratory IVC example and distinction from the aorta |
| Suprasternal | Aortic arch | Arch course, branch origins and descending aortic flow |

The [heart geometry](heart-geometry.js), [section renderer](heart-echo.js)
and [torso registration](torso/README.md) share a phase and scan plane.
The torso and heart come from independent sources. See the
[contact view](torso/placement.webp) for probe positioning.

## Measurements and Doppler

The [measurement routines](measure/README.md) support chamber contours,
calipers, strain, flow and spectral sampling. Keep units and gate settings
with the saved plane and phase.

The motion, grayscale scattering and flow are illustrative. Color velocity is the beam projection of an authored local flow field. The spectral exercises have independently prescribed waveforms and adjustable beam or gate settings. Respiratory IVC change is a separate exercise. A derived number describes the selected exercise. The geometry does not impose equal stroke volumes across circuits. Source spectra, calipers and patient-specific results remain confined to their original images. [ASE adult TTE examination](https://www.asecho.org/wp-content/uploads/2019/01/2019_Comprehensive-TTE.pdf) · [BSE adult minimum dataset](https://doi.org/10.1530/ERP-20-0026)

## Acquired reference review

The archived study aligned eight independent cines at three approximate
landmarks. The suprasternal arch kept native timing. The [reference
inventory](../research/README.md) describes recovery and reuse limits.

| Cine | Source frames at the three model landmarks, zero-based | Review cue |
| --- | --- | --- |
| Parasternal long axis | 2 / 20 / 29 | Compare cavity narrowing with the excursion of the mitral valve. |
| Short axis, papillary level | 1 / 18 / 27 | The wall thickens around a smaller cavity. Compare the positions and shape of the papillary muscles. |
| Short axis, apical level | 2 / 19 / 28 | Follow the inward motion of the muscular ring. Valve timing is inferred from chamber motion here. |
| Apical four chamber | 2 / 18 / 26 | The annular plane approaches the apex during contraction. The mitral tips separate again in filling. |
| Apical five chamber | 1 / 22 / 32 | Compare systolic narrowing with reopening of the inlet. The source outflow tract is clearer at some phases. |
| Apical two chamber | 3 / 18 / 26 | Compare long-axis shortening between the anterior and inferior walls. |
| Apical three chamber | 4 / 22 / 32 | Inspect inlet and outflow in the same beat, allowing for different angulation. |
| Subcostal four chamber | 1 / 17 / 25 | Follow the oblique AV plane between the atria and ventricles. |

These matches use visible changes in shape and leaflet motion across independent cases. They are approximate visual landmarks. The model has cleaner borders and simpler valve and outflow joins. The subcostal acquisition includes a liver window that the heart-only tissue renderer omits. The age of each acquired subject is unspecified. Clinical sonographer acceptance, disease grading and a validated diagnostic examination remain open.

**Cine rights.** I.A.C. van der Bilt, MD (Vdbilt), Department of Echocardiography, AMC, via CardioNetworks / ECHOpedia. The eight phase-matched sheets are complete frames resized and tiled under CC BY-SA 3.0. The arch WebM is the original. [A4C source, transform and landmark indices](acquisition.json) · [Additional source identities, frame selections and URLs](reference/sources.json) · [License](../../../sources/licenses/CC-BY-SA-3.0.txt)

**Published example rights.** Robinson et al., [© 2021 The British Society of Echocardiography](https://eprints.whiterose.ac.uk/id/eprint/201179/). The historical BSE table images were included for noncommercial teaching under [CC BY-NC-ND 4.0](reference/CC-BY-NC-ND-4.0.txt). Use this credit for new reviews. The [historical inventory](reference/sources.json) credits the authors as rights holders. The [Worked receipt](../gallery-worked/receipt.json) pins those bytes for replay.

The historical assembler verifies the original archive hash and extracts all 88 JPEGs byte-for-byte. The filenames identify the actual image pixels. File 52 displays an MR continuous-wave spectrum and file 88 displays mitral annular tissue velocities. The interface classifies them by the visible acquisition, since the numbering and XML row context do not always agree. Some cases demonstrate findings beyond normal anatomy. See the [original publication](https://doi.org/10.1530/ERP-20-0026).

The [earlier idealized heart package](../../../heart/synthetic-imaging/beating-heart/imaging/README.md) samples its atlas at end diastole. Echodemo’s Views and Cycle chapters informed the interaction. The new cardiac geometry, renderer, signal profiles and controls are original. [Echodemo](https://github.com/douyang/echodemo)

## Local replay

With Node 24, run from the repository root:

```sh
study=experiments/ultrasound-sweep
node "$study/cardiac/verify-cycle.mjs"
node "$study/cardiac/measure/verify-measure.mjs"
node "$study/cardiac/torso/verify-contact.mjs"
node "$study/cases/echo/verify-playable.mjs"
```

The [historical study](https://github.com/qianyizhang/med-assets/tree/e1a025ab/experiments/ultrasound-sweep/cardiac)
retains the former UI instructions, measurements and cine-sheet recipe.
Use the [archived launcher](../../../sites/workbench/README.md#historical-playback)
only for playback at the original revision.
