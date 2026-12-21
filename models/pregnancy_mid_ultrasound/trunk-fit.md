# Inspect the 20-week assembly

The [trunk](trunk-fit-r01.json) and [thigh](../pregnancy_mid_biometry_worked/thigh-fit-r01.json) share the fetal envelope and amniotic cavity by exact export identity. The 23 trunk masters and four thigh masters are project-authored comparison inputs. The earlier stage models cannot supply these coupled internal surfaces through a rigid transform. Keep the existing teaching models and measurement holds.

The packed meshes are already in maternal RAS millimetres. The positive axes point right, anterior and superior. Use the frame in each recipe without applying the older scene scale. The assembly starts at the packed masters. It does not reproduce the original sculpting steps.

## Check the corrections

Use the [corrected surfaces](trunk-fit-r02.json) for further testing. Retain the initial meshes for the crossing check. Six transverse face pairs shared individual vertices and escaped the first intersection screen. The correction moves one vertex per surface just inside the opposing plane while preserving all triangle indices.

| Part | Vertex | Displacement | Crossing pairs before → after |
| --- | ---: | ---: | ---: |
| Mitral plane | 366 | 0.001072 mm | 2 → 0 |
| Tricuspid plane | 869 | 0.003820 mm | 2 → 0 |
| Fetal envelope | 3761 | 0.011626 mm | 2 → 0 |

Run the [surface check](check_trunk_fit.py) from the repository root with the project installed, hydrated Git LFS and the prepared scientific cache. The [reader](owner_inputs.py) verifies the stored bytes and replays the corrections. The check independently computes each projection and tests all 30 surfaces, including triangles that share a vertex.

```sh
UV_CACHE_DIR="${US_SCIENTIFIC_CACHE:-$HOME/.cache/uv}" \\
  uv run --offline --no-sync --with scipy==1.18.1 --with numpy==2.5.5 \\
  --with pymeshlab==2025.7.post1 --with trimesh==5.2.0 \\
  python -B models/pregnancy_mid_ultrasound/check_trunk_fit.py
```

Passing this check establishes individual surface integrity. Inter-part clearance, valve recognition, situs and measurements require separate evidence.
