# First-trimester ultrasound reference anatomy

Two standalone sweeps share the same modeled singleton at about 12 weeks. Locate the crown and rump, follow the fetal profile, and relate the posterior placenta, cavity and cervix in the maternal frame.

| Port | Orientation task | Reference sweep |
| --- | --- | --- |
| `fetus` | Locate the crown and rump and recognize the face-to-neck profile | Fetal profile and head, frame 12 |
| `placenta` | Identify the posterior disc and the cavity-facing rim | Posterior placenta, frames 12 and 48 |
| `uterus` | Follow the anteverted wall to the cervix | Posterior placenta, frames 12 and 48 |
| `amniotic-fluid` | Locate the modeled cavity around the fetus at the placental plane | Posterior placenta, frames 12 and 48 |
| `umbilical-cord` | Locate the authored loop outside the fetal abdomen and orient it toward the posterior placental disc | Fetal profile frame 12 and posterior placenta frame 48 |

The [authored fields](../../experiments/ultrasound-sweep/pregnancy_anatomy.py) define the 3D surfaces and the original acquisitions. Positive XYZ axes point right, anterior and superior in the maternal frame. The output preserves the origin and stores 1.5 mm per scene unit. The cavity port retains the study slot `amniotic_fluid`. Its surface represents the whole cavity boundary. The uterine wall has a closed outer shell and a separate inward-wound cavity surface. The fetus, placenta and cavity each have one closed outer shell.

The model covers gross exterior orientation and placement of authored landmarks. The original worked chapters retain their own acquisitions and measurements. Clinical dating, nuchal translucency, measurements, pathology and patient-specific fidelity require separate evidence. The fields are project-authored teaching geometry with no separately declared public reuse license. [Acquisition and teaching references](../../experiments/ultrasound-sweep/pregnancy-tracks.json) · [Exact inputs](reference.json) · [Package record](asset.record.json)

The [r02 cord recipe](recipes/shared-context-r02/README.md) replays the exact shared cord.

The `r03` and `early-torso-r02` revisions share `exports/r03/torso.mesh`. The [seven-week torso controls](../pregnancy_early_ultrasound/recipes/authored-torso-r02/inputs.json) and [matched views](../../experiments/ultrasound-sweep/development/asset-reviews/pregnancy-torsos-wave-5a/reviews.json) pin the same mesh SHA-256, maternal origin, right/anterior/superior axes and scale of 1.5 mm per scene unit. The seven-week revision keeps its own native case qualification and uses the exact surface for maternal exterior orientation. The original seven-week Library revision continues to open that surface.

## Replay and measure r01

Use the [sweep Python environment](../../experiments/ultrasound-sweep/README.md#replay) and Blender 5.2.3 LTS Release Candidate `fab76e95306d`. Run from the repository root with `experiments/ultrasound-sweep` on `PYTHONPATH`. Use fresh scratch output and report paths.

The [fetal-detail source record](recipes/fetal-detail-surfaces-r01/inputs.json) pins the geometry inputs. The [earlier scene](https://github.com/qianyizhang/med-assets/blob/eed6ba363f311c3c174aa8b9a89660e1f0bfe80c/experiments/ultrasound-sweep/scene.js) displayed the comparison. Its comparison assembler is recorded at `8832851b`. The [runtime package](../../packages/ultrasound-runtime/) owns current playback.

```sh
python models/pregnancy_first_ultrasound/rebuild.py "$REPLAY" --blender "$BLENDER"
python models/pregnancy_first_ultrasound/verify.py "$REPLAY" "$BASELINE_SWEEPS" "$REPORT"
```

The recipe samples the zero surfaces and fairs the denser fields before quadric collapse. The verifier reimports the packed meshes and checks the 3D departure against the unfaired zero surfaces and the turning silhouettes against the dense faired surfaces. The saved cuts compare the exact original probe planes. Supply the two original standalone sweeps as `BASELINE_SWEEPS`.

## r01 geometry qualification

Both clean replays reproduced all four SHA-256 digests. The [geometry receipt](geometry.json) records the exact exports, previous identities and gate results.

| Port | Original triangles | r01 triangles | Maximum 3D distance | Turning silhouette |
| --- | ---: | ---: | ---: | ---: |
| Fetal exterior | 111,600 | 8,000 | 0.52 mm | 0.75 px |
| Placenta | 49,636 | 7,500 | 0.29 mm | 0.50 px |
| Uterus | 112,316 | 8,000 | 0.68 mm | 0.56 px |
| Amniotic cavity | 26,516 | 5,500 | 0.06 mm | 0.50 px |

All four meshes preserve the expected manifold shells and winding with zero detected self-intersections and degenerate faces. Matched views keep the fetal pose and profile while the uterus loses coarse relief at the cervix. Rebuilding both sweeps through their native pins preserved all 204 baseline pose, scan and overlay files and delivered the four exact ports in each scene. The rebuilt sweeps passed `verify_pregnancy.py`. Its lowest checked section Dice was 0.966 on the unchanged spinal echoes and 0.995 on the updated uterine wall.
