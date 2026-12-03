# Opt-in Worked slicer

The overlay assembles declared Worked visits over a pinned Gallery player in a fresh directory. The [thyroid-normal declaration](../../../lessons/ultrasound-anatomy/visits/thyroid-normal/visit.json) covers the six approved chapters. The [trial record](../../../records/campaigns/ultrasound-refinement/wave-5b-trial/README.md) owns the evidence and approval scope.

Replay the historical overlay commands from the matching batch revision and its Wave 5A Worked receipt. The example below uses the original declaration path in that checkout. The canonical checkout uses the [canonical Worked pack rebuild](../gallery-worked/README.md#rebuild-the-canonical-local-packs) with the retained accepted overlay and verification.

The migrated breast survey, limited breast and axillary-node visits keep the original batch witness in `evidence`. Their `verification.referenceReplaySha256` pins the complete numerical witness for the qualified shared exterior on the saved planes. The replay checks both digests.

Use Node 24 and the [sweep replay environment](../README.md#replay). Accuracy verification also uses NumPy 2.2.6, SciPy 1.16.1, scikit-image 0.25.2 and Trimesh 5.2.0. Keep the local trial bundle and its pinned CT reference inputs available. The offline repository tests use synthetic media and run with the ordinary project dependencies.

```sh
export PYTHONPATH="$(pwd)/experiments/ultrasound-sweep:$(pwd)/sites/anatomy-gallery/tools${PYTHONPATH:+:$PYTHONPATH}"
release=.artifacts/ultrasound-wave5-b7-production/packed/release
visit=experiments/ultrasound-sweep/worked_slicer/visits/thyroid-normal/visit.json
bundle=.artifacts/wave-5b-trial
output=.artifacts/wave-5b-thyroid-overlay
uv run --with numpy==2.2.6 --with Pillow==11.3.0 python -m worked_slicer.overlay "$release" \
  --manifest-sha256 e4d2b3236c8d852bf07942a893ff6adcd6ef882ae41aba7ccab7a4db108beb49 \
  --visit "$visit" --bundle "$bundle" --output "$output"
uv run --with numpy==2.2.6 --with Pillow==11.3.0 --with scipy==1.16.1 \
  --with scikit-image==0.25.2 --with trimesh==5.2.0 python -m worked_slicer.verify_overlay "$output" \
  --release "$release" --visit "$visit" --bundle "$bundle"
```

- Repeat `--visit` on both commands for a cumulative overlay. Supply `--batch-bundle` on both commands for declarations with batch-local pins. Shared served routes accept identical pinned bytes and reject conflicting bytes. Pass `--portable` to the assembler with the path to a prior `ultrasound-player` export to reuse it. The assembler verifies both packed and portable inputs against the independent manifest pin.
- An opt-in visit can identify held chapters explicitly. The tour opens their original acquisition at the same saved address and labels the hold. The browser gate separately compares those saved scans with the frozen baseline.
- A visit declaration pins its AssetKit meshes and local media, describes the acquisition and saved caliper lines for each chapter, and lists scoped approvals. Its `acquisition.js` provides the visit renderer. Shared scripts handle the player controls and report readout.
- `routes.json` records the exact served bytes. `overlay-receipt.json` binds the selected visits, changed routes and frozen Worked receipt. `verification/verification.json` records native accuracy, saved playback, missing-mesh retry, control chapters and idle scan timing.
- Serve the output over loopback on port 8875 to open the selected chapters from [Workbench Coverage](../../../sites/workbench/README.md#opt-in-worked-coverage).
