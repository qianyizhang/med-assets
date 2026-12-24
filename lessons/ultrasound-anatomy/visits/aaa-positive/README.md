# AAA positive · Wave 5C opt-in visit

Run the offline authoring commands below from revision `23465228` with the recorded input bundles.

The Wave 5C visit registers nine of the ten saved chapters at frame 14. The bifurcation opens the ordinary saved acquisition. The impression remains a positive modeled screen with a fusiform infrarenal aneurysm, posterior mural thrombus and an anterior patent residual lumen. The sac ends above the modeled bifurcation. The suprarenal aorta and proximal common iliacs remain nondilated.

| Saved view | Ordinary AP | Registered AP |
| --- | ---: | ---: |
| Proximal suprarenal aorta | 24 mm | 24.1 mm |
| Proximal infrarenal reference | 21 mm | 22.1 mm |
| Sac maximum, transverse acquisition | 43 mm | 40.7 mm |
| Distal neck below the sac | 22 mm | 21.7 mm |
| Sac long axis | 43 mm | 40.7 mm |
| Right proximal common iliac, both axes | 13 mm | 10.1 mm |
| Left proximal common iliac, both axes | 12 mm | 10.7 mm |

The transverse sac width changes from 46 mm to 43.9 mm. The authored AP is 40.659 mm in both planes, at the same physical station, and the width is 43.873 mm. The frame-7 color probe shows modeled direction inside the residual lumen and supplies no PW measurements. Its `signal-measurement` exception is proposed for lead approval. [C0-A and C0-B evidence](https://github.com/qianyizhang/med-assets/blob/d93db10618e655842e2739984d81ef7f5ebada44/records/campaigns/ultrasound-refinement/wave-5c/pretrial.md)

The seven native stations use CT-derived grayscale and mask overlays and the exact governed aorta and iliac exports. Each iliac pair uses one AP beam and two orthogonal views. The saved contour p95 is at most 0.73 mm for native sections and 0.06 mm for authored sections. Each native endpoint is within 0.55 mm of its independent CT-mask endpoint, and the three sac calipers match their independent triangle intersections. The original schematic plates remain illustrative. Use the registered measurements in the exam and report.

**Held bifurcation**

The native aorta starts at axial voxel 147. The left and right iliacs end at 145 and 144, respectively. The separated masks cannot establish a one-to-two junction. Keep `iliac-bifurcation` on its ordinary saved route until a governed continuous junction in the s1233 frame passes independent review. [Native iliac package](../../../../models/iliac_arteries_s1233/README.md)

## Replay

Run from the repository root with Node 24, the pinned public `S1233_CASE`, the verified Wave 5B manifest and its portable player. Use a fresh bundle and declaration output for an independent replay.

```sh
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/sites/anatomy-gallery/tools"
uv run --with numpy==2.2.6 --with scipy==1.16.1 --with trimesh==5.2.0 \
  --with scikit-image==0.25.2 --with Pillow==11.3.0 python \
  experiments/ultrasound-sweep/worked_slicer/visits/wave-5c/aaa-positive/build.py \
  "$WAVE_5B_MANIFEST" "$WAVE_5B_PORTABLE/ultrasound-player" "$S1233_CASE" "$BATCH_BUNDLE" \
  --visit "$BATCH_BUNDLE/replayed-positive-visit.json"
```

Compare the replayed declaration to [visit.json](visit.json). The bundle holds the independent contour and endpoint receipt, its exact CT raster inputs and the regenerated C0-A geometry witness. The [Wave 5C pretrial assembler](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/experiments/ultrasound-sweep/worked_slicer/pretrial.py) keeps these assets on namespaced routes alongside the frozen player. Replay the existing [color check](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/experiments/ultrasound-sweep/worked_slicer/pretrial_visits/aaa-positive/check_color.mjs) on the served candidate. The batch browser receipt covers registered scan and report playback, the ordinary bifurcation, and required-mesh isolation and retry.
