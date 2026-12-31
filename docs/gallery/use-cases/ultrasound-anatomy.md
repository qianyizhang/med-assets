# Ultrasound Anatomy · Frozen tour specification

For current teaching and authoring, use [Ultrasound Guides and Scanner](../../ultrasound/README.md). Their regional study has its own review and release process. The [3D modeling standard](#3d-modeling-standard-for-sweeps-and-tours) below still applies when the task matches.

The loopback links in this historical specification require the old launcher. [Start frozen Development](../../../sites/workbench/README.md#historical-playback) to replay the earlier sweeps, exams and reviews. The learner connects probe contact, imaging field, section and image at a saved frame. Check differences in shape, depth and landmarks against the credited comparison. The model’s calipers, Doppler exercises and exam reports belong to that snapshot. Keep their conclusions within the recorded case and task.

[Full tour specification and sources](https://github.com/qianyizhang/med-assets/blob/fb99a29aa9e197d81aa2512aa365be8f4e6f0fdd/docs/gallery/use-cases/ultrasound-anatomy.md) · [Replay inputs](../../../experiments/ultrasound-sweep/README.md) · [Campaign](https://github.com/qianyizhang/med-assets/blob/d93db10618e655842e2739984d81ef7f5ebada44/records/campaigns/ultrasound-gallery.md)

## Sweeps and exam tours

A [sweep](../../../GLOSSARY.md#ultrasound-acquisition) binds case anatomy, probe track and imaging field. A tour selects frame intervals, case parameters and evidence frames from one or more sweeps. A full exam follows one case from referral through acquisitions to its impression. Report links seek to the saved finding.

For a shared acquisition, reopen the chapter’s evidence frame in the standalone player. Check that the pose, section and B-mode match and advance together. Preserve camera state across sections of the same sweep. Explain any repositioning. Record gaps before moving findings or measurements to another acquisition. See the [original viewer and timeline examples](https://github.com/qianyizhang/med-assets/blob/fb99a29aa9e197d81aa2512aa365be8f4e6f0fdd/docs/gallery/use-cases/ultrasound-anatomy.md#sweeps-and-exam-tours).

### Exam coverage survey

The survey at `a4c9877` identified gaps in the standalone sweeps and exams. Use the resulting checklist to review modeled coverage in the full visits. Each package records its delivered views and limits.

| Scenario | Coverage to verify |
| --- | --- |
| [Abdominal survey and focused exams](#abdomen-coverage) | Complete liver, biliary, pancreatic, splenic, renal, aortic and IVC coverage. Add organ and duct measurements, positional reassessment and Doppler where indicated, and bladder views for a complete urinary-tract exam. [AIUM abdomen](https://doi.org/10.1002/jum.70430) |
| [AAA screening and diagnostic evaluation](#normal-aortic-screening-survey) | Follow the aorta through the bifurcation and save the largest clinical diameter. Exercise negative, positive and indeterminate screening results. Add longitudinal and iliac views and aneurysm characterization for diagnostic evaluation. [AIUM abdominal aorta](https://doi.org/10.1002/jum.70167) |
| [Thyroid and nodules](#thyroid-coverage) | Cover both lobes and the isthmus, record lobe dimensions, and assess relevant cervical nodes. Add nodule localization, three-dimensional measurement, feature scoring and TI-RADS assessment. [AIUM head and neck](https://www.aium.org/docs/default-source/resources/guidelines/extracranial_head_neck.pdf) · [ACR TI-RADS](https://www.acr.org/clinical-resources/clinical-tools-and-reference/reporting-and-data-systems/ti-rads) |
| [Bilateral carotid duplex](#bilateral-carotid-duplex-exam) | Complete normal documentation and add a plaque case with grayscale and color assessment, spectral samples before, at and beyond the narrowing, and a stenosis impression. Record limited visualization. [IAC vascular standards](https://intersocietal.org/wp-content/uploads/2026/08/IACVascularTestingStandardsAug2026.pdf#page=24) |
| [Breast and axilla](#breast-coverage) | Add systematic whole-breast coverage for supplemental screening. For diagnostic visits, localize and measure a finding in orthogonal planes, including retroareolar and axillary cases, and record the BI-RADS assessment. [ACR screening](https://gravitas.acr.org/PPTS/GetDocumentView?docId=61) · [ACR diagnostic breast ultrasound](https://gravitas.acr.org/PPTS/GetDocumentView?docId=124) |
| [Early pregnancy](#pregnancy-coverage) | Add dating and cardiac activity recording, maternal and adnexal assessment, transvaginal views when needed, and an uncertain-location pathway. [SRU first-trimester lexicon](https://doi.org/10.1148/radiol.240122) |
| [11–14-week pregnancy scan](#pregnancy-coverage) | Add crown–rump length and nuchal translucency acquisition, cardiac activity and plurality, and the remaining basic fetal anatomy views. [ISUOG 11–14 weeks](https://doi.org/10.1002/uog.26106) |
| [Mid-trimester anatomy survey](#pregnancy-coverage) | Complete the organ checklist, including orbits, chest and diaphragm, transverse spine and all four limbs. Record biometry and cardiac activity. Let learners reattempt or document an unobtainable view. [ISUOG mid-trimester survey](https://doi.org/10.1002/uog.24888) |
| [Third-trimester growth and assessment](#pregnancy-coverage) | Add biometry, estimated fetal weight, prior comparison, a measured fluid pocket and indication-specific Doppler acquisition. [ISUOG third-trimester scan](https://doi.org/10.1002/uog.27538) |
| [Adult transthoracic echo](#cardiac-cycle) | Record a comprehensive exam with consistent views, chamber and valve measurements, Doppler and pericardial assessment. Add a finding-driven pathway such as aortic stenosis, including alternate Doppler windows and an integrated report. [ASE exam protocol](https://www.asecho.org/guideline/comprehensive-tte-in-adults/) · [ASE reporting](https://www.asecho.org/guideline/guidelines-for-the-standardization-of-adult-echocardiography-reporting/) |

### Acceptance

Apply the [3D modeling standard](#3d-modeling-standard-for-sweeps-and-tours) to each acquisition before assessing the assembled visit.

1. Map each required and indication-triggered acquisition to a playable chapter. Record gaps where the anatomy or acquisition is missing or still in draft. A companion plate can explain a gap.
2. Review the normal, abnormal and technically limited pathways for each scenario through full-exam playback. In each visit, follow the same case across positions, planes and indicated Doppler samples. Show the repeat attempt and residual blind spot when a required view is unobtainable.
3. From the final impression, trace each reported finding and measurement to its labeled case frame, clip or waveform. Verify that the visitor can jump to and replay that acquisition. Withhold measurements unsupported by the available acquisition. In the positive AAA visit, for example, scrub from the neck through the sac to the bifurcation. At the largest section, check the outer wall, thrombus and lumen against the grayscale boundaries, then verify that the report restores that same section with outer-wall calipers. Quizzes and learner assessment are deferred. [AIUM documentation](https://www.aium.org/docs/default-source/resources/guidelines/documentation.pdf)

This checklist covers the frozen exam families. Additional scenarios require separate review. [AIUM practice parameters](https://www.aium.org/resources/practice-parameters)

## 3D modeling standard for sweeps and tours

A learner should be able to point to the probe’s contact, follow its imaging plane into the patient and identify the structure responsible for the current B-mode finding. The primary assets for a modeled acquisition are the case’s 3D anatomy and its B-mode renderer. The same standard applies to standalone sweeps and tour chapters.

### Choose and build the anatomy

1. **Check the closest acquisition.** Match the task, case, side, plane and protected landmarks. Record the gap before changing anatomy, acquisition or fit. Inspect one delivered chapter before applying a change across a batch.
2. **Follow the [reuse hierarchy](../../adr/0003-universal-atlas-base-and-reuse.md).** Prefer unchanged parts, then a reversible pose. Swap only the part requiring a different shape. Use same-case anatomy or document registration and its limits. Record a borrowed exterior’s source and fit separately. Contact and orientation alone establish no internal fidelity.
3. **Support procedural shapes with evidence.** Supply an editable recipe and anatomical reference. Label inferred construction and generated references. Compare anatomy with its source and appearance with independently acquired ultrasound. Withhold a finding or measurement if a required landmark or boundary lacks evidence.

| What the model must show | How to build and review it |
| --- | --- |
| A recognizable patient and case anatomy | Use a fitted, attributed exterior and internal surfaces that preserve the relevant side, stage, pathology and spatial relationships. Check the task-critical shape in the assembled scene and the labeled scan plane. |
| The physical probe and its field | Seat the appropriate curved, linear, phased-array or endocavitary probe at the authored external or internal contact. Transform the footprint, image-width direction and beam together. Show the sampled field at its physical depth and width or sector angle. Outline a magnified or cropped raster within that plane. |
| One acquisition frame | For simulated B-mode, use the same case, transform and time for the 3D scene and calibrated section. Derive the grayscale image, tissue overlay and calipers from that section. Keep the overlay registered during playback. Apply case changes to the geometry that both views use. Draw a caliper at its saved frame in its acquisition plane. A recorded acquisition retains its own tracked frames and calibration. |
| A readable 3D view | Include a shaded exterior, internal surfaces, a physical transducer, orientation axes and an identifiable field in one orbitable scene. The default oblique view should expose both contact and anatomy. Camera presets, orbit, zoom and skin opacity are inspection controls. They preserve the sampled plane and B-mode frame. Diagrams, waveforms and acquired images can sit alongside the scene. |

### Record and review the acquisition

- **Pin the source and recipe.** Record the subject and anatomy revisions or case recipe, selected parts, spatial axes, transforms and units, probe poses, field dimensions, section palette, orbit target and keyframe names and frame numbers. For acquired comparisons, retain the author, source, reuse terms, edits and case differences. Cross-case references support visual comparison. Claims of pixel alignment or measured anatomical agreement need matched acquisitions. [Source records](../../../experiments/ultrasound-sweep/research/README.md)
- **Review anatomy and acquisition together.** Replay the pinned inputs. For new or changed task-critical anatomy, retain a representative scene, the corresponding B-mode and overlay, the source comparison, and the result of checking the protected structure or measured boundary in its scan plane at teaching scale. Use a matched baseline when replacing geometry. Inspect a second angle, check the actual probe contact at the authored windows, and ensure the target and named endpoint relationships are visible. Verify that a saved finding reopens the same pose, scan and calipers in both players, then scrub a neighboring frame. Exercise the relevant direct route, inspection controls, playback, sources and missing-media paths.
- **Record each review result.** Use [Development review](#development-review) for asset qualification, motion and rendering evidence. Playback and geometry checks establish the behavior they exercise. The anatomy assessment establishes fitness for the named task. Independent clinical review is required for claims about scanning technique or sonographic fidelity.

The regular sweeps and registered AAA cases use the [sweep scene](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/packages/ultrasound-runtime/scene.js). The [case scene](https://github.com/qianyizhang/med-assets/blob/4327f833c742af1ce25ff6a5682feac028802ba3/packages/ultrasound-runtime/case-scene.js) shares its camera and probe geometry and takes the case-specific surfaces and frame transform from the family acquisition module. The specialized echo and duplex studies also expose their registered acquisition geometry. These models illustrate authored teaching cases. Clinical fidelity and independent sonographer review are tracked with each family.

## Tour contract

| Surface or action | What the visitor gets |
| --- | --- |
| Select a sweep | A direct, reloadable route for the named organ and side. The sweep opens at its designated comparison with the corresponding pose and images. The previous gallbladder entry still opens the gallbladder sweep. |
| Orbit the patient | One orbitable scene containing patient exterior, probe, wireframe imaging field, and internal structures. The selected organ or regional vessel segment is the pivot. Changing frame or torso opacity preserves camera orientation. [Spatial terms](../../../GLOSSARY.md#ultrasound-acquisition) |
| Select a camera view | Oblique, axial, coronal and sagittal presets orient the **3D camera**. Reselecting a preset restores its framing after manual orbit. The sweep timeline continues to own the sampled ultrasound plane. The carotid exam has a separate volume viewer for reslicing its recorded B-mode stack. |
| Adjust torso opacity | Move continuously from an external contact view to isolated probe and internal geometry. Retain the value across playback, reference ticks, camera presets and a round trip through the current asset review. |
| Play or scrub | One ordered pose sequence drives probe, field, section and simulated scan. Support pause, replay, keyboard scrubbing, patterned phase spans, and labeled reference ticks. Decode images before switching them. Keep control bounds stable as the readout changes. |
| Inspect a reference | Show simulated and acquired images side by side. The anatomy overlay uses named structure labels in matching hues. At intermediate frames, name the nearest acquired reference. If a reference uses a different level, window, or crop, label the comparison honestly. |
| Inspect sources | Fold acquisition credit, licensing, transformations, and case limits into Sources. The context-specific reference and its source stay reachable from the current keyframe. |
| Recover from missing media | A missing scan affects its frame. A missing reference or failed WebGL scene has its own unavailable state. Keep the other views and navigation usable. |

## Abdomen coverage

The [nine paired abdominal views](https://github.com/qianyizhang/med-assets/blob/fb99a29aa9e197d81aa2512aa365be8f4e6f0fdd/docs/gallery/use-cases/ultrasound-anatomy.md#abdomen-coverage) include both kidneys, liver, gallbladder, pancreas, spleen, portal vein, aorta and IVC. The s1233 model lacks separate extrahepatic duct and hepatic vein segmentations. The right renal long-axis view includes little liver. Acquired comparisons illustrate the gaps.

## AAA screening tours

[Three cases](http://127.0.0.1:8874/tours/aaa/index.html) share a fitted torso and probe. In the positive case, the modeled outer-wall span includes thrombus. A separately selectable thrombus boundary remains open. The indeterminate case preserves the failed window, repeat and withheld measurements. [Case evidence](../../../experiments/ultrasound-sweep/cases/vascular/README.md)

## Normal aortic screening survey

The [three-level survey](http://127.0.0.1:8874/index.html?sweep=aortic-screening) measures the CT segmentation. The [acquired images](../../../experiments/ultrasound-sweep/research/aortic-screening.json) retain their own annotations and scale. See [model spans and missing branch labels](https://github.com/qianyizhang/med-assets/blob/fb99a29aa9e197d81aa2512aa365be8f4e6f0fdd/docs/gallery/use-cases/ultrasound-anatomy.md#normal-aortic-screening-survey).

## Thyroid coverage

The [bilateral tour](http://127.0.0.1:8874/tours/thyroid-orientation/index.html) relates both lobes and the isthmus to the trachea and carotids. The s1127 gland lies deeper than the [acquired examples](https://github.com/qianyizhang/med-assets/blob/fb99a29aa9e197d81aa2512aa365be8f4e6f0fdd/docs/gallery/use-cases/ultrasound-anatomy.md#thyroid-coverage). Limit the task to orientation.

## Common carotid coverage

The [s1127 sweeps](https://github.com/qianyizhang/med-assets/blob/fb99a29aa9e197d81aa2512aa365be8f4e6f0fdd/docs/gallery/use-cases/ultrasound-anatomy.md#common-carotid-coverage) have separate poses for each side. Only the right jugular trace was verified. The right longitudinal comparison illustrates shape on the left.

### Bilateral carotid duplex exam

The [combined exam](http://127.0.0.1:8874/carotid-survey/) uses nine stations per side. Lumen contours supply the reconstructed surface and stored grayscale pixels supply the B-mode volume. Coverage stops short of the intrathoracic origins and skull base. Waveforms are illustrative. Independent sonographer review remains open. [Acquisition and replay](../../../experiments/ultrasound-sweep/carotid-survey/README.md)

## Breast coverage

The [right-sided survey, duct and axillary routes](https://github.com/qianyizhang/med-assets/blob/fb99a29aa9e197d81aa2512aa365be8f4e6f0fdd/docs/gallery/use-cases/ultrasound-anatomy.md#breast-coverage) use the same displacement field for the displayed mesh and sampled tissue. Pressure is uncalibrated. The survey reached about 44% of the projected fat silhouette. Whole-breast coverage and independent sonographic review remain open.

## Pregnancy coverage

The [four modeled stages and comparison planes](https://github.com/qianyizhang/med-assets/blob/fb99a29aa9e197d81aa2512aa365be8f4e6f0fdd/docs/gallery/use-cases/ultrasound-anatomy.md#pregnancy-coverage) teach singleton orientation with fixed fetal poses. Dating, viability, growth, fluid measurements and flow assessment remain outside scope.

## Development review

[Start Development](../../../sites/workbench/README.md#historical-playback) and open [Assets](http://127.0.0.1:8874/development/assets.html?panel=assets). Filter by region and tour, then select an exact use.

- **Asset** isolates parts. **Scene** preserves their placement among neighboring assets. Change acquisitions to inspect another case or chapter.
- **Compare** groups meshes by digest and physical scale. A verified placement reopens the saved probe and scan plane. **Centered overlay** aligns bounding-box centers at one scale. Keep the saved witness available when the pose or mesh cannot load.
- **Coverage** shows the frozen dispositions and exceptions. Keep the 28 standalone sweeps separate from the 32 Worked visits and 410 chapters. See [historical counts and reuse criteria](https://github.com/qianyizhang/med-assets/blob/fb99a29aa9e197d81aa2512aa365be8f4e6f0fdd/docs/gallery/use-cases/ultrasound-anatomy.md#development-review) for the original denominators.

Use **Browse geometry bindings** to look up a named part, its geometry, source revision and downstream chapters. Keep one asset identity across releases. Keep the subject, fitted variant, delivered file and teaching use traceable. A live scene can use a fitted asset in the case frame or show an independent reference in its own source frame. The acquisition picker identifies the frame being shown. [Gallery vocabulary](../../../GLOSSARY.md#gallery-and-surfaces)

| Binding kind | Evidence needed | Workbench example |
| --- | --- | --- |
| Exact source reused | A reference to the same packed mesh at the same scale, or a named source node whose indexed geometry is preserved during transfer. | The biliary workbench shows the exact standalone s1233 gallbladder mesh in its source frame. The worked chapter renders its own modeled gallbladder. |
| Existing asset adapted | The recipe names the source revision and describes a change to its geometry or fit. | The atlas body envelope is fitted to the abdominal or neck scan window. |
| Separately derived from source data | Independent extractions share an identified upstream dataset or subject. Record the extraction recipe and resulting geometry. | The abdominal sweeps extract their own surfaces from s1233 CT labels. |
| Independently authored | A case or sweep recipe constructs the surface. Record the recipe revision and the limits of its teaching use. | The pregnancy sweeps generate anatomy at a specified gestational stage. |
| Unresolved provenance | A source or construction path has yet to be established. | An unbound requirement carries its reason and downstream chapters. |

Record the immediate binding and its source history separately. For example, a tour can reuse an exact sweep mesh whose original geometry was adapted from a Gallery asset. Group repeated bindings for browsing while retaining the acquisition links and task-specific assessments. Calipers, motion and Doppler waveforms belong to the acquisition where they were recorded.

Choose **Rebuilds and missing parts** under **Availability** to see the remaining work. **Rebuild required** marks an asset whose necessary anatomy has no suitable geometry. **Missing part** identifies the individual structure or case state still needed, including gaps within a partly reusable asset. An existing whole-organ surface can support orientation while its wall, lumen or abnormal state still needs a source. Every wholly missing asset uses one labeled AI illustration across its teaching uses. For a missing part, the [gallbladder wall prototype](http://127.0.0.1:8874/development/assets.html?region=abdomen&tour=abdomen-biliary-stone#requirement/abdomen-biliary-stone/biliary-stone-supine/gallbladder-wall/1) pairs the orbitable source outline with a separately framed illustration. The amber rim identifies the requested wall. Geometry checks and scores require an actual bound surface and review evidence.

For available geometry, **Unrated** means no current assessment covers that part and teaching task. Opening another use of the same shape can reveal a review for a different task. Only a retained assessment with an explicit matching binding supplies the score.

A **qualification review** names one learner task and binds its evidence to the part and geometry revision. Use the [canonical four-axis rubric](../../guides/asset-quality.md). The frozen Workbench assessment filter applies the [Wave 5 qualification rule](../../ultrasound/refinement-spec.md#qualification-and-acceptance). Retain unrated and below-target results so the coverage is visible. An inventory entry, a fitted exterior, or a qualified part for a different task carries no qualification for the current acquisition.

- Compare geometry at matched scale and inspect each rubric axis against its witnesses.
- Play motion in the source sweep or Worked visit. Keep the camera steady to see jumps or loss of contact between the probe, patient and imaging field.
- At a named frame, compare simulated B-mode with the credited acquisition. Record missing evidence and differences in case, plane or scale. Link the exact sweep and frame so the reviewer can inspect the pose.

For a renderer change, use the [batch comparison procedure](../../../experiments/ultrasound-sweep/README.md#review-a-renderer-change) to hold the case, pose, field, reference, crop and scale fixed. Report anatomy or acquisition changes with their own evidence.

Keep the identities and decisive images needed to reproduce a finding. Retire superseded trial clips and render batches under the [retention policy](../../WORKFLOW.md#retention).

## Asset display and integration

Use the [asset map](../../ultrasound/asset-map.md) for ownership and holds. [Source leads and standalone limits](https://github.com/qianyizhang/med-assets/blob/fb99a29aa9e197d81aa2512aa365be8f4e6f0fdd/docs/gallery/use-cases/ultrasound-anatomy.md#starting-assets-and-standalone-sweep-limits) describe the initial inventory at `e51891b`. The [current Library](../../../reviews/ultrasound/README.md) verifies exports and figures independently of tour playback.

## Cardiac cycle

The adult study covers 17 views from parasternal, apical, subcostal and suprasternal windows. The default spatial pane shows the probe seated on an orbitable torso. Close-up and chest landmarks reveal the contact and beam, while the heart section shows the sampled tissues. Plane rotation and cardiac phase are independent. Open Doppler and measurements for view-specific exercises, or inspect licensed acquired cines, stills and spectra. Each recorded reference keeps its original plane. [Replay, licensed acquisition and landmark review](../../../experiments/ultrasound-sweep/cardiac/README.md)
