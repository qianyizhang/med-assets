# Worked carotid duplex · normal

Run the offline authoring commands below from revision `23465228` with the recorded input bundles.

The opt-in visit preserves all 22 saved chapters at frame 14. It uses the bilateral Z-Anatomy RAS millimetre frame from Wave 5C-2. Each transverse sweep follows the tracked CCA into the two corrected daughter branches. The saved bifurcation sections identify ICA and ECA separately. The long-axis chapters use the registered CCA, fork and ICA sections. The ipsilateral internal jugular vein appears as separate 3D context where the saved plane crosses the source. Its open terminal rings are preserved. Each chapter seats the probe on the sealed atlas skin and displays the matching outer skin. [Wave 5C-2 registration](../../../../records/campaigns/ultrasound-refinement/wave-5c/batch-2.md) · [Visit](visit.json)

Each side has a separate bulb color view and six centered PW samples. Color is confined to the selected lumen within the acquisition's field. The left bulb uses the registered 70° color-only window. Neither bulb produces a PW measurement. The modeled Doppler envelope preserves each original PSV and EDV. Registered PW beam-to-flow angles are 60°, two to seven degrees above the original schematic labels. Vertebral flow remains cranial on both sides. Its signed shift is away from the probe at the saved windows.

| Side | Qualified distal CCA | Strongest eligible ICA | ICA/CCA PSV ratio |
| --- | ---: | ---: | ---: |
| Right | 72 cm/s | 84 cm/s, proximal ICA | 1.17 |
| Left | 76 cm/s | 92 cm/s, proximal ICA | 1.21 |

The saved normal finding is preserved. Directional color, modeled velocity and flow phase are proposed for the 14 exact signal chapters. The transverse sweeps use real tracked poses. The other chapters retain their registered saved view during playback. [Independent cut evidence](../../../../.artifacts/wave-5c-bundles/batch-3/carotid-normal/normal-accuracy.json) · [Signal replay and original anchors](../../../../.artifacts/wave-5c-bundles/batch-3/carotid-normal/normal-signal.json)

The independent fork oracle rejects opposite-side anatomy, a swapped daughter branch and a proximal CCA plane on each side. The final emitted renderer produces separate ICA and ECA section colors that match the corresponding legend swatches. The focused Chromium run before the tint correction also checked all 22 saved links, both report ratios, four missing-mesh retries and three ordinary control chapters. [Geometry controls](../../../../.artifacts/wave-5c-bundles/batch-3/carotid-normal/decisive-geometry.json) · [Section tint evidence](../../../../.artifacts/wave-5c-bundles/batch-3/carotid-normal/fork-tint.json) · [Focused Chromium receipt](../../../../.artifacts/wave-5c-bundles/batch-3/carotid-normal/candidate/verification/browser.json)

## Replay

From the repository root, use Node 24 and the project Python 3.12 environment. The replay verifies the exact Wave 5C-2 survey payload, AssetKit route bindings and raw atlas extraction inputs. It repeats the accepted daughter separation from the raw atlas, intersects meshes independently of the browser slicer, and compares both contour directions at every saved plane. It checks the whole centered PW gate against the independent chord. The largest contour p95 was under 0.001 mm, and the smallest centered PW wall clearance was 0.87 mm. The canonical normal case has no saved geometric caliper marks.

```sh
sweep=experiments/ultrasound-sweep
wave="$sweep/worked_slicer/visits/wave-5c"
export PYTHONPATH="$PWD/$wave:$PWD/$sweep/carotid-survey:$PWD/$sweep${PYTHONPATH:+:$PYTHONPATH}"
normal_replay="$(mktemp -d)/carotid-normal"
uv run --with numpy==2.2.6 --with scipy==1.16.1 --with scikit-image==0.25.2 \
  --with Pillow==11.3.0 python "$wave/carotid-normal/author.py" "$normal_replay"
cmp "$normal_replay/visit.json" "$wave/carotid-normal/visit.json"
```

The atlas binding and scene authors for the limited and plaque visits can reuse `CarotidSources` in [carotid_base.py](../../../../experiments/ultrasound-sweep/worked_slicer/visits/wave-5c/carotid_base.py). Its `normal_chapter` method returns a chapter and its source station metadata. `verify` accepts the authored chapters and that metadata keyed by chapter ID. For a new governed variant, `register` additionally requires the separately authored reference geometry in the same frame.
