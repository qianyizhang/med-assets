# Bilateral Z-Anatomy carotid fork

At either **Bulb and bifurcation** stop, turn on **Show branches**. Identify the distinct internal and external carotid artery contours in transverse view, then follow them to the common carotid in long axis. The four exact AssetKit exports replay the existing standalone duplex anatomy. [Owner record](asset.record.json) · [Candidate review](candidate-review.json)

| r01 export | Teaching structure | Triangles |
| --- | --- | ---: |
| [`left-ica`](exports/r01/left-ica.mesh) | Left internal carotid | 2,904 |
| [`left-eca`](exports/r01/left-eca.mesh) | Left external carotid | 1,752 |
| [`right-ica`](exports/r01/right-ica.mesh) | Right internal carotid | 2,904 |
| [`right-eca`](exports/r01/right-eca.mesh) | Right external carotid | 1,752 |

The ports keep the original RAS frame, at one millimetre per scene unit. The existing [branch recipe](../../experiments/ultrasound-sweep/carotid-survey/branch_geometry.py) displaces the daughters in opposite transverse directions, fading in over 9 mm and reaching about 3.36 mm per daughter. It keeps the shared bulb origin and distant cervical courses. The terminal rings are capped for section fill. The visible seam at the CCA marks the separate atlas tubes. The ports serve the modeled fork task. The [tracked-section reconstruction](../../experiments/ultrasound-sweep/carotid-survey/README.md#measurement-and-reconstruction) has its own observed slab and recovery evidence. The separate [native artery package](../carotid_duplex_z_anatomy/asset.record.json) retains the capped, undisplaced inputs.

## Replay

Use the [standalone duplex source extraction](../../experiments/ultrasound-sweep/carotid-survey/README.md#replay) and repository Python 3.12 with NumPy, SciPy, scikit-image and Pillow. Set `CAROTID_ATLAS` to the directory containing the pinned extraction. Set `FORK_REPLAY` to a fresh comparison directory. Run from the repository root.

```sh
survey=experiments/ultrasound-sweep
export PYTHONPATH="$survey/carotid-survey:$survey${PYTHONPATH:+:$PYTHONPATH}"
python models/carotid_fork_z_anatomy/rebuild.py --atlas "$CAROTID_ATLAS" --output "$FORK_REPLAY"
```

The recipe reads the [source manifest](../../experiments/ultrasound-sweep/carotid-survey/source-manifest.json) and checks the exact CCA, ICA and ECA NPZ size and hash for both sides. It checks the resulting capped donor bytes against the six native AssetKit ports, then verifies the four corrected output identities before writing. Supply `CAROTID_ATLAS` and the same Python environment to `assetkit build anatomy:authored:z-anatomy-carotid-fork r01 --apply` to install the pinned meshes.

## Evidence

The four files match the C0 standalone `carotid-survey/data/scenes/{side}-{vessel}.mesh` bytes. Independent packed-triangle intersections in 24 saved fork and branch views gave 0 mm contour p95 and 0 mm error at each near and far cut endpoint. A 0.65 mm beam-direction translation of each export failed the 0.5 mm gate. Both CCA scene files, all daughter face indices and axial coordinates, and distant daughter coordinates matched their donor controls. [Geometry receipt](../../.artifacts/wave-5c-bundles/batch-2/fork/geometry.json) · [Exact stage pins](../../.artifacts/wave-5c-bundles/batch-2/fork/stage-pins.json)

Pinned Chromium showed both labeled daughter contours in transverse view at default and zero skin opacity. Long axis showed the labeled CCA and the branch separation. The adjacent CCA stop supplied a positive control. Matched, shaded close-ups show the exact native and corrected packed meshes from two angles. Four native `check-port` receipts and the registry validation are in the same evidence directory. [Chromium witnesses](../../.artifacts/wave-5c-bundles/batch-2/fork/visibility/visibility.json) · [Lateral close-up](../../.artifacts/wave-5c-bundles/batch-2/fork/native-vs-corrected-lateral.webp) · [Oblique close-up](../../.artifacts/wave-5c-bundles/batch-2/fork/native-vs-corrected-oblique.webp)

Z-Anatomy, The libre 3D atlas of anatomy, CC BY-SA 4.0. Original BodyParts3D, DBCLS, CC BY-SA 2.1 Japan. The modeled separation and terminal caps are the changes. [Source and license](../../experiments/ultrasound-sweep/carotid-survey/source-manifest.json)
