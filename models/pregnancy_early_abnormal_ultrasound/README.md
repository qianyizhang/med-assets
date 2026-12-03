# Right tubal ectopic anatomy in the worked early pregnancy

Use these fitted exports in the opt-in worked visit. The two saved right-adnexal views show the right ovary, the separate gestational sac, and the yolk-sac rim within its lumen. The ampullary and medial tube and the native maternal exterior supply 3D context. The B-mode tissue labels follow the authored worked acquisition, which does not assign a separate label to the tube.

The frame uses 1.5 mm per scene unit. Positive axes point right, anterior and superior. The r01 ectopic companion retains its original atlas frame. The [owner record](asset.record.json) and [input pins](inputs.json) identify each reused donor and the worked chapter recipe.

- The fitted lesion retains the donor sac and yolk-sac topology. Separate inner and outer boundaries follow the saved 18 mm lesion and its modeled contents.
- The tube is a worked-case authoring derived from the pinned donor topology and longitudinal extent. The donor has one connected hollow wall with closed annular rims. Its fitted replacement uses a monotone centreline so the medial wall clears the worked ovary and the widened ampulla surrounds the sac. The original donor surface remains available in the companion.
- Both worked ovaries fit the donor right ovarian topology to the authored bilateral ovarian boundaries. The [normal early Worked package](../pregnancy_early_normal_worked/asset.record.json) owns the exact reused follicle surfaces, with their original interior labels.
- The empty uterus uses the outer connected surface of the early stage uterus and omits the inner cavity of the intrauterine gestational sac. The original nonnormal sampler assigns that region uterine tissue.
- The posterior fluid follows the worked sampler’s authored pocket. The visit binds the governed early stage torso directly and seats the external probe on its original surface.

The original ovarian and tube donor derives from the Human Reference Atlas source by Kristen Browne and Heidi Schlehlein, HuBMAP, CC BY 4.0. [Native source and adaptations](../ectopic_pregnancy_ultrasound/README.md)

## Replay

Use Python 3.12 and the pinned Wave 5D ultrasound environment. Run the [worked visit replay](../../lessons/ultrasound-anatomy/visits/pregnancy-early-abnormal/README.md) to freeze the seal’s original timeline. Then regenerate the fitted exports from that receipt.

```sh
python models/pregnancy_early_abnormal_ultrasound/rebuild.py \
  "$BATCH_BUNDLE/abnormal/ordinary/frozen.json" "$FRESH_EXPORTS"
```

Compare the outputs with the owned exports and follicle source pins in [the owner record](asset.record.json). The worked replay checks the saved anatomy in both adnexal planes, confirms independent caliper endpoints, and records the fitted clearances. The ports are provisional until independent review of the composed visit.

## Wave 2 placement audit

Keep the case-specific `r01` ectopic geometry. The atlas-adapted donor uses 1.0 mm per unit and the Worked frame uses 1.5 mm. After conversion, the fitted wall and yolk rim still miss a proper rigid fit by 6.85 and 1.37 mm. The fitted ovary and tube change topology from their atlas donors. The fluid uses a separately fitted inner shell with reversed winding. The uterus keeps the exact outer component and drops the original sac boundary. The separate pouch-fluid field has no corresponding stage mesh.

The right ovary reuses the fitted left ovarian export with a 52-scene-unit translation along maternal +X (78 mm). Its indexed winding is preserved and the maximum physical vertex departure is 0.000003 mm. The right follicles use the same placement on the normal package's left follicle export. The original right ovarian mesh is still reproduced by the authored recipe. Its exact 29,552-byte output has SHA-256 `bbf62dc958f8b4fa53caa5ec0b92d32857ab7dd007fd1c0103a963d25ae5006e`.
