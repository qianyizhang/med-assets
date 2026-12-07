# B-mode simulation pilot: registered thyroid mesh, right longitudinal view

This experiment renders a reproducible B-mode-like image from governed thyroid and nodule mesh assets in the repository. The mesh-backed path supersedes the earlier ellipsoid-only pilot when the Git LFS inputs are hydrated.

## Geometry inputs and provenance

| Input | Source | Role |
|---|---|---|
| Bilateral thyroid / isthmus | `models/thyroid_s1127/exports/r04/thyroid_gland.mesh` | CT-derived exterior |
| Irregular nodule | `models/thyroid_nodule_s1127/exports/r01/tr5-nodule.mesh` | Authored teaching lesion |
| Echogenic foci | `models/thyroid_nodule_s1127/exports/r01/echogenic-foci.mesh` | Seven authored intranodular solids |

The thyroid exterior is derived from TotalSegmentator v2.0.1 case s1127, under CC BY 4.0. The nodule and foci are authored teaching geometry, not findings established by that CT. The relevant asset records pin the exact SHA-256 hashes and common RAS transform.

The packed `.mesh` files are Git LFS objects. Before running the mesh-backed renderer, hydrate them:

```sh
git lfs pull --include="models/thyroid_s1127/exports/r04/thyroid_gland.mesh,models/thyroid_nodule_s1127/exports/r01/tr5-nodule.mesh,models/thyroid_nodule_s1127/exports/r01/echogenic-foci.mesh"
```

The renderer verifies the packed file structure and records each actual payload SHA-256 in the output metadata. It fails clearly if any input is still an LFS pointer.

## Selected view and coordinate registration

- Case: s1127 thyroid with authored right mid-lobe teaching nodule.
- View: right mid-lobe longitudinal section.
- Coordinate convention: RAS millimetres.
- Plane: RAS X = 20.2 mm.
- Lateral image axis: positive RAS Z, centered at 267.3 mm.
- Depth image axis: anterior-to-posterior, positive-to-negative RAS Y.
- FOV: 48 mm lateral × 40 mm depth.
- Pixel spacing: 0.15 mm.
- Probe: linear, 12 MHz, 38 mm aperture, 22 mm focus.
- Seed: 42.

The plane and center follow the nodule asset record's authored reference center (20.2, 162.5, 267.3) RAS mm. The anterior-most thyroid mesh intersection defines the scan depth origin, with a 10 mm procedural superficial-tissue offset. This is an explicit educational acquisition assumption, not a measured skin-to-gland distance from the CT.

## Mesh slicing

`src/ultrasound_sim/geometry.py` reads the repository's packed mesh format, applies the exact asset-record voxel-to-RAS affine, intersects each triangle mesh with the selected RAS-X plane, stitches the intersection segments into closed contours and rasterizes those contours using an even-odd fill rule.

The thyroid mask defines the gland boundary. The nodule mask overrides the thyroid label. The foci mask is rendered as a high-backscatter inclusion. The renderer does not approximate these three boundaries with ellipsoids in the mesh-backed path.

Skin, fat and strap muscle remain procedural because the selected mesh package does not contain those superficial layers. Their dimensions and material appearance remain explicit assumptions.

## Reference image

The qualitative appearance target is [Thyroid ultrasound 110322134324 1347260.jpg](https://commons.wikimedia.org/wiki/File:Thyroid_ultrasound_110322134324_1347260.jpg), by Nevit Dilmen, CC BY-SA 3.0. It is used only as a visual reference; no reference pixels are sampled or composited into the synthetic image.

See [reference provenance](references/thyroid-nodule.json).

## Run

From the repository root, after hydrating the three LFS inputs:

```sh
uv sync
uv pip install -r experiments/ultrasound-simulation/requirements.txt
PYTHONPATH=src uv run python experiments/ultrasound-simulation/render_thyroid.py
PYTHONPATH=src uv run pytest -q src/ultrasound_sim/tests
```

The runner writes `bmode.png`, `display.png`, `envelope.npy`, `segmentation.npy`, `metadata.json` and `metrics.json` under `results/thyroid-right-long-nodule/`.

The checked-in v0.2 ellipsoid preview and metrics are historical and must not be interpreted as output from the new mesh-backed geometry path. A mesh-backed preview is pending execution against the hydrated LFS payloads.

## Image formation

The current native renderer still uses a deterministic complex scatterer field, tissue-dependent effective scattering/attenuation, an approximate coherence kernel, interface echoes, depth gain and log compression. The mesh replacement improves the macro-anatomical boundary conditions; it does not turn the native backend into a calibrated RF or full-wave simulator.

The foci are modeled as bright backscatter inclusions for teaching visualization. Their geometry does not imply clinical echogenicity, diagnosis or risk.

## Evaluation and limitations

The synthetic test fixture verifies packed-mesh decoding, affine transformation, plane intersection and contour rasterization. The thyroid-specific evaluation checks remain qualitative display-intensity and reproducibility checks.

A mesh-backed render has not yet been produced in this environment because the actual Git LFS payload bytes were not available to the connected repository reader. The code path is configured to require those hydrated assets rather than silently falling back to the ellipsoid scene.

No sonographer review, physical-phantom calibration or clinical validation is claimed. The next validation step is to render the hydrated meshes, inspect the actual section contour against the repository's orthogonal asset-review evidence, then tune the scan origin and superficial layers before comparing the PSF against Field II/MUST or k-Wave.
