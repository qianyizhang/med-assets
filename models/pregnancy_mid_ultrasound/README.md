# Modeled mid-trimester ultrasound anatomy

Use these 20-week stage ports to locate the fetus inside the maternal cavity and relate the calvarium, heart exterior, segmented spine, posterior placenta, and femoral shafts to saved study poses. The five standalone mid-trimester sweeps share a single subject. The worked visits have their own acquisitions, calipers and grading.

| Port | Preserved landmark | Reference sweep frame |
| --- | --- | --- |
| `fetus` | Head, flexed trunk, hands and feet, and distinct digit silhouettes | Mid brain 48 and mid abdomen 10 |
| `calvarium` | Vault outline and basal rim with orbital notches | Mid brain 20 |
| `heart` | Left-anterior ventricular body, apex and position within the thorax | Mid heart 8 |
| `spine` | Curved course and gaps between authored ossification centers | Mid spine and limbs 10 |
| `placenta` | Posterior edge and surface toward the cord insertion | Mid placenta 12 and 48 |
| `femur` | Both ossified femoral shafts and their modeled orientation | Mid spine and limbs 24 |
| `cervical-canal` | Locate the modeled channel in the lower uterine contour | Mid placenta 12 |
| `stomach`, `umbilical-vein` | Locate the stomach and adjacent venous course in the modeled fetal abdomen | Mid abdomen 10 and 48 |
| `kidneys`, `renal-pelves` | Locate paired kidneys and their small internal pelvis regions | Mid abdomen 24 |
| `umbilical-arteries` | Locate the paired courses around the modeled bladder | Mid abdomen 36 |
| `hands` | Locate the ossification landmarks of the flexed hands | Mid spine and limbs 36 |

The [authored zero surfaces](../../experiments/ultrasound-sweep/gestational_anatomy.py) and [shared field primitives](../../experiments/ultrasound-sweep/pregnancy_anatomy.py) are the reference. The [owner record](asset.record.json) pins their exact identities. The mesh stores 1.5 mm per scene unit with the authored maternal origin and right, anterior, superior positive XYZ axes. The recipe evaluates fields in their native sampling spaces and applies the same template transform and pose as the acquisition. The heart exterior supports situs and apex orientation. Chamber walls, flow, measured biometry, pathology and patient-specific fidelity fall outside the scope of these exports.

The `r01` replay samples the field at 0.25–0.60 mm, preserves intended shells and apertures, and reduces the extracted meshes using topology-preserving quadric error metrics. Two light fairing passes clean sampling relief on the calvarium, original heart and femora. Local simplification weights preserve the digits, face and the thin placental rim. The spine recipe gives more weight to triangle aspect ratio around its separate ossification centers.

## Atlas-adapted heart exterior

`r02:heart` uses the rest surface of [anatomy:s1233:heart-body-shell@texture-pack-r02:teaching](../heart/exports/texture-pack-r02/README.md). It gives the modeled 20-week stage a tapered, left-anterior ventricular body and the asymmetric superior extent of the adult donor exterior. This is an illustrative scaled adult adaptation for situs and apex orientation. The adult donor is an s1233 CT heart-label surface by Jakob Wasserthal and TotalSegmentator contributors, University Hospital Basel, under CC BY 4.0. [Source attribution and notices](../heart/exports/metadata-cleanup-r01/README.md)

In fetal template coordinates, the recipe converts rest glTF vertices to RAS millimetres, subtracts adult origin `(-20, 17, 53)`, scales by `(0.176, 0.253, 0.230)` along RAS, rotates by extrinsic XYZ angles `(17°, 24°, 17°)`, and translates to `(-3.2, 0.65, 44.2)` mm. The fit closes a through-cut in the adult label using a 3.25 mm radius in fetal space. The retained chamber envelopes guide local expansion and the packed lungs guide medial clearance. The final 3,500-triangle exterior uses the authored fetal pose and maternal sweep coordinates. The heart sweep resamples that exterior on its existing planes for B-mode and overlay. The fit provides no claim of anatomically registered chamber walls, patency of vessel openings, flow, fetal biometry or pathology.

The packed mesh has zero triangle intersections with the fetal skin, lungs, spine or trachea. The donor fit reduces overlap with the modeled diaphragm. The separate authored left-atrial stand-in extends up to 0.03 mm beyond the fitted exterior at the lung junction. The diaphragm and vessel overlaps are recorded as relationships between independent schematic surfaces. [Matched clay and exact saved cut](../../experiments/ultrasound-sweep/development/asset-reviews/pregnancy-mid-heart-atlas/heart-matched.webp) · [Geometry and replay receipt](heart-fit.json)

## Cervical canal context

The `r03` [replay and source ledger](recipes/shared-context-r03/README.md) identifies the retained canal used at the mid-placenta frame-12 stop. Locate it in the lower uterine contour using the sagittal or oblique scene and full saved section. The frame-48 section misses the canal. The scene supports static orientation. Cervical length, patency, clinical measurements and diagnosis require separate evidence.

## Abdomen and hands

The `r04` [replay and source ledger](recipes/abdomen-limbs-r04/README.md) retains six exact meshes already delivered in the named standalone sweeps. The acquisition recipe, probe poses, rasters and Worked routes retain their existing inputs.

## Shared cord exterior

The `r05` [display recipe](recipes/cord-r05/README.md) locates the fetal abdominal insertion and the posterior placental approach in their two frame-48 standalone sweeps. The current display runs to 6,952 triangles. The saved acquisitions and Worked sweeps retain the original 0.9 mm geometry. The coarser surface changes locally by up to 1.179 mm near the disc. Fine attachment shape, vessel tracing and clinical measurements require separate evidence.

## Maternal wall, cavity and bladder

The `r06` [display recipe](recipes/containers-r06/README.md) retains three exact reduced 20-week maternal context surfaces for standalone orientation. The uterus and cavity share native registration across the five mid-trimester sweeps. The placenta frame-12 view places the maternal bladder anterior to the lower uterine wall. The saved acquisitions and Worked playback retain their original context geometry.

## Neuro and face orientation

The [neuro and face recipe](recipes/neuro-face-r01/README.md) and [paired thalami recipe](recipes/thalami-r01/README.md) supply eleven static display ports for the 20-week standalone Mid Brain sweep. The thalami are paired in the magnified frame-20 section and oblique 3D view. Axial 3D superimposes them.

## Fetal heart and thorax

The [cardiac display recipe](recipes/cardiac-landmarks-r01/README.md) supplies ten static orientation ports. At Heart frame 8 use sagittal 3D and the magnified section for the small left atrium. Use the oblique scene at the same frame to locate the diaphragm below the heart and lungs. The saved section misses the sheet.

## Fetal bladder and foot landmarks

The [fetal-bladder recipe](recipes/fetal-tail-r01/README.md) preserves the bladder between the umbilical arteries at Abdomen frame 36. The [feet recipe](recipes/feet-q12-r01/README.md) preserves both patterned foot landmarks at Spine and Limbs frame 48. These ports support static orientation in the authored fetus.

## Replay and verification

Use the repository package and pinned study environment with Python 3.12, NumPy 2.2.6, SciPy 1.16.1, scikit-image 0.25.2, Pillow 11.3.0 and PyMeshLab 2025.7.post1. The checked-in `.mesh` files use Git LFS. Run from repository root in that environment.

```sh
export PYTHONPATH="$PWD/experiments/ultrasound-sweep"
export OMP_NUM_THREADS=1
python models/pregnancy_mid_ultrasound/rebuild.py .artifacts/us-wave3a/mid/replay-1 --reference
python models/pregnancy_mid_ultrasound/rebuild.py .artifacts/us-wave3a/mid/replay-2
python models/pregnancy_mid_ultrasound/check_geometry.py \
  .artifacts/us-wave3a/mid/replay-1 "$BASELINE_SWEEPS" .artifacts/us-wave3a/mid/geometry
```

`BASELINE_SWEEPS` is the standalone output directory at the pre-wave revision `7b57e7f9`. The checker decodes the new exports and records the previous identities, watertight topology, winding, intersection counts, 24-view silhouettes, 3D deviation, extent, volume, and saved-plane diagnostics. The ±1.5 mm adjacent cuts distinguish a grazing-plane change from displacement of a persistent feature. The acquisition and worked-chapter reviews have their own evidence bindings.

The [geometry receipt](geometry.json) records two byte-identical clean replays, between 3,000 and 8,000 triangles per port, and a largest 24-view silhouette departure of 1 pixel at 3 px/mm. The worst conservative 3D bound is 0.94 mm and the largest sampled displacement in the saved and adjacent planes is 0.38 mm. All six exports have outward winding and no open or nonmanifold edges, degenerate triangles, or intersecting nonincident pairs. The higher-resolution placental rim removes visible coarse-grid perforations and keeps the hook at its modeled margin.

To replay `r02:heart`, hydrate the exact adult teaching GLB and add point-cloud-utils 0.34.0 to the study environment above. Each command derives the mesh from the same immutable GLB and authored fields. The receipt checker reimports the two packed outputs. To assemble its historical comparison inputs, create a fresh `$R01_SWEEPS/pregnancy-mid-heart` directory with a `scenes/` subdirectory. Use these sources for the 14 files the checker reads:

| Comparison input | Exact source |
| --- | --- |
| `sweep.js` and 11 neighbor meshes | Copy the pose file and the named neighbors other than `fetus` from `ultrasound-player/worked/sweeps/pregnancy-mid-heart/` in the retained Worked player with baseline manifest `18ec1207cd34654a1fbc279b304881554bb21e7a632129e85e56a0d49bc486c0`. Preserve the `scenes/` paths. |
| `scenes/fetus.mesh` | Use this package’s [r01 fetus](exports/r01/fetus.mesh). |
| `scenes/heart.mesh` | Regenerate the r01 schematic in scratch with `rebuild.py FRESH_DIRECTORY --only heart`, or restore its exact retired bytes from the Wave 2 backup. |

Check each file against `savedCuts.poses`, `neighbors` or `r01` in the [reference receipt](heart-fit.json). Current playback uses the r02 heart. The comparison replay below reproduced the entire reference receipt byte for byte with those inputs.

```sh
python models/pregnancy_mid_ultrasound/rebuild_heart.py .artifacts/mid-heart-replay-a --reference
python models/pregnancy_mid_ultrasound/rebuild_heart.py .artifacts/mid-heart-replay-b
python models/pregnancy_mid_ultrasound/check_heart.py \
  "$R01_SWEEPS/pregnancy-mid-heart" .artifacts/mid-heart-replay-a \
  .artifacts/mid-heart-replay-b .artifacts/mid-heart-receipt.json
cmp models/pregnancy_mid_ultrasound/heart-fit.json .artifacts/mid-heart-receipt.json
```

## Workbench comparison

The [trunk and thigh assembly](trunk-fit.md) has separate provisional surfaces for a 20-week Workbench comparison. Use the corrected fetal envelope and valve planes for further inspection. The existing teaching selections stay unchanged.

[Upper chest and pelvic fits](registered-fits.md) use the corrected assembly. The extended junction keeps the original vessel roots.

[Selectable heart parts](cardiac-parts.md) include the four chambers, vessel branches, four pulmonary venous inlets, ventricular relief and two valve configurations for the local guided case.
