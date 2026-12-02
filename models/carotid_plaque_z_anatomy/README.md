# Right proximal ICA plaque in the Z-Anatomy atlas

Find the eccentric posterior plaque in the right ICA and trace the patent channel through it. The paired transverse views show the narrowing and unaffected local reference. The long-axis view intersects both caliper lines. [Worked visit](../../experiments/ultrasound-sweep/worked_slicer/visits/wave-5c/carotid-plaque/README.md) · [Exact AssetKit exports](asset.record.json)

| r01 export | Contents | Triangles |
| --- | --- | ---: |
| [`residual-lumen`](exports/r01/residual-lumen.mesh) | Continuous right ICA channel through the modeled deposit and onward to the native course | 4,234 |
| [`posterior-plaque`](exports/r01/posterior-plaque.mesh) | Wall-based posterior deposit sharing its lumen-facing surface with the residual channel | 1,050 |

The exterior stays in the governed [corrected carotid fork](../carotid_fork_z_anatomy/asset.record.json) at native RAS millimetres. Its source lineage also binds the [unadjusted atlas right ICA](../carotid_duplex_z_anatomy/asset.record.json) and the exact [extraction manifest](../../experiments/ultrasound-sweep/carotid-survey/source-manifest.json). The model refines only the intervention area and locally moves the posterior boundary toward the anterior wall. The donor surface retained behind that boundary encloses the plaque. The anterior wall, unaffected distal artery and terminal caps come from the donor geometry. Both outputs remain individually closed.

## Replay and evidence

Use repository Python 3.12 with NumPy 2.2.6 and SciPy 1.16.1. Hydrate the pinned donor ports. From the repository root, run the recipe into a fresh comparison directory.

```sh
python models/carotid_plaque_z_anatomy/rebuild.py --output "$PLAQUE_REPLAY"
```

The recipe checks input SHA-256 and size, rebuilds both meshes, verifies their pinned identities, and then installs them. Run `assetkit build anatomy:authored:z-anatomy-carotid-plaque r01 --apply` in the same Python environment to install the governed files.

At the apex, the modeled lumen measures 2.700 mm AP. The unaffected reference just beyond the lesion measures 6.087 mm AP. The distal cervical spectral gate uses a separate window. The section comparison found zero contour p95 error for the combined partition against the donor on the saved long axis and tested transverse cuts. On a 0.025 mm grid, the largest exterior mismatch was one pixel. Both parts passed the watertight and component checks, and the sampled post-lesion gate cleared the vessel wall and plaque. [Exact cut witnesses](../../.artifacts/wave-5c-bundles/batch-3/carotid-plaque/registered-plaque-cuts.webp) · [Independent partition check](../../.artifacts/wave-5c-bundles/batch-3/carotid-plaque/partition-geometry.json) · [Candidate review](candidate-review.json)

The lesion and velocities are modeled teaching evidence. The s1127 plaque scene remains a separate comparison. Credit Z-Anatomy, The libre 3D atlas of anatomy, CC BY-SA 4.0, and the original BodyParts3D, DBCLS, CC BY-SA 2.1 Japan. The authored deposit and residual-lumen partition are the changes.
