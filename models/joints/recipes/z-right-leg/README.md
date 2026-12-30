# Shared Z-Anatomy right leg

Use one evaluated [native source](../../../../sources/datasets/z-anatomy/joint-regional-studies/external-source-map.json) for the [knee](../../exports/z-knee-r01/README.md), [posterior hip](../../../peripheral_nerves/exports/sciatic-hip-r01/README.md) and [calf and Achilles study](../../../../assemblies/musculoskeletal-teaching/2026-10-23/README.md). The historical preservation records describe the earlier exports. This recipe adds a source replay for the knee. It leaves every issued GLB in place.

With the pinned Startup.blend and Blender 4.3.2, run from the repository root.

```sh
blender -b --factory-startup --disable-autoexec --threads 4 --python-exit-code 1 \
  --python models/joints/recipes/z-right-leg/build.py -- --source /path/to/Startup.blend --out /tmp/leg-new
blender -b --factory-startup --disable-autoexec --threads 4 --python-exit-code 1 \
  --python models/joints/recipes/z-right-leg/verify.py -- --source /path/to/Startup.blend
```

The femur supplies the knee and hip. The tibia and fibula supply the knee and calf. The knee keeps baked world-space triangulation and smooth shading. The calf triangulates before baking. Keep the first winding of each opposed duplicate face on the medial gastrocnemius. Preserve the different tibial diagonal in each delivery.

The [verifier](../../../../tools/verify_z_limb.py) checks the hip and calf byte for byte. For knee replays it compares materials, transforms and oriented corners within 0.0001 mm for positions and 0.0003 for normal vectors. A disposable 0.1 mm change to each shared bone must reach precisely its consumers on reimport. Wrong inputs, partial exports and existing output directories must fail safely.

Keep Z-Anatomy CC BY-SA 4.0 and historical BodyParts3D / DBCLS credits. Preserve the [knee limits](../../exports/z-knee-r01/README.md), the hip’s omitted soft tissues and the conditional tendon seam. No attachment or motion validation is implied.
