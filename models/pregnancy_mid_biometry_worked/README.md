# Twenty-week worked biometry and limb ports

The [mid-trimester biometry and landmark fragments](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/mid-biometry/README.md) use 29 exact exports in the authored 20-week maternal frame. The [AssetKit record](asset.record.json) pins each export and its source. The fetal-local points are mapped once to the maternal RAS origin `[-31, 35, 94] mm` with the orthonormalized axes from the frozen worked sampler. The packed exports use 1.5 mm per scene unit.

| Surfaces | Construction |
| --- | --- |
| Calvarial and abdominal outlines | Closed case-specific surfaces centered on the frozen biometry planes. The saved axial outlines reproduce the authored ellipse axes. The abdominal surface is a local measurement segment, which transitions outside the saved slice. The abnormal AC does not receive a contour bridging the defect. |
| Calibrated intracranial and abdominal landmarks | The governed cavum, falx, thalami, stomach and umbilical-vein ports retain their individual geometry and follow the frozen exam's local AP and lateral fits. |
| Measured femoral shaft | A closed flat-ended cylinder on the original hip-to-knee line, matched to the case's 32, 33 or 34 mm ossified span. |
| Paired distal shafts | Separate closed shafts at the source's ±1.55 mm lateral offsets, restricted to the authored field. Each export contains the pair for one limb. |
| Hands and feet | The native donor triangles are split by fetal laterality. The Worked left-foot variant replaces one folded toe fan with its oriented boundary triangle. |

The local toe repair removed one vertex and replaced its three incident faces with one. All retained vertex positions and faces outside the patch are identical. The accepted standalone donor and Worked right foot retain their exact bytes. The [repair verifier](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/mid-biometry/verify_foot_repair.py) checks for zero intersections and a worst contour p95 of 0.094 mm across the saved and neighboring cuts.

Native placental and maternal shapes stay in their original frame. The local measurement surfaces are schematic and support the named saved exercise. The shared native fetal surface remains available in orientation chapters.

## Replay

Use Python 3.12 with the ultrasound environment, NumPy 2.2.6, SciPy 1.16.1, scikit-image 0.25.2 and Trimesh 5.2.0. Supply a fresh output directory. Replay verifies exact input and output identities against the owner record.

```sh
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:${PYTHONPATH:-}"
python models/pregnancy_mid_biometry_worked/rebuild.py "$FRESH_MODEL_OUTPUT"
```

## Wave 2 placement audit

Keep the `r01` case-calibrated ports, measured shafts and separate digit parts. The named AP/lateral landmark fits have principal scales from 1.000 to 1.1724 and at most 0.000008 mm affine residual. A proper rigid fit misses by up to 4.05 mm. The head and abdominal contours are separate local closed surfaces, and the measured shafts have their own extents. The right and left hands and right foot match the original oriented triangles after selecting a side. The full donor exports include the opposite side. The left foot also removes one folded vertex and two net triangles. The owner check reproduced the repair and all 15 saved and neighboring cuts.

## Volumetric geometry r02

The normal case keeps its three r02 meshes for regional use. The abnormal and limited cases remain reproducible from r01. The six generated copies retired after all nine outputs matched the [original r02 exports](https://github.com/qianyizhang/med-assets/tree/eed6ba363f311c3c174aa8b9a89660e1f0bfe80c/models/pregnancy_mid_biometry_worked/exports/r02) byte for byte. The issued Worked visits still use their r01 geometry.

From this directory, run the [shared recipe](recipes/volumetric_biometry.py) with Python 3.12 and the [pinned package versions](volumetric-r02-inputs.json) in a fresh output directory.

```sh
python recipes/volumetric_biometry.py volumetric-r02-inputs.json "$FRESH_OUTPUT"
```

The three femora use a projected anterior bow. Each calvarium preserves the original outer triangles and has a matching intracranial surface. The 1.5 mm scene scale and source geometry stay fixed. The forms away from the measured planes are schematic.

Before reintroducing either generated case, reinstate the [original review conditions](https://github.com/qianyizhang/med-assets/blob/eed6ba363f311c3c174aa8b9a89660e1f0bfe80c/reviews/ultrasound/lifecycle.json). Compare the outer surface to the matching r01 head, test the new inner wall separately, and verify femoral spans, head boundaries and adjacent planes in all three cases. No case has been promoted.

## Workbench comparison

The [thigh assembly](thigh-fit-r01.json) uses the [shared fetal envelope and cavity](../pregnancy_mid_ultrasound/trunk-fit.md) in maternal RAS millimetres. The fitted shaft, cartilage and muscle are provisional. Shaft endpoints and measurement remain on hold. The existing teaching selections stay unchanged.

[Thigh muscle clearance](thigh-fit-r02.json) is generated with the [pelvic fit](../pregnancy_mid_ultrasound/registered-fits.md). The existing shaft and cartilage stay fixed.
