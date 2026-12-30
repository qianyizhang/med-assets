# Seven geometry experiments

**These are the seven original geometry protocols.** See [results by relationship](results.md#model-decisions) for the outcomes. The [phase plan](../ultrasound-guides-repair-campaign.md) sets the order and scope. The [frozen ledger](../ultrasound-relationship-baseline.json) owns the issued measurements and the [repair list](../ultrasound-relationship-repairs.md#repair-order) explains them.

First reproduce the installed display **and** material field at the saved registration. Pin the owner revision, transform, display hash, acoustic input and paint order. A display-only edit can remove an intersection while leaving the original signal in the scan. Check both representations, then test recognition on the unchanged pose. Only after that comparison may a separately recorded plane change be tried. Every option below is a hypothesis for a private copy.

## G1 · First-trimester arm and free cord

**Question.** Can we keep the bend of the right elbow and remove the route that takes a reader from upper arm to cord? The crossing occupies 35.773619 mm³ and 25 cells. The apparent tip on the previous oblique trial was cord on five cuts. The rival explanation is that the plane still misses the elbow after separation.

**Input.** Use the [authored cord](../../../models/pregnancy_first_ultrasound/recipes/shared-context-r02/README.md) and [worked arm and fetal exterior](../../../models/pregnancy_first_normal_worked/README.md). Verify the 1.5 mm source scale and existing fetal fit. The fitted shoulder-to-tip control polyline has successive spans of 10.652, 11.561 and 5.245 mm after applying the existing 60/63 superior scale. Retain that model geometry separately from any clinical measurement. Use the modeled root at (0, 10, 2) mm. The larger contact at the arm is the wrong anchor.

**A/B.** A uses the selected surfaces. B adjusts only the free cord segment nearest the arm. Taper the displacement back to zero before either insertion. C changes only the supported elbow or forearm pose and the corresponding fetal outline. Both the arm and exterior use the [same authored limb coordinates](../../../experiments/ultrasound-sweep/pregnancy_anatomy.py). Move them consistently to avoid leaving a second limb in the body surface. D combines B and C at the same settings. Freeze the shoulder, segment lengths, wrist identity, cord caliber, genuine endpoints and placental disc. Record the displacement interval, peak displacement, curvature and diameter profile. Reject a new kink, self-intersection, double outline, shortened limb or shortcut through the abdomen. Hold C and D if the pose lacks support.

**Decision.** Claim `arm-cord@base` and `first-insertion@base` separately. Require zero source penetration, zero sampled contact with the arm and no extra fetal insertion. Retain the original abdominal and placental sites (10 and 45 centers). One cleared measurement cannot erase the other. Do not move the wrist or shrink the cord to win the test.

**Challenge.** Repeat 11 normal presets / 275 positions. Check the dedicated cord, placenta, abdomen, bladder, neck and spine views. Keep the wider-pocket variant separate. Preserve the earlier oblique false tip as a negative control. [#04](teaching.md#04--right-arm) still requires an independent joint trace even if both claims pass.

## G2 · Carotid fork and jugular

**Question.** Does the jugular course create a false daughter, or are the daughter contours themselves unreliable? The same external, internal and common artery conflicts occupy 986, 401 and 11 cells in each of the normal and plaque configurations. The common artery conflict falls outside the saved sweeps.

**Input.** Register the [right jugular](../../../models/duplex_neck_jugular_volume/README.md), [common artery](../../../models/carotid_duplex_z_anatomy/README.md), [fork](../../../models/carotid_fork_z_anatomy/README.md) and [plaque](../../../models/carotid_plaque_z_anatomy/README.md) together in the donor's millimetre frame. The original field builder removes some isolated diagonal common artery–jugular contacts while preserving the direct ones. Compare the independent pre-paint masks as well as the final labels. Do not change that sampling rule to pass the source check. The jugular end caps are analytical closures. Do not treat them as evidence of a continuation.

**A/B.** A is the issued fork and vein. B changes only the local venous course near the external branch, keeping the end rings, lumen profile, artery origins, plaque, skin and probe fixed. Inspect the entire vein. If the upper or lower contacts persist, explicitly stage their own local comparisons. In the first comparison C changes daughter courses alone beyond the protected origin and D combines them with the venous adjustment. Apply each layout consistently to both cases. Preserve one common donor and retain the entire plaque footprint in its host. Compare all four arms at the same section levels. The old fork-only result, which increased the external artery–vein overlap from 2.36 to 15.82 mm² on one section, is a rejection control.

**Decision.** Use `eca-jugular`, `ica-jugular` and `cca-jugular` each at `@base` and `@carotid-plaque`. Each claim requires zero excess in source and sampled geometry. Keep `origin-ica`, `origin-eca`, `shared-bulb`, the two real daughter courses and the plaque's host. Preserve the 143 and 111 common-to-daughter face contacts as site references. A branch may pass while another stays open. Review any change in the position or extent of a legitimate seam.

**Challenge.** All six presets / 150 positions. Follow each vessel upstream, through the bulb and downstream. Verify that a second lumen upstream has not been mistaken for a daughter. Protect both plaque views and the original 362 plaque centers. [#17](teaching.md#17--carotid-fork) is a separate reading. A change to the internal artery also reopens G7's comparison.

## G3 · Aneurysm channel and vena cava

**Question.** Can the modeled sac and the caval course coexist without a shared blood channel? Only the transverse sac sweep samples the current 685.775201 mm³ / 137-cell intersection, at 12 of 25 positions. The alternative explanation is that the authored sac envelope itself leaves insufficient space.

**Input.** Verify the [s1233 abdominal cava](../../../models/ivc_s1233/README.md) and the [three-part aneurysm](../../../models/aaa_thrombus_s1233/README.md) at the existing 1.5 mm conversion. The vena cava mesh is identical across six abdominal configurations. The sac, patent channel and mural thrombus form one modeled lesion. The largest outer-wall chord within the 48 authored transverse rings measures 47.405547 mm at ring 23 (one-based). Use the same 40-point outer rings to compare the registered teaching model. The separate Worked calipers have a different scope. Keep the existing channel-specific scatter adjustment and the donor CT background fixed.

**A/B.** A uses the issued positive variant. B varies only the case-specific cava course with fixed ends. C adjusts the sac course alone, rebuilding wall, channel and mural thrombus together at the original size. D combines the caval and sac adjustments. Preserve both necks, the normal reference and iliac segment in every condition. Check the outer wall, adjacent pancreas and caval caliber. An isolated lumen carve can break the shared wall or thrombus interfaces.

**Size branch.** The s1233 source provides a normal trunk. The lesion is authored. A different size requires independent support specific to this modeled lesion, with the convention, plane, target range, applicability and uncertainty recorded before tuning. Use the same outer-wall measurement on the issued and proposed surfaces. Compare size alone at fixed course, then test interaction with the supported caval course. Never use the collision count to choose the diameter. If the evidence does not support a change, keep the original dimension or hold that branch.

**Decision.** `sac-vein@aneurysm` requires zero shared source volume, components and centers. Reject a collapsed caval segment or swapped material. Review the outer wall and thrombus boundaries even if the channel passes. Require an open residual channel and recognizable thrombus throughout the sac, without a break at either neck. Report the original and proposed dimensions, section and orientation together.

**Challenge.** A case-only derivative requires the three positive presets / 75 positions, plus evidence the other abdominal cases stayed identical. A change to the common vena cava expands the affected set to 29 presets / 725 positions and 30 guide stops. Recheck [#15](teaching.md#15--long-iliac) against a transverse view from the positive case. [#14](teaching.md#14--short-iliac) uses a different case.

## G4 · Cardiac great vessels

**Question.** Which conflicts follow the shared vessel lofts, and which remain problems of chamber partition or valve visibility? The [five penetrating pairs](../ultrasound-relationship-repairs.md#cardiac-session) recur in three configurations. The 3,784-center left atrium–outflow finding has a different review rule.

**Input.** Reserve a dedicated session. Reproduce the [moving chamber and vessel ports](../../../models/cardiac_echo_chambers/README.md) and [valve inserts](../../../models/cardiac_echo_valves/README.md) at normal phases 0.20, 0.35 and 0.50 and stenosis phases 0.20 and 0.35. The same ascending aorta occurs in all five mounted configurations. Keep the measured lumen scatter and leaflet treatment fixed. The two stenosis configurations omit the opposing pulmonary parts. They still exercise the aortic input.

**A/B.** Freeze annular rings, root planes, branch order, wall and lumen correspondence, chamber identities, valves, acquisition clock and frame. Compare the issued course with one pulmonary course adjustment that carries its own wall and right branch. If an aortic or venous correction is independently supported, test it alone before combining. Recompute the full matrix after every attempt. Never tune individual snapshots or adjust the shared blood appearance to hide a crossing.

**Decision.** For `@base`, `@normal-0-2` and `@normal-0-5`, test `aorta-pulmonary-artery`, `aorta-right-pulmonary-artery`, `aortic-arch-pulmonary-artery`, `aortic-arch-right-pulmonary-artery` and `svc-right-pulmonary-artery` independently. All require zero overlap, including the 0.005488 mm³ arch contact with no shared centers. Protect the other nine clean adult comparisons, contiguous arterial segments, both venous returns, wall envelopes, motion and valve roots. Review uncertain chamber, valve and hinge boundaries separately. Leave the fetal ductal junction outside the adult rule.

**Challenge.** Cover 15 normal presets / 375 positions and both stenosis controls / 50 positions for the full session. Recheck all 18 cardiac guide stops, the registered 49-frame heart sequence and relevant owner motion and section checks. Use [#16](teaching.md#16--right-ventricular-inflow) as an independent chamber-identification task. A successful outflow repair cannot certify that task.

## G5 · First-trimester stomach and bladder

**Question.** Do the modeled positions create the 7.518607 mm³ / five-cell overlap, or is the apparent merger only a labeling effect? Seven presets reach the crossing at 75 positions. The [first-trimester field builder](../../../experiments/ultrasound-sweep/volumetric/gestation.py) gives both structures fluid code 11.

**Input.** Check [both source landmarks](../../../models/pregnancy_first_normal_worked/README.md), their original dimensions and the fitted trunk together. Establish the supported location of each structure from the existing subject and registration. Record the two centers, principal extents, organ volumes, nearest approach and containment in the fetal body. The original stomach occupies 121.392921 mm³ / 88 centers and the bladder 61.242559 mm³ / 43 centers. Hold if no reference distinguishes which position is wrong.

**A/B.** Keep the original body and free cord unchanged. B moves only the less well aligned organ toward its supported location, preserving shape and volume. Test the other position separately only if the references support both alternatives. Measure the original and proposed sections with identical tissue assignment. Never convert overlapping centers to background to create an apparent separator.

**Decision.** `stomach-bladder@base` requires zero shared interior, components and centers. Require two preserved structures in the correct locations, with no replacement conflict or false fluid bridge in the sampled field. Reopen the field question separately if a real geometric gap fails to survive sampling.

**Challenge.** Repeat the 11 normal presets / 275 positions. Protect the original abdominal and bladder sweeps, cord sites and all G1 results. Verify the distinct wider-pocket variant. Repeat #01, #03 and #04 on the combined first-trimester study.

## G6 · Normal mid-pregnancy cord

**Question.** Does the extra 0.008247 mm³ component come from the original surface or the [regional pose adjustment](../../../experiments/ultrasound-sweep/volumetric/stage_sources.py)? It occupies zero native centers. The primary fetal attachment has 71 centers and the placental attachment has 174. The [abnormal membrane case](teaching.md#08--sac-attachment) uses a different cord.

**Input.** Replay the [worked cord](../../../models/pregnancy_mid_wall_worked/README.md) at 1.5 mm per unit with the current regional fit and registered fetal body. Compare the same source section before and after the pose transform. Corroborate the residual with a local independent raster at a second origin and direction. Record the distal free turns and both ends of the [pelvic vessels](../../../models/pregnancy_mid_ultrasound/registered-fits.md#pelvis-and-thigh).

**A/B.** A uses the fitted control. If the regional fit creates the contact, test one local reduction of that displacement, tapering to the original fit outside the affected span. If the contact predates the fit, test only a source-supported free-course adjustment. Do not replace the cord with the coarser display mesh. Do not change the normal and abnormal cases together.

**Decision.** `mid-insertion@base` and `mid-insertion@filling` each require exactly one source attachment at the original fetal site, no residual and one placental attachment. Guard the sampled sites, arterial terminals and venous join. A lost component caused by resolution changes earns no credit. Any new contact with spine or limb requires review before acceptance.

**Challenge.** Include the 27 normal presets and pulmonary-fork plane in each state, 716 + 716 positions. Check the 32 normal guide stops, insertion, placental insertion, bladder, limb and spine sweeps. Protect thigh, chest and pelvic details and the distinct altered-cord case. Repeat affected #05–07 and #09–11 trials against the combined study.

## G7 · Plaque containment

**Question.** Are the 60 tiny pieces outside the right internal carotid a surface construction discrepancy or a meaningful defect? The total is about 0.000124 mm³. The 362 sampled plaque centers are all inside. This is an open review.

**Input.** Compare the [plaque and residual channel](../../../models/carotid_plaque_z_anatomy/README.md) against the exact registered carotid exterior. The volume represents the full native channel and partitions it with the plaque patch. Verify both the patch and its host in the mounted case. Preserve the anterior wall, unaffected reference segment, posterior location, narrowing and terminal caps. Recheck the result on the winning G2 geometry if it differs.

**A/B.** A records the source difference, largest slivers and sampled footprint. First verify the units, triangulation and common surface in local cross-section. B, if warranted, rebuilds the common surface consistently, preserving the shared channel-facing interface. Compare the unrounded escaped volume, individual pieces, footprint and residual channel. Deleting or shrinking plaque to remove the discrepancy fails the control.

**Decision.** `plaque@carotid-plaque` closes only at zero escape or by an explicit, evidence-backed `plaque-surface` exception for this case and candidate. Keep all 362 original centers in their host. Any sampled escape, increased escaped volume or extra piece blocks. Preserve the measured residual in any exception record. No similar exception follows for another part.

**Challenge.** Both plaque presets and four normal carotid presets / 150 positions. Recheck all six artery–jugular claims, both daughter origins, the shared bulb and #17. Review the residual channel and deposit in transverse and longitudinal source sections even where the guided preset omits one orientation.
