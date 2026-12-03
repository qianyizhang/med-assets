# Limited early-pregnancy pelvic anatomy

Use this modeled pelvis in the [pregnancy-of-unknown-location visit](../../lessons/ultrasound-anatomy/visits/pregnancy-early-limited/README.md). The right and left ovaries follow the exact centers, radii and follicle fields of the frozen Worked sampler. The native early-pregnancy uterine corpus and cervix support an authored thin, empty endometrial cavity. The display canal provides a contact surface for transvaginal probes in the same maternal frame.

All exports use the native right-handed maternal frame at 1.5 mm per scene unit. The model contains no gestational sac, embryo, cardiac region, ectopic gestation, or cul-de-sac fluid. The acoustic limitation belongs to the visit and does not remove anatomy from these meshes. The cavity and vaginal canal are schematic teaching geometry.

The [asset record](asset.record.json) pins three local exports, the two ovarian and follicle sources reused from the [normal early Worked package](../pregnancy_early_normal_worked/asset.record.json), the source fields and the recipe. Run from the repository root with the study’s Python 3.12 environment and NumPy 2.2.6, SciPy 1.16.1, scikit-image 0.25.2, Trimesh 5.2.0 and PyMeshLab 2025.7.post1.

```sh
export PYTHONPATH="$PWD/experiments/ultrasound-sweep"
export OMP_NUM_THREADS=1
uv run python models/pregnancy_early_limited_ultrasound/rebuild.py "$FRESH_EXPORT_DIRECTORY"
```

The replay verifies source identities, mesh closure and winding, and exact bytes for each export and both historical right-side witnesses. The visit replay independently checks sections against the continuous fields in the saved and adjacent acquisitions.

## Wave 2 placement audit

Keep the three `r01` local ports. The uterus and empty cavity change the gestational boundary relative to the intrauterine stage ports. The vaginal canal is a separately authored probe-contact landmark. The two left-side bindings use the normal owner’s exact exports. The two right-side bindings use the same sources translated 78 mm to the right in the saved maternal frame. Both right adnexal approaches retain their own acquisition and acoustic shadow.
