# Wave 5A · Standalone sweeps

**Closed locally.** The [delivery record](https://github.com/qianyizhang/med-assets/blob/d93db10618e655842e2739984d81ef7f5ebada44/records/campaigns/ultrasound-refinement/wave-5a/delivery.json) pins the qualified
candidate, packed manifest, inventory changes and strict check. Of 220 standalone
slots, 215 had exact AssetKit pins and five had procedural exceptions. No structural
gaps or unreviewed pinned tasks remained. One pin required a quality exception.

The [baseline survey](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/campaigns/ultrasound-refinement/wave-5-survey.json) covered 8,971 rows. All 175 changed
adjudicated rows were standalone uses. The packed check verified 8,008 player
files and preserved all 4,794 Worked routes. The [checkpoint history](https://github.com/qianyizhang/med-assets/blob/46a2ccdececaa5dd943b8c880361efb4645634e7/records/campaigns/ultrasound-refinement/wave-5a/README.md)
records the intermediate seals, trials, reviewer findings and measurements.
See [Wave 5B](../wave-5b/README.md) and the [combined closeout](../wave-5-closeout.md)
for subsequent Worked decisions and playback holds.

## Standalone exception decisions

The [five exceptions](exceptions.json) apply to the named acquisitions only.

The two `breast_fat` slots require AssetKit pins. Both use the named HRA fat donors. The right breast layer sweep applies the nonrigid supine fit, which requires a variant. The nipple-and-duct sweep retains the named donor geometry. These two decisions add structural work relative to the original seven proposals. [HRA package](../../../../models/breasts_hra/asset.record.json) · [Donor loading](../../../../experiments/ultrasound-sweep/breast_anatomy.py#L277) · [Supine model](../../../../experiments/ultrasound-sweep/breast_layers.py#L105) · [Focused route](../../../../experiments/ultrasound-sweep/breast_nipple.py#L63)

The four deep and retromammary fat slots depict continuous tissue layers derived from the fat envelope. Their use in the two named breast acquisitions is approved as `diffuse-interface`. The late-pregnancy vertical fluid span is a guide with calculated endpoints and is approved as `signal-measurement`. The amniotic cavity and other structures that bound the span have their own AssetKit bindings. [Posterior fat layers](../../../../experiments/ultrasound-sweep/breast_anatomy.py#L289) · [Survey fat modeling](../../../../experiments/ultrasound-sweep/breast_layers.py#L58) · [Fluid span guide](../../../../experiments/ultrasound-sweep/gestational_anatomy.py#L475) · [Scoped approvals](exceptions.json)

## Pancreas and kidney limits

The exact pancreas r02 standalone use closes under the [donor-limited quality exception](pancreas-quality-exception.json). The four scores remain 3/2/3/4 with the form score below target. The learner can use the saved stops to locate the head, uncinate region, body and tail on the exterior. The internal, measurement and clinical limits remain in force. A higher-resolution or alternative donor reopens the decision.

Two fairing trials failed to improve the inner border at teaching scale. The
additional donor comparison measured a mean silhouette distance of 0.41 mm
and a maximum of 0.89 mm. The donor cannot distinguish anatomy from segmentation
error. The raw saved plane still misses by about 10 mm. Neither the exception
nor later replay changes the form score.

Independent review completed the 19 outstanding learner tasks. Eighteen retain their exact mesh, and the right-kidney sweep uses the new s1233 inferior liver fit for the saved renal views. The 42,000-triangle fit preserves the registered contours at frames 12 and 48. The unchanged right-kidney exterior still supports distinguishing the poles and medial recess. The existing renal caliper remains held. The older liver mesh retains its digest route, portal-vein Worked alias and Library revision. [Adult reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/adult-standalone-final-wave-5a/reviews.json)

The [right-kidney decision](https://github.com/qianyizhang/med-assets/blob/d93db10618e655842e2739984d81ef7f5ebada44/records/campaigns/ultrasound-refinement/wave-1b/README.md) explains why the straight span
through the medial recess cannot teach a continuous tissue measurement.

## Adult economy checkpoint

Independent review qualified the two retained renal rib sets and the screening spine at 3/3/3/3 for their saved static orientation tasks. Reducing one shell saved about 17% of each complete rib set, which costs under 0.45 MB with the existing geometry. The posterior processes and recesses help show which way the vertebral stack faces during rotation. The retained spine exceeds both soft targets and passes both hard limits. Each lighter comparison lost contour detail, including two distinct loops that merged in an adjacent section. [Renal rib reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/regional-ribs-wave-5a/reviews.json) · [Screening spine review](../../../../experiments/ultrasound-sweep/development/asset-reviews/screening-context-wave-5a/reviews.json)

## Breast and axilla checkpoint

The survey, focused breast and axilla acquisitions required distinct placement.
The focused papilla missed the survey frame by 43.5 mm anteriorly. The accepted
10,000-triangle nipple came from the survey-native papilla and preserved contact
and duct position. See the [original fit reviews](https://github.com/qianyizhang/med-assets/blob/470bbfe4c5cadde2954a7f9d920600e84323c57a/experiments/ultrasound-sweep/development/asset-reviews/breast-axilla-wave-5a/reviews.json)
for the tested versions.

Both standalone duct sweeps now pin separate 12,000-triangle exports under the authorized cap. The sample maximum is 0.9014 px across the 24 frozen directions in three sampling modes. Both meshes preserve 44 closed shells and pass the exact crossing audit. All four saved duct sections match the originals. Between sampled directions a projected gap reaches 4.93 px outside the saved task sections. Independent review qualified the two static tasks at 3/3/3/4 for locating the modeled duct beside the gland and the branch beneath the right papilla. Continuous-orbit fidelity, branch tracing and clinical measurement remain unqualified. [Breast owner recipe](../../../../models/breast_ultrasound/README.md)

## Standalone pregnancy load budgets

The [scoped budget record](standalone-load-budgets.json) captures the existing anatomy request roles and mesh bytes from the sealed B3 Gallery. Each listed route uses its original number of anatomy requests as its ceiling. In `uv run assetkit economy`, a route exceeding the default of 12 governed exports can use that ceiling when its projected anatomy still has the same roles and fits the B3 mesh-byte total. The projection uses registered sizes for pinned meshes and B3 sizes for the remaining roles. The standard export and consumer byte, triangle and utilization checks still apply.

AssetKit pins the approved record SHA-256. The hydrated `gate-release` and `preview-lock` recheck the exact roles and aggregate anatomy bytes from the verified packed player. The record also binds the B3 standalone routes, including the entrypoint alias and each sweep's pose script, and the tour declaration fields that control playback. New geometry URLs require exact bindings. B3 geometry used by archived or Worked playback may stay available. Match all six routes against the sealed baseline before changing these runtime inputs or the approved record. Keep each candidate build and its browser receipt together. Each exact teaching task still needs its own verdict.

The first- and late-trimester batch qualified seven named tasks. The mid-trimester batch qualified nine, including the three route-specific placental orientation tasks in their saved sagittal context. [First and late reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/pregnancy-first-late-standalone-final-wave-5a/reviews.json) · [Mid-trimester reviews](../../../../experiments/ultrasound-sweep/development/asset-reviews/pregnancy-mid-standalone-final-wave-5a/reviews.json)

The [mid-trimester heart](../../../../models/pregnancy_mid_ultrasound/README.md#fetal-heart-and-thorax)
tasks cover static orientation. The diaphragm is visible in the oblique scene
but the frame-8 section misses it. The left atrium needs the tested sagittal
view and magnified section. The separate articulated study remains a draft.

## Wave 5A closeout

Use the [Wave 5 plan](https://github.com/qianyizhang/med-assets/blob/d93db10618e655842e2739984d81ef7f5ebada44/docs/ultrasound/wave-5-plan.md#wave-5a-acceptance-details)
for acceptance. The ordinary offline gate checks metadata with LFS pointers.
The strict check needs the verified pack and hydrated inputs. The browser
reopened the signed views and rejected a wrong liver body and a corrupt
replacement while preserving the saved scan. The local result did not authorize
Gallery publication.

## Comparison retirement

The [pre-retirement review tree](https://github.com/qianyizhang/med-assets/tree/470bbfe4c5cadde2954a7f9d920600e84323c57a/experiments/ultrasound-sweep/development/asset-reviews) preserves the original scores and measurements.
The [collection catalog](../../../../transport/collection-archives.json) pins the archived files.
Archive membership does not require a live comparison.

- Retired 22 superseded Wave 5A assessments. Shared s1233 and s1127 exteriors replace 14 torso assessments. Shared HRA exteriors replace three torsos and the survey areola. Shared breast fat and lobe reviews replace four more. Each replacement matches the current case, part, mesh and pose.
- Of 313 archived Wave 5A images, 45 served only those assessments. The 148 retained assessments use 268 images, including two shared with retired rows. Keep the focused areola, nipple and duct tasks, pregnancy and jugular verification, and the pancreas form score of 2.
- Retired the seven original organ trials and their 35 images from Workbench. Each has a newer standalone review. The original spleen and pancreas form findings remain in history. The current pancreas exception still limits teaching to orientation.
- Preserve the below-target pancreas and thyroid records required by the survey receipt, including the two thyroid r03 uses. A later passing assessment does not change a recorded failure.
