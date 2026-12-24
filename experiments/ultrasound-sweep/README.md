# Ultrasound anatomy tours

This is the frozen playback and historical acquisition workspace. Start new scan work from the [v1.0 candidate](../../docs/ultrasound/README.md). The [review deck](#review-a-renderer-change) remains available for matched comparisons.

Building or changing a sweep or tour starts with the [3D modeling standard](../../docs/gallery/use-cases/ultrasound-anatomy.md#3d-modeling-standard-for-sweeps-and-tours). This README owns the local replay commands and review workflow.

Start [Development on demand](../../sites/workbench/README.md#build-and-serve). Open the [local tour](http://127.0.0.1:8874/index.html) for abdomen, thyroid, carotid, breast and pregnancy. The [bilateral carotid duplex exam](http://127.0.0.1:8874/carotid-survey/) adds gated velocity measurements and a reconstructed volume from recorded transverse sections. The [pregnancy sequence](http://127.0.0.1:8874/index.html?sweep=pregnancy-early) includes eleven sweeps across four gestational windows. The stage links open the early pregnancy, first-trimester anatomy, mid-trimester survey and third-trimester sequences. The probe, patient and imaging field occupy one 3D scene, with simulated and acquired ultrasound images below. The camera orbits the selected organ or the named region of a larger vessel. **Oblique**, **Axial**, **Coronal** and **Sagittal** set the 3D viewing direction. Select a preset again after orbiting to restore its framing. Changing the camera preserves the selected ultrasound frame and torso opacity.

Choose [Tours](http://127.0.0.1:8874/tours/index.html) to play an entire visit, scrub its acquisitions and return from an impression to the measured frame. [Worked cases](http://127.0.0.1:8874/cases/index.html) contains companion plates and acquired examples. [Case packages and verification](cases/README.md)

Scrub the timeline, play the sweep, or jump directly to a named reference tick. **Anatomy overlay** identifies the tissue intersected by that plane, using CT labels, atlas surfaces or the pregnancy model’s tissue boundaries. Each acquired image retains its own subject, scale and orientation. Differences in plane, level and crop are identified on the card or in Sources. **Keyframe assets** groups the current frame into 3D anatomy, simulated scan and acquired ultrasound. Open **Related anatomy** on a supported sweep for additional acquired views and their credits. Returning to the tour preserves the selected frame. Use the inspector for [motion and B-mode review](../../docs/gallery/use-cases/ultrasound-anatomy.md#development-review). [Full tour specification](../../docs/gallery/use-cases/ultrasound-anatomy.md) · [Reference records](research/README.md)

## Teaching and Development

Open **Three landmarks in the liver window** to follow one continuous medial sweep. Compare the current B-mode frame with the pinned opening plane. Select a landmark to check its identity and open long- or short-axis evidence from its dedicated sweep. Play across sections, scrub the whole tour, or select a named section mark. **Open standalone sweep** opens the current source frame. In [Bilateral thyroid orientation](http://127.0.0.1:8874/tours/thyroid-orientation/index.html), each lobe sweep supplies two consecutive sections: slide from the isthmus, then rotate into long axis. [Tours → AAA screening](http://127.0.0.1:8874/tours/aaa/index.html) uses the same tour controls for three cases. Play the negative screen, follow the positive case through diagnostic views, or replay the limited window and repeat attempt in the indeterminate case. In the complete build, all three cases use the normal aortic sweep’s fitted torso, curved probe and sector. The same pose determines the 3D field and the simulated B-mode frame. A source CT supplies surrounding tissue after the native vessels are removed locally. The chapter draws the wall, lumen and calipers from the modeled vessels. Mural thrombus appears in the scan and overlay. A separately selectable 3D thrombus surface remains open. The report links open the exact vascular sweep and frame. All [exam families](cases/README.md) open from Tours. Each case has one timeline from referral through acquisitions to the impression. Use the acquisition picker on longer visits to jump directly to a named view. Each saved finding opens its source frame.

Open the [Ultrasound Workbench](http://127.0.0.1:8874/development/) for Review, Assets and Coverage. Review connects each sweep's saved assessment to the exact geometry it used. Assets and Coverage lead back to the corresponding acquisition.

### Refresh the Development preview

The [Workbench runbook](../../sites/workbench/README.md#build-and-serve) owns the local build, serve and verification commands. The experiment still owns [the sealed assessments](development/asset-reviews/), sweep placement and modeled acquisitions. Keep each assessment bound to its exact task, geometry or recipe, and witnesses. [Review contract](../../docs/gallery/use-cases/ultrasound-anatomy.md#development-review)

## Review a renderer change

1. Freeze the baseline before rebuilding. Use assembled player directories with local references, Python with Pillow and Node 24. Choose named sweeps with repeated `--sweep` arguments, a region with `--region Abdomen`, or omit the filter for all keyframes.
2. Assemble the candidate in a fresh directory. The [batch helper](../../sites/workbench/ultrasound/compare_renders.py) checks the case, pose, field, labeled section, dimensions and acquired reference. It writes a [local review deck](../../packages/review-deck/README.md) to a new directory, leaving both players unchanged.
3. Open the resulting `index.html`. Use S, C and T to focus the simulation, acquired reference and matching anatomical section. Press ←/→ to step through views, hold Space to swap the candidate and baseline, and press ? for shortcuts. Compare contrast, texture and brightness against the same acquired frame. Use N for a private note or 1/2/3 to mark Reviewed, Flagged or Revisit. Export before moving the deck. These marks do not qualify a study.

```sh
python sites/workbench/ultrasound/compare_renders.py snapshot "$BASELINE_STUDY" "$BASELINE_FRAMES" --sweep gallbladder
python sites/workbench/ultrasound/compare_renders.py compare "$BASELINE_FRAMES" "$CANDIDATE_STUDY" \
  --label-before "Previous render" --label-after "Candidate render" --output .artifacts/gallbladder-review
```

Check movement in the sweep player. If a finding needs a clip, [capture](../../sites/workbench/ultrasound/capture_motion.mjs) only the named sweeps with Playwright, Chrome and ffmpeg. Keep local comparisons private and select only permitted, decisive evidence for a [promotion PR](../../docs/adr/0008-promote-ultrasound-guides-by-pr.md).

```sh
node sites/workbench/ultrasound/capture_motion.mjs "$STUDY_URL" .artifacts/motion-review gallbladder
node sites/workbench/tests/playback.mjs "$STUDY_URL"
node experiments/ultrasound-sweep/composed-tour/verify-tour.mjs "$STUDY_URL"
```

## Cardiac echo

The **Heart → Adult echocardiography** study covers 17 views from four transthoracic windows. Inspect the probe on the torso, freeze the beat for calipers or compare Doppler practice with a published acquisition. [Replay and review](cardiac/README.md)

## Replay

Run the [mesh measurement tests](../../tests/scientific/test_ultrasound_mesh_measurement.py) from the repository root in the pinned sweep Python environment. These tests use NumPy, Pillow and SciPy to measure decoded geometry.

```sh
PYTHONPATH="$PWD/src${PYTHONPATH:+:$PYTHONPATH}" python3.12 -m unittest discover -s tests/scientific -p test_ultrasound_mesh_measurement.py
```

Before assembling a checkout with archived Development witnesses, restore those exact members into the [local review cache](../../sites/workbench/README.md#build-and-serve). Assembly reads the cache without fetching media. Metadata verification can run with the archive pins alone.

Install the repository package into the sweep Python environment and hydrate the exports pinned by the track manifests. The [abdominal](abdomen-tracks.json), [screening](aortic-screening-track.json), [thyroid](thyroid-tracks.json) and [carotid](carotid-tracks.json) builders verify the CT voxel grid and registered bytes. The [breast](breast-track.json), [axilla](axilla-track.json), [early pregnancy](early-pregnancy-track.json), [first trimester](pregnancy-tracks.json) and [mid and late pregnancy](gestational-tracks.json) builders verify the modeled subject, scene scale, placement and registered bytes. Each acquisition retains its own pose and image sampler. The gallbladder root scene uses `prepare_scenes.py`. The other tracks use their regional builder. [CT packages and replay](../../records/campaigns/ultrasound-refinement/wave-2b/README.md) · [Modeled packages and replay](../../records/campaigns/ultrasound-refinement/wave-3a/README.md)

The six earlier abdominal survey chapters open a separate s1233 exemplar directly at frame 12. The right-kidney chapter retains the saved pole-to-pole chord for exterior orientation. The chord crosses the medial recess, so the continuous-tissue caliper task remains held. Pancreas r02 covers 3D exterior orientation. Other chapters retain their worked acquisition and open a separate scene under **CT anatomy** or **Modeled reference anatomy** at its reviewed frame. Each companion binds the saved pose, scan, overlay, exact mesh and context. Modeled companions cover exterior orientation and landmark placement. The original worked exercise supplies the teaching measurements and acquisition. [Organ chapter declarations](cases/organs/consumer.json) · [Vascular chapter declarations](cases/vascular/consumer.json) · [Pregnancy chapter declarations](cases/pregnancy/consumer.json) · [Right-kidney chord review](../../records/campaigns/ultrasound-refinement/wave-1b/README.md)

On a Wave 4A chapter, open **Authored teaching anatomy · interactive 3D** to inspect the model at the saved frame. Select visible parts, choose a view, or switch model state where the companion includes paired shapes or placements. The chapter declaration pins every packed mesh and each state’s parts. Assembly binds those inputs and the viewer to the chapter review. The worked scan, measurements and report retain their existing acquisition and subject. [Wave 4A packages and chapter bindings](../../records/campaigns/ultrasound-refinement/wave-4a/README.md)

The [exterior atlas recipe inputs](exterior-atlas.json) pin the exact BodyParts3D skin and skeleton used by gallbladder, abdominal, thyroid, and carotid builds and by the cardiac torso packer. Hydrate both source GLBs before building. The recipes verify the native atlas frame and source bytes, then fit or pack the anatomy for their own scenes. The player loads the resulting packed meshes. The gallbladder uses the [shared abdominal fit](../../models/skin/recipes/s1233-shared-r01/README.md).

The [Gallery reference catalogue](gallery-reference-assets.json) pins ten native package exports for the workbench. Its named nodes generate the same packed meshes in their own source spaces. An optional missing payload or matching Git LFS pointer leaves that donor unavailable in the local workbench. Hydrate the mammary export for the breast and nipple acquisitions, which use the same exact package reference and the recipe’s separate female skin source. Rebuild the two breast sweeps before assembly to refresh their receipts.

Use Python 3.12 with NumPy 2.2.6, SciPy 1.16.1, scikit-image 0.25.2 and Pillow 11.3.0. Retrieve the public TotalSegmentator v2.0.1 cases s1233 (abdomen) and s1127 (thyroid and common carotid), the two original gallbladder images linked in the reference study, and the hydrated LFS inputs for the atlas meshes and the other [acquired comparisons](research/acquired/). For breast, hydrate the [mammary atlas](../../models/breasts_hra/exports/teaching-economy-r01/README.md) and download the [female skin GLB](https://cdn.humanatlas.io/digital-objects/ref-organ/skin-female/v1.3/assets/3d-vh-f-skin.glb). Set `HRA_SKIN` to the downloaded file. The builder verifies the identities of both models. Run from the repository root with a fresh output directory.

```sh
python experiments/ultrasound-sweep/build_study.py "$S1233_CASE" "$LONG_AXIS_PNG" "$SHORT_AXIS_GIF" "$STUDY_OUTPUT"
python experiments/ultrasound-sweep/prepare_scenes.py "$STUDY_OUTPUT" --vendor-dir lessons/one-breath/.local/vendor
python experiments/ultrasound-sweep/build_abdomen.py "$S1233_CASE" "$STUDY_OUTPUT/sweeps"
python experiments/ultrasound-sweep/build_aortic_screening.py "$S1233_CASE" "$STUDY_OUTPUT/sweeps"
python experiments/ultrasound-sweep/aaa_acquisition.py "$S1233_CASE" "$STUDY_OUTPUT" "$STUDY_OUTPUT/aaa-acquisitions"
python experiments/ultrasound-sweep/build_thyroid.py "$S1127_CASE" "$STUDY_OUTPUT/sweeps"
python experiments/ultrasound-sweep/build_carotid.py "$S1127_CASE" "$STUDY_OUTPUT/sweeps"
python experiments/ultrasound-sweep/build_breast.py "$STUDY_OUTPUT/sweeps" --skin "$HRA_SKIN"
python experiments/ultrasound-sweep/build_axilla.py "$STUDY_OUTPUT/sweeps" --skin "$HRA_SKIN"
python experiments/ultrasound-sweep/build_early_pregnancy.py "$STUDY_OUTPUT/sweeps"
python experiments/ultrasound-sweep/build_pregnancy.py "$STUDY_OUTPUT/sweeps"
python experiments/ultrasound-sweep/build_gestational.py "$STUDY_OUTPUT/sweeps"
# Optional: generate the bilateral carotid duplex acquisition here before assembly.
python experiments/ultrasound-sweep/assemble_tours.py "$STUDY_OUTPUT"
python -m http.server 8874 --bind 127.0.0.1 --directory "$STUDY_OUTPUT"
```

The [AAA acquisition recipe](aaa_acquisition.py) needs the same pinned s1233 source as the normal aortic builder. Use a fresh bundle directory. Assembly picks up `$STUDY_OUTPUT/aaa-acquisitions` or accepts another verified copy with `--aaa-acquisitions PATH`. The bundle binds the case recipe, the original full-fit screening torso and spine, per-chapter poses and render files. A stage with the exact original surfaces supplies them directly. With the reduced standalone screening torso, restore the current Discovery screening ZIP so the raw builder and assembler can resolve the exact retained AAA torso. The independent worked pack keeps its original routes and acquisitions. A smaller build that omits it retains modeled B-mode and identifies the unavailable shared-torso view. The complete build keeps B-mode playable if the 3D view cannot load.

For the original nine abdominal sweeps, omit the aortic screening and other regional builders. The two thyroid lobes, the two carotid sides, the two breast routes and each pregnancy builder’s routes are assembled as complete sets. For the combined carotid exam, build the [registered atlas acquisition](carotid-survey/README.md#replay) in the same staging tree before assembly. Both assembly modes include cardiac echo and require its [hydrated LFS inputs](cardiac/README.md#local-replay).

For a compact serving directory, run `python experiments/ultrasound-sweep/assemble_tours.py "$STUDY_OUTPUT" --delivery "$TOUR_OUTPUT"` and serve `$TOUR_OUTPUT`. Choose a fresh destination. The compact build includes one copy of each byte-identical sweep mesh, every distinct torso fit, and the runtime images. Keep the generated receipts and source inputs with the staging tree for replay.

Open [the local study](http://127.0.0.1:8874/index.html) after assembly. The raw assembler stages the maintained [ultrasound player package](../../packages/ultrasound-runtime/). The earlier geometry commands retain their original player witnesses in the intermediate study directory. Scene preparation checks the repository's pinned Three.js runtime and license. Omit `--vendor-dir` to retrieve those bytes if a staged copy is unavailable. WebGL 2 renders the spatial view. The scan timeline and image comparisons also work when it cannot load.

The abdomen builders sample 49 planes per sweep on the s1233 grid (1.5 mm per voxel, RAS axes). The contact is where the central ray meets the patient surface. The 3D sector and image sampler share its contact, direction and depth. The [track data](abdomen-tracks.json) identifies the target, context, section palette, camera focus, depth and named keyframes. The gallbladder retains its original paired render. Each additional sweep has a verification receipt alongside its generated frames. The projections and overlay share the structure palette. Rebuild a sweep after changing its pose or section colors. The catalogue assembler verifies the acquired derivatives against their hashes and checks the input inventory before writing its tour and reference indexes.

The [normal aortic survey](http://127.0.0.1:8874/index.html?sweep=aortic-screening) takes probe contacts from the s1233 CT and samples the same-case aortic and caval masks, iliac arteries and vertebrae. A rib-registered BodyParts3D torso conforms to those probe contacts. Its three transverse stops follow the artery along its local centerline. **AP span** projects the native segmented contour’s anterior–posterior extent onto the scan and its anatomy overlay. Run `python experiments/ultrasound-sweep/verify_aortic_screening.py "$S1233_CASE" "$STUDY_OUTPUT/sweeps/aortic-screening"` to verify physical calibration, contour intersections and probe contact. [Coverage and interpretation](../../docs/gallery/use-cases/ultrasound-anatomy.md#normal-aortic-screening-survey)

The [thyroid builder](build_thyroid.py) samples the [two lobe tracks](thyroid-tracks.json) on the s1127 RAS grid. Its linear probe samples a rectangle with equal horizontal and vertical pixel spacing. The [fitted head and shoulders](display_neck.py) use the BodyParts3D exterior registered to s1127 cervical, thoracic and rib landmarks. The contact patch follows the case skin. A rigid footprint’s center and edges meet the curved skin at different depths. Each receipt records that difference and the anatomy present at the reference stops. [Thyroid acquisitions](research/README.md#thyroid)

The [right](http://127.0.0.1:8874/index.html?sweep=carotid-right) and [left common carotid](http://127.0.0.1:8874/index.html?sweep=carotid-left) sweeps use the s1127 CT for probe placement, artery geometry and grayscale tissue context. Follow the linear probe from a transverse section into a longitudinal view. At a reference stop, **Magnify section** resamples a smaller physical field through the artery and outlines that region in 3D. The right jugular segment is traced from the same CT. Both sweeps use one [shared neck exterior](../../models/skin/recipes/s1127-shared-r01/README.md). The original full-precision atlas still seats the saved acquisitions. The verifier checks the packed display against the same saved lens positions. Run `python experiments/ultrasound-sweep/verify_carotid.py "$S1127_CASE" "$STUDY_OUTPUT/sweeps"` to check the source trace, scan geometry and seated probe footprint. [Carotid sources and comparison limits](research/README.md#common-carotid-artery)

The [breast builder](build_breast.py) produces a four-pass layer survey and an independently steerable nipple and duct route. Each pose stores a two-dimensional height grid for the probe footprint in millimetres. This grid flattens the displayed skin and anatomy against the probe face. Inverting the same map through depth gives the tissue coordinates for the simulated scan and section overlay. The focused route samples a second set at 3 mm of additional probe displacement. Its HRA nipple has a modeled base enclosing the native anterior surface. The [axilla builder](build_axilla.py) uses the female exterior and an authored node, vessels and muscle. Its per-pose imaging depth changes from a shallow nodal portrait to a deeper regional section. Both the rectangular 3D field and raster sampling use that depth. The survey, nipple and axillary routes share the Breast picker group. [Tour controls and coverage](../../docs/gallery/use-cases/ultrasound-anatomy.md#breast-coverage) · [Breast sources](research/README.md#breast)

The pregnancy builders use independent maternal and fetal geometry at about 7, 12, 20 and 32 weeks. The earliest [track](early-pregnancy-track.json) follows the gestational sac, embryo and cardiac region. The [12-week tracks](pregnancy-tracks.json) extend the existing profile and placenta routes. The [mid- and late-trimester tracks](gestational-tracks.json) define the modeled lie, probe orientation, target and purpose of each stop. To reproduce the complete set, run all three pregnancy commands above into a staging tree with fresh pregnancy output directories and hydrate the acquired WebPs in Git LFS.

At a magnifiable stop, the builder samples the physical crop at the full image resolution. Each emitted scan stays registered to the original frame. The [early checks](verify_early_pregnancy.py) and [12-week checks](verify_pregnancy.py) accept `"$STUDY_OUTPUT/sweeps"` and compare exported triangle cuts against the image sampler. The [mid/late builder](build_gestational.py) records target and contact coordinates and crop bounds with each sweep. Run `python experiments/ultrasound-sweep/verify_gestational.py "$STUDY_OUTPUT/sweeps"` to check the delivered mid/late meshes and both image magnifications against the recorded poses. Serve a compact pregnancy build with `python -m http.server 8878 --bind 127.0.0.1 --directory "$TOUR_OUTPUT"`. [Learning objectives and direct routes](../../docs/gallery/use-cases/ultrasound-anatomy.md#pregnancy-coverage)

The abdominal and thyroid simulations use CT-derived tissue interfaces and illustrative brightness. Acoustic properties, pressure and respiration are unmeasured. The fitted [BodyParts3D exterior](../../models/skin/exports/bp3d-envelope-r01/README.md) is an illustrative body around the CT organs. The [gallbladder fit](display_body.py) uses ribs 6–10 and conforms its contact window to the CT surface. For the eight additional abdominal sweeps, the [contact-window fit](fit_abdomen.py) checks the first intersection of each incoming beam with the exterior. The lateral kidney and left posterior splenic windows use a staged arm position to expose the flank. Each sweep records its exterior and contact error. These are illustrative placements, with independent technique review still open. The earlier Blender pose plates remain historical evidence.

Run `python experiments/ultrasound-sweep/verify_assembly.py "$STUDY_OUTPUT"` against a fresh build to check the compact delivery, reference bindings and rejection of stale or corrupt inputs. For a build with all three breast routes, run `python experiments/ultrasound-sweep/verify_breast_contact.py "$STUDY_OUTPUT"` to ray-test the deformed delivery meshes. With the built study served locally, run `node experiments/ultrasound-sweep/verify_playback.mjs` in the Gallery Playwright environment. Set `MODEL_SURVEY_PLAYWRIGHT_MODULE` or `MODEL_SURVEY_BROWSER` to use an installed browser. Verification walks all sweep routes, reference ticks, overlays, camera presets, playback, asset return, responsive layout and unavailable-media states.

### Shared builders and Worked exams

When changing a standalone sweep mesh or a builder that also supplies Worked exams, replay the affected Worked chapters against the pinned baseline.

1. List the affected chapters and their shared inputs from the [Worked catalog and receipt](gallery-worked/README.md). Compare the exact prior mesh alias, SHA-256 and byte count in the assembled candidate. Verify the bytes served at that alias, including when the changed standalone sweep uses a new mesh.
2. Reopen the same case, chapter and saved frame. Compare case context, probe poses, B-mode scans and tissue overlays against the baseline. Match frame, camera, scale and overlay state for visual comparisons. Record exact identities alongside the comparison.
3. In scratch, corrupt a shared mesh and exercise the [ordinary assembly verifier](verify_assembly.py) to confirm rejection. At the served chapter, confirm that unusable 3D leaves the same saved B-mode and overlay playable. Record the expected and observed failure and fallback.

Use the [canonical Worked pack replay](gallery-worked/README.md#rebuild-the-canonical-local-packs) and the [packed Gallery browser checks](../../sites/anatomy-gallery/README.md#packed-ultrasound-checks) to verify the delivered routes.

### Source and authoring dispositions

| Input or demand | Owner and disposition |
| --- | --- |
| s1233 Workshop case | CT, masks, geometry fitted from the body surface, probe poses, B-mode and overlays remain with the acquisition recipes and their receipts. The liver scene uses its existing exact voxel-grid export. Workshop GLBs independently owned by Gallery or Body Systems need their own reader evidence. [Case input identities](../../assemblies/workshop-s1233/inputs.json) |
| s1127 neck and endocrine reference candidates | The thyroid and common-carotid sweeps sample the s1127 CT and masks. The s0189 thyroid and endocrine locator retain their standalone review and replay scope. [Thyroid and carotid replay](#replay) · [Endocrine locator](../../assemblies/endocrine-locator/) |
| Breast and axilla | The mammary package supplies the named breast anatomy. Both routes and the axillary model use the hash-pinned female HRA skin as an external recipe input. Posterior tissue layers, the modeled axillary node, and compression stay with the acquisition recipes. [Breast geometry](breast_anatomy.py) · [Axillary geometry](axilla_anatomy.py) |
| Pregnancy and cardiac | Gestational anatomy and the current echo heart are generated by their owning recipes. The standalone fetal study and earlier cardiac volumes retain their replay and review uses. [Gestational recipe](gestational_anatomy.py) · [Cardiac replay](cardiac/README.md#local-replay) |
| Shared probe geometry | Curved, linear, phased-array and endocavitary props remain with their authored scenes until there is a reusable export with a footprint and coordinate frame. [Shared sweep geometry](geometry.py) |
| Remaining teaching geometry | Hepatic-vein junctions, bile duct and modeled vascular disease, neck nodules and plaque, breast lesions and axillary context, fetal stages, and cardiac valves need their own geometry and teaching evidence where the learner task requires it. |
