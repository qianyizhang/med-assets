# Wave 5A launch and verification

Wave 5A starts from `1a4b4f2` on `codex/ultrasound-anatomy-wave-5`. The first delivery gate is 220 standalone sweep slots with an exact AssetKit pin and current task evidence, or an approved exception for the named use. The [Wave 5 plan](../../../../docs/ultrasound/wave-5-plan.md#wave-5a-acceptance-details) owns scope and acceptance.

The launch replay matched the [survey receipt](../wave-5-survey.json) and its CSV from the retained portable Gallery release `481c97c99e99a4dc49a55214997017afac085702475eee169e04eef8cad170d4`. It found 8,971 rows, including 220 standalone slots. Of these, 72 have a pin, 141 have a structural gap and seven have a proposed procedural exception. Twenty-seven of the existing standalone pins need task-specific evidence. The active pancreas r02 review retains its form score of 2 and its existing orientation scope.

## Slice order

| Slice | Ownership and acceptance |
| --- | --- |
| Inventory gates | The survey and its regressions cover offline declaration validation and hydrated delivery validation. Exercise missing, new and stale rows, unapproved exceptions, mismatched digests and regressions in existing pins. |
| Qualification readers | The workbench and Gallery ultrasound progress compile the current four axis scores at a floor of 3. Exercise Exemplar, below-target, zero, missing evidence and prior identities. |
| Same-byte liver reuse | Bind the liver context in `kidney-right`, `ivc` and `portal-vein` to the exact r01 export. Verify the served bytes and each route. Record qualification separately for each use. |
| Remaining abdominal and neck context | Reconcile 11 organ and vessel slots after liver reuse. Use exact existing exports where their bytes and frame match. Register any fitted or combined geometry with source provenance. |
| Regional fits, skeleton and vessel context | Address 22 adult torso, rib, vertebra, iliac and traced right IJV slots. Keep regional placements and contacts intact. |
| Breast and axilla | Address 19 HRA-based or authored structural slots. This includes the 17 baseline gaps and two breast fat slots confirmed as structural. Keep the established duct budget and protected landmarks. |
| Stage-specific pregnancy | Address 88 standalone slots in four independently reviewed stage batches, including maternal exteriors and discrete fetal structures. |
| Outstanding reviews and exceptions | Confirm each of the seven proposed exceptions against the renderer and its scope. Review the unrated primary uses at their saved acquisitions. Recheck the active pancreas r02 review against its protected landmarks. |

The first three slices were dispatched in parallel to Sol High implementers. Isolated package preparation can overlap where asset ownership and inputs are independent. Integrate one reviewed batch at a time when it changes a shared package record or Gallery input. Each slice requires bounded Astra High review against the tested candidate before integration. Follow the handoff stop conditions and the lead's recorded decisions for any held slice. Wave 5B opens after Wave 5A closes and pauses at the six-chapter Thyroid pilot for the lead's confirmation of payload, latency and acquisition correspondence.

Group compatible ports by donor, stage, registration and builder. Verify shared mesh bytes once and record Astra High's verdict separately for every exact sweep and learner task. The remaining sequence starts with same-byte posterior breast and axilla context and verified first-trimester ports. Prepare mid-trimester shared context and regional subparts by builder, then late-trimester small ports. Keep nipple and torso reductions, the over-cap late uterus, held anatomy, and shared runtime changes in isolated slices. Group pending reviews by family once their exact scene inputs are stable. Reuse a Gallery seal when its inputs are proven identical, and check inventory and qualification against each integrated candidate.

## Local scratch and Gallery tooling

The Dec 1 cleanup raised available disk space from about 14 GiB to 183 GiB before implementation. The local receipt at `.artifacts/scratch-reclamation-2026-12-01/README.md` records the retired paths, protected predecessors and an exact build 14 recovery. Review the receipt and its retained pack store at Wave 5A closeout. Keep material that still supports replay, recovery or an open review.

The tooling in `cacd9397` adds selective checkout hydration, shared Gallery build storage, and survey and browser checks against packed releases. Cold, warm and independent clean builds matched. APFS extent checks showed about 1.5 GiB shared on the warm run, and the packed and portable survey results matched on the mid-trimester brain and face checkpoint. Use the [Wave 5 execution protocol](../../../../docs/ultrasound/wave-5-plan.md) for the current commands.

The review approved integration. Follow-up coverage should automate the pointer-first and selective hydration checks, packed survey parity and rejection checks, and npm cache isolation and clean-build behavior. The cache can verify the staged clone once and rebuild if a cached payload changes or disappears during use. Check macOS path aliases and cross-volume copy behavior when tightening that path.

## Evidence for independent review

Each implementer hands off one short index before review. Identify the base, owned paths, tested commit or patch SHA-256, and exact build or export. Give each criterion a Passed, Failed, Blocked or Unrun result with a decisive output link, command, inputs and expected result. Record the exact route, row, binding and digest delta. Pair visual claims at the same saved frame, camera, scale and overlay. Exercise the most relevant rejection through the normal entry point and compare with the baseline where applicable. Point the reviewer to two or three decisive probes and the open judgments. Keep full logs in scratch.

The reviewer independently reproduces decisive checks and checks whose inputs changed. A fix handoff identifies its exact changes and refreshed evidence. The two-round review bound and wave-close gates still apply.

## Standalone exception decisions

The two `breast_fat` slots require AssetKit pins. Both use the named HRA fat donors. The right breast layer sweep applies the nonrigid supine fit, which requires a variant. The nipple-and-duct sweep retains the named donor geometry. These two decisions add structural work relative to the original seven proposals. [HRA package](../../../../models/breasts_hra/asset.record.json) · [Donor loading](../../../../experiments/ultrasound-sweep/breast_anatomy.py#L277) · [Supine model](../../../../experiments/ultrasound-sweep/breast_layers.py#L105) · [Focused route](../../../../experiments/ultrasound-sweep/breast_nipple.py#L63)

The four deep and retromammary fat slots depict continuous tissue layers derived from the fat envelope. Their use in the two named breast acquisitions is approved as `diffuse-interface`. The late-pregnancy vertical fluid span is a guide with calculated endpoints and is approved as `signal-measurement`. The amniotic cavity and other structures that bound the span have their own AssetKit bindings. [Posterior fat layers](../../../../experiments/ultrasound-sweep/breast_anatomy.py#L289) · [Survey fat modeling](../../../../experiments/ultrasound-sweep/breast_layers.py#L58) · [Fluid span guide](../../../../experiments/ultrasound-sweep/gestational_anatomy.py#L475) · [Scoped approvals](exceptions.json)

## Launch checks

- The retained portable player reproduced the pinned CSV and tracked survey receipt. The baseline survey regression tests passed.
- The repository offline gate and teaching assessment register check passed on the launch checkout.
- Slice and wave acceptance need the changed candidate, including hydrated payload and browser checks. Record the tested commit and exact inventory delta when the wave closes.

## Mesh preflight verification

The [mesh preflight](../../../../docs/ultrasound/refinement-spec.md#wave-5-mesh-preflight) read the seven stock landmark meshes on both first-trimester sweeps from Gallery seal `ae3ab68270701a22a7e62594d5a17e9f853573ed65357012c427e37efe45900a`. The 1,448-triangle fetal bladder passed with **Hide fetal exterior** and was held in the default view despite a visible cord control. The nasal bone, falx, nuchal space, spinal echoes and stock calvarium called for lighter trials. The choroid plexus was held for two degenerate faces and 14 flagged nonincident pairs. These are dispatch decisions on the stock captures.

The [focused CLI regression](../../../../experiments/ultrasound-sweep/tests/test_mesh_preflight.py) covers the two visibility modes, failed positive control, topology defects, and changed mesh and capture bytes. Run `python -m unittest discover -s experiments/ultrasound-sweep/tests -p test_mesh_preflight.py` in the sweep environment, which includes Pillow. The repository offline gate runs the JavaScript mesh-slicer suite.

## Foundation checkpoint

The local packed Gallery candidate is `b4caba7573bc421f8f038081bd0668504ba25653c6b4c5393eb40f54312595ed`. The hydrated gate verified 7,942 player files and reproduced all 8,971 inventory keys. The raw census SHA-256 is `ae6b7c59d150f0fe2490a733b4e960843beb80641de5108aea870c17aa8baf04`. After applying the approved decisions, the current CSV is 2,635,729 bytes with SHA-256 `a9afabd78baae10e779de2cd18c539b004c19de4250513a3aae08046d71cb3ea`. The launch CSV and receipt remain the comparison baseline.

| Standalone disposition | Launch | Foundation checkpoint | Exact change |
| --- | ---: | ---: | --- |
| AssetKit pins | 72 | 75 | Liver r01 added to the right-kidney, IVC and portal-vein sweeps. |
| Structural gaps | 141 | 140 | Three liver pins resolved, two HRA fat slots reclassified as structural. |
| Approved procedural exceptions | 0 | 5 | Four route-specific tissue layers and one fluid span guide. |
| Proposed exceptions awaiting decision | 7 | 0 | Five approved, two structural. |
| Pinned standalone uses needing task review | 27 | 30 | The three new liver context uses need evidence for their individual tasks. |

The liver recipe reproduced the exact r01 mesh. The three source builds matched all 147 poses and 294 scan and overlay images. Chrome opened both saved views per sweep and received the exact mesh. A one-byte mesh mutation failed the pin check in each sweep. The export retains two soft budget flags and the new pins add zero mesh bytes. Each contextual use needs its own assessment.

The qualification readers use current, exact task bindings and the four-axis floor of 3. The worked freezer reproduced its two playback archives and added 31 independently derived chapter fingerprints to the 86 already frozen. The hydrated compiler counted 29 qualified cards among 32 reviewed cards. The workbench browser fixture covered qualified, exemplar, below-target, incomplete and prior reviews, including zero and unavailable geometry.

The metadata gate passed in a fresh LFS pointer-only checkout. The packed Gallery browser passed the ultrasound, Development, worked exam and Library routes. The independent gate review rejected an undeclared track, altered historical review, forged exception reason and changed render bytes. `--require-closed` still fails on the open coverage and task reviews.

## Left kidney and spleen context checkpoint

The left kidney sweep now pins the s1233 r01 spleen, and the spleen sweep pins the s1233 r01 left kidney. Independent review qualified both named 3D orientation uses at 3/3/3/4. Scan and overlay bytes matched across both rebuilt sweeps, and Chrome verified the exact mesh at both saved stops. On the spleen sweep at frame 48, the full-plane renal contour error increased from 8.90 to 9.35 mm. Section tracing and calipers are outside these assessments.

The [discovery package](../../../../experiments/ultrasound-sweep/gallery-discovery/README.md) retains both prior mesh routes for unchanged worked-exam playback. Their exact bytes come from the existing verified standalone ZIPs. The freezer now checks those dependencies when the new standalone binding first supersedes a mesh and when the package is rebuilt later. Gallery verified 32 worked visit routes and all 410 chapter links. The two changed uses required no new archive.

The packed manifest is `17bb6dee3e3e90fc01ec5583bdff9baa63341ff174737a42a5bf67833eadfa24`. All 7,942 portable player routes and 8,971 inventory keys remain present. The standalone tour declaration is the only player route whose bytes changed. The inventory now has 77 pins, 138 structural gaps and five approved exceptions. Thirty pinned uses still need task-specific reviews. The adjudicated CSV is 2,635,867 bytes with SHA-256 `0b1ddd65818a1f4bf861c9b81dc02113cff57fefd680bc0a9c8cdea800c748d2`.

## Liver and gallbladder context checkpoint

The liver and portal-vein sweeps now pin the s1233 r01 gallbladder. The gallbladder sweep pins the s1233 r02 liver. Independent review qualified the three 3D orientation uses at 3/3/3/3. The gallbladder is visible as 3D context even at saved stops whose source section does not intersect it. Scan and overlay bytes matched across all six named views. Each altered mesh was rejected under its exact pin. [Scoped review package](../../../../experiments/ultrasound-sweep/development/asset-reviews/hepatobiliary-context-wave-5a/reviews.json)

The packed candidate `6ad2b207f7b959c826a01f291f84b49cbea679a8b2274713dbd44c50ee562540` preserves all 30 source archives and the 4,787 worked player files. Only the standalone tour declaration changed among the 7,942 portable player files. The adjudicated CSV contains 8,971 rows and is 2,636,087 bytes with SHA-256 `26d96a1d0ebfe502624c78e0f195704bb41bb5741c0f08d12f96fba0349ba73b`. The 220 standalone uses now include 80 pins and five approved procedural exceptions, with 135 structural gaps and 30 pins still needing task assessment.

## Native abdominal vessel context checkpoint

Five liver and pancreas sweep slots now pin existing s1233 aorta, abdominal cava and combined portal-splenic exports. Independent review qualified all five exact uses at 3/3/3/4 for static 3D orientation. The worst protected junction result was approximately 0.70 mm. The 7.55 mm miss in an adjacent sampled plane limits the assessment to orientation. Both fresh sweep builds preserved the 49 poses and 98 scan and overlay images per sweep. The ordinary assembler rejected a one-byte corruption in each changed slot. [Scoped reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/vessel-context-wave-5a/reviews.json)

The packed manifest `19ebe9d200f646450b930ddfb361100231df1a1335d307033c393a29be9dc416` retains all 7,942 portable player files and their worked dependencies. The standalone tour declaration is the only changed player file. The hydrated gate checked all 8,971 inventory keys. The updated CSV is 2,636,522 bytes with SHA-256 `347e23404933ddd219e7736599b9da7a7182c8bf99c693df103ae832f7a4ba25`. This checkpoint had 85 pins, five approved procedural exceptions and 130 structural gaps. Thirty pinned uses needed task assessment.

## Screening IVC checkpoint

The aortic screening sweep pins a dedicated s1233 IVC crop. Independent review qualified it at 3/3/3/4 for distinguishing the cava from the aorta in 3D. The source recipe reproduced the exact crop and both original IVC exports. Saved AP chords, poses, scans and overlays retained their identities at frames 12, 30 and 48. The normal reader rejected a one-byte mesh corruption. [Owning recipe and scope](../../../../models/ivc_s1233/README.md) · [Scoped review](../../../../experiments/ultrasound-sweep/development/asset-reviews/screening-ivc-context-wave-5a/reviews.json)

The local packed manifest `83485612f4a2684a13ceb97aee4bee753f66710fbf93bdeb201d00d3640bfe43` adds the 108,032-byte exact mesh. The prior mesh remains available through its original verified ZIP for worked playback. The hydrated gate checked 7,943 player files and 8,971 inventory keys. The adjudicated CSV is 2,636,611 bytes with SHA-256 `6f2932ed50334ab70e8c3d347539b17b738c127e2e582e7b3e405ca2e2495152`. Wave 5A now has 86 pins, five approved exceptions and 129 structural gaps. Thirty pinned uses still need task assessment.

## First fitted torso checkpoint

The liver sweep now pins a fitted BodyParts3D skin variant in the exact s1233 voxel frame. The shared standalone slot rule recognizes the exterior once, keeps organ selection and raster declarations intact, and rejects a fit from the wrong sweep even when its case grid matches. The [owner recipe](https://github.com/qianyizhang/med-assets/blob/470bbfe4c5cadde2954a7f9d920600e84323c57a/models/skin/recipes/s1233-liver-fit-r01/README.md) reproduces the source fit and the protected reduction.

Independent review rated the probe contact and liver exterior orientation task 4/3/3/3 at frames 12 and 48. All 343 sampled rays retained identical contact to numerical precision. Maximum center error was 0.174 mm against the 1 mm limit. The 145,326-triangle, 2.63 MB export meets both hard limits. It still exceeds the soft budgets and shows arm shading bands and a 1–2 pixel silhouette shift away from the probe. The stock assembly reproduced all 49 poses and 98 scan and overlay images and rejected both a wrong-route fit and a same-size corrupt payload. [Scoped review](https://github.com/qianyizhang/med-assets/blob/470bbfe4c5cadde2954a7f9d920600e84323c57a/experiments/ultrasound-sweep/development/asset-reviews/liver-torso-wave-5a/reviews.json)

The packed manifest is `e4f3823878f31843b91f6395390e7d2d58c298a45fa724585acd94d0fee531bf`. The 30 archive ZIPs and 4,787 worked files retained their identities. This candidate adds one mesh to the 7,944 portable player files. The adjudicated CSV contains 8,971 rows and is 2,636,678 bytes with SHA-256 `8ac7ba5f4877ae8d10fcc12c28643ffab63364a8f241703c3b8aa14bdfef8d46`. Wave 5A now has 87 pins, five approved exceptions and 128 structural gaps. Thirty pins still need task assessment.

## Regional ribs and left kidney task checkpoint

Four s1233 rib sets use exact AssetKit pins for their specific gallbladder, spleen and kidney routes. The original case-derived meshes, 196 poses and 392 scan and overlay images matched the prior delivery. The native reader rejects a same-grid import from the wrong side or from a different same-side sweep. Independent review qualified the gallbladder and spleen rib orientation tasks. Both renal rib reviews still needed an economy assessment at this checkpoint. The standalone left-kidney exterior is independently qualified at 4/3/3/4 for identifying both poles and the medial recess at the named saved views. [Ribs](../../../../experiments/ultrasound-sweep/development/asset-reviews/regional-ribs-wave-5a/reviews.json) · [Left kidney](../../../../experiments/ultrasound-sweep/development/asset-reviews/left-kidney-standalone-wave-5a/reviews.json)

The packed manifest is `cc016661cdd32600d9c5ebf78b07e6cb6ac76eb38715bf5e3c63c078a4536a8b`. The 7,944 player files, 30 ZIPs and 4,787 worked files retain their membership. The standalone declaration is the only player file that changed. The adjudicated CSV contains 8,971 rows and is 2,637,009 bytes with SHA-256 `9315834b3dfd5a9ae5adc1454a62ac688a91e9519d610f05598932d2bc8f9fca`. Wave 5A now has 91 pins, five approved exceptions, 124 structural gaps and 31 pinned uses with missing or incomplete task reviews.

## Screening iliac and vertebral context checkpoint

The exact s1233 iliac segments and posterior T12–L5 spine union are now pinned. A scoped voxel export can name its exact scene slot as well as its sweep. The ordinary reader rejects same-grid left/right and artery/spine substitutions at the same screening route. Independent review rated both iliac segments 3/3/3/3 for sided 3D orientation. They lie outside the named planes, whose 49 aortic AP chords and 98 scan and overlay images retained their exact values and bytes. The spine was 3/3/3/unrated at this checkpoint. Its lighter trial preserved sampled sections but changed a narrow silhouette opening. All 20 worked AAA chapters retain the prior shared vertebral bytes. [Scoped review](../../../../experiments/ultrasound-sweep/development/asset-reviews/screening-context-wave-5a/reviews.json)

The packed manifest `090b92c30302d04334d974d0c1c16545a14899e2a8ba67f0124c060e28ebb304` retains 7,944 portable files, 30 source ZIPs and 4,787 worked files. The standalone declaration is the only changed player file. The adjudicated CSV is 2,637,299 bytes, 8,971 rows and SHA-256 `4468448a174066230fff4ac22ccec4eab31429decedf81089cb05c992449dd42`. Wave 5A has 94 pins, five approved exceptions, 121 structural gaps and 32 pinned uses still needing assessment.

## Anterior torso checkpoint

The portal-vein, pancreas and aorta sweeps now pin separate s1233 torso fits. Independent review rated each 4/3/3/3 for seating the probe and orienting the field at frames 12 and 48. Across the three fits, all 2,058 sampled contact rays passed and all 297 saved pose and raster files matched. The normal reader rejected a fit from the wrong sweep and a corrupt mesh after resealing the stage receipt. The exact exports meet the hard limits. Soft size warnings, arm and chest shading, and an outline shift of up to 1.4 px remain away from probe contact. [Scoped reviews](https://github.com/qianyizhang/med-assets/blob/470bbfe4c5cadde2954a7f9d920600e84323c57a/experiments/ultrasound-sweep/development/asset-reviews/anterior-torso-wave-5a/reviews.json)

The packed manifest `89c933f99331bace87049a9677d9b2f01f1937af26201bd235faedad01261d54` adds three meshes to the portable player for a total of 7,947 files. All 30 source ZIPs and 4,787 worked files retained their identities. The adjudicated CSV contains 8,971 rows and has SHA-256 `17061f1506a27818c8e4bb12327a23be0c66eae00ef5945f730380db0671652d`. The standalone inventory now has 97 exact pins, five approved exceptions, 118 structural gaps and 32 pinned uses still needing assessment.

## Traced right jugular vein checkpoint

The right carotid sweep now pins the existing traced right internal jugular vein. The s1127 contrast CT reproduced the exact 53,384-byte display crop. The reviewed task scored 3/3/3/3 for distinguishing the vein from the carotid beside the thyroid in the transverse view and finding the venous edge in the artery-centered longitudinal view. The ordinary reader rejected wrong-side, wrong-slot, shifted-affine and corrupt meshes. The task covers static orientation at the two saved stops. [Owner recipe](../../../../models/internal_jugular_right_s1127/README.md) · [Scoped review](../../../../experiments/ultrasound-sweep/development/asset-reviews/carotid-right-ijv-wave-5a/reviews.json)

The packed manifest `589bfc52d14039a3e03f6d600555a83660cb745a707e3a534a1736d7dbdfdab1` retains all 7,947 portable files, including 4,787 worked files, and all 30 source ZIPs. The standalone tour declaration is the only changed player file. The adjudicated CSV contains 8,971 rows and has SHA-256 `2ee9ce5e2f70f52115ae5eb48f0207d6b07005743c05f995c275a609edbf6484`. The standalone inventory now has 98 exact pins, five approved exceptions, 117 structural gaps and 32 pinned uses still needing assessment.

## Liver context task checkpoint

The inferior vena cava and portal-vein sweeps now pin liver r02. Independent review rated each 3/3/3/4 for static vessel-to-liver orientation. The portal-vein views were refreshed with the exact current torso. Both sweeps retained their saved scan and overlay bytes. The right-kidney sweep keeps liver r01 with its assessment open. At frame 12 the two revisions exceeded the frozen 3 mm sector-contour limit, with errors of 4.44 mm for r01 and 6.87 mm for r02. The worked portal-vein route keeps the exact r01 mesh. [Scoped IVC and portal-vein reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/liver-context-wave-5a/reviews.json)

The packed manifest `cb4ca6cd15938d27220251f2072b17b561e9b2fd933abd5798a26e6f6d421ace` retains all 7,947 portable files, 4,787 worked files and 30 source ZIPs. The standalone tour declaration is the only changed player file. Two of 8,971 inventory rows changed. The adjudicated CSV has SHA-256 `e9044bf5b4b8c4e8d1d8c0f6c9b5b2c4a2ca2855440e81e396546d29e1798bdc`. The standalone inventory has 98 exact pins, five approved exceptions, 117 structural gaps and 30 pinned uses still needing assessment.

## Flank torso checkpoint

The spleen and both kidney sweeps now pin separate s1233 torso fits. Independent review rated each 4/3/3/3 for static probe seating and field orientation at frames 12 and 48. All 1,029 calibrated probe-ray intersections matched, as did the 297 saved pose and raster files. Each export is about 29% smaller than its original and meets both hard mesh limits. The left-kidney fit has a 2.2 px shift at the inner arm edge away from the probe, and the right-kidney scene still exceeds the soft size recommendation. The ordinary assembler rejected wrong-route fits and resealed one-byte corruptions. [Scoped reviews](https://github.com/qianyizhang/med-assets/blob/470bbfe4c5cadde2954a7f9d920600e84323c57a/experiments/ultrasound-sweep/development/asset-reviews/flank-torso-wave-5a/reviews.json)

The packed manifest `49eda5c5cdb8547ea0fed1a98f41c9f039e2576e1b319c16cc17fa261e5ec818` adds three meshes for a total of 7,950 portable files. All 30 source ZIPs and 4,787 worked files retained their identities. The adjudicated CSV contains 8,971 rows and has SHA-256 `2fed0fc55b71fb2ca7aa934dafad0d8af2303bf2edb1c3546cfe48ab9be5cb91`. The standalone inventory now has 101 exact pins, five approved exceptions, 114 structural gaps and 30 pinned uses still needing assessment.

## Standalone spleen and gallbladder task checkpoint

Independent review qualified the existing r01 meshes at 4/3/3/4 for two standalone tasks. The spleen view uses a documented frame-12 orbit that exposes the medial recess beside the ribs. The decisive view reproduced with the current torso hidden. The gallbladder axial view shows the exterior narrowing from fundus toward neck, while the coronal view shows partial overlap with the liver. These reviews cover exterior orientation. [Scoped reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/spleen-gallbladder-primary-wave-5a/reviews.json)

The packed manifest `a91e0d891a95ae35f2989be30f2ef6f6f97257eca37b78cbc5022a8212129aab` retains the complete route map and all 7,950 portable files. Exactly two rating rows changed. The adjudicated CSV contains 8,971 rows and has SHA-256 `ef7da793246d477da0fd026446b19e00a430acbee088a1fb6fe10ae6d62dd4b0`. Wave 5A has 101 exact pins, five approved exceptions, 114 structural gaps and 28 pinned uses still needing assessment.

## IVC and aortic-screening torso checkpoint

The IVC and aortic-screening sweeps now pin separate s1233 torso fits. Independent review rated both 4/3/3/3 for static probe seating and field orientation. All 198 pose and raster files matched. The IVC liver context remained exact, and all 49 screening AP chords retained their saved values. The prior build diagnostic paired the original atlas vertices with reduced triangle indices. The corrected diagnostic uses the original atlas topology, and the verified fitted meshes and contact results retain their identities. [Scoped reviews](https://github.com/qianyizhang/med-assets/blob/470bbfe4c5cadde2954a7f9d920600e84323c57a/experiments/ultrasound-sweep/development/asset-reviews/ivc-screening-torso-wave-5a/reviews.json)

The AAA generator and installer resolve the original shared torso and spine for raw worked replay. All 580 worked frames and 1,253 media and vascular meshes reproduced the archived values and bytes. The installer rejects mismatched or corrupt shared mesh identities, including original bytes placed at the standalone candidate’s new path. The raw assembly uses the exact original torso’s content-addressed path. Frozen Gallery worked routes retain their original aliases. [Replay and verification](../../../../experiments/ultrasound-sweep/README.md#replay)

The packed manifest `c585980c2c22253c9d44b69e7cddc5fb11e77d096cca82fc98a217162b389f6d` adds two meshes for a total of 7,952 portable files. All 30 source ZIPs and 4,787 worked files retained their identities. Two of 8,971 inventory rows changed. The adjudicated CSV has SHA-256 `75da661a0476e226a85545cd25ce9c662b57ab0317fa9bf281567a4b850a8ce2`. Wave 5A has 103 exact pins, five approved exceptions, 112 structural gaps and 28 pinned uses still needing assessment.

## Gallbladder torso checkpoint

The gallbladder root sweep now pins its exact s1233 torso fit. Independent review rated it 4/3/3/3 for static probe seating and field orientation at frames 12 and 48. The reduction preserved all 343 calibrated contact rays, the saved pose script and all 98 scan and overlay images. Both hidden-torso views for the existing gallbladder exterior task reproduced pixel-for-pixel. The visible shoulder shading and roughly 1 px outline shift are away from probe contact. The ordinary assembler rejects a corrupted mesh even after its stage receipt is resealed. [Scoped review](https://github.com/qianyizhang/med-assets/blob/470bbfe4c5cadde2954a7f9d920600e84323c57a/experiments/ultrasound-sweep/development/asset-reviews/gallbladder-torso-wave-5a/reviews.json)

The updated root producer refreshed four exact source pins. The raw AAA replay reproduced all 1,253 archived media and mesh payloads. The 18-station raw duplex replay from the pinned atlas reproduced 655 payloads exactly, and its protocol JSON differed only in the recipe digest.

The packed manifest `13fb2f0db5698514d0643ece768b49a642bf0a07cc944a680e67ba8dec2ebd4f` adds one mesh for a total of 7,953 portable files. All 30 source ZIPs and 4,787 worked files retained their identities, including the original root torso. One of 8,971 inventory rows changed. The adjudicated CSV has SHA-256 `68bc78dfdd851f32c479e0318301761d683a2dc0d9a7cb4d41bde37788cbc9e3`. Wave 5A has 104 exact pins, five approved exceptions, 111 structural gaps and 28 pinned uses still needing assessment.

## Bilateral thyroid torso checkpoint

The standalone left and right thyroid sweeps now pin one shared s1127 torso fit. Independent review rated both 3/3/3/3 for static probe seating and field orientation. The accepted reduction preserved 67,781 protected faces and all 1,666 measured aperture rays. The normal placement reader accepts the exact thyroid pair and rejects a same-grid carotid route, a mixed bilateral declaration, a wrong slot and a shifted affine. [Scoped reviews](https://github.com/qianyizhang/med-assets/blob/470bbfe4c5cadde2954a7f9d920600e84323c57a/experiments/ultrasound-sweep/development/asset-reviews/thyroid-torso-wave-5a/reviews.json)

The governed builds measure the emitted mesh for their aperture receipts. One displayed right-side minimum changed from 0.652 mm on the unquantized fit to 0.653 mm on the packed mesh. Both saved pose and raster sets retained their identities. Fresh carotid builds reproduced all non-receipt artifacts, including the exact right jugular vein, with the new recipe fingerprints.

The packed manifest `154e005f50c93cb9a8cfab55fc19fc0e5c4afdb3b95b3118f32a660dea53f26b` adds one shared mesh for a total of 7,954 portable files. All 30 source ZIPs and 4,787 worked files retained their identities, including the original shared thyroid torso. Two of 8,971 inventory rows changed. The adjudicated CSV has SHA-256 `5b5d6c67fd28ea2874847af7ce2731370b7d08297efdc66d33c1483b1dd7caac`. Wave 5A has 106 exact pins, five approved exceptions, 109 structural gaps and 28 pinned uses still needing assessment.

## Bilateral carotid torso checkpoint

The standalone left and right carotid sweeps now pin one shared s1127 torso fit. Independent review rated both 3/3/3/3 for static probe seating and field orientation. The original full-precision fit still supplies the authored probe poses. All 185,220 protected ray samples on the emitted mesh matched the original packed mesh to numerical precision, and all 98 poses and 204 full and magnified rasters retained their exact bytes. The right jugular mesh remains exact. Ordinary placement rejects a thyroid fit on either carotid side, a carotid fit on either thyroid side, mixed route declarations and rehashed one-byte mesh corruption. [Scoped reviews](https://github.com/qianyizhang/med-assets/blob/470bbfe4c5cadde2954a7f9d920600e84323c57a/experiments/ultrasound-sweep/development/asset-reviews/carotid-torso-wave-5a/reviews.json)

The packed manifest `ed3274f75cc9a0f33dbe24d1a7ca0ef9cd15c25306b84d1589c94a7e4b43f6a1` adds one shared mesh for a total of 7,955 portable files. All 30 source ZIPs and 4,787 worked files retained their identities, including the original shared carotid torso. Two of 8,971 inventory rows changed. The adjudicated CSV has SHA-256 `45f01a3ee1a4bcb4c8117049174e486b910f5cb7b5a4b102302bc58bfb87275d`. Wave 5A has 108 exact pins, five approved exceptions, 107 structural gaps and 28 pinned uses still needing assessment. The structural gaps are in breast and axilla and in the authored pregnancy sweeps.

## Breast fat envelope checkpoint

The breast survey and focused subareolar sweep now pin separate reduced HRA fat envelopes. The survey uses its recorded supine fit. The focused sweep retains the native placement. Independent review rated both 3/3/3/4 for locating the superficial fat envelope at frames 12 and 48. The accepted reductions reproduced all 24 tested turning outlines, all four saved cuts, both pose scripts, and all 294 scan and overlay files. The posterior surface loses some shallow ridging outside the named task. [Scoped reviews](https://github.com/qianyizhang/med-assets/blob/470bbfe4c5cadde2954a7f9d920600e84323c57a/experiments/ultrasound-sweep/development/asset-reviews/breast-fat-wave-5a/reviews.json)

The current breast owner record and reference recipe now pin the verified `prepare_scenes.py` digest. The historical views retain their exact fat meshes from the original recovery ZIPs. The two structural slots first identified in the exception decisions now have exact AssetKit bindings. [Owner recipe](../../../../models/breast_ultrasound/README.md)

The packed manifest `08ca867e88e4751089baf1f426455a064eacae2f4310851277546f0df0ae9502` adds two meshes for a total of 7,957 portable files. All 30 source ZIPs and 4,787 worked files retained their identities. Two of 8,971 inventory rows changed. The adjudicated CSV has SHA-256 `aad13bd3bc337f3a812eac61e5f54799dec3a2f685dd9ea8fc4ea9cf0a38a906`. Wave 5A has 110 exact pins, five approved exceptions, 105 structural gaps and 28 pinned uses still needing assessment.

## Six adult orientation tasks checkpoint

Independent review qualified six existing exact pins at 3/3/3/3. These are the IVC on the aorta sweep, the aorta on the IVC sweep, the liver exterior, the thyroid on both carotid sweeps, and the trachea on the left thyroid sweep. The aorta is visible as a 3D neighbor only at the saved IVC frame 12. Thyroid appears in both full transverse carotid views and in the right magnified transverse view. Both saved longitudinal carotid slices omit thyroid, while the 3D views show its relation to the vessels. [Scoped reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/adult-standalone-orientation-wave-5a/reviews.json)

The local Gallery reseal kept manifest `08ca867e88e4751089baf1f426455a064eacae2f4310851277546f0df0ae9502` and its 7,957 portable files. Six of 8,971 inventory rows changed qualification. The adjudicated CSV has SHA-256 `505c042f9d82b9dc42f569b380708c381d09a13d03f729260cb11af88e79a248`. Wave 5A has 110 exact pins, five approved exceptions, 105 structural gaps and 22 pinned uses still needing assessment.

## Breast areola checkpoint

The breast survey and focused subareolar sweep now pin separate HRA-derived areola exports. Independent review rated both 3/3/3/4. The survey task locates the surface ring beside the probe. The focused task locates the exposed crescent at frame 48 and observes modeled seating at frame 12. All 98 poses and 294 raster files matched, including the focused pressure rasters. Worst simulated contact displacement differences were 0.0234 mm for the survey and 0.0549 mm for the focused sweep. [Scoped reviews](https://github.com/qianyizhang/med-assets/blob/470bbfe4c5cadde2954a7f9d920600e84323c57a/experiments/ultrasound-sweep/development/asset-reviews/breast-areola-wave-5a/reviews.json)

The packed manifest `5d370f9b82052f51a0d46768533ee8f381223225660e26332945be516371e646` adds two meshes for a total of 7,959 portable files. All 30 source ZIPs and 4,787 worked files retained their identities, including both original areola meshes. Both earlier breast-fat recipes reproduced their exact meshes after removing a whole-track file pin that neither recipe reads. The adjudicated CSV contains 8,971 rows and has SHA-256 `02b536b4cbf3891cfc78f5f5d829ac8b326b9dab4d2150f0b849e65f25976105`. Wave 5A has 112 exact pins, five approved exceptions, 103 structural gaps and 22 pinned uses still needing assessment.

## Axillary vessel checkpoint

The axilla sweep now pins the exact artery and vein meshes it already served. Independent review rated each 3/3/3/4 for static location relative to the probe field and the modeled node. Both vessels are visible as 3D context at frame 12 outside the shallow sampled section. Frame 48 shows the vein beneath the node and the artery deeper than the vein. Fresh replay matched all 49 poses, 98 raster files, and the earlier node and hilum exports. The owner and its two references now record the verified shared recipe fingerprints. [Scoped reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/axilla-vessels-wave-5a/reviews.json)

The packed manifest `6ccdf263a274d510851f5cfb4263ad745c04190459d6eb5df85ec557e48d7374` retains all 7,959 portable paths, 30 source ZIPs and 4,787 worked files. Only the standalone tour declaration changed among player files. Two of 8,971 inventory rows changed. The adjudicated CSV has SHA-256 `2574a6a699b43e963387916a8732ac21a929b87d72d9b90038277ea7330db3b6`. Wave 5A has 114 exact pins, five approved exceptions, 101 structural gaps and 22 pinned uses still needing assessment.

## Mammary-lobe checkpoint

The breast survey and focused sweep now pin separate HRA-derived mammary-lobe exports. Independent review rated both 3/3/3/3 for locating the modeled lobes and their relation to the saved probe field. The two meshes use 149,790 and 149,848 triangles. Each preserves every pixel of its accepted control masks across 24 views, including the interior openings. The four saved cuts agree within numerical roundoff. Both pose scripts and all 294 raster files matched. [Scoped reviews](https://github.com/qianyizhang/med-assets/blob/470bbfe4c5cadde2954a7f9d920600e84323c57a/experiments/ultrasound-sweep/development/asset-reviews/breast-lobes-wave-5a/reviews.json)

The packed manifest `66f21e64436f736fa005c1b10258441b4d98ed7255fc438d59cac21ae93af158` adds two meshes for a total of 7,961 portable files. All 30 source ZIPs and 4,787 worked files retained their identities, including both original mammary-lobe meshes. Two of 8,971 inventory rows changed. The adjudicated CSV has SHA-256 `b37d3180c7d99cfab277c7866756142936a99300f3b5c229509256fe58bc28fb`. Wave 5A has 116 exact pins, five approved exceptions, 99 structural gaps and 22 pinned uses still needing assessment.

## Early-pregnancy context checkpoint

The early-pregnancy sweep pins the original authored cardiac-region mesh and a lighter maternal-bladder export from the same authored field. Independent review rated the two saved static tasks 3/3/3/3 and 3/3/3/4. At frame 48 the magnified overlay localizes the modeled cardiac region within the embryo. At frame 12 the full field shows the bladder in front of the uterus. The lighter bladder uses 14,548 triangles and preserves the saved section within 0.05 mm. It sits outside the magnified field. All 49 poses and 104 scan and overlay files retained their identities. [Scoped reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/early-pregnancy-context-wave-5a/reviews.json)

The packed manifest `ac4a1acb83126b5827afab11353595eb7923bd2a83fa6d7979c3081a4ca3c5ef` adds one mesh for a total of 7,962 portable files. The original dense bladder keeps its worked mesh alias. Exactly two of 8,971 inventory rows changed. The adjudicated CSV has SHA-256 `391f7ab7566d530bedb284af9f769b96b3c9c5b8d9d75d34c7be0cf1dd8c8ad0`. Wave 5A now has 118 exact pins, five approved exceptions, 97 structural gaps and 22 pinned uses still needing assessment.

## Adult economy checkpoint

Independent review qualified the two retained renal rib sets and the screening spine at 3/3/3/3 for their saved static orientation tasks. Reducing one shell saved about 17% of each complete rib set, which costs under 0.45 MB with the existing geometry. The posterior processes and recesses help show which way the vertebral stack faces during rotation. The retained spine exceeds both soft targets and passes both hard limits. Each lighter comparison lost contour detail, including two distinct loops that merged in an adjacent section. [Renal rib reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/regional-ribs-wave-5a/reviews.json) · [Screening spine review](../../../../experiments/ultrasound-sweep/development/asset-reviews/screening-context-wave-5a/reviews.json)

An ordinary rebuild produced the same packed manifest and player files as the early-pregnancy checkpoint. Exactly three of 8,971 inventory rows changed, all for the resolved economy assessments. The adjudicated CSV has SHA-256 `062d61aba6dcc06b30fdff5238883ded7170da39e51a9edcb8355397aa6dd201`. Wave 5A has 118 exact pins, five approved exceptions, 97 structural gaps and 19 pinned uses still needing assessment.

## First-trimester cord checkpoint

The fetal-profile and posterior-placenta sweeps pin one exact 6,708-triangle cord export in the authored 12-week frame. Independent review rated both static orientation tasks 3/3/3/3. Fetal frame 12 shows the loop outside the fetal abdomen, and both fetal frame-48 sections lie clear of it. Placental frame 48 shows the cord beside the posterior disc in 3D and in the full section. Both ordinary readers reject a corrupted mesh, and all 98 poses, 202 scans and overlays, and the shared worked mesh retained their identities. [Scoped reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/pregnancy-first-cord-wave-5a/reviews.json)

The packed manifest `98e990f1a16f2cd1e447b9ee3a163f31f64d3ab5b2d6a716507a7427c76b0057` retains all 7,962 portable files. The standalone tour declaration is the only file whose bytes changed. Exactly two of 8,971 inventory rows changed. The adjudicated CSV has SHA-256 `c993d5f1e96f212a94bfaa444432e8ed7aa7603cfd1b95b38a695f1dc1c3e9b0`. Wave 5A has 120 exact pins, five approved exceptions, 95 structural gaps and 19 pinned uses still needing assessment.

## Posterior breast and axilla context checkpoint

Both breast sweeps pin the same chest-wall mesh. The axilla sweep pins its original muscle mesh. Independent review rated all three exact uses 3/3/3/3 for static orientation. The survey shows the deep chest-wall layer in its saved sections. The focused sweep shows it in the sagittal 3D overview, and both saved sections lie clear of it. The axillary muscle is visible in 3D at frame 12 and reaches the saved section at frame 48. The two pectoralis uses still needed an economy assessment at this checkpoint. [Scoped reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/posterior-breast-axilla-wave-5a/reviews.json)

The packed manifest `2d3ce501b5fd3c24f3bce2d60a445a99e0aeefde87b77cc9f55ea5dd51a88a92` retains all 7,962 portable files. The standalone tour declaration is the only file whose bytes changed. The 147 saved poses and 392 raster files, including the focused pressure views, retained their identities. Exactly three of 8,971 inventory rows changed. The adjudicated CSV has SHA-256 `73ac6e704e5ac6b68adf1f08078395fde9a0a7199fb89b202621ac43c5ffbb96`. Wave 5A has 123 exact pins, five approved exceptions, 92 structural gaps and 19 pinned uses still needing assessment.

## Mid-trimester cervical canal checkpoint

The posterior-placenta sweep pins the original 4,388-triangle cervical canal in the authored 20-week frame. Independent review rated it 3/3/3/3 for locating the canal along the lower uterine contour. Frame 12 shows it in both 3D views and the full section. The frame-48 section lies clear. The two mid-trimester cord uses still needed a same-body economy comparison at this checkpoint. The owner record now pins the active `prepare_scenes.py`, whose mesh-packing routine retains the original implementation and output bytes. [Scoped review](../../../../experiments/ultrasound-sweep/development/asset-reviews/pregnancy-mid-cervical-canal-wave-5a/reviews.json)

The packed manifest `9234816523776d38dd632635e3b24782a1f869e6b1b094f6ec2fff72d73cf0af` retains all 7,962 portable files. The standalone tour declaration is the only file whose bytes changed. The original scan and overlay files and worked alias retained their identities. Exactly one of 8,971 inventory rows changed. The adjudicated CSV has SHA-256 `64984e31589676742ee0f98e6bab8e326021ebbbd72e7a50e5a3d17cd202780f`. Wave 5A has 124 exact pins, five approved exceptions, 91 structural gaps and 19 pinned uses still needing assessment.

## Authored torso reader checkpoint

The standalone reader, DeliveryGraph, inventory and metadata gate now share a native torso fit check for the existing HRA breast and axilla frames and the four authored pregnancy stages. The check binds the case, exterior, authored scale, route scope when declared, whole torso part and packed identity. It rejects undeclared parts, boolean scale values, mismatched placement and corrupt bytes. The adult voxel placement checks passed their existing regressions. A scratch binding for the exact 20-week torso reproduced all 109 ordinary placental build files byte for byte. The torso task and economy reviews remain open.

A fresh Gallery build reproduced manifest `9234816523776d38dd632635e3b24782a1f869e6b1b094f6ec2fff72d73cf0af` byte for byte and the real hydrated gate matched the cervical-canal checkpoint. The 124 exact pins, 91 structural gaps, five exceptions and 19 pending task reviews carry forward.

## Pectoralis checkpoint

Both breast sweeps pin the same original bilateral pectoralis mesh. Independent review rated each saved orientation task 3/3/3/3. The lighter comparison saved 205,200 bytes and preserved depth order and the saved survey cuts. It exceeded the frozen 1 px turning-outline criterion. Unrounded samples confirmed about 1.21 px of departure on each lateral taper. The retained mesh preserves those contours. Both focused sections lie clear of pectoralis, which is visible in the sagittal 3D overview. [Scoped reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/breast-pectoralis-wave-5a/reviews.json)

The packed manifest `c196aa97f88e527b528ce3840801e5e2ce42992f804b5fe58676befe90931597` retains all 7,962 portable files. The standalone tour declaration is the only file whose bytes changed. All 98 poses and 294 raster files, including the focused pressure views, retained their identities. Exactly two of 8,971 inventory rows changed. The adjudicated CSV has SHA-256 `6b97e4a3397698aaf510ee5638f7c867d5b161471cd90374222dd527681a3e05`. Wave 5A has 126 exact pins, five approved exceptions, 89 structural gaps and 19 pinned uses still needing assessment.

## Mid-trimester abdomen and hand checkpoint

The standalone abdomen sweep pins the original stomach, umbilical vein, kidneys, renal pelves and umbilical arteries. The spine and limbs sweep pins its original hand groups. Independent review qualified all six static tasks. The renal pelvis assessment uses the oblique scene and magnified section because axial contrast is insufficient. The hand assessment covers both groups in 3D and the ossification strokes in the one hand in the saved section. The fetal bladder and feet remain open pending geometry review. [Scoped reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/pregnancy-mid-abdomen-limbs-wave-5a/reviews.json)

The packed manifest `7df3ac3caed3fd844d5285f1eaec3c154efd90c2a8b6db8c09d2ea701743bc43` retains all 7,962 portable files. The standalone tour declaration is the only file whose bytes changed. All 98 poses, 212 raster files, and the original worked aliases retained their identities. Exactly six of 8,971 inventory rows changed. The adjudicated CSV has SHA-256 `98030a55ccd68457f4a148ed9d9268dcf5417de31c280d9ebb74d2c37ebb54cd`. Wave 5A has 132 exact pins, five approved exceptions, 83 structural gaps and 19 pinned uses still needing assessment.

## Mid-trimester cord checkpoint

The abdomen and posterior-placenta sweeps now pin one 6,952-triangle cord mesh extracted from the same authored field. It saves 44% of the original payload. Independent review rated both frame-48 tasks 3/3/3/4 for orienting the loop and its visible course toward the fetal and placental joins. Saved sections retain connected overlap at both ends. The local difference near the placental approach reaches 1.18 mm and limits the assessment to orientation at the saved scale. The original scans, poses and worked cord alias retain their identities. [Scoped reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/pregnancy-mid-cord-wave-5a/reviews.json)

The packed manifest `58a5a567bd1c1c2a65da8a89a67ab9961d906e64daa9ff1fca25704cb860c790` adds one mesh for a total of 7,963 portable files. The original cord digest remains available through the verified abdomen ZIP. Only the standalone tour declaration changed among existing player files. The standalone fetal visibility control and original Worked renderer retain their exact bytes. Exactly two of 8,971 inventory rows changed. The adjudicated CSV has SHA-256 `95cbe7625ab8c3c1c4b50c18df2061dfd840a52770af56910b9f66912261089d`. Wave 5A has 134 exact pins, five approved exceptions, 81 structural gaps and 19 pinned uses still needing assessment.

## Late-trimester context checkpoint

Independent review qualified eight static orientation tasks across late Biometry, Cord and Presentation. Seven original native meshes replay byte for byte. Biometry and Cord share the umbilical vein mesh and have separate task reviews. The saved Biometry femur at frame 48 remains open for an economy comparison. Declared mesh loads are above the soft threshold in Biometry and Presentation and within the hard limit in both. [Scoped reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/pregnancy-late-context-wave-5a/reviews.json)

The packed manifest `6e73a5aee68a056d29ba03a53bb9a7677319710fbff8f76d69b30115c57c6bff` retains all 7,963 portable files and the 30 source archives. The standalone tour declaration is the only player file that changed. The 147 saved poses, 296 rasters, all eight paired browser views and all 4,794 Worked route identities match the preceding seal. The native reader rejects wrong-stage, wrong-slot and resealed corrupt exports. Exactly eight of 8,971 inventory rows changed. The adjudicated CSV has SHA-256 `1c51be9f13fcc104bc097355f6c95ee46f816f217280b2241b9bc49d10f29a9a`. Wave 5A has 142 exact pins, five approved exceptions, 73 structural gaps and 19 pinned uses still needing assessment.

## Pancreas decision frontier

Pancreas r02 keeps its accepted exterior-orientation use and its four-axis scores of 3/2/3/4. The frozen exterior check and both saved routes replayed on the exact mesh. A 12 mm shift failed the identity and geometry checks. The raw saved plane continues to miss by about 10 mm.

Both fairing trials passed their frozen geometry and budget limits. Independent form review held the compact patch (`bce277927485c593ceb6894937b81a8c3a9db11a5ae58bc41d00c73a21b2b4e8`) and the elongated strip (`50cb3e5ead29875566af01b3f690354ea3b280cb1f0df7351fff20d7fd35c5fa`). The detail crops showed local smoothing. At the 180 mm teaching scale and in both saved routes, the inner border remained difficult to follow. No trial earned a new score or consumer binding.

The second hold reached the original review limit. The campaign lead authorized resuming 5A and one additional bounded Astra High polish pass for the pancreas. The existing task, clinical limits and protected geometry criteria govern that pass. The Wave 5A closure gate still applies before 5B.

The additional pass found both projections and the intervening notch in the pinned donor label at the 180 mm reverse camera. Across the measured segment, r02 follows the donor silhouette within 0.41 mm on average and 0.89 mm at worst. The label cannot establish whether those features are anatomy or segmentation error. The pass retained r02 and its existing assessment. Its standalone task review and the below-target form criterion remain open.

## Breast duct decision frontier

Both standalone duct slots entered Wave 5A as structural gaps. An exact replay of the two historical 8,000-triangle exports measured 6.15 px worst outline error against the 1 px limit in 24 fixed views. The smallest historical exports recorded as passing that limit used 10,438 triangles for the survey and 11,478 for the focused sweep. The common worst view shows a small opening where two separate source shells overlap in projection. Failures also occur in other views. The original display, all 98 saved poses and 294 raster files, and both original worked mesh aliases retained their identities. [Wave 3A decisions](../wave-3a/delivery.json)

The campaign lead authorized one bounded source-preserving trial and resumed the other Wave 5A slices. The trial follows the existing branch and junction geometry and protects the saved right-side sections, papilla relationship and both turning outlines. The cap remains 8,000 triangles per export and the outline limit remains 1 px. Astra High reviews and can polish this candidate. An exception to either numeric limit requires its explicit judgment for the exact export and task. AssetKit ownership, protected landmarks, four-axis task evidence and the Wave 5A closure gate still apply.

The bounded trial reproduced both 8,000-triangle exports byte for byte. The survey `e11681b8879b180b5e16457dd47bbfd3bec5d4787dbc73a751738ccc9435a389` reached 4.65 px outline error. The focused export `cc7b56e8d948e63b5c2fc4a3c299207ebe9d78d1c41b26d5067d5cc360f8ae1f` reached 6.15 px. Every tested turning view exceeded 1 px. All four saved cuts and the fixed papilla landmark passed. Independent exact geometry checks found 86 and 85 crossing triangle pairs across 17 and 18 source envelopes. The corresponding dense source regions were clean. The projected openings and surface folds require separate corrections across both sides.

Astra High held both exports and retained both numeric limits for that trial. Its verdict found no local polish that could resolve the distributed failures within the trial. The original standalone meshes, worked aliases, 98 poses and 294 rasters retained their identities. Both slots stayed open at that checkpoint. The local independent evidence index has SHA-256 `6fe0bcff4991bdc8ba1d424397edf7cc6b08446a87f5b110eb5dd9bf95f219dd`.

## First-trimester landmark visibility frontier

Calvarium, falx, nuchal space and spinal echoes remain open in both first-trimester standalone sweeps. The exact stock meshes reproduced. Hiding each landmark in the ordinary player changed zero pixels in both saved camera views. Hiding the opaque fetal exterior in the diagnostic exposed all four. The visible cord served as a positive control. The fetal-profile sections label the modeled landmarks, and the posterior-placenta overlays omit those labels. The independent evidence has SHA-256 `47bf2d5f6037395536edb0f92a27e673adcccf3bc2df6e24dc59d0cb381ffd40`.

The existing default fetal exterior provides context for the fetal profile and both accepted cord tasks. The campaign lead authorized one opt-in visibility test. In the packaged Gallery, **Hide fetal exterior** is available on the two standalone sweeps. The keyboard and pointer controls reveal the target landmarks. All ten saved camera views reproduce their exact default pixels when the exterior is restored. Both default cord witnesses, the viewport layout and saved scan and overlay pixels passed their comparisons. The raw research player and Worked playback retain the original renderer.

The checked Gallery manifest is `217d5ab028ea74e9f0b8393aa301c5c2e31dbedbd86c7e1119f61741843ca403`. Its only changed player path is the standalone `scene.js`. All 4,794 Worked routes and 30 original archives kept their identities. The 8,971-row inventory and qualification results match the prior checkpoint. All eight landmark uses stay open for independent task, economy and topology review.

A follow-up on the sealed Gallery reproduced the opt-in visibility of all eight exact uses. The falx remains faint in some 3D cameras. The calvarium exceeds the soft face target, and each of the four stock bodies still needs economy evidence. The spinal echoes include two tiny closed components that lie outside the five saved review planes. The new visibility evidence leaves the eight inventory rows unchanged.

## Mid- and late-trimester landmark visibility checkpoint

**Hide fetal exterior** now also appears in the standalone mid-trimester brain, heart, abdomen, spine and limbs sweeps and in late-trimester Biometry. Independent Chrome verification matched the default and restored pixels at 26 saved stops in two cameras per stop. An additional mid-brain check at its ordinary 32% torso setting matched the default view after restoration. Keyboard input and reset passed. Embedded viewers and Worked companions retain their existing controls. The original two first-trimester routes retain the same behavior.

Early visibility probes found that all 25 targeted mid- and late-trimester landmarks contributed pixels in both tested cameras. The mid-trimester nasal bone, nares and left atrium gave small visual signals. The late falx was clearer in the oblique view than in the axial view. The probe fixes the replay views for part-level assessment. The 25 uses retain their pending bindings and task ratings.

The packed manifest `48fcda8b4353996011d8603e51981a344b26ea9c5d0b0dce6018789f8c5bb3e3` changes only the standalone `scene.js`. All 4,794 Worked routes, 30 original archives, saved pose and raster identities, and 8,971 raw inventory rows match the preceding seal. Three same-size mesh corruptions reproduced the expected identity rejection and kept the scans readable. The independent evidence index has SHA-256 `461b0cfa70f0dc96378e76c7d7ee0f59423ee8be7b0452a4ed5f66aab7b018be`. Wave 5A remains at 142 exact pins, five approved exceptions, 73 structural gaps and 19 pinned uses still needing assessment.

## Pregnancy torso checkpoint

Eleven standalone uses now pin exact maternal torso exports in the authored 7-, 12-, 20-, and 32-week frames. Early and first trimester share one mesh body with separate stage-specific bindings. Mid and late trimester each use a separate mesh. The three bodies each contain 48,000 triangles. Independent review rated each exact use 4/3/3/4 for static probe orientation in its named saved views. [Scoped reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/pregnancy-torsos-wave-5a/reviews.json)

The first mid-trimester candidate exceeded the 1.5 mm surface limit at the superior cap. The replacement preserves the cap seams. All 16 previous failing samples now match the original surface and the largest new sampled departure is 0.86 mm. Probe seating showed zero measured drift. The original poses, scans and overlays retain their identities.

The packed manifest `ae3ab68270701a22a7e62594d5a17e9f853573ed65357012c427e37efe45900a` adds three geometry routes for a total of 7,966 portable player files. All 4,794 Worked routes, 30 source archives, original torso geometry aliases, the fetal visibility control, and the shared mid-trimester cord retain their identities. The standalone tour declaration is the only prior player payload that changes. The hydrated inventory changes exactly eleven of 8,971 rows. Its adjudicated CSV has SHA-256 `6e94e25da26a97529be8f6f0099f8b88260840f9a507d4be2e7a841ffa0582c1`. Wave 5A has 153 exact pins, five approved exceptions, 62 structural gaps and 19 pinned uses still needing assessment.

## Breast and axilla checkpoint

The breast survey, focused breast and axilla sweeps now pin separately fitted native torsos. Each export contains 149,800 triangles and meets both hard delivery limits. The soft economy warnings remain visible. The focused papilla had a 43.5 mm anterior mismatch in the survey frame. The accepted 10,000-triangle nipple comes from the survey-native papilla and preserves the saved contact and its relation to the duct. [Scoped reviews](https://github.com/qianyizhang/med-assets/blob/470bbfe4c5cadde2954a7f9d920600e84323c57a/experiments/ultrasound-sweep/development/asset-reviews/breast-axilla-wave-5a/reviews.json)

Both standalone duct sweeps now pin separate 12,000-triangle exports under the authorized cap. The sample maximum is 0.9014 px across the 24 frozen directions in three sampling modes. Both meshes preserve 44 closed shells and pass the exact crossing audit. All four saved duct sections match the originals. Between sampled directions a projected gap reaches 4.93 px outside the saved task sections. Independent review qualified the two static tasks at 3/3/3/4 for locating the modeled duct beside the gland and the branch beneath the right papilla. Continuous-orbit fidelity, branch tracing and clinical measurement remain unqualified. [Breast owner recipe](../../../../models/breast_ultrasound/README.md)

The packed manifest `cfb72af3c5adba6f27c34bd6f8c6c0b43e09f8b2b1b1b9fe047231228f59d0bf` adds six geometry routes for a total of 7,972 portable player files. All 4,794 Worked routes, 30 original archives, 147 affected poses and 392 scan and overlay rasters retain their identities. The six signed rows comprise five fitted variants and one canonical export. No structural gaps remain in Breast and Axilla. The 8,971-row adjudicated CSV has SHA-256 `4fde0fd064e881bf621e6d96504e99ea8d9d80019c3eb4f47d8e444ce7dc48d9`. Wave 5A has 159 exact pins, five approved exceptions, 56 structural gaps and 19 pinned uses still needing assessment.

## Pregnancy maternal context checkpoint

Seventeen standalone uses now pin six replayable exports in their authored gestational frames. Independent review rated each 4/3/3/4 for its named static orientation task. The 7-week rim, 12-week maternal bladder, 20-week outer uterine wall and bladder, and 32-week outer uterine wall retain their saved orientations. In the 12-week fetal profile the center ray misses the maternal bladder at frame 12, while its peripheral pixels remain distinct from the labeled fetal bladder. The accepted 32-week uterine mesh keeps its eight protected opening windows and reaches a maximum 0.79 px outline shift across the 24 sampled directions. [Scoped reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/pregnancy-maternal-context-wave-5a/reviews.json)

In the five standalone 20-week sweeps, the new **Show cavity boundary** control draws the modeled cavity intersection with the current probe plane. It starts off. The accepted cavity tasks use the highlighted contour to distinguish it from the nearby inner uterine wall. All 12 tested camera pairs reproduce the same default pixels when the control is turned off. The control is excluded from embedded and Worked playback. The reviewed use is orientation in the authored model. Clinical tracing, segmentation and volumetry remain outside scope.

The packed manifest `9a77efdd33fd7219c0dca06f0fcc658b68e9824a958f469448c3c28aa6f47c3a` adds six immutable meshes for 7,978 portable files. The standalone declaration and renderer are the only changed existing player payloads. All 4,794 Worked routes, 30 source archives, 539 pregnancy poses and 1,128 scan and overlay rasters retain their identities. The ordinary assembler rejected all 17 resealed corruptions. Exactly 17 rows changed in the 8,971-row inventory. The adjudicated CSV SHA-256 is `ca3c30bcb148be3dde3caf12edd46fc82525ac7fdcb0364bd9e519cf5980dbe4`. Wave 5A has 176 exact pins, five approved exceptions, 39 structural gaps and 19 pinned uses still needing assessment.

## Standalone pregnancy load budgets

The [scoped budget record](standalone-load-budgets.json) captures the existing anatomy request roles and mesh bytes from the sealed B3 Gallery. Each listed route uses its original number of anatomy requests as its ceiling. In `uv run assetkit economy`, a route exceeding the default of 12 governed exports can use that ceiling when its projected anatomy still has the same roles and fits the B3 mesh-byte total. The projection uses registered sizes for pinned meshes and B3 sizes for the remaining roles. The standard export and consumer byte, triangle and utilization checks still apply.

AssetKit pins the approved record SHA-256. The hydrated `gate-release` and `preview-lock` recheck the exact roles and aggregate anatomy bytes from the verified packed player. The record also binds the B3 standalone routes, including the entrypoint alias and each sweep's pose script, and the tour declaration fields that control playback. New geometry URLs require exact bindings. B3 geometry used by archived or Worked playback may stay available. Match all six routes against the sealed baseline before changing these runtime inputs or the approved record. Keep each candidate build and its browser receipt together. Each exact teaching task still needs its own verdict.

## First-trimester fetal landmark checkpoint

The fetal profile and posterior placenta sweeps now pin seven shared 12-week exports with 14 separate task reviews. Ten uses scored 4/3/3/4. Nasal bone and fetal bladder each scored 4/3/3/3 in both sweeps. Each review uses the exact saved view and controls that make its target visible. Both choroid plexus reviews identify the separate bodies. In the placental sweep, the bodies overlap in sagittal and separate in oblique. The local source repair merged one coincident corner and removed exactly two zero-area faces before reduction. The export has two outward shells and no detected intersections. The placental falx is qualified at frame 48 with the ordinary axial view, 3.2× zoom, two left orbit steps and **Hide fetal exterior** enabled. [Scoped reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/pregnancy-first-fetal-landmarks-wave-5a/reviews.json)

Each route retains its 14 existing anatomy requests. Its total mesh payload fell from 4.54 MB to 2.04 MB under the sealed route budget. The maternal bladder added in the prior batch retains its exact mesh, and the paired browser checks confirm the reviewed fetal landmarks remain visible close to it. The original acquisitions, 98 poses, 202 scan and overlay rasters, 30 archives and 4,794 Worked URLs retain their identities.

The packed manifest `668251db1f70fb08e23f770b466ffc0843b6bbfe081506c3baa28dfca0a5cafc` adds six immutable geometry routes for 7,984 portable files. Only the existing standalone declaration changes. Exactly 14 of 8,971 inventory rows changed. The adjudicated CSV SHA-256 is `8082db010b3d76e93b40ecaced660c5ed39d3293679fb501a914cb994eaa2e38`. Wave 5A has 190 exact pins, five approved exceptions, 25 structural gaps and 19 pinned uses still needing assessment.

## Mid-trimester brain and face checkpoint

The mid-brain sweep now pins eleven separately reviewed 20-week landmarks. Nine exports are lighter and the nares and nasal bone use their exact original meshes. The nine reductions scored 4/3/3/4. The two original meshes scored 4/3/3/3. The nasal bridge uses the saved midsagittal section and oblique 3D because the sagittal 3D view shows only a fragment. [Scoped reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/pregnancy-mid-neuro-face-wave-5a/reviews.json)

The first thalami trial missed the 1 px turning limit at the notch between the projected lobes. The accepted 2,000-triangle version preserves 695 directed source faces and two outward closed shells. Its worst frozen outline difference is 0.56 px. At frame 20 the oblique 3D view and magnified section resolve both lobes beside the cavum. Axial 3D superimposes the lobes.

The sweep keeps 17 anatomy requests and reduces their payload from 4.40 MB to 2.03 MB. The packed manifest `a4727974c9488375771af95489f22f356db658e793721b8a99848a0ff0d60b64` adds nine immutable geometry routes for 7,993 portable files. The existing standalone declaration is the only old player payload that changes. All 49 saved poses, 108 scan and overlay rasters, 30 original archives and 4,794 Worked URLs retain their identities. Exactly 11 of 8,971 inventory rows changed. The adjudicated CSV SHA-256 is `ef3ad393f9059a9b05cb60b6e798182832f1568569a01948e9292378da396899`. Wave 5A has 201 exact pins, five approved exceptions, 14 structural gaps and 19 pinned uses still needing assessment.

## Mid-trimester heart and fetal landmarks checkpoint

The mid-heart sweep now pins ten separate exports. Nine tasks scored 4/3/3/4. The diaphragm scored 3/3/3/4 for identifying the bowed sheet in the oblique scene. Its frame-8 section misses the sheet. The left atrium uses the ordinary sagittal view and magnified frame-8 section. The other tested cameras give a weaker contour or leave it occluded. The reviews cover static orientation and keep clinical measurements outside scope. [Scoped reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/pregnancy-fetal-landmarks-wave-5a/reviews.json)

Four additional tasks cover the mid-abdomen fetal bladder, mid-spine-and-limbs feet, and late-biometry falx and femur. Each scored 4/3/3/4. The fetal bladder repair merges eight coincident packed vertices and removes 16 zero-area faces, with unchanged volume before reduction. The feet keep all 14 outward shells, three handles and 8,629 protected facets. Three local vertex moves eliminated four confirmed crossings from the 13,000-triangle trial. The largest frozen outline shift remains 0.71 px. The late femur uses the current full frame-48 overlay and retains the original Worked measurement evidence.

Chrome reproduced the same anatomy request counts on mid-heart, mid-abdomen, mid-spine-and-limbs and late biometry, respectively 17, 13, 9 and 13. Each mesh payload fell. The packed manifest `fbf8b4f4f1669305b05a290ffd9bf3550db67ab00e0c955aeaa2a520e56a6b04` adds 14 immutable geometry routes and has 8,007 portable files. The standalone declaration is the only existing player payload that changes. All 30 archives and 4,794 Worked routes retain their identities. Exactly 14 of 8,971 inventory rows changed. The adjudicated CSV SHA-256 is `1516e94f5da0fecbceb3c51a8577d50855276e8509136bed51c00d5aee96631d`. Wave 5A has 215 exact pins, five approved procedural exceptions and zero structural gaps. The closure gate still rejects the 19 pinned uses with pending task assessment.

## Final standalone task reviews

Independent review completed the 19 outstanding learner tasks. Eighteen retain their exact mesh, and the right-kidney sweep uses the new s1233 inferior liver fit for the saved renal views. The 42,000-triangle fit preserves the registered contours at frames 12 and 48. The unchanged right-kidney exterior still supports distinguishing the poles and medial recess. The existing renal caliper remains held. The older liver mesh retains its digest route, portal-vein Worked alias and Library revision. [Adult reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/adult-standalone-final-wave-5a/reviews.json)

The first- and late-trimester batch qualified seven named tasks. The mid-trimester batch qualified nine, including the three route-specific placental orientation tasks in their saved sagittal context. [First and late reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/pregnancy-first-late-standalone-final-wave-5a/reviews.json) · [Mid-trimester reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/pregnancy-mid-standalone-final-wave-5a/reviews.json)

The exact pancreas r02 standalone use closes under the [donor-limited quality exception](pancreas-quality-exception.json). The four scores remain 3/2/3/4 with the form score below target. The learner can use the saved stops to locate the head, uncinate region, body and tail on the exterior. The internal, measurement and clinical limits remain in force. A higher-resolution or alternative donor reopens the decision.

The packed manifest `e4d2b3236c8d852bf07942a893ff6adcd6ef882ae41aba7ccab7a4db108beb49` adds one immutable geometry route and changes the standalone declaration. All 30 source ZIPs and 4,794 Worked route identities match the preceding seal. The strict hydrated gate verified 8,971 inventory rows and 8,008 portable player files. Wave 5A accounts for all 220 standalone slots with 215 exact pins and five approved procedural exceptions. The pancreas quality exception is one of those pins. Zero structural gaps or pending standalone reviews remain.

The adjudicated inventory SHA-256 is `0370b6ad9c9008207b98c489c0a8da2a6e5fcba5a5f41453778d6fe5733c4296`. The actual packed browser checks reopened the signed saved views and rejected both a wrong liver body and a corrupt replacement while preserving the saved scan.

## Wave 5A closeout

**Closed locally.** The [delivery record](delivery.json) pins the qualified commit, packed manifest, strict gate receipt and before-and-after inventory. The original survey receipt remains the frozen baseline. Of 8,971 rows, 170 raw rows and 175 adjudicated rows changed since launch, all on standalone sweeps.

The ordinary offline verifier now checks Wave 5A metadata in a pointer-only checkout. The strict exit uses the verified pack with hydrated inputs and requires zero unresolved standalone slots. The offline check rejects both a changed protected pin and an undeclared slot. The final packed browser check reopened the named views and accepted Worked playback at the saved chapters. The full payload check verified indexed files against their declared sizes and SHA-256 digests.

The Gallery candidate and commits are local. The approved six-chapter [Thyroid trial](../wave-5b-trial/README.md) is consolidated as an opt-in replay. Formal Wave 5B opening and Gallery promotion require separate authorization.

## Comparison retirement

The [pre-retirement review tree](https://github.com/qianyizhang/med-assets/tree/470bbfe4c5cadde2954a7f9d920600e84323c57a/experiments/ultrasound-sweep/development/asset-reviews) preserves the original scores and measurements.
The [collection catalog](../../../../transport/collection-archives.json) pins the archived files.
Archive membership does not require a live comparison.

- Retired 22 superseded Wave 5A assessments. Shared s1233 and s1127 exteriors replace 14 torso assessments. Shared HRA exteriors replace three torsos and the survey areola. Shared breast fat and lobe reviews replace four more. Each replacement matches the current case, part, mesh and pose.
- Of 313 archived Wave 5A images, 45 served only those assessments. The 148 retained assessments use 268 images, including two shared with retired rows. Keep the focused areola, nipple and duct tasks, pregnancy and jugular verification, and the pancreas form score of 2.
- Retired the seven original organ trials and their 35 images from Workbench. Each has a newer standalone review. The original spleen and pancreas form findings remain in history. The current pancreas exception still limits teaching to orientation.
- Preserve the below-target pancreas and thyroid records required by the survey receipt, including the two thyroid r03 uses. A later passing assessment does not change a recorded failure.
