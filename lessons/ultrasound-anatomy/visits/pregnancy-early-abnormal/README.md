# Early pregnancy · Right tubal ectopic pregnancy

Run the [historical builder](https://github.com/qianyizhang/med-assets/blob/5af68c199e870b62150b834400df795bb250399d/experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/pregnancy-early-abnormal/build.py) from checkout `5af68c19` with the original Wave 5B inputs. The current tree retains the visit declaration for review.

The Wave 5D overlay uses the six original saved chapter links at frame 8. It keeps the modeled empty intrauterine cavity, right tubal pregnancy, and posterior fluid. The original saved sac width is 18 mm. The registered width rounds to 18.0 mm. CRL and embryonic rate remain unassigned.

| Saved chapter | Evidence |
| --- | --- |
| `ta-orientation` | External probe sits on the native maternal surface. The anterior bladder and uterine exterior retain the original plane. |
| `tv-location` | The internal approach reopens the empty uterine section with its original probe seat and crop. |
| `left-adnexa` | The left ovarian surface and its local follicles use the modeled left-sided boundaries. |
| `right-adnexa` | The right ovary is separate from the sac. The yolk-sac rim is visible within the tubal lumen. |
| `tubal-measure` | The original oblique screen chord follows maternal +X through the centre of the sac. Both caliper tips match their independent authored endpoints. |
| `posterior-pelvis` | The posterior cul-de-sac fluid retains its local relationship to the cervix. |

The [fitted package](../../../../models/pregnancy_early_abnormal_ultrasound/README.md) traces the exact r01 donor and early stage inputs. The right ovary and follicles use the corresponding left source meshes translated 78 mm right in the maternal frame. The bladder and native torso use their existing governed exports. The fitted ovary and sac have a 0.57 mm separating gap in 3D. Their saved sections remain separate in both planes and on adjacent frames. The tube is 3D locator context because the original sampler lacks a separately labeled tube contour.

The largest saved authored contour p95 is 0.154 mm. The separate outer sac endpoint errors are 0.004 and 0.011 mm. The new material labels agree with 99% of the original categorical pixels at each saved section. The stored labels use the original precedence where tissues overlap.

The transabdominal probe seats 3.78 mm along the original beam on the native torso at frame 8. The revised aperture excludes 25 background pixels from the 280 × 160 source-size crop. The posterior probe seats 2.23 mm back along the original beam at frame 8 to clear the modeled cervix. Its physical aperture reveals 41 tissue pixels along the top of the 280 × 160 source-size crop. The saved plane, crop and modeled fluid are preserved. The report gates both decisive chapters, so required right-sided geometry must load to present the registered impression.

## Replay

Run from the repository root in the pinned Wave 5 ultrasound environment with Python 3.12 and Node 24. Use the frozen Wave 5B manifest and a matching portable player. The builder checks the saved route bytes against the manifest, extracts the original case record, checks the ordered saved links, and samples the frozen acquisition. Use a fresh bundle and declaration destination for independent replay.

```sh
VISIT=experiments/ultrasound-sweep/worked_slicer/visits/wave-5d/pregnancy-early-abnormal
export PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/sites/anatomy-gallery/tools:${PYTHONPATH:-}"
python "$VISIT/build.py" "$WAVE_5B_MANIFEST" "$WAVE_5B_PORTABLE/ultrasound-player" \
  "$BATCH_BUNDLE" --visit "$BATCH_BUNDLE/early-abnormal-visit.json"
python "$VISIT/verify_fit.py" "$BATCH_BUNDLE/abnormal"
```

Compare the replayed parts and acquisition with [visit.json](visit.json). Check the `abnormal/accuracy.json` SHA-256 against `verification.referenceReplaySha256`. The bundle also contains the original label samples, matched label witnesses and the probe, lesion and donor fit checks. Verify the browser acquisition, mode toggle, report and missing-layer retry in the assembled candidate before qualification.
