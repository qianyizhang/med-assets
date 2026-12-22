# Replay the closed ultrasound trials

The original Wave 1, 1B, 2A, 2B, 3A and 4 comparison commands run together in the detached repository tree below. This revision preserves the script bodies, input layout and linked evidence. Use the pinned Python and Blender versions from each packet.

```sh
git worktree add --detach .artifacts/ultrasound-historical-replay 15a6c428fe28c9d97d4dad0ead7e2494f35f9269
cd .artifacts/ultrasound-historical-replay
export PYTHONPATH="$PWD/src:$PWD/experiments/ultrasound-sweep${PYTHONPATH:+:$PYTHONPATH}"
```

This checkout also contains the browser scripts linked from the wave records, including the Wave 3A placenta and breast checks. The [Wave 0 audit](wave-0/README.md#reproduce-and-inspect) remains with its summary ledger.

Run the commands from the root of that checkout and keep their scratch outputs there or give them explicit absolute paths. Stage independent input files where the linked packet expects them. Hydrate the exact LFS inputs listed by the packet. Use the archived scripts together because some resolve their sibling modules, data and output paths from their own location.

| Packet | Inputs outside the checkout |
| --- | --- |
| [Wave 1 right kidney](wave-1/README.md) and [Wave 1B replay](wave-1b/README.md) | Public s1233 case, sealed Wave 0 and Wave 1 baseline deliveries, frozen NPZ and the Wave 1B focused browser identity for the final receipt. |
| [Left kidney](wave-2a/kidney-left/README.md) and [gallbladder](wave-2a/gallbladder/README.md) | s1233 and the original sweep inputs identified by each freeze. The two tests share the left kidney packet's commands. |
| [Liver](wave-2a/liver/README.md) and [spleen witness composition](wave-2a/spleen/README.md) | Exact case, dense and packed replays, original compact delivery, measured cuts, clay renders and browser captures specified by each comparison. |
| [Aorta](wave-2b/aorta/README.md), [right carotid](wave-2b/carotid-right/README.md), [left carotid](wave-2b/carotid-left/README.md) and [trachea](wave-2b/trachea/README.md) | The frozen s1233 or s1127 case and previous stage/final delivery for the relevant compound or single export. Trachea shares carotid freeze and IVC witness code. |
| [IVC](wave-2b/ivc/README.md), [portal vein](wave-2b/portal-vein/README.md) and [initial thyroid plates](wave-2b/thyroid/README.md) | Original staged sweeps, compact deliveries and packed/dense replays for the selected comparison. Use the corresponding archive's renderer and capture inputs. |
| [Wave 4 lighter meshes](wave-4-review/README.md) | Hydrated package-owned controls. The first command emits disposable candidates that the second command compares. |

The [adopted pancreas r02 exterior checks](wave-2a/pancreas/orientation-r02/README.md) and [adopted thyroid r04 bilateral checks](wave-2b/thyroid/surface-r04/README.md) identify their maintained commands separately.
