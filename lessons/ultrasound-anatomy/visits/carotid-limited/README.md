# Wave 5C limited carotid duplex

Run the offline authoring commands below from revision `23465228` with the recorded input bundles.

Open the limited visit at its 23 original saved frame-14 links. The registered player uses the accepted bilateral Z-Anatomy models and the original authored signal anchors for the visible gates. The case impression, limits and source reading remain those of the frozen exercise. The usual 29-frame chapters retain frame 14 as their saved evidence. The two limited chapters compare a left anterolateral attempt with a posterolateral repeat. Both withhold distal left ICA color and PW measurements. The visit withholds the left ICA/CCA ratio. [Visit declaration](visit.json) · Candidate receipt (`README.md`, historical)

Both attempts aim at one high distal ICA center in the native atlas at RAS `[-14.08, 20.42, 1582.00] mm`. The saved bearings are 84° and 105° from anterior toward patient left. The earlier standalone distal station uses a more inferior accessible window. Both limited probes seat on the exact governed contact skin and reproduce the first external hit on the display skin. The native mandible returns before the protected distal-wall and gate points. A 0.25 mm acoustic barrier samples the left mandibular surface with a bounded crop. The original mandible stays separately visible in the 3D scene, including its source seams. The raster and part coordinates use an explicit 0.25 mm unit with the same physical RAS placement. [Duplex chapter scope](https://github.com/qianyizhang/med-assets/blob/d93db10618e655842e2739984d81ef7f5ebada44/records/campaigns/ultrasound-refinement/wave-5c/batch-2.md) · [Exact governed mandible](../../../../models/duplex_neck_z_anatomy/README.md)

The same gate geometry produces a modeled signal in a diagnostic replay with the barrier removed. The delivered views suppress signal and tissue color through the shadow. This technical control leaves the normal learner report ungraded for the distal left ICA. The acoustic barrier and authored Doppler behavior remain proposed exceptions for lead decision.

## Replay

Run in the pinned scientific sweep environment with the repository package installed. Add `experiments/ultrasound-sweep`, its `carotid-survey` directory, and `worked_slicer/visits/wave-5c` relative to that sweep root to `PYTHONPATH`. `author.py` takes the batch evidence directory and optionally a different declaration output. It uses the accepted 5C-2 stage and pinned extracted atlas by default. The evidence directory contains the raw barrier and native proof needed for assembly.

```sh
python experiments/ultrasound-sweep/worked_slicer/visits/wave-5c/carotid-limited/author.py \
  .artifacts/wave-5c-bundles/batch-3/carotid-limited
```

After assembling the opt-in candidate, pass its `ultrasound-player` root, this folder’s `visit.json`, the bundle’s `window-proof.json`, and an output JSON path to `node verify-windows.mjs`. It checks all limited frames and both modes through the emitted mesh sampler and Doppler decorator. [Authoring](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/experiments/ultrasound-sweep/worked_slicer/visits/wave-5c/carotid-limited/author.py) · [Runtime check](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/experiments/ultrasound-sweep/worked_slicer/visits/wave-5c/carotid-limited/verify-windows.mjs)
