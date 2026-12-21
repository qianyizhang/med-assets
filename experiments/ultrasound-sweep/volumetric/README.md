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

## Mid-pregnancy detail fields

Run `run_volume_check "$V/mid_pregnancy.py" "$BUNDLE"` in the same shell with the [trunk and thigh masters](../../../models/pregnancy_mid_ultrasound/trunk-fit.md) and [extended surface fits](../../../models/pregnancy_mid_ultrasound/registered-fits.md) hydrated. This prints hashes for the new display meshes and three compressed fields. It reads the issued region without modifying it.

The [grid sampler](detail_grid.py) uses a 0.15 mm thigh grid and 0.20 mm chest and pelvic grids. The [local tissue corrections](thigh_context.json) select 345 cells by index and prior material on the exact issued field. They affect only the thigh mask. Protected cells retain the issued background. The pelvic grid owns the shared boundary with the chest. The vessel selectors remain internal to the field.

This replay checks registration and material assignment. Measurements and teaching approval remain separate.
