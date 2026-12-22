# Source-defined opaque heart exterior

Use the [compact static r02](r02/README.md) for the Workshop placement. For the animated view, use the clinical Atlas with the exterior preset or generate the clip on demand. Both original exterior files are now scratch outputs. The visibility rule keeps 124 exterior mesh nodes and excludes the 123 internal nodes. The static recipe also removes the 142 cutaway duplicates.

This is a presentation correction for the shared seam concern in #150. It is not a correction of the RV inlet, valve, papillary or chordal geometry. The visible gaps, separate vessel joins and schematic surface remain. Do not teach complete anatomical containment, lumen continuity or physiology from these derivatives.

## Source evidence

`heart/Cardiac_Atlas/build_heart.py:509–514` hides collections 02 and 03 when `cut < .5 and mode < 1.5`. Independent inspection of both native `.blend` sources confirmed all 123 nodes are hidden in tissue and clinical opaque exterior states, and available in cutaway/transparent states. The static and animated portable export recipes remove visibility drivers and select these internal collections for their full exports. That export-to-native difference explains the unwanted cord/leaflet presentation.

`visibility-spec.json` records the exact native member names and native source hashes. The builder accepts only the exact Workshop and original clinical Atlas inputs. The separate fitted animation has its own identity. The [later fitted-artifact check](../../reviews/heart_exterior/2026-11-01-fitted-applicability/README.md) established visibility correspondence in memory. Neither a fitted export nor a registration claim follows from it.

| Derivative | Source SHA256 | Result SHA256 |
|---|---|---|
| `exports/static-opaque-exterior.glb` | `83dd48731d0cc67e8aa61abbd7b03163fb01bcba78f501e9d2c939927aaecf6e` | `595380d0aff153db4494fc5f9e8ffba062d0732c2bf0886242ebe1a188d3806f` |
| `exports/animated-source-opaque-exterior.glb` | `6912d439271c3525230a90fe403d586000e6a66ab37f82bf0419604181e52263` | `aec9c13d3b9a0fa919bdc362ed17c582f895f77fc44f5e29cd184cea57599e0f` |

The operation filters node participation, remaps scene/child indices and removes animation channels for excluded nodes. All retained node transforms, mesh/material/accessor definitions and the entire original BIN chunk remain byte-identical. Unused original payload data remains in the file; this is not a size or runtime optimization. The animated derivative retains 109 exterior channels, all 25 authored samples and the original 0.8-second loop.

## Reproduce and check

Use hydrated Workshop and Atlas sources from the repository root. The verifier checks both generated clips against their retained native and review evidence.

```sh
scratch="$(mktemp -d)"
uv run python heart/exterior-presentation/build.py --repo . --kind static --output "$scratch/static"
uv run python heart/exterior-presentation/build.py --repo . --kind animated-source --output "$scratch/animated-source"
uv run python heart/exterior-presentation/recipes/verify_package.py --source-repo . --candidates "$scratch"
uv run python heart/exterior-presentation/recipes/regression.py --source-repo . --candidates "$scratch" --output "$scratch/regression.json"
```

The regression check covers deterministic replay, overwrite protection and rejection of changed sources and candidates.

Use Blender 4.3.2 to reproduce the original r01 import and render evidence. The later [static repack comparison](../../reviews/heart_exterior/2026-11-21-static-repack/README.md) used Blender 5.2.3 LTS Release Candidate for both imports and both sides of each matched view. The former compares all 124 retained objects after clean import at every authored sample; use `--animated` for the 25-frame clip. The latter takes a source/candidate GLB, a new output directory and `--match` with a retained original binding record. Logical `view` names preserve cameras after evidence file relocation. Render whole/front detail/neutral as needed; label outputs `Original` or `Updated`. Source static state hides explicit cutaway duplicates. These are offline renders, not browser screenshots.

[Actual images, independent review and receipts](../../reviews/heart_exterior/2026-10-30-native-visibility-r01/README.md) document scope and remaining gates.

## Static repack candidate

Rebuild the compact export from the generated intermediate in the same scratch directory. The repack copies only reachable objects and buffer views. The [review](../../reviews/heart_exterior/2026-11-21-static-repack/README.md) binds both files to their import and pixel checks.

```sh
source_glb="$scratch/static/static-opaque-exterior.glb"
candidate_glb="$scratch/static-opaque-exterior-repacked.glb"
uv run python heart/exterior-presentation/repack_static.py --source "$source_glb" --output "$candidate_glb"
uv run python heart/exterior-presentation/verify_repack.py --source "$source_glb" --candidate "$candidate_glb"
```

## Attribution and limits

Project-authored analytic Cardiac Atlas, not patient-derived anatomy. Source recipes, package manifests and the owner's prior distribution identify authored geometry; no unresolved third-party geometry provenance was found. The package declares no separate public reuse license, and this derivative grants none. That absence is distinct from authorization to deliver the owner's project work. Preserve the native/source documentation and original identities.

Independent source/pixel review supports only the restored opaque-exterior presentation. Internal spatial relationships remain unresolved; a coherent RV inlet/apparatus redesign is a separate design choice, not a mesh weld determined by the current source. Clinical/anatomy approval, live viewer runtime and canonical fitted-animation integration remain unverified. Authorized draft publication does not promote those gates. #150 is not closed by this package.
