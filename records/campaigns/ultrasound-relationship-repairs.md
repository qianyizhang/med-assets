# Guides relationship repairs

Historical source checkpoint `2a541679` predates the PR rewrite. It identifies a local run against the issued study `e3269372`. Use the linked replay instructions and pinned inputs for new comparisons.

**This is the historical v1.0 seven-group baseline.** Use the [v1.0.1 control](ultrasound-relationship-v1.0.1.json) for new comparisons. See the [promotion record](../../docs/ultrasound/release-v1.0.1.md) for the two remaining groups. The [two-wave comparisons](ultrasound-guides-repair-campaign/results.md#model-decisions) and [calibration retests](ultrasound-guides-calibration/results.md#registered-assemblies) are private. They do not reset the issued measurements, failures or protected controls.

[Experiment protocols](ultrasound-guides-repair-campaign.md) · [Reproduce the checks](../../experiments/ultrasound-sweep/volumetric/README.md#compare-a-private-repair) · [Frozen cases and measurements](ultrasound-relationship-baseline.json) · [Nine-region evidence](ultrasound-occupancy.md) · [Trial scaffold](../../docs/ultrasound/experiment-template.md)

The [37 relationship rules](../../src/med_assets/ultrasound/validation/relationships.py) yield 67 checks in the cases where both parts are mounted. **28 need work and 39 protect a clear baseline.** A case means one coexisting set of parts, volume, patch and valve state. A repeated finding in a second case gets its own result. One bad crossing can trigger two tests. Never add their volumes or count them as two repairs.

## Repair order

Volumes are source intersections in mm³. Cells count shared centers on the registered grid. For containment both numbers measure the portion **outside** the host. For an attachment they exclude the intended site. Exposure estimates identify cuts to inspect. They cannot tell us which structure a reader sees.

| Order and open checks | Measured baseline | First comparison and acceptance | Retest and protected controls |
| --- | --- | --- | --- |
| **1 · #04 Right arm and cord** · 2 | `arm-cord@base` shares 35.773619 mm³ and 25 cells. The same crossing produces an extra fetal contact of 35.196801 mm³ and 25 cells in `first-insertion@base`. Only Limb samples the crossing, at 19/25 positions. A reader followed cord to the apparent hand on five cuts. | Compare the free cord, a supported fixed-length limb pose with matching body outline, and both together. Protect both true cord sites. Require zero arm intrusion and exactly one contact at each original endpoint. Then find the joint and trace both segments on adjacent cuts. Verify that the apparent distal tip belongs to the arm. | All 11 normal first-trimester presets, 275 positions. Preserve the 10 abdominal and 45 placental centers as site references. Check #01, #03, the dedicated cord, abdomen, placenta and bladder views. Keep the separate #02 variant isolated. |
| **2 · #17 Carotid fork** · 6 | In both `base` and `carotid-plaque` the jugular shares 225.676420 mm³ / 986 cells with the external carotid, 91.445401 / 401 with the internal and 2.951330 / 11 with the common. The three contacts appear at 97, 2 and 0 of 150 sampled positions respectively. | Compare vein and daughter-branch adjustments alone and together. Keep one arrangement for both cases. Test the external crossing first. Require zero shared source volume, cells and components for each claimed pair and case. No extra daughter join. Follow one common channel into two daughters and track the vein separately. | Four normal and two plaque presets, 150 positions. Protect the original bulb, common-to-internal and common-to-external face contacts (143 and 111 centers), plaque containment and branch identity before and after the split. Keep the off-sweep 11 cells in scope. |
| **3 · Aneurysm channel and vena cava** · 1 | `sac-vein@aneurysm` shares 685.775201 mm³ / 137 cells. The transverse sac sweep reaches them on 12/25 positions. Neither long-axis sweep samples this crossing. | Compare caval and coherent sac adjustments alone and together. Keep both necks and lesion layers. A size change requires independent support for the proposed dimensions. Require zero intersection and independently distinguish both channels through all affected cuts. | A case-only derivative affects three positive presets / 75 positions. Check transverse sac, long sac and long right iliac (#15). The shared caval mesh serves all six abdominal configurations. Changing it expands the check to 29 presets / 725 positions including #14. |
| **4 · Great vessels** · 15 | Five conflicts recur in each of three normal configurations. The [breakdown](#cardiac-session) includes a source-only crossing. | Reconcile outflow and venous courses together. Require zero across all claimed channels, preserving continuous intended branches, chamber boundaries, phase behavior and controls. | All 15 normal presets / 375 positions including #16. The ascending aorta also serves both stenosis presets. Include them for any shared change, giving 17 presets / 425 positions. Reserve the full dependent phase replay. |
| **Separate · First-trimester stomach and bladder** · 1 | `stomach-bladder@base` shares 7.518607 mm³ / 5 cells, sampled at 75/275 positions across seven presets. | Compare placement using the original reference sections. Require zero shared volume and cells while retaining two distinct, traceable structures in their intended locations. | All 11 normal presets. Protect abdominal landmarks, bladder, cord and #04. Do not bundle this change into the first arm trial. |
| **Separate · Mid-pregnancy cord** · 2 | `mid-insertion@base` and `mid-insertion@filling` have a second 0.008247 mm³ source component, with zero sampled centers. The primary contact is 178.040669 mm³ / 71 cells. | Inspect the small second contact at high resolution. Require one source attachment at the original fetal site and one at the placenta, with no remote residual in either configuration. | 27 normal presets plus the pulmonary fork plane, 716 positions per valve configuration. Preserve the primary contact and 174 placental centers. #08 uses a different model. |
| **Separate · Plaque containment review** · 1 | `plaque@carotid-plaque` has 60 source slivers outside the internal carotid, about 0.000124 mm³ total. All 362 sampled plaque cells are inside. | Check the surface locally. Close only at zero escape or with a documented, case-specific `plaque-surface` review. Keep all 362 original centers inside the host. Any new sampled escape, increased escaped volume or additional piece blocks. No general tolerance. | All six carotid presets. Keep the plaque's extent and host identifiable. Inspect a changed footprint even if all remaining cells are inside. |

### Cardiac session

Each row applies independently to `base`, `normal-0-2` and `normal-0-5`. Their measured volumes and counts match. Their sampled exposure differs. The stenosis cases do not mount both roles in these checks. The [private heart comparison](ultrasound-heart-rebuild/results.md) cleared these lumen pairs but failed the combined checks. Keep the issued measurements below. The exposure counts use default sweeps. [Selectable phases](ultrasound-heart-rebuild/protocol.md#affected-views) extend candidate coverage.

| Channel pair | Shared mm³ | Shared cells | Positions in base / 0.2 / 0.5 |
| --- | ---: | ---: | --- |
| Ascending aorta and main pulmonary artery | 7,113.307416 | 3,863 | 132 / 0 / 0 |
| Ascending aorta and right pulmonary artery | 97.849133 | 52 | 69 / 0 / 0 |
| Aortic arch and main pulmonary artery | 741.937462 | 412 | 74 / 0 / 0 |
| Aortic arch and right pulmonary artery | 0.005488 | 0 | 0 / 0 / 0 |
| Superior vena cava and right pulmonary artery | 2,259.174615 | 1,237 | 67 / 16 / 20 |
| Superior vena cava and main pulmonary artery, inferior vena cava and either pulmonary artery | 0 each | 0 each | 0 / 0 / 0 each |

The [20-week assembly](../../models/pregnancy_mid_ultrasound/cardiac-parts.md) names the ascending course and arch together. Both its aortic outflow and superior vena cava remain separate from its pulmonary outflow and both branches in ejection and filling. Keep those 12 clean checks. The separately modeled ductal junction and valve seams require their own review.

## Which relationships count

- **Enforce** 45 separation checks, eight single-site cord checks, six carotid origin or shared-bulb checks and eight containment checks. Keep the original host and location. In the first trimester the authored abdominal root at (0, 10, 2) mm identifies the true contact. Choosing the largest blob would protect the arm crossing by mistake. A pure shared face can carry a valid origin. Preserve the single bulb, including its original shared section, without merging the daughters farther up.
- **Protect intentional overlap** within its frozen case and extent. Plaque, thyroid nodule, node cores, stones and embryo have named hosts. A [wall envelope and its own lumen](../../models/cardiac_echo_chambers/README.md), contiguous segments of the same modeled channel, authored host layers and the cyst patch within fat have bounded uses. Changes to those uses require review. These permissions never extend to the adjacent vein, ducts or another case.
- **Require inspection** of uncertain boundaries, thin parts, seams, contact shifts and newly exposed views. Confirm against source sections, the active material field, matched grayscale and adjacent cuts. A verified lost required feature or wrong identity blocks the candidate. An isolated count cannot establish either.
- **Keep the rest pending.** The 1,121 measured intersections occur in 1,684 case uses. There are 46 uses with enforced roles, 118 bounded uses, 641 routed to review and 879 pending classification. The 21 enforced checks without any raw intersection are clean separation controls. Search the generated `contacts.csv` by region, case, role or view. New or changed unclassified contacts require review. No volume or percentage cutoff approves them.

## Sampling and boundary review

These are investigation baselines. Do not add them to the seven repair counts without evidence. The [116-preset screen](ultrasound-validation.md#study-wide-review-of-116-presets) prioritizes lesson checks separately. Its retrospective reporting thresholds do not waive any relationship.

| Region | Review next | What would decide it |
| --- | --- | --- |
| First trimester | #01 and #02 skin split into nine and six sampled groups. #03 retains 11 spinal pieces by count. | Trace the intended boundaries separately on adjacent cuts. Preserve the normal and abnormal distinction. |
| Carotid | A face connection can persist with no shared center. The apparent second daughter was already visible upstream. | Compare upstream, bulb and downstream sections by identity. Check #17 before giving teaching credit. |
| Abdomen | The normal aorta and orientation-only iliac segment have a 3.31 mm gap. #12 lost the intended identity even after beam clearance. | Check the authored frame and task. Separate a one-vessel trace (#14) from a complete fork claim. |
| Heart | Left atrium and left ventricular outflow share 6,944.149056 mm³ / 3,784 centers at baseline. Three mitral hinge meshes sample to zero. | Inspect chamber partitions, valve inserts and opening phases on the active fields. Keep the chamber overlap under review. |
| Mid pregnancy | #08 altered cord and membrane share 7.551111 mm³ with no common grid center. The membrane splits into ten sampled groups. The normal cavum and falx share 15 centers. | For #08, compare the existing fine-field candidate on both planes. All 25 center cuts cross the source junction. The prior transverse packet repeated one physical plane. Require distinct neighbors and check the cavum boundary separately. |
| Late pregnancy | Cavum and falx share 205.031254 mm³ / 55 centers. The head sweep reaches the overlap at 16 positions. | Check the intended partition and material assignment in the head sweep. Preserve the two cord endpoints. |
| Breast | Ducts and cyst share 47 centers. The patch assigns 45 to cyst. | Establish replacement versus displacement in both cyst views. A patch in fat grants no duct exception. |
| Thyroid | Right lobe and jugular share 17 centers. Right lobe and carotid share seven. | Verify border and vessel identity in lobe, node and nodule views. #18's faint node rim is a separate reading problem. |
| Early pregnancy | Sac and rim share 4.604181 mm³ / two centers. The amnion has three sampled groups. | Inspect both contours on neighboring cuts before changing either surface. Preserve embryo containment. |

`sampling.csv` covers 286 distinct non-skin meshes. Of 283 closed sources, three vanish on the base grid, 58 have more sampled groups, eight have fewer, 29 agree by count only with diagonal neighbors and 185 agree under both definitions. The areola, chest bones and cartilage are unavailable as closed solids. A matching count cannot prove identity. A changed count can reflect sampling, clipping or a genuine split. Use the source geometry and the actual detail field to decide.

## Original teaching issues

The [two-wave outcomes](ultrasound-guides-repair-campaign/results.md#teaching-decisions) supersede the [first trials](ultrasound-guides-v1-1.md#closeout) and the starting routes below. The [18-case review](ultrasound-validation.md#what-counted) owns the diagnostic measurements, and the [issue register](https://github.com/qianyizhang/med-assets/blob/0e3eb8fe6d728a3f43ac3ebba36c898b0ac8ea95/sites/workbench/guides/known-issues.json) owns each original retest, keyed by preset. Use the trial numbers below, independent of file order.

| Issue | Starting route | Original evidence needed |
| --- | --- | --- |
| 01 · Neck membranes | Hold | Independently trace skin and amnion across neighboring cuts. |
| 02 · Wider pocket | Candidate | Repeat both margins through the paired sweep with variant detail isolated. |
| 03 · Early spine | Hold | Identify individual echoes apart from skin, including the central group. |
| 04 · Right arm | Rejected trial, repair 1 | Identify the joint and trace both segments without switching to cord. |
| 05 · Posterior fossa | Hold | Preserve the internal cerebellar margin after recovering the skull rim. |
| 06 · Upper lip | Baseline review | Reconcile the original reading before crediting a new view. |
| 07 · Profile | Candidate | Keep forehead through chin on the same cut throughout the sweep. |
| 08 · Sac attachment | Sampling candidate | Trace the rim to insertion in both planes. Preserve the source junction. |
| 09 · Axial spine | Candidate | Retain three registered echoes across cuts with the frequency and beam controls. |
| 10 · Forearm | Hold | Show two continuous shafts on grayscale, including the difficult incidence. |
| 11 · Hand | Candidate | Confirm fingers on the issued field with matched reserve offsets and no extra hand layer. |
| 12 · Pancreatic tail | Hold | Verify source registration and grayscale identity beside the spleen. |
| 13 · Renal branches | Hold | Follow a branch into the main space through adjacent cuts. |
| 14 · Short iliac | Baseline review | Resolve single-vessel tracking separately from the fork wording. |
| 15 · Long iliac | Candidate, control for repair 3 | Keep the same-case transverse cross-check and full aperture. |
| 16 · RV inflow | Hold, control for repair 4 | Identify the valve and chambers independently across phases. |
| 17 · Carotid fork | Rejected trial, repair 2 | Follow both daughters from the common channel and exclude the vein. |
| 18 · Thyroid node | Hold | Identify the node rim on adjacent cuts before the map. |

## Recording progress

Predeclare the relationship and case, intended views and protected set. Record the trial digest, before/trial/return measurements, independent review and remaining siblings. For example, verified `eca-jugular@base` can earn credit while `ica-jugular@base` and the plaque case remain open. A sibling regression blocks the trial. The parent closes only after every affected case meets its own target. The [v1.1 promotion requirements](../../docs/ultrasound/README.md#known-issues-and-the-v11-target) remain separate. No teaching credit follows from a geometry decision.

The [frozen ledger](ultrasound-relationship-baseline.json) pins the study, catalog, filling input, audit, classifications, sites and per-case measurements at base revision `2a541679` with the accompanying implementation. Preserve this reference during trials. Re-baselining requires a separate reviewed decision. Keep generated records private and reproduce them from the [audit](ultrasound-occupancy.md#replay-record) and comparison command. No learner-facing package or selection changed.

### Verification and limits

The unchanged replay reproduced the [registered audit](ultrasound-occupancy.md#replay-record) byte for byte. Forcing every case through the private comparison with in-memory preset labels exercised 2,941 standard and 716 filling positions. It reported no spurious changes. Each of seven unchanged repair claims held with its expected dependent set. A partial study and a substituted audit also held. The control decision is 268,061 bytes with SHA-256 `5ed096ac1cc4e5680704846e4435b12b6d935a567e08704d8b1e06191cf6df03`.

The [offline tests](../../tests/test_relationship_gate.py) and [scientific fixtures](../../experiments/ultrasound-sweep/volumetric/test_relationship_sites.py) check regression, missing evidence, partial credit, site loss, grid changes and the plaque exception. They use synthetic geometry and evidence to exercise successful and rejected repairs. The study run supplied no new repair, grayscale reading, assessment or clinical validation. Review the private, reproducible comparison bundle for retirement by 27 January 2027. Keep the original study and earlier review evidence under their own retention decisions.
