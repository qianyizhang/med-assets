# Left retroareolar cyst visit

The [governed simple cyst](../../../../models/breast_cyst_hra/README.md) sits at the registered left 12 o’clock site on the native HRA breast. The two frame-12 acquisitions cross the same center with perpendicular in-plane axes, one common beam, and a physically seated probe. The saved readings reproduce the original 12 mm radial length, 8 mm AP, and 10 mm antiradial width. Both the BI-RADS 2 impression and the separate right-sided nipple comparison retain their original teaching scope. If the cyst mesh is unavailable the scan and linked measurements withhold the result until retry.

| Task | Check |
| --- | --- |
| Form and calibration | The authored mesh is one closed outward shell with 1,280 triangles. The analytic ellipsoid reference gives a worst contour discrepancy of 0.033 mm across the two planes, with all three endpoint errors below 0.001 mm. Across 294 analytic boundary samples the local anterior–posterior clearance from the underlying HRA fat envelope is at least 4.19 mm. |
| Contact | Both planes preserve the 10 mm superior surface offset from the papillary apex and the shared oblique depth. The 50 acquisition apertures need at most 3.70 mm of modeled coupling. An independent sample of the native skin and fitted surface agrees within 0.068 mm. |
| Acoustic model | Direct raster probes give median interior signal 1 in both planes. In the shared renderer the median posterior gain over an independent same-depth cohort is 41 and 11.5 grayscale levels. Disabling the cyst transmission effect changes these gains to 9.5 and −11. The probes exclude caliper strokes and inspect the same physical points across scan modes. |

The lead approved the **simple-fluid posterior enhancement** acoustic exception for the two exact saved planes and closed fluid envelope. The decision includes the disabled-enhancement control. [Batch 3 decision](../../../../records/campaigns/ultrasound-refinement/wave-5b/batch-3.md#lead-decision) The authored envelope and bounded echo effect support the simulated visibility and measurements. Mammographic correlation and absence of color flow remain assumed in the fictional visit.

The [replay](../../../../experiments/ultrasound-sweep/worked_slicer/visits/breast-retroareolar-cyst/reference.py) verifies the HRA donor coordinates, regenerates the same governed mesh, compares the independent analytic cuts and caliper endpoints with the runtime section results, and emits `breast-accuracy.json`. The negative test alters a saved reference endpoint by 0.501 mm and fails the pinned-witness comparison.

[Exact visit declaration](visit.json) · Independent endpoint and contour replay (`breast-accuracy.json`, historical) · Native aperture probes (`native-aperture-scout.json`, historical) · Echo probes (`echo-probe.json`, historical) · Paired scan and disabled-enhancement rasters (`cyst-paired-raster-check.png`, historical) · Wrong-reference result (`reference-negative.log`, historical)
