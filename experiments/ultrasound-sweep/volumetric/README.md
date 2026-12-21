# Regional volume replay

Use the repository root, Python 3.12, a C compiler and the prepared scientific cache. Hydrate the two pregnancy owners and their source meshes with Git LFS. Set `BUNDLE` to the installed v0.2 bundle directory containing `manifest.json`. All checks read local inputs.

```sh
V=experiments/ultrasound-sweep/volumetric
export PYTHONPATH="$PWD"
export UV_CACHE_DIR="${US_SCIENTIFIC_CACHE:-$HOME/.cache/uv}"
run_volume_check() {
  uv run --offline --no-sync --with numpy==2.5.5 --with scipy==1.18.1 \
    --with scikit-image==0.26.0 --with trimesh==5.2.0 python -B "$@"
}
run_volume_check "$V/test_raster.py"
run_volume_check "$V/gestation.py" "$BUNDLE"
```

The [raster tests](test_raster.py) check axis order, the exterior boundary, triangle distance and invalid input rejection. The [gestation check](gestation.py) regenerates [spinal echoes](../../../models/pregnancy_first_normal_worked/spinal_echoes.py) and the [maternal bladder](../../../models/pregnancy_late_ultrasound/maternal_bladder.py). It verifies each registered export in scene units, checks the original placement in millimetres and requires each native field to reproduce the issued bytes before applying its replacement. It prints the new mesh, volume and metadata hashes without writing into the installation.

These are provisional comparisons. Keep the current teaching selections and measurement holds.
