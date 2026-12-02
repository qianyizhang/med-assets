# Wave 5A B6 independent review, round 1

**Astra High accepts ten exact standalone 20-week static orientation tasks on candidate `9bcdac7143825ff99d95acc49f7c7e46b73908dfd47d582326646bfc107cc6ae`.** The normal Gallery requests 17 anatomy meshes before and after. The governed count rises from 7 to 17. The default hard cap of 12 still fails. Q9’s exact-cap experiment and integrated wave-close gates belong to separate decisions.

Reviewed against commit `9b4e16722985c5fe2ea6aa2701695a4df4d9cd9c` and B3 Gallery manifest `9a77efdd33fd7219c0dca06f0fcc658b68e9824a958f469448c3c28aa6f47c3a`. The three edited files match that commit before the patch. All thirteen new paths are absent there. Verified the 16 resulting file identities, exact worker patch `29dd378fa8ad75966812b6855f705593bfb474873759af87f592814a6cf0be41`, compiled declaration `ddce176ede7a0918f83c84b9ad4234119b4498439bb5ac7fc08a09d2de942fc7`, worker index `24449648057497575f02672acba43a3c16a2f032e05bf629dffdd83dba18ab69` and all entries in evidence manifest `3f06ac9aa25a64f806e46b37cbb759b65c57c9c119579caccdb66b135817531b`. The worker prepared the candidate from its archived commit plus the sealed B3 overlay. [File and route delta](../projected/delta.json) · [Independent readback](audit.json)

## Ten exact verdicts

Every row uses case `pregnancy-mid-heart`, reference prefix `anatomy:authored:pregnancy-mid@cardiac-landmarks-r01:`, native registration and the export suffix below. The corresponding scene slot uses underscores in place of hyphens. The [exact digest and inventory ledger](audit.json) records the full SHA-256 for every row. Scores are **fidelity / form / teaching readability / mesh economy** under the [asset-quality rubric](../../../docs/guides/asset-quality.md).

All scores cover source preservation within this authored schematic. I inspected two neutral projections per exported part, their surfaces in the actual palette, matched B3 and candidate views, and the saved sections. The two lungs are separate closed shells. Every other port is one closed shell. Eight small parts use 2,000 triangles each. The lungs and diaphragm use 10,000 each. Each economy score of 4 includes a lighter same-shape trial and its worst 24-angle silhouette displacement at 3 px/mm. [Neutral surface views](neutral.png) · [Measured budgets and topology](../geometry.json) · [Reprojected labels over the delivered sections](sections.png)

| Export suffix and SHA-256 prefix | Verdict and scores | Observable named task and limit |
| --- | --- | --- |
| `left-atrium` · `e864de153bb4` | **Pass · 4/3/3/4** | At 8, the rounded posterior patch in the ordinary sagittal view sits behind the ventricle. The same side of the magnified section shows a round atrium below the tapered ventricle. Registered cut Dice 0.9986. Axial/oblique alone give a weak outline. [Frame 8, actual view and control identities](frame8-identities.png) |
| `left-ventricle` · `b0eb028d11d7` | **Pass · 4/3/3/4** | At 8, the tapered upper-right profile in the image sits anterior to its round atrial neighbor. At 22, the illustrated aortic envelope crosses the ventricular profile. Axial and sagittal show its body within the heart. Its modeled extent survives the lighter trial with 0.50 px worst departure. [Sections](sections.png) |
| `right-atrium` · `708af38aaaa2` | **Pass · 4/3/3/4** | At 8, the rounded lower-left profile in the image sits behind its ventricle. Oblique shows the atrial envelope beneath the group of vessels. The small caval projection overlaps the atrial cut locally. Section Dice 0.9985. [B3, candidate and omission](../witnesses/right_atrium.png) |
| `right-ventricle` · `eefa4af18b6f` | **Pass · 4/3/3/4** | At 8, the upper-left tapered profile lies in front of its round atrial neighbor. At 35, the violet pulmonary profile meets its projected body. The two-view chamber outline and registered cut support position. [Frame 8 witness](../witnesses/right_ventricle.png) · [Sections](sections.png) |
| `lungs` · `bf82c9fa8944` | **Pass · 4/3/3/4** | At 8, two discrete envelopes flank the cardiac cut, each with an inward-facing margin. The two shells and their cardiac impressions persist on neutral rotation. The low-opacity oblique scene gives depth context. Frame-8 cut Dice 0.9984. [Neutral surfaces](neutral.png) · [Sections](sections.png) |
| `diaphragm` · `b5bcfe9a19fc` | **Pass · 3/3/3/4** | At 8, oblique shows the shallow bowed inferior sheet under the cardiac and lung group. The corresponding section orients that group but misses the diaphragm in both B3 and candidate. Actual sections at 22/35 corroborate the sheet; worst silhouette displacement 0.35 px. [Oblique witness](../witnesses/diaphragm.png) · [Cut counts](sections.json) |
| `aortic-outflow` · `2669261dd7ab` | **Pass · 4/3/3/4** | At 22, follow the pink lateral profile beside the left ventricle. At 42 the smaller round profile lies below the broader violet profile. At 48 the separate upper limbs remain distinguishable away from their overlap. Worst outline change 0.56 px. [Aortic witness](../witnesses/aortic_outflow.png) · [Sections](sections.png) |
| `pulmonary-outflow` · `4edca89ab5fe` | **Pass · 4/3/3/4** | At 35, the violet oblique profile lies beside the right ventricular body. At 42 it is the broader upper profile beside the aorta and across from the cava. Frame 48 confirms its distinct upper limb. Worst turning view 0.75 px and maximum sampled cut departure 0.1244 mm. [Fresh mesh and cuts](geo.json) · [Sections](sections.png) |
| `superior-vena-cava` · `2afe084609be` | **Pass · 4/3/3/4** | At 42/48 the small blue caval cut remains on modeled fetal right, image left, distinct from the two outflows. Its long shallow 3D profile supplies a second orientation. The short envelope represents position. Cut Dice 0.9932/0.9939. [Caval witness](../witnesses/superior_vena_cava.png) · [Sections](sections.png) |
| `trachea` · `a808fae45edc` | **Pass · 4/3/3/4** | At 48 the small mint profile lies posterior to the vessel profiles, image bottom. The axial and oblique scenes show the separate short course. Its blunt closed ends are schematic. Frame-48 cut Dice 0.9904. [Tracheal witness](../witnesses/trachea.png) · [Sections](sections.png) |

## Decisive checks

| Criterion | Independent result |
| --- | --- |
| Ordinary saved views and labels | **Passed.** Fresh B3 and candidate Chromium captures at 1440×1050, torso 0%, zoom 1.81063936×, axial/oblique at frames 8, 22, 35, 42, 48. Used **Anatomy overlay**, **Magnify section**, **Hide fetal exterior** on/off and, at 8, **Show cavity boundary** on/off. The rasters matched per stop, and both switches restored exact initial-state pixels at the tested camera and zoom. The region in mm at each stop is in the receipts. [B3](browser-stock/receipt.json) · [Candidate](browser-candidate/receipt.json) |
| Marginal left atrium | **Passed with the ordinary sagittal preset and section.** In the unmarked frame-8 sagittal view the pale mauve rounded patch lies posterior to the ventricular body, partly covered at its edge by the mint trachea. It can be found using the color legend for Left atrium and Left ventricle and the corresponding four-chamber section. Sagittal Hide-on omission pixels, B3→candidate, were 298→295 atrial, 253→250 ventricular and 1,244→1,242 cardiac exterior. The axial/oblique counts were only 122/118 for the candidate atrium. Coronal had zero. Candidate mesh cut centers at (286,225) and (304,118) in the 500×350 section confirm distinct atrial and ventricular locations and match the labeled source regions with Dice 0.9986/0.9984. Per-role omission was a reviewer diagnostic. **Carry the sagittal plus magnified-section witness into the accepted record.** [Ordinary view and measured masks](frame8-identities.png) · [Source field and section measurements](sections.json) · [Candidate sagittal, coronal and actual legends](extra-candidate/receipt.json) |
| Turning silhouette and adjacent cuts | **Passed.** Reran 24-view silhouettes, topology, distances and saved/adjacent cuts for pulmonary outflow, left atrium and left ventricle. All matched the submitted measurements. Pulmonary stayed under 1 px; frames 35/42/48 each retained a single component at the saved plane and both ±1.5 mm cuts. Frame 48 has 1,432 overlapping projected outflow pixels at magnified resolution and frame 42 has 28. These verdicts cover the modeled positions and distinct exposed portions. Shared pixels do not identify a unique structure. Clinical anatomy, caliber, continuity, patency and flow were outside review. [Geometry](geo.json) · [Frame-48 saved and adjacent cuts](contours/pulmonary_outflow-48.png) · [Cut-to-field measurements](sections.json) |
| Replay and default rejection | **Passed.** Clean replay matched all ten candidate files byte-for-byte. A resealed, valid-sized byte-8 change to `left_ventricle.mesh` raised `Export size or SHA-256 mismatch: left_ventricle.mesh` in ordinary assembly. The unbound B3 assembly accepted its own resealed mutation. The wrong tracheal slot and wrong brain sweep both raised the expected incompatible-slot error. Both browsers rejected their corrupted ventricular response with `Unexpected mesh identity: left_ventricle` and retained the scan. 49 poses and all 108 original rasters matched. [Replay](replay.log) · [Exact observed failures](stage.json) |
| Inventory and traffic | **Passed.** All 8,971 inventory keys matched. Only the ten scoped rows gained refs. Five stops gave 17→17 browser geometry requests and 4,074,976→2,366,488 bytes each. [Fresh audit](audit.json) · [Exact route and inventory delta](../package-readback.json) |
| Default load-cap and full close | **Failed** at 17 governed exports against default cap 12. Native economy reproduced this exact hard warning. **Unrun** here for the Q9 separate lane, production qualification and integrated wave-close gates. [Fresh economy](economy.json) |

## Reproduction

From the repository root, source `.artifacts/ultrasound-wave5-b6-mid-heart/env.sh` and set `R="$B6/independent-r1"`. Browser commands require the approved disposable local Chrome setup. Use fresh output names for clean replays. The following commands reproduce the probes with the identities and expected results above.

```sh
sh "$B6/run-tree.sh" models/pregnancy_mid_ultrasound/recipes/cardiac-landmarks-r01/rebuild.py "$R/replay-new"
diff -qr "$R/replay-new" "$B6/trial"
sh "$B6/run-tree.sh" -c 'import stage_readback as s; from tempfile import TemporaryDirectory; s.TemporaryDirectory=lambda dir: TemporaryDirectory(dir=dir/"independent-r1"); s.main()'
"$B6_NODE" "$B6/browser.mjs" stock independent-r1/browser-stock
"$B6_NODE" "$B6/browser.mjs" candidate independent-r1/browser-candidate
"$B6_NODE" "$R/frame8.mjs" stock independent-r1/extra-stock
"$B6_NODE" "$R/frame8.mjs" candidate independent-r1/extra-candidate
"$B6_PY" "$R/geo.py"
sh "$B6/run-tree.sh" "$R/sections.py"
sh "$B6/run-tree.sh" "$R/neutral.py"
sh "$B6/run-tree.sh" -m assetkit --repo "$B6/tree" --native-only economy > "$R/economy.json"
sh "$B6/run-tree.sh" "$R/audit.py"
```

Signed by **Astra High**, independent agent reviewer, 2026-12-01. R1 complete. Clinical and specialist validation are unassessed.
