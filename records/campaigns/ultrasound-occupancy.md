# Ultrasound Guides · pre-repair assembly audit

Historical source checkpoint `13c1208c` predates the PR rewrite. It identifies a local run against the issued study `e3269372`. Use the linked replay instructions and pinned inputs for new comparisons.

**Report only · 2026-12-28.** The registered study reproduces the [arm and carotid findings](ultrasound-guides-v1-1.md#closeout). Review the heart and aneurysm channels too. These observations do not qualify anatomy, change a teaching disposition or add a release gate. The [relationship repair list](ultrasound-relationship-repairs.md) now sets the order and records the separate private candidate checks.

[Run the audit](../../experiments/ultrasound-sweep/volumetric/README.md#inspect-the-current-study) · [AssetKit API](../../src/assetkit/README.md#check-a-registered-assembly) · [Study and catalog pins](../../packages/ultrasound-runtime/regional/guided-studies.json) · [Display bindings](../../reviews/ultrasound/guide-bindings.json)

## Findings

| Region | Presets | Tested pairs | Shared volume | Shared cells¹ | Beam hit¹ | Finding to review |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Heart | 17 | 3,279 | 769 | 680 | 433 | The [aortic and pulmonary lumens](../../models/cardiac_echo_chambers/README.md) share 7,113 mm³, 24% of the modeled aortic lumen. Six normal presets sample the intersection at 132 positions. Of 3,863 shared centers, 3,835 carry blood in the base volume. Three distinct mitral hinge meshes occupy no native centers. |
| Abdomen | 29 | 169 | 18 | 18 | 18 | The [aneurysm channel](../../models/aaa_thrombus_s1233/README.md) and vena cava share 686 mm³ and 137 blood cells. The transverse sac sweep reaches them at 12 of 25 positions, excluding the opening. The normal aorta stops 3.31 mm from the [orientation-only iliac segment](../../models/iliac_arteries_s1233/README.md). |
| Carotid | 6 | 28 | 15 | 12 | 10 | #17 external carotid and jugular share 226 mm³ and 986 cells, exposed in 97/150 positions. The center plane at the bulb misses the vein but side samples reach it. The higher internal carotid contact is separate. |
| First trimester | 12 | 151 | 44 | 38 | 38 | #04 arm and cord share 35.77 mm³ and 25 cells. Only Limb reaches the collision (19/25 positions). The saved arm plane intersects two disconnected regions and misses the elbow. The earlier worked frame 8 has the same plane and omits the cord. |
| Mid pregnancy | 28 | 2,582 | 231 | 181 | 161 | #08 altered cord and membrane share 7.55 mm³. All 25 center planes cross the junction. No native cell center samples both. Check sampling before changing their shapes. |
| Late pregnancy | 6 | 91 | 27 | 26 | 25 | Cavum and falx share 205 mm³, about one third of the cavum. The head sweep reaches those 55 shared cells at 16 positions. Check intended boundaries and material assignment. |
| Breast | 10 | 70 | 7 | 7 | 7 | The cyst and ducts share 47 centers. The patch assigns 45 to the cyst. Both cyst sweeps reach the crossing throughout. Check intended replacement versus displacement. |
| Thyroid | 7 | 34 | 5 | 5 | 5 | The right jugular and thyroid share 17 cells. All keep the vessel label. Review the small border in the right-lobe and node sweeps. |
| Early pregnancy | 1 | 21 | 5 | 5 | 5 | Rim and sac share a thin seam (4.60 mm³) but only two native centers. The amnion samples as three groups even with diagonal neighbors included. |
| **Total** | **116** | **6,425** | **1,121** | **972** | **702** | **149 intersections have no shared grid center.** |

¹ Pair counts, including intended nesting and attachments. “Beam hit” requires a non-air shared cell reached in a standard displayed acquisition. The three sample planes account for contact, loaded depth and beam thickness. This screen does not evaluate shadowing, final pixel visibility or a reader's ability to identify a structure. The nine example sweeps include separate zero-thickness source sections and two fine-grid volume estimates using different pitches and scan axes.

## Coverage and controls

- The 123 stops use 116 presets in 18 base and variant volumes plus eight active patch combinations. The 2,940 preset positions and separate pulmonary-fork plane give 2,941 standard positions. The fetal filling comparison adds a configuration covering 716 repeated positions. It contributes to the geometry inventory only. Four Scanner-only controls, unused patches and arbitrary probe motion are outside these counts.
- Source matches use the same frame and the same active case. Identical display payloads count once per region even with alternate role names. Among 286 non-skin meshes, 283 yield solid measurements. The open areola, chest bones and cartilage remain unavailable. Contact skins seat the probe. The audit carries exact AssetKit display references for 88 meshes, retaining verified payload hashes for the rest.
- The cord still has its intended abdominal and placental contacts. Its two fetal attachment groups contain 10 and 25 centers. The normal mid-stage cord has one sampled fetal attachment. The [source check](ultrasound-relationship-repairs.md#repair-order) also finds a second 0.008247 mm³ component between cell centers. The normal and abnormal axillary node cores, thyroid nodule, embryo and plaque pass their sampled containment questions. The plaque still has a small source residual outside its host. Both carotid daughters meet the common artery across cell faces. Requiring shared interior samples would miss those joins.
- Coordinates and surfaces are teaching-model evidence. A grid fragment may be an intended shell, a clipped structure or a sampling artifact. Material labels and source identity differ. Confirm suspected findings with the owner, matched grayscale, neighboring cuts and a blinded read before deciding on a repair.

## Replay record

Measured from the installed study at base revision `13c1208c`. The audit code, tests and this record travel together. Keep the generated JSON, CSV and interactive review private under the ignored audit directory. The reproducible measurement file `audit.json` is 10,661,475 bytes with SHA-256 `36c8757c0e0910349277ac6134b439c1685bb5803672f1d2a4fe6f6a0e377e48`. The report includes the input hashes. The [study proof](../../experiments/ultrasound-sweep/volumetric/test_assembly_audit.py) is a regression witness for this baseline only. No model, renderer, preset, package pin or installed selection changed.
