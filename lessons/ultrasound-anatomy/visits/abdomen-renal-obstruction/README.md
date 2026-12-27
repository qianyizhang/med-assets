# Registered renal and bladder visit

Eight saved chapters pair the native s1233 CT material with governed kidney outlines, an authored dilated collecting system and the two authored bladder filling states. Both right-long acquisitions cut the same kidney and collecting system in the same plane. The linked impression preserves the original worked-case findings and identifies the scope of the registered anatomy.

| Saved chapter | Registered evidence | Limit |
| --- | --- | --- |
| `renal-right-hydro` | Standalone right renal long-axis contact and plane, re-rendered with the authored dilated collecting system inside the exact right exterior. | The prior 112 mm length remains part of the schematic. The continuous registered pole-to-pole caliper is held at the medial recess. |
| `renal-right-hydro-trans` | Standalone right renal short-axis plane and an independent section of the authored pelvis and calyces. | The outline supplies no separate cortical thickness or cause of obstruction. |
| `abd-left-kidney` | Same-case left long axis with one continuous chord. The overlay reads 97.9 mm. Its independent CT reference is about 99.2 mm. | The former 113 mm value is schematic. The registered chord applies to the saved plane. |
| `abd-left-kidney-trans` | Same-case left short axis for opposite-side comparison. | Standalone orientation and diffuse native CT context. |
| `renal-bladder` | Anterior native pose cuts the modeled prevoid fluid extent transversely. The drawer retains the two same-scale authored states. | Supports filling and shape comparison. Junctions, wall-layer thickness and volume are held. |
| `renal-bladder-sagittal` | Grayscale shows the visible prevoid fluid space. The overlay and 3D pose support tracing the registered envelope from dome to neck. | The grayscale neck and posterior edge merge into an attenuation band. Posterior wall assessment remains held. |
| `bladder-uvj` | The original sealed schematic remains the comparison for bilateral ureterovesical junctions. | **Chapter held.** Neither the patient label inventory nor the authored envelopes supplied both junction geometries. |
| `bladder-postvoid` | An anterior median plane cuts the smaller modeled postvoid state at the same displayed field width and depth. | The modeled state demonstrates a filling change. A residual volume is unavailable. |
| `renal-right-postvoid` | Exactly the prevoid right-long pose and geometry. The saved section and the dilated lumen persist. | The continuous right kidney length remains held at the same medial recess. |

## Registration and witness

The native inferior bladder-label cap gives the midpoint in X and Y. Its first included slice gives the inferior half-voxel boundary in Z. Both HRA local-millimetre exports share the same neck origin and RAS axes. The overlay converts units with a diagonal factor of `1 / 1.5` and translates to s1233 voxel `[123.2, 122.1333333333, 41.5]`. It preserves the exact governed export bytes and relative filling-state sizes. The flank fits provide context for the renal sections. The pelvic views use the CT-derived native skin contact and the active bladder shape. The available flank-fit exterior surfaces place the pelvic contact 55–68 mm behind the native boundary. [Asset recipe](../../../../models/renal_obstruction_s1233/README.md) · [Earlier teaching review](https://github.com/qianyizhang/med-assets/blob/d93db10618e655842e2739984d81ef7f5ebada44/records/campaigns/ultrasound-refinement/wave-4a/README.md)

Independent native CT contour p95 was at most 1.12 mm. Both endpoints of the left continuous chord were within 0.76 mm of the native mask. Independent Trimesh cuts of the exact authored shells matched the runtime sections within 0.051 mm. The pelvic cuts had at least 20.6 mm field margin. Nine anterior rays per cut peaked at or below 142 HU in the sampled source CT. Both bladder meshes also had zero label overlap at the sampled vertices and face centers of their registered surfaces against the native hip and sacrum masks. The registered report attributes preserved cortical thickness to the original worked case. It leaves the cause and level of dilation undetermined.

## Replay

Run the [reference check](https://github.com/qianyizhang/med-assets/blob/5af68c199e870b62150b834400df795bb250399d/experiments/ultrasound-sweep/worked_slicer/visits/abdomen-renal-obstruction/reference.py) from checkout `5af68c19`. Set `REVIEW_ROOT` to the checkout holding the local RGC-007 review with the pinned s1233 freeze, its companion `s1233-material.raw` and the renal reference. These inputs live outside Git. The [sweep Python environment](../../../../experiments/ultrasound-sweep/README.md#replay) supplies the analysis dependencies. Set `S1233_CASE` to the verified TotalSegmentator s1233 case if it is stored outside the default local path. The recipe verifies the native NIfTI bytes and affine before selecting the neck, contours and endpoints. The renal cortex opens directly from the [canonical right kidney export](../../../../models/kidney_right_s1233/asset.record.json).

```sh
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/sites/anatomy-gallery/tools"
replay="$REVIEW_ROOT/.artifacts/rgc-007/replay-review"
recipe=experiments/ultrasound-sweep/worked_slicer/visits/abdomen-renal-obstruction/reference.py
visit=lessons/ultrasound-anatomy/visits/abdomen-renal-obstruction/visit.json
uv run --with numpy==2.2.6 --with Pillow==11.3.0 --with scipy==1.16.1 \
  --with scikit-image==0.25.2 --with trimesh==5.2.0 python "$recipe" \
  --visit "$visit" --freeze "$replay/abd-inputs/frozen-s1233.json" \
  --reference "$replay/gate-abdomen-renal-obstruction/renal-reference.json" \
  --output "$FRESH_OUTPUT"
```

The historical Wave 5B authoring replay remains available from revision `23465228` with its original Wave 5A player export and batch bundle. That replay reproduced the initial declaration and reference witness byte-for-byte, and the gate rejected an altered left endpoint. [Registration declaration](visit.json)
