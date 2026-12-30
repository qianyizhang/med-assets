# Evidence for rebuilding the adult heart

**The #16 plane misses part of the valve. The heart also contains connections that the lesson does not intend.** A different angle can address the first problem. The second reaches the source geometry, the material grid and the way the moving parts meet.

[Campaign](../ultrasound-heart-rebuild.md) · [How to replay](protocol.md) · [What to test](trials.md)

## What the reader sees

The issued [right inflow task](https://github.com/qianyizhang/med-assets/blob/0e3eb8fe6d728a3f43ac3ebba36c898b0ac8ea95/sites/workbench/guides/known-issues.json) opens at `#heart/1/1`, `echo-normal--rv-inflow-section`, position 37 on the zero-based guide slider, local cut 13 of 25, normal phase 0.35. The original source record refers to frame 27. These indices are different. Keep the [clear-path replacement](../../../docs/ultrasound/README.md#decision-register) separate from the older obstructed acquisition. Its 85/85 ventricular and 16/16 valve rays established access only.

Two independent masked simulator readers placed the presumed ventricle at 58% across and 59% down the issued image. The registered center sample there belongs exclusively to the right atrium. The nearest unambiguous right ventricular sample is 22.12 mm away in the image, and the nearest registered tricuspid tissue is 23.85 mm away. The superior vena cava (SVC) and right pulmonary artery (RPA) conflict is 32.65 mm away. It is in the field on all 25 cuts, displaced from the mark.

| Existing view at cut 13, phase 0.35 | Distance to mean hinge-ring center | Chord between plane crossings of that ring | Section area of sheet A / B | Hinge / A / B displayed samples |
| --- | ---: | ---: | ---: | ---: |
| Issued | 14.93 mm | 15.66 mm | 3.10 / 0 mm² | 9 / 13 / 0 |
| Earlier oblique | 1.48 mm | 44.47 mm | 2.68 / 6.87 mm² | 0 / 6 / 42 |
| Later inlet approach | 5.82 mm | 33.43 mm | 3.58 / 4.00 mm² | 16 / 36 / 75 |

The ring center is the mean of the fitted hinge cross-section centers. The chord measures access to the ring, not a clinical diameter. Section areas use the seated center plane clipped to the sector and displayed window. Sample counts use registered central material and independent part masks at 500 × 350. They can share a cell. The two tighter approaches also changed the field of view. Their pixel counts alone cannot rank angles.

- **Missing section.** The issued center plane missed sheet B on all 75 cut–phase combinations. It cut the hinge and A on all 75. Some central tissue samples disappeared on the grid. At 0.35 only 9/25 cuts hit a painted hinge, 17/25 hit A and 18/25 hit any tricuspid tissue. Zoom cannot bring an absent sheet into the section. These are two authored [teaching sheets](../../../models/cardiac_echo_valves/README.md).
- **Missing identity.** An earlier inferior approach elicited 36/36 correctly placed marks, including three on papillary muscle. Preserve it as a limited positive control. Another tracking challenge from the long axis elicited mitral responses on 36/36 right-sided tasks. In the later inlet trial, readers found the atrium 18/18 times, but 14/18 ventricular marks also belonged to right ventricular outflow. Neither established the side. Shared membership within the same ventricle is ambiguous evidence for the inlet.
- **Matched negative intervention.** Replaying the prior rejected `thoraxFit` comparison on the original planes, phase by phase, changed 115,869 of 13,125,000 grayscale pixels. It changed 16,805 of 43,002 pixels at the original SVC–RPA overlap, **0/2,122** on registered tricuspid tissue, **0/308,436** on exclusive right atrium and **0/273,583** on exclusive right ventricle. Ten images had no registered tricuspid sample. At cut 13 the nearest overlapping vessel sample was 54.24 mm from a tricuspid sample at 0.35. The distant anatomy could still affect contextual judgment. No new reader comparison has been performed.

## What the source connects

Use three independent measurements. Intersect the fitted closed blood spaces in mm³. Rasterize each separately at the registered cell centers. Then test for a path through the **final painted blood** between deep, uniquely assigned cells in the two spaces, excluding every third lumen and background. Face contact is the main test. Edge and corner contact alone flags review. A missing seed remains indeterminate. A negative path between two seeds cannot prove a complete partition.

| Existing state | Left/right atrial intersection | Shared centers | Of those, painted blood | Face path between atria | Face path between ventricles |
| --- | ---: | ---: | ---: | --- | --- |
| Normal 0.20 | 2.598108 mm³ | 0 | 0 | Yes | No, diagonal only |
| Normal 0.35 | 193.843857 mm³ | 96 | 65 | Yes | No |
| Normal 0.50 | 92.648405 mm³ | 48 | 28 | Yes | No |
| Stenosis 0.20 | 2.598108 mm³ | 0 | 0 | Yes | Yes |
| Stenosis 0.35 | 193.843857 mm³ | 96 | 71 | Yes | No, diagonal only |

The atrial masks touch at 13 faces on the restricted path component at normal 0.20 even with zero shared centers. At stenosis 0.20, the ventricular solids and masks have zero shared volume and centers. Two face adjacencies nevertheless connect the painted chambers. At grid indices (z, y, x) `(89,89,106)`, `(88,89,106)` and `(89,89,105)` the normal left outflow wall is present and all three samples are material 3. The variant has the same ventricular meshes, lacks that wall at those sites and paints blood 12. Test the independent wall and sampling hypotheses before reshaping either ventricle.

| Additional existing observation | Consequence for a rebuild |
| --- | --- |
| Left atrium and pulmonary artery share 486, 313 and 436 blood cells at 0.35, 0.20 and 0.50. A local face path exists in every normal state. | Route the pulmonary fork against the chamber envelope. Preserve a separation control at the left atrium. |
| Right atrium and right outflow share 142 centers at 0.35 without a direct face path between the two deep seeds. At 0.20 and 0.50 the normal field does admit that path. | Test whether an apparent route bypasses the valve. Inspect the right inlet and muscular boundary before changing materials. |
| Left atrium and left outflow overlap by 6,944.15 mm³ and 3,784 centers at 0.35. The local face path is absent. | Distinguish the artificial ends of overlapping solids, actual partition and final tissue assignment. This old review remains open. |
| The right atrium and right ventricle have zero volume overlap. Their local face path appears in normal 0.50 and is absent at 0.20 and 0.35. | Protect the annular seam and state change. Reject a solution that simply closes every narrow connection. |
| A 101-sample source replay, including the repeated cycle endpoint, finds atrial intersection on 77 of 100 distinct time steps. The largest sample is 287.9323 mm³ at 0.43. Left atrium–left outflow peaks at 6,984.85 mm³ at 0.41. | Include intermediate motion and extrema even when only three normal snapshots are delivered. These are sampled maxima, without a guarantee between samples. |

These findings concern model consistency. The earlier [relationship rules](../ultrasound-relationship-repairs.md#which-relationships-count) still distinguish forbidden channels, legitimate joins and uncertain boundaries. A sampled blood path is neither a flow measurement nor evidence of a clinical condition.

## Why G4 needs a different construction

[The five frozen pairs](../ultrasound-relationship-repairs.md#cardiac-session) repeat in all three normal fields. Ascending aorta versus main pulmonary artery accounts for 7,113.307416 mm³ and 3,863 cells per field. Arch versus RPA accounts for only 0.005488 mm³ and **zero** cells. Both must reach zero independently. The aorta–RPA, arch–pulmonary and SVC–RPA conflicts contribute another nine violations. Protect the three clear pairs in each field. The stenosis cases do not mount the opposing pulmonary or caval structures.

The earlier private gate for `thoraxFit` recorded 15 claims and zero eligible repairs while independent retests and other evidence were pending. That preliminary hold was separate from the subsequent rejection on shape. A fresh replay of the issued control recovered the same 67 checks, seven open groups and zero regressions.

The [native construction](../../../experiments/ultrasound-sweep/cardiac/heart-vessels.js) independently lofts closed tubes. The main pulmonary port continues toward the left lung. A separately capped right branch enters it. Shared aortic knots also create overlapping segments. The rotating frame can change reference axis between rows. A 150.57° correspondence jump and the previous 22 folded faces are separate failure controls. Neither a corrected seam nor a different voxel priority supplies a sound fork.

| Previous comparison | Why it cannot be accepted |
| --- | --- |
| Local pulmonary route | A fixed second ring enters the ascending aorta by 0.356 mm. The right terminal ring enters the SVC. The later local route left about 977 mm³ and 3.90 mm³ respectively. |
| Arch lift | Twelve bone and eight cartilage triangle pairs crossed the new pulmonary wall. The branch origin sat above the arch apex. |
| Chest fit | Cleared the 15+9 named checks and the 20 chest crossings. The valve-to-fork centerline length grew from 36.81 to 105.95 mm. The child's entrance area was 1.41 times its parent's section, exposing 18.20 mm² or 7.21% of the artificial cut end. Minimum wall distances to bone and cartilage were only 0.027 and 0.036 mm. |
| Six shorter routes | All cleared the named pairs with 39–54 mm stems. All worsened chamber contacts and missed the intended projected branch order. Reject a short route that simply moves the damage. |

## Candidate sources and teaching references

- **Keep the existing frame first.** [Chambers](../../../models/cardiac_echo_chambers/README.md), [valves](../../../models/cardiac_echo_valves/README.md) and [chest](../../../models/cardiac_echo_chest/README.md) supply a reproducible moving scaffold, measurements and probe sites. The [registration](../../../experiments/ultrasound-sweep/cardiac/torso/registration.js) maps a left-handed echo model into the body. Compare anatomical order in patient axes. Native apex-to-base Y alone cannot establish superior position.
- **Screened the local [Cardiac Atlas](../../../heart/README.md).** Its [static shared GLB](../../../heart/Cardiac_Atlas_Animated/exports/shared-source-r01/README.md) shows 300 intersecting triangle pairs between aorta and RPA, and 368 between SVC and RPA. The independent [centerline approximation](../../../heart/synthetic-imaging/beating-heart/imaging/occupancy.py) on a 0.5 mm native-frame lattice gave 596 and 29 shared centers, respectively. At 0.25 mm the counts were 4,739 and 213. These are two separate checks. The six vessel wall meshes were watertight with inconsistent winding. Do not treat them as oriented solids or compare raw counts across pitches. Use the atlas and [static leaflets](../../../models/atrioventricular_leaflets/README.md) for orientation only. Neither is a registered replacement or an echo motion source.
- **If the native fit is impossible**, screen one control from the [four-chamber CT cohort](https://zenodo.org/records/17048091) for retained vessel extent, septa, named landmarks, permitted use and registration. The listing alone establishes none of those requirements. The [MRI-based mechanics model](https://zenodo.org/records/5573921) has truncated vessels and added valve representations. It cannot by itself settle the fork. No external geometry has been obtained, approved or incorporated.
- **Independent cues.** Use [ASE parasternal RV inflow](https://www.asecho.org/wp-content/uploads/2025/04/2019_Comprehensive-TTE.pdf#page=25) and [BSE tricuspid views](https://pmc.ncbi.nlm.nih.gov/articles/PMC8052586/) for tilt and chamber order. The registered [BSE table](https://pmc.ncbi.nlm.nih.gov/articles/PMC7923056/#tbl1) is labeled and unphased. No full three-phase matched reference is established. Preserve the reference hold. The proximal vena cava can corroborate the side when visible. Its absence alone cannot disprove the view.
- **Anatomical checks.** The [septum](https://www.nhlbi.nih.gov/health/heart/anatomy), [valve relationships](https://www.nhlbi.nih.gov/health/heart/blood-flow), [right ventricular regions](https://pmc.ncbi.nlm.nih.gov/articles/PMC3609960/), [muscular boundary](https://pmc.ncbi.nlm.nih.gov/articles/PMC7808065/) and [pulmonary arterial course](https://pmc.ncbi.nlm.nih.gov/articles/PMC6039811/) support the relationships under test. Use [CTA dimensions](https://pmc.ncbi.nlm.nih.gov/articles/PMC9026207/) for scale context with the same endpoints, never as a prescribed patient size. No claim of clinical validation follows.
