# Bilateral s1127 thyroid display torso

This is the historical bilateral fit. Replay it at `142bf30a`. The [shared neck recipe](../s1127-shared-r01/README.md) owns the current four-sweep exterior.

One fitted BodyParts3D exterior is shared by the left and right standalone thyroid sweeps. Use it to locate the modeled linear probe below the chin and relate the rectangular plane to the thyroid at saved frames 0, 12, and 48. The exterior illustrates the s1127 contact window. The thyroid and other structures come from the separate exact case pins. Facial anatomy, ultrasound acquisition fidelity, tissue mechanics, and clinical interpretation are outside the torso review.

[Inputs](inputs.json) pin the original CT, C7–T4 and first/second rib landmarks, modeled acquisition and BodyParts3D donors in the native s1127 affine. The ten-pass recipe keeps the original outside bounds, seams, shoulder region and both apertures, and preserves the incident surface of the donor chin band. It tests new face area in the coordinates the packed mesh stores. The reviewed packed result has 114,544 triangles and 2,082,536 bytes. The 150,000-triangle and 4 MB caps pass. The soft 50,000-triangle and 1.5 MB comparison triggers remain exceeded.

Run from the repository root with the scientific runtime for the thyroid sweep and Blender commit `fab76e95306d`.

```sh
PYTHONPATH="$PWD/experiments/ultrasound-sweep:$PWD/src" \
  uv run python models/skin/recipes/s1127-thyroid-bilateral-fit-r01/rebuild.py \
  --case /absolute/path/to/s1127 --work /absolute/path/to/fresh-output \
  --blender /absolute/path/to/Blender
```

Expect the [governed torso](../../exports/s1127-thyroid-bilateral-fit-r01/torso.mesh) SHA-256 `f4f2dae1c06883d70a34b3b0858d93f8803effda00447530afda9bb6b7b78cb9`. The recipe compares all 17 aperture hits for each of 49 poses on both sides and writes the decoded displayed-body measurement beside the exact export. The ordinary thyroid build measures the same emitted body for governed pins and keeps the original fit diagnostics for legacy inputs. The worked left and right readers keep the original `8757b666833f9df2f44611af5f5b1b78122481165dfe3b91d7263c195e9c0e60` mesh from the thyroid-right Discovery archive.

[Matched saved views and contact evidence](https://github.com/qianyizhang/med-assets/blob/470bbfe4c5cadde2954a7f9d920600e84323c57a/experiments/ultrasound-sweep/development/asset-reviews/thyroid-torso-wave-5a/reviews.json)
