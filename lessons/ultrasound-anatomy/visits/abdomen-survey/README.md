# s1233 abdominal survey and limited pancreas

The two declarations share sealed s1233 CT stations and currently select 31 of their 36 worked chapters. The five held chapters continue to open their frozen ordinary views and existing comparisons. See the [campaign record](../../../../records/campaigns/ultrasound-refinement/wave-5b/README.md) for the cumulative decision.

## Supported acquisition changes

| Task | Before | Registered acquisition |
| --- | --- | --- |
| Right liver and transverse liver | The first chapter used liver frame 12 as a separate-subject teaching exemplar. The second used a procedural transverse figure. | Liver frames 1 and 8 have CT contour p95 of 1.495 and 1.441 mm, respectively. The original exemplar pose measured 2.469 mm at the 1.5 mm limit. The registered views demonstrate the outline and portal context. The worked 144.3 mm span is unavailable at these stations. |
| Gallbladder long and short axis | The ordinary casebook illustrated a 2 mm anterior wall. Only the long axis used the separate s1233 exemplar in the comprehensive tour. | Both visits use exact native frames 12 and 48. The s1233 label supports the visible contour and lumen outline. The anterior wall caliper is unavailable because this input has no separately labeled anterior wall surfaces. |
| Pancreatic body and head | A separate s1233 orientation exemplar and a procedural right parasagittal view. | Registered body and head stations use pancreas frames 12 and 48. The r02 exterior supports orientation. At the body frame the raw section still exceeds the 1.5 mm contour limit. |
| Pancreatic tail | Procedural view through a splenic window. | The tracked recipe seats a new CT plane at the native and fitted splenic surfaces. Saved frame 12 has 597 native tail pixels and seven angular bins with splenic foreground before the tail. The fitted contact residual was 0.202 mm. Tail and spleen contour p95 were 0.646 and 0.882 mm. Pancreatic r02 retains its established orientation scope. |
| Spleen and both kidneys | The casebook gives 113.9 mm splenic, 107 mm right renal and 113 mm left renal lengths. The comprehensive tour adopted separate s1233 exemplars for the long-axis orientation tasks. | Both visits use long and short native views. Long-axis splenic and left renal full spans are unavailable in these acquired fields. The existing right renal 103.3 mm exterior chord crosses the medial hilar recess. The continuous-tissue caliper remains held. |
| Aorta and IVC | The procedural aorta illustration lists an 18 mm outer-wall AP diameter. The long-axis caval chapter includes an authored hepatic-vein comparison. | Native aortic frame 48 gives a 19.9 mm segmented AP chord. Independent endpoint departures are 0.288 and 0.002 mm. Aortic and caval long views use their native frame 12. The authored hepatic-vein comparison remains selectable. The registered static vessels support contour and orientation. |
| Limited pancreatic attempts | A procedural bowel-gas field and left lateral repeat. | Two distinct native poses use the pinned CT and gut masks to locate an acoustic barrier. The projected shadow moves 4.747 mm at 110 mm depth. The head is visible. The body and its in-frame tail portions stay behind the barrier for each sampled frame. The full gland exterior survives 3D orbit. The report withholds characterization and measurements for the obscured body and tail. |

### Holds

| Visit and chapter | Remaining evidence |
| --- | --- |
| Survey `abd-left-liver` | The bounded s1233 subxiphoid search found zero planes with both the left portal landmark and native/fitted contact. The original subxiphoid chapter remains readable. |
| Survey `abd-portal-doppler` | The governed portal exterior and the worked hepatopetal illustration remain available. The sample gate and illustrated direction need binding to the same registered beam and geometry. |
| Survey `abd-hepatic-vein-doppler` | Native s1233 has no separate hepatic-vein label. The governed authored confluence covers orientation. The beam, sample gate and phasic trace need an independent binding for that geometry. |
| Survey and limited pancreas `abd-cbd` | No native extrahepatic lumen segmentation or exact governed substitute supports the two inner-wall endpoints of the illustrated 4 mm caliper. |

### Approved exception

The lead approved the registered bowel-gas acoustic exception for `abd-pancreas-limited` and `pancreas-retry`. The independently replayed barrier comes from CT below −510 HU inside the frozen stomach, colon and small-bowel masks. Spatial partitions of the native pancreas mask separate the sampled visible head and hidden body/tail from a neck transition. The partitions serve probe testing. The fitted whole r02 pancreas remains an exterior orientation model. The modeled field and shadow demonstrate visibility limits in these two planes. [Batch 2 decision](../../../../records/campaigns/ultrasound-refinement/wave-5b/batch-2.md#lead-decision)

## Exact replay

Run the original builder from the Wave 5 compact landing at `23465228`. That checkout contains both `experiments/ultrasound-sweep/worked_slicer/visits/abdomen-survey/build.py` and the thyroid-normal pilot declaration it reads. Use the [pinned slicer dependencies](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/experiments/ultrasound-sweep/worked_slicer/README.md), the common [s1233 freeze and material recipe](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/experiments/ultrasound-sweep/worked_slicer/prepare_abdomen_inputs.py), and the Wave 5A sealed player. Set `S1233_CASE` to a digest-matching native case. Pass the verified player tree, packed manifest, batch bundle and a fresh output directory to the builder.

The [native reference](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/experiments/ultrasound-sweep/worked_slicer/visits/abdomen-survey/reference.py) independently samples the CT contours and the aortic endpoints and compares them with the served mesh sections. The [splenic-window recipe](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/experiments/ultrasound-sweep/worked_slicer/visits/abdomen-survey/tail.py) checks contact and splenic ray order before writing the rasters. The [limited pancreatic reference](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/experiments/ultrasound-sweep/worked_slicer/visits/abdomen-limited-pancreas/reference.py) reproduces the CT barrier, both physical windows and the independent visible/hidden sample cohorts.

Survey proof (`abdomen-accuracy.json`, historical) · Limited proof (`abdomen-accuracy.json`, historical) · Tail window frame witnesses (`tail-reference.json`, historical) · Sealed CT inputs (`sealed-survey-inputs.json`, historical)
