# AAA-negative · native s1233 chapters

Run the offline authoring commands below from revision `23465228` with the recorded input bundles.

Five saved chapters use segmented boundaries in the same native s1233 grid. The three aortic stations retain the negative finding at the sampled levels and report a largest saved AP span of 23.6 mm. The two isolated iliac stations measure their distinct labeled segments. Their proximal joins are outside the supported source evidence. The ordinary casebook retains its original schematic findings and measurements.

| Saved chapter at frame 14 | Native reference | Registered AP | Contour p95 | Endpoint errors |
| --- | --- | ---: | ---: | ---: |
| Proximal suprarenal aorta | Screening frame 12 | 23.6 mm | 0.38 mm | 0.01 / 0.33 mm |
| Mid aorta at the renal level | Screening frame 30 | 19.4 mm | 0.34 mm | 0.04 / 0.24 mm |
| Distal infrarenal aorta | Screening frame 48 | 16.6 mm | 0.34 mm | 0.06 / 0.13 mm |
| Right common iliac | Native centerline slice 138 | 9.8 mm | 0.58 mm | 0.04 / 0.63 mm |
| Left common iliac | Native centerline slice 139 | 10.4 mm | 0.44 mm | 0.04 / 0.08 mm |

The [bifurcation chapter](visit.json) stays on ordinary playback at saved frame 14 and carries a hold in the opt-in tour. The aortic label starts at voxel slice 147. The right and left iliac labels end at slices 144 and 145. Their closest occupied samples are 4.5 and 3.0 mm from the aortic label, respectively. Reopen with independently verified continuous s1233 junction labels or a same-case source-traced model that supports both joins. Verify the native cut and saved playback before selecting that geometry. [Continuity evidence](../../../../.artifacts/wave-5c-bundles/batch-1/aaa-negative/native-continuity.json) · [Iliac package limits](../../../../models/iliac_arteries_s1233/README.md)

## Exact replay

Use Node 24 and Python 3.12 with the pinned dependencies below. Set `S1233_CASE` to the verified TotalSegmentator case directory. Set `WAVE_5B_MANIFEST` to the packed manifest pinned by the declaration and `WAVE_5B_PLAYER` to its verified portable `ultrasound-player` directory. [Worked slicer setup](../../../../experiments/ultrasound-sweep/worked_slicer/README.md) · [Source pins](../../../../.artifacts/wave-5c-bundles/batch-1/aaa-negative/source-pins.json)

```sh
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/sites/anatomy-gallery/tools${PYTHONPATH:+:$PYTHONPATH}"
aaa_replay="$(mktemp -d)/aaa-negative"
aaa_visit=experiments/ultrasound-sweep/worked_slicer/visits/wave-5c/aaa-negative
uv run --with numpy==2.2.6 --with scipy==1.16.1 --with scikit-image==0.25.2 \
  --with Pillow==11.3.0 python "$aaa_visit/author.py" \
  "$WAVE_5B_MANIFEST" "$WAVE_5B_PLAYER" "$S1233_CASE" "$aaa_replay"
cmp "$aaa_replay/visit.json" "$aaa_visit/visit.json"
cmp "$aaa_replay/native-accuracy.json" \
  .artifacts/wave-5c-bundles/batch-1/aaa-negative/native-accuracy.json
```

The replay verifies the sealed player payloads, compressed label identities and native affine. It projects patient AP into each transverse plane, seats all probe poses on the fitted torso, and samples the independent CT labels at 0.125 mm in the saved planes. The runtime cut must pass the 1.5 mm contour p95 gate in both directions and both endpoints must independently pass 1.5 mm. The context meshes support 3D orientation. The browser checks use the independent endpoints and exercise required-mesh failure and recovery on all three measured shells. [Accuracy evidence](../../../../.artifacts/wave-5c-bundles/batch-1/aaa-negative/native-accuracy.json)

The exact prior screening exports all met the four-axis floor for their reviewed orientation tasks. The native calipers in this visit have their own reference checks and require the Wave 5C task review. [Review and mesh digest check](../../../../.artifacts/wave-5c-bundles/batch-1/aaa-negative/assetkit-prior-reviews.json) · [Aorta review](../../../../experiments/ultrasound-sweep/development/asset-reviews/aorta-wave-2b/reviews.json) · [Iliac and vertebral review](../../../../experiments/ultrasound-sweep/development/asset-reviews/screening-context-wave-5a/reviews.json) · [Caval review](../../../../experiments/ultrasound-sweep/development/asset-reviews/screening-ivc-context-wave-5a/reviews.json) · [Torso review](https://github.com/qianyizhang/med-assets/blob/470bbfe4c5cadde2954a7f9d920600e84323c57a/experiments/ultrasound-sweep/development/asset-reviews/ivc-screening-torso-wave-5a/reviews.json)
