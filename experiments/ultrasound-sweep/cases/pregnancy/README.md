# Pregnancy worked scan scenarios

The [case records](cases.json) cover early pregnancy, 11–14 weeks, mid-trimester anatomy and third-trimester growth. Each family includes a normal visit, a finding and a technically limited exam with the views, measurements and impression saved in order. Different visits depict independent synthetic patients. The 28- and 32-week observations in each growth scenario depict the same modeled pregnancy.

| Family | Worked finding | Limited acquisition |
| --- | --- | --- |
| Early pregnancy | Extraovarian sac with a yolk sac, consistent with right tubal ectopic pregnancy | Pregnancy of unknown location with obscured right adnexa |
| 11–14 weeks | Increased nuchal translucency | Posterior neck and amnion cannot be separated reliably |
| Mid-trimester anatomy | Membrane-covered abdominal wall defect with cord insertion into the sac | Repeat cardiac outflow and three-vessel planes still obscured |
| Third-trimester growth | Low estimated weight, small fluid pocket and persistent absent end-diastolic flow | Abdominal circumference, fluid pocket and Doppler envelope remain unreliably seen |

[Case records](cases.json) link clinical protocols and acquired comparison figures. The acquired figures depict separate visits and retain their own measurements and rights. The [dating function](dating.js) reproduces the early CRL and corrected first-trimester calculations in these cases. The [chapter code](playable-chapters.js) retains the authored cardiac timing and Hadlock weight calculation. The separate Hadlock 1991 weight standard provides the plotted 28- and 32-week reference values.

## Omphalocele illustration

The mid-trimester finding pairs the fetal abdominal cord insertion with an [editable SVG](omphalocele-transverse-cutaway.svg). Follow the bowel through the midline defect, then trace the covering membrane to the cord attachment at the sac apex. Compare the transverse `insertion` and `omphalocele-sagittal` chapters with the tissue overlay at evidence frame index 8. Read the 15 mm modeled neck measurement from the transverse acquisition.

The built-in ImageGen tool used the transverse (`views/mid-abnormal-04.svg`) and sagittal (`views/mid-abnormal-05.svg`) [historical schematics](https://github.com/qianyizhang/med-assets/tree/e1a025ab/experiments/ultrasound-sweep/cases/pregnancy/views) as references. The generated PNG was traced into separately editable anatomical paths and labeled with SVG text. The trace removes an artificial line across the open neck. The drawing simplifies proportions and bowel geometry. The acquired comparison is a different twin pregnancy. Figure 1B marks bowel herniation in one fetus. [Dahal et al., 2025](https://link.springer.com/article/10.1186/s13256-025-05449-y#Fig1)

The [original ImageGen PNG](omphalocele-source/imagegen-original.png), [generation prompt](omphalocele-source/imagegen-prompt.txt) and [vector tracing recipe](omphalocele-source/trace.py) are retained together. To reproduce the initial editable artwork with OpenCV and NumPy, run `python3 trace.py imagegen-original.png /tmp/omphalocele.svg` from the source directory. The download on the worked case page contains the individual anatomy paths, leader lines and text labels.

## Replay and verification

The [shared checks](../README.md#replay-and-review) cover 12 records, the
retained cutaway and the acquisition checks below. Clinical coverage and
fidelity still need independent review.

## Playable exams

The [chapter recipe](playable-chapters.js) binds the acquisition to its worked view. The [B-mode sampler](playable.js) and archived [3D scene adapter](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/experiments/ultrasound-sweep/cases/pregnancy/playable-scene.js) use the same contact, beam, image width and crop. The adapter fits the stage’s maternal exterior at the modeled contacts. It reuses the original stage surfaces for matched fetal, cord and placental anatomy, with case-specific calibration where required. Tissue-constrained surfaces supply divergent findings. The [qualification review](https://github.com/qianyizhang/med-assets/blob/eed6ba363f311c3c174aa8b9a89660e1f0bfe80c/experiments/ultrasound-sweep/development/asset-reviews/pregnancy/README.md) records the tested placements, protected features and lighter trials. Transabdominal and transvaginal acquisitions show their respective probes. Orbit, camera presets and skin opacity preserve the scan and its calipers.

For the deepest vertical pocket, the gold caliper in the 3D scene connects the same two endpoints as the saved B-mode evidence. In the omphalocele sections the [case geometry](playable-omphalocele-model.js) supplies the membrane and bowel surfaces, sampled tissue labels and transverse measurement.

[The volume exporter](build_playable.py) reuses the four existing early, 11–14-week, mid- and late-stage anatomy fields. It records categorical tissue voxels at 0.75–1.8 mm spacing, together with the stage landmarks and maternal transforms used by the chapter recipe. The runtime adds the case-specific sac and yolk sac, nuchal space, abdominal wall defect, calibrated biometry contours and fluid boundaries. It also models attenuation and altered probe approaches for the repeat attempts. The first-trimester cord crop interpolates brightness with the existing samples. M-mode and umbilical artery spectral traces are reconstructed from authored periodic motion or flow envelopes at the marked site.

| Stage | Visit coverage |
| --- | --- |
| Early pregnancy | Abdominal orientation, transvaginal localization, both adnexa and cul-de-sac, and CRL and M-mode when there is an intrauterine embryo to measure. The right tubal case includes a separately visualized ovary and extraovarian yolk-sac rim. The limited right adnexal case has an oblique repeat and retains a residual blind spot. |
| 11–14 weeks | Count, CRL, NT, M-mode, brain, face, spine, stomach, bladder, abdominal insertion, four limbs, placenta and cervix. The limited visit separates the acceptable dating plane from unsuccessful initial and repeat NT attempts. |
| Mid-trimester | Separate biometry, heart rate, cerebral and facial planes, diaphragm and lung fields, four chambers and four great-vessel planes, kidneys and bladder, wall and cord, longitudinal and transverse spine, all limbs and digits, placenta, cervix and fluid. The finding is confirmed across two wall planes. Each limited great-vessel view has an alternate acquisition. |
| Third trimester | Lie, placenta, maternal vertical fluid pocket, HC, AC and FL, 28- to 32-week estimated-weight comparison, and a free-loop sample. Absent flow is confirmed at a second position. The limited case reattempts AC, fluid and the arterial waveform before restricting the impression. |

Use the ultrasound builder’s Python environment to reproduce the four volumes and run the CPU acceptance checks.

```sh
python experiments/ultrasound-sweep/cases/pregnancy/build_playable.py --check
node experiments/ultrasound-sweep/cases/pregnancy/verify-playable.mjs
```

The CPU check exercises every route and verifies that every worked view maps to a changing, registered chapter. It checks sampled anatomy at selected evidence frames, confirms the ectopic ring and tissue-anchored labels, compares primary and repeat paths, checks overlay pixels and shadow boundaries, and verifies the authored measurement and waveform results. For omphalocele, it verifies the 15 mm neck against the sampled wall edges, membrane coverage around the sac, bowel and cord continuity, and the four tissue anchors on adjacent transverse and sagittal frames. Locator checks cover both endpoints of the orbit slider. The probe contact shell and acoustic intensity are schematic. The image zooms and grading support modeled teaching use. Clinical coverage and fidelity still require sonographer review.
