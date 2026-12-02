# Mobile calculus · Wave 5B biliary slice

Run the offline authoring commands below from revision `23465228` with the recorded input bundles.

The three supported saved chapters use the public s1233 frame, the governed gallbladder cutaway and lumen, and the two authored calculus exports. The same longitudinal plane and physical scale apply to the supine and rolled states. It shows the stone move from the neck toward the body. The separate transverse plane revisits the supine stone and neck. The existing selectable pathology drawers remain available for anatomy and comparison. [Visit declaration](visit.json) · [Asset recipe and scope](../../../../models/gallbladder_calculus_s1233/README.md)

| Saved chapter | Acquisition | Evidence |
| --- | --- | --- |
| `biliary-stone-supine` | Shared longitudinal pose with the governed supine stone | Anterior wall 1.8 mm, compared with 2 mm in the schematic. Bright stone at the neck and a posterior dark band. |
| `biliary-stone-transverse` | Distinct transverse pose with the same supine stone | Neck, lumen and shadow remain visible. This station intentionally carries no caliper. |
| `biliary-stone-roll` | Same longitudinal pose with the governed left lateral decubitus stone | Anterior wall 1.8 mm, compared with 2 mm in the schematic. Projected shadow shifts 14.18 mm at unchanged scale. The exact stone centers differ by 19.05 mm in the s1233 frame. |
| `abd-cbd` | Held for a registered duct source | The 4 mm duct and portal color-flow exercise remain labeled schematic. The native s1233 release supplies no separate extrahepatic duct mask or governed lumen. The acquired plate is a distinct subject. |

Both measured marks select the anterior interval of the same closed authored shell beside the stone. The reported thin-wall finding is supported by this registered teaching geometry. The exported exterior and compact pathology apply to the modeled case. The authored roll changes the stone seat with fixed liver, gallbladder and skin geometry. [Baseline casebook](../../../../experiments/ultrasound-sweep/cases/organs/cases.json) · [Acquired landmark source and scope](../../../../experiments/ultrasound-sweep/research/normal-landmarks.json)

## Replay and evidence

The [tracked reference recipe](../../../../experiments/ultrasound-sweep/worked_slicer/visits/abdomen-biliary-stone/reference.py) verifies each mesh identity and native voxel frame. It rebuilds exact probe contacts from pinned CT, samples the unmodified gallbladder mask separately from the governed donor mesh, and intersects the exact authored wall, lumen and stones with Trimesh. Each saved contact is within 1 mm of the fitted surface across the sampled probe aperture. The donor contour worst p95 is 0.90 mm under the 1.5 mm limit. Authored cut maximum error is below 0.051 mm and both independently replayed wall endpoints agree within 0.001 mm. The 25-frame scrub per chapter clears the anterior beam and maintains positive sampled clearance inside the lumen.

The [reference](../../../../.artifacts/wave-5b-bundles/batch-2/biliary/reference/biliary-reference.json) is SHA-256 `36bf97786bf490744c43fc9bc8e96769a7e291b451e04187c93dd965fbbe50fd`. The native replay reproduced the exact reference and rejected a falsified endpoint. The [accuracy receipt](../../../../.artifacts/wave-5b-bundles/batch-2/biliary/reference/abdomen-accuracy.json) records the contour and caliper errors. The [shadow witness](../../../../.artifacts/wave-5b-bundles/batch-2/biliary/reference/shadow-witness.json) records the measured shift, independently projected stone beams and visible positive controls.

The [shared renderer images](../../../../.artifacts/wave-5b-bundles/batch-2/biliary/renderer-comparison.png) and [pixel readback](../../../../.artifacts/wave-5b-bundles/batch-2/biliary/renderer-probes.json) show the bright stone and the dark shadow in both display modes. Deliberately dropping the barrier exposes signal at the protected probe locations. Cumulative Chromium, missing-mesh retry and Workbench results belong to the campaign gate.

Replay from the repository root using Node 24, the [pinned science dependencies](../../../../experiments/ultrasound-sweep/worked_slicer/README.md) and a case directory holding the exact public s1233 source. Set `S1233_CASE` and choose a fresh output path.

```sh
export PYTHONPATH="$PWD/experiments/ultrasound-sweep"
batch=.artifacts/wave-5b-bundles/batch-2
uv run --with numpy==2.2.6 --with scipy==1.16.1 --with scikit-image==0.25.2 \
  --with Pillow==11.3.0 --with trimesh==5.2.0 \
  python experiments/ultrasound-sweep/worked_slicer/visits/abdomen-biliary-stone/reference.py \
  --frozen "$batch/common/frozen-s1233.json" \
  --reference "$batch/biliary/reference/biliary-reference.json" --output "$FRESH_OUTPUT"
```

## Scoped decisions

The lead approved the acoustic-phenomenon exception for the three mobile calculus acquisitions. The authored closed shell supplies the echo location and beam occlusion for the simulated mobility exercise. `abd-cbd` requires a separately governed and independently measured extrahepatic duct source before migration. [Batch 2 decision](../../../../records/campaigns/ultrasound-refinement/wave-5b/batch-2.md#lead-decision)
