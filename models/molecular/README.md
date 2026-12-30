# Molecular reference models

Use the [owner record](asset.record.json) to select a specific structural
example. Each [Protein Data Bank](https://www.rcsb.org/pages/usage-policy)
deposit is CC0. Keep the accession, original attribution and limitations with
the copy. Retain the [Bio OS license](LICENSE) with preparation code.
The [film review](../../lessons/bio-os/README.md) concerns illustrations.
Deposited states supply no rates, trajectories or clinical predictions.

## Replay

From the repository root with hydrated Git LFS, Node 24, uv and Python 3.12,
run the following into a fresh directory. The command checks the deposits,
recipe evidence, generated content and authored groups. Use `--offline`
once both pinned Python environments are cached.

```sh
uv run python models/molecular/rebuild.py --output .artifacts/molecular-replay
uv run python tests/biological/test_payloads.py
```

The [cell](recipes/cell.txt) and [metabolism](recipes/metabolism.txt)
environments reproduce their original numerical pipelines. The 35 pinned deposits remain under
[source](source/) until external recovery is approved and verified.
Bio OS reads `source/2DN1.pdb` directly. Keep that file with the checkout.

To test the other 34 inputs from a fresh local restore, point `--deposits`
at the restored directory containing the deposit files. Both Node and
Python read that directory. A missing, modified or unhydrated input stops
the rebuild before it creates the output directory.

```sh
uv run python models/molecular/rebuild.py --offline \
  --deposits "$RESTORED/models/molecular/source" --output .artifacts/molecular-restored
```

The 29 structural outputs and
[one authored map](exports/r01/synthase.json) have distinct entry IDs.
Five large JSON payloads here use gzip. Replay compares decoded bytes.
The [selection](../../lessons/bio-os/selection.json) pins both the stored
bytes and the working copy. For new compressed exports use a single gzip
stream with empty filename and zero timestamp.

## Backbone traces

[Trace preparation](recipes/traces.mjs) selects model one, primary conformers and
continuous runs of alpha carbons, preserving chain order and deposited entity
numbers. Entries store integer tenths of an angstrom, with original orthogonal
X, Y and Z axes. Omitted residues leave gaps. Decode before applying display
alignment. For the ATP synthases subtract the authored origin, then map
(x, y, z) to (x, z, −y). The head faces positive Y on screen. The two
specimens have separate origins and polymer assignments.

| Source | Use and boundary |
| --- | --- |
| [6ZPO](https://www.rcsb.org/structure/6ZPO), Spikes, Montgomery & Walker | Bovine mitochondrial ATP synthase monomer, state 1. Retain IF1 in the reference. The active illustration omits IF1 and turns the ring and central stalk together. |
| [6FKF](https://www.rcsb.org/structure/6FKF), Hahn et al. | Spinach chloroplast ATP synthase, conformation 1. The head faces the same way on screen as the bovine example. The enzymes represent different specimens. |
| [5GUP](https://www.rcsb.org/structure/5GUP) and [1HRC](https://www.rcsb.org/structure/1HRC) | Pig supercomplex and horse carrier. Keep the separate deposits and heme landmarks. Any separation, placement and motion are explanatory. |
| [3JBT](https://www.rcsb.org/structure/3JBT) | Seven human and seven horse partners. Keep their positions in the reference wheel. |
| [3J9M](https://www.rcsb.org/structure/3J9M) | Mitochondrial ribosome. Preserve phosphorus runs for RNA entities 1, 2 and 55. The protein gap check splits Cα jumps over 4.7 Å, including 13 gaps in entity 85. The rule applies only to protein traces. |

## Other preparations

| Recipe | Coordinates and limits |
| --- | --- |
| [Crystal](recipes/crystal.mjs), [clock](recipes/clock.mjs), [core](recipes/core.mjs) | 1BNA atom positions in integer hundredths of an Å, 1TF7 markers in tenths and centered 2CV5 Cα and sugar paths in Å. The clock state does not define elapsed time. |
| [Metabolism](recipes/metabolism.py) | Twelve chain selections with local Cα runs in Å and smoothed envelopes. Membrane views use local +Y out. The 7KI0 comparison uses a fit to 6X18. See the explicit per-entry transforms and selected landmarks. |
| [Expression](recipes/expression.py) | The `spoke` in the expression set and `pore` in the reduced precursor use **nm**. All other packed surfaces in these sets use **Å**. Repetition completes a pore, and each isolated base or factor has its own alignment. Keep the separate close and cell scales. |
| [Globin and transferrin](recipes/surfaces.py), [oxygenated pose](recipes/oxygenated.py) | 2HHB supplies the reference chains and heme positions. Align 2DN1 to the same frame for a pose comparison. 3V83 supplies a separate envelope and iron landmarks. Coordinates are in Å. |
| [Motor](recipes/motor.py) and [fork](recipes/fork.py) | Surfaces in local Å. The motor wall is a dimensionless repeating relief scaled by 100. The fork consists of independent cutouts and an oriented six-part ring. The fitted arrangement is illustrative. |

[Packed surfaces](recipes/packed_surface.py) store base64 little-endian
int16 coordinate triples in hundredths of the declared unit and uint16
triangle triples. An optional third field holds one byte of occlusion per
vertex. After rounding, merge coincident points in first-occurrence order,
preserve the first shade, remove collapsed triangles and split a collinear
neighbor only when it covers the same patch. Reject inconsistent winding
or an open edge. Keep small disconnected components unless the underlying
selection justifies removal. Use the envelopes for shape at the reviewed
distance. They cannot resolve atomic contacts or individual binding paths.

[Admission, limitations and inspection evidence](../../lessons/bio-os/README.md)
