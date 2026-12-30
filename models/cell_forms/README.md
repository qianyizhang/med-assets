# Schematic cellular forms

The [package](asset.record.json) supplies pure functions in right-handed scene
units. X runs across the section, Y up and Z toward the viewer in the default
view. These shapes have no measured size, kinetics or patient registration.
Film Studio owns tessellation, materials, staged movement and framing. The
[MIT license](LICENSE) travels with this code adapted from Bio OS.

## Mitochondrion

[The section](exports/r01/mitochondrion.mjs) exposes two shells and a continuous
cut rim. Evaluate `shell(layer, u, v)` at layers 0 and 1, with u and v in
[0, 1]. Use `cut(layer, turn)` between the two edges. Sample each
`fold(j, u, v)` for j from zero to `foldCount - 1`. Both ends root on the
inner wall. The thirteen illustrative folds leave an open matrix for the
enlarged DNA loop. This cut surface is for illustration. It does not encode a
sealed volume or a measured crista junction. The central film's section
continues into its own enlarged working patch.

## Red cell

[Two radial profiles](exports/r01/red-cell.mjs) share one origin. For a
meridian parameter t in [0, π], use r = sin(t) and axial height
cos(t) × profile(r). Revolve around the cell axis. `restingHeight` follows
the [blood cell study](../blood_cell_study/) and supports the lifecycle
close-up. `flowHeight` keeps the dimple legible on smaller cells in the
metabolic films. The traveling deformation and vessel remain with the shot.

## Membrane and cell contacts

- [Membrane](exports/r01/membrane.mjs) supplies a patch between two slot
  edges. For u and v in [0, 1], s = −1 and +1 select the two faces along
  local Y. Give `fusionProfile` a positive scale and poses in [0, 1]. Mirror
  its 65-point section, joining at `join` only when the aperture is visible.
  The slot, junction and apparent thickness illustrate access and fusion.
- [Packed cell](exports/r01/packed-cell.mjs) returns the radial extent for
  each unit direction. Supply cell centres, radii, sampled vessel clearances,
  fullness and optionally a front plane in the same frame. This is a soft
  fit. Check the *rendered* extremities for exposed vessel ends, collisions
  or a blocked opening during each new pose.

These functions are the editable exports. Render them with the Studio
adapter and run the [consumer checks](../../lessons/bio-os/README.md)
after changing either side.
