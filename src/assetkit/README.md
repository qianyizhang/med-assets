# AssetKit

Find a reusable 3D export, check the exact file and trace its consumers before changing it. Use the [AssetKit glossary](GLOSSARY.md) to interpret statuses and decisions. See [design and ownership](DESIGN.md) for package boundaries and [the metadata fixture](pilot/README.md) for a self-contained example.

## Quickstart

From the [prepared checkout](../../README.md#local-checkout), trace one export to its readers.

```sh
uv run assetkit find liver
uv run assetkit show anatomy:s1233:liver-window@r02:liver
uv run assetkit impact anatomy:s1233:liver-window@r02:liver
uv run python tools/verify.py retained models/liver_s1233/exports/r02/liver.mesh
uv run assetkit validate --strict
```

`find` includes undeclared files. Only declared exports can satisfy a consumer pin. Check the [sweep](../../experiments/ultrasound-sweep/abdomen-tracks.json) for the selected revision and its [package](../../models/liver_s1233/asset.record.json) for identity and placement. Use `uv run assetkit --help` and `uv run assetkit COMMAND --help` for the [current commands](cli.py).

A bundle preserves one item per runtime use, including its transform. Totals count each pinned export once. Check each item’s storage status and digest before runtime use. R2 projections include demand from exact maintained selections. The transport owner controls upload admission.

Use the [lifecycle audit](../../reviews/ultrasound/README.md#review-lifecycle-and-replay) to distinguish saved limitations from open checks. `archiveMatches` lists frozen playback paths with the same size and digest. This evidence does not identify a current reader or verify archive availability.

The [selected Guides index](../../reviews/ultrasound/README.md#trace-guides-inputs) and Worked visits appear in `impact`. Check `stage` on each pin. `regional-source` identifies input geometry, `display` and `contact` identify matching pack members, `upstream` follows package recipes and `acquisition` traces the prior reference. `replay` identifies a preserved Worked visit or [standalone sweep](../../experiments/ultrasound-sweep/README.md#replay). Replay pins still participate in validation and dependency tracking. They contribute no runtime loads to `bundle`, `economy` or the R2 sync plan. Every runtime consumer uses the same default hard cap of 12 distinct exports. Only the owning player determines which parts appear at a stop. Pack downloads have their own byte accounting.

Gallery Library entries and recipe inputs appear in `impact`. A candidate Library route can list several downloads without loading any of them. The [Gallery release guide](../../docs/gallery/asset-library.md#making-a-release-selection) describes how to update those bindings.

[Bio OS](../../lessons/bio-os/README.md) uses prepared display files and upstream recipe inputs. Run `uv run assetkit impact anatomy:pdb:6zpo@r01:traces` to find its copy and rotary grouping. Follow the copy in Film Studio for affected films. A saved inspection shows a specific use and angle. It grants no qualification.

## Local library

Run `uv run assetkit serve` for the [local viewer](../../sites/assetkit/README.md). Use `uv run assetkit library` for JSON, `uv run assetkit audit` for unregistered files, findings, promotion checks and source decisions, and `uv run assetkit inventory --lifecycle retained` for stored revisions. Declared bytes count export keys. Checkout bytes count each local path once. Both JSON views include the same `plan` of registered pairs, saved consolidations and outstanding issues. Gallery pins carry the exact route roles under `contexts`. A recommended route can depend on a retained revision.

Run `uv run assetkit similar --maintenance` to check source bindings and decisions. Add `--verify` with hydrated models to test the recorded geometric relationships. The `sourceOnly` count covers explicit source commitments without a confirmed surface match. A motion plan checks the input identities separately from its Blender replay. Run the [owner checks](../../reviews/asset-similarity/README.md#shared-source-without-a-surface-match) separately for source rebuilds and edit propagation. Inventory’s legacy JSON field `nearDuplicates` groups similar names. Use `similar --verify` to measure surfaces.

## Check reuse before registration

Use `uv run assetkit reuse <repository-relative-file>` with a GLB or packed mesh. Add `--base <asset>@<revision>:<export>` to include a known donor. Inspect [similarity evidence](../../reviews/asset-similarity/README.md) before deciding whether to reuse a named part or create a variant.

## Check a registered assembly

Use [occupancy](occupancy.py) with any set of coexisting, independently sampled parts. Use [solids](solids.py) for a separate check on closed triangle surfaces. These are optional scientific readers. The [regional audit](../../experiments/ultrasound-sweep/volumetric/README.md#inspect-the-current-study) includes environment setup, tests and a complete consumer. Neither reader changes a package, selection or assessment.

Register the inputs to one [shared frame](../../GLOSSARY.md#anatomy-and-spatial-alignment) first. Keep each role separate before applying material precedence. In Python with NumPy and SciPy, two boolean masks from the same stack can be compared directly.

```python
import numpy as np
from assetkit.occupancy import Grid, Occupancy, compare, components

grid = Grid("demo", dims=(7, 5, 3), spacing=(0.5, 0.5, 1.0))
left = np.zeros(grid.dims[::-1], dtype=bool)
left[1, 2, 1:4] = True
right = np.roll(left, 2, axis=2)
a = Occupancy.from_mask(grid, "first", left)
b = Occupancy.from_mask(grid, "second", right)
assert components(a.mask).connected
assert compare(a, b).check("separate") == "review"
assert compare(a, b).shared.cells == 1
```

- **Grid.** Origin is the first cell center in XYZ millimetres. Arrays are ZYX. `contacts(grid, masks)` compares all pairs in a name-to-mask mapping. Use `a.interface(b)` to find cells of A sharing a cell or a face with B. An interface alone cannot establish penetration.
- **Questions.** `inside` tests the first mask within the second. `intersect` and `separate` test shared centers. `single-join` expects one connected intersection. Empty inputs are unavailable. A single join that depends on including edge or corner neighbors is sensitive. Read both component lists for thin or multipart structures.
- **Solids.** With Manifold3D, pass the same registered XYZ millimetre frame, vertex array and triangle indices to `Solid.from_mesh`. Use `measure(a.intersection(b)).mm3` for two solids. A net volume includes signed voids. Do not infer anatomical validity from closure, or fill open surfaces to make a test run.

Use [`compare_relationship`](anatomy/relationships.py) to compare a single expectation in one registered case. Supply two `Measurement` records in the same frame and grid. Measure the prohibited portion only (intersection, escaped interior or contacts outside the protected site). Include source pieces, both adjacency counts, a location signature, exposure keys and the state of the join. A missing operand or incomparable grid leaves the check unverified. [Guides](../../records/campaigns/ultrasound-relationship-repairs.md) supplies one set of domain rules and evidence requirements.

The caller owns expectations, tolerated seams, case membership and interpretation. Keep source, grid and visible evidence distinct. A change to a shared input can affect other uses even when a particular cut misses the original intersection.

## Propose an assembly fit

Use the experimental [calibration library](calibration/__init__.py) for a finite, reversible search on registered copies. The [small examples](tests/test_calibration.py) run without asset downloads. NumPy suffices for points, distances and transforms. Closed-solid rules need Manifold3D. Adding an independently sampled grid also needs SciPy. Use the [scientific setup](../../experiments/ultrasound-sweep/volumetric/README.md#inspect-the-current-study) and run `run_occupancy -m pytest src/assetkit/tests/test_calibration.py` for the full suite.

1. Verify each input with `Source(id, BytePin(sha256, size), raw)`. Decode it once into a shared `Frame(id, subject, coordinates)` with an evidenced `CoordinateFrame` in millimetres. The caller owns the transform from native axes. Give each [Part](calibration/model.py) its name, vertices, triangles and affected uses.
2. Supply a separate `State` for each case or pose. Declare the relationships and protected neighbors explicitly. `Pair` checks separation, containment or an attachment inside a fixed box. Its optional grid sampler must return an independent [Occupancy](occupancy.py) for each current part. `Site` tests distance to each named triangle surface. A point can still lie on a cap that slid sideways. Protect the center or ring with `Fixed`, `Dimension` or a caller-measured `Metric` as well.
3. Call `report = calibrate((state,), (motion,))`. Each [Motion](calibration/motion.py) links its members across states. Declare offsets in mm, rotations in degrees or axis factors about an explicit pivot. Each changed scale axis needs positive bounds and supporting evidence. Scale and local cubic tapers require stretch limits. Test important dimensions separately.

Choose the measurement that could actually disprove the fit.

- For an open surface, use [`surface_contacts(first, second)`](calibration/surfaces.py) to get intersecting or touching triangle index pairs, including coplanar contact. A `Metric` can count them. Check closed interiors separately. A contained object can have zero surface crossings.
- For separate parts on one grid, `first_mask.neighbors(second_mask)` counts distinct cell pairs that meet at a face, edge or corner. `first_face` gives flat indices into the original ZYX grid. A lumen can have zero shared centers and still look connected to its neighbor. Set `Pair("channels", "artery", "vein", require_face_gap=True)` where a face connection would be misleading. Other separation checks report adjacency without enforcing a gap. Check the composited labels again after material assignment.

Read `report.trials[0]` for the original. A passing original returns `unchanged` immediately. For `proposed`, inspect `report.trials[report.selected]` and the fitted copies in `report.result`. Every enforced rule must pass in every state. Among passing options the order is fewest affected uses, fewest parts, least peak movement, least peak stretch deviation, then declaration order. If use IDs are omitted the containing state counts as one use.

A bad declaration raises `ValueError`. Missing evidence yields `unverified`. A `contradiction` includes a distance witness against the declared translation bound. `no-proposal` describes only the tested choices. Review flags and residuals remain in each trial. Original files stay untouched. Recheck the actual export, neighboring sites and all affected uses before adoption.

## Inspect a teaching review

Use the export key to see the task, scores and evidence attached to the exact file.

```sh
uv run assetkit show anatomy:hra:liver@r02:teaching-economy
uv run assetkit show ultrasound:sweep:liver:liver
```

The HRA review asks the learner to locate the posterior bare area. The s1233 liver sweep asks the learner to orient the oblique portal view at frame 12 and relate the liver section at frame 48 to the deeper inferior vena cava. Each assessment applies to its own geometry, task and rubric. The Gallery starting file is an editorial selection. Asset qualifications require an explicit decision.

AssetKit discovers mesh-bound workbench reviews by the SHA-256 of a native packed export. Inspect the export with `show` or `impact` to see the scores, rubric, image identities and any chapter fingerprint. A held candidate can have a verified export and a review with no active consumer. The [workbench](../../experiments/ultrasound-sweep/README.md) owns the review collection.

Run `uv run assetkit review check` to validate the maintained teaching register and scorecard. The [promotion guide](../../docs/guides/teaching-assessments.md) covers preview, apply and recovery.

## Register a package

1. Write the owner record with explicit IDs, source references, and stored coordinate conventions. A revision frame may also apply to its exports. Give an export its own frame when storage uses a different convention. Declare known axes and units in `frame`, link its evidence, and keep patient or source identity separate. An `unverified-frame` names the matching issue from the record's `unresolved` list. Use the [record contract](DESIGN.md#record-contract) for the allowed conventions and placement rules.
2. Preview `sync` and review the changes, input fingerprints, and affected readers. Apply using the returned `planToken` or the Python functions `plan_record_sync()` and `apply_record_sync()`. Identical token reuse preserves the installed bytes. Sync rejects changes to a pinned export, the reviewed record, or its observed inputs. The metadata fixture still supports its `assets.json` sync command.
3. Run `check-port` with an expected identity from the package assignment or an existing owner pin. Supply repeatable `--selector` flags and `--triangles` for independent expectations when available. The command requires an exact native owner and verifies every declared selector on the selected hydrated export. `--allow-lfs-pointer` permits a match on both pinned SHA-256 and size in offline CI. A pointer receipt omits mesh statistics. The Python API is `check_port(repo, PortExpectation(...))`.
4. Follow the package's replay instructions and reader acceptance. The generic `build` command runs Python entry points, including those that require Blender. An owner-defined JSON recipe uses the package's documented command, as in the [HRA liver rebuild](../../models/liver/exports/teaching-economy-r02/README.md#rebuild). AssetKit verifies the maintained portable recipe's declared source and output pins against the record and local artifacts.

### Package format

Set [revision status, default and retention reasons](GLOSSARY.md#lifecycle) according to [ADR 0007](../../docs/adr/0007-assetkit-lifecycle.md#ownership).

Use a v2 `asset.record.json` with a nonempty `assets` array. See [declaration parsing](declarations.py), [package ownership](package_records.py) and [executable examples](tests/test_location_independent_packages.py). Keep recipe and export paths package-relative. Reference a governed export by asset, revision and export IDs. Use an asset-scoped member locator for another package’s ancillary file. Follow [package move checks](DESIGN.md#moving-a-package) before relocating files.

### Historical source recovery

A package source or export may declare an immutable recovery locator. When recovery is the only locator, include the exact SHA-256 and byte count. Keep the original credit and issued archive member or Gallery route through a package move.

For a collection use `{"kind":"collection","collection":"collection-id","member":"models/package/exports/r01/source.glb"}`.
The collection catalog pins the
ZIP and the exact copy of its embedded payload manifest in `membersManifest`.
The member's size and digest must match the source declaration. The legacy
teaching-media backup uses its exact checksum list and a recorded member size.

For Gallery use `{"kind":"gallery","route":"/assets/<sha256>/<name>"}`.
The public delivery index must bind the exact route, byte count and digest.
Validation succeeds offline with matching local bytes, a matching LFS
pointer, or an absent source or export with verified recovery metadata. Use
the [transport restore procedure](../../transport/README.md#restore-an-archived-collection) to recover payload bytes before replay. [On-demand Blender sources](../../transport/README.md#editable-blender-sources) keep their original package paths.

Use the [package change safeguards](DESIGN.md#safeguards-for-package-changes) for evidence, qualification, and retirement. For hydration and archived recovery, use the [transport workflow](../../transport/README.md).

## Running Tests

```sh
uv run pytest src/assetkit/tests
```
