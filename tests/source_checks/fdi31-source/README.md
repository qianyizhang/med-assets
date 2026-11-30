# FDI31 staged-source check

`Git-pinned Gallery index → bounded download → SHA-256/header checks → CI receipt`

- Scope: #96 retained unapproved FDI31 candidate + 4 matched images. No canonical or clinical approval.
- Attribution: Benz, Leander; Heck, Katrin; Walter, Elias (2024), Data: Visualization of Pulpal Structures by SWIR in Endodontic Access Preparation. https://data.ub.uni-muenchen.de/477/ ; CC BY-SA 4.0 https://creativecommons.org/licenses/by-sa/4.0/ . Derivative: protected interfaces with exterior-only simplification; original specimen frame and mm-to-m scale retained.
- Identity · The [frozen evidence index](../../../reviews/swirendo_fdi31/2026-10-27-interface-locked/evidence-index.json) pins the five bodies. The check resolves each identity through the Gallery index and the maintained fetcher. [Original transport manifest](https://github.com/qianyizhang/med-assets/blob/849368b4d61be3d5cf08118bd369983b3ea7f4ed/transport/manifests/ab97d341e9490f418a06d4d9943c0ab2743f22713c174446d8d3f3c0b7ee1118.json)
- For a fresh remote readback, manually dispatch `fdi31-source-verification.yml` on the revision to examine, or run `python3 tests/source_checks/verify_fdi31_source.py --output /tmp/fdi31-NEW-review`. The ordinary PR gate runs the offline failure-path suite.
- Cost/size · Gallery serves 27,593,900 identity-encoded bytes. The manual public-repo Linux job has a five-minute ceiling and requires only public reads.
- Failure: stop on first source/size/hash/header error; no automatic retry.
- Evidence: job log + summary; explicit fresh directory contains 5 verified payloads + this notice. Existing output is refused; failure removes only newly created output.
- Consumer: the shared GLB reader checks the embedded buffer and the range of each referenced buffer view; checks 4 named layers and 1,328,980 triangles. PNGs are hash/header checked, not visually reviewed.
- Not proved: repository LFS hydration, clean-checkout media availability, anatomy, clinical validity or runtime. [PR109](https://github.com/qianyizhang/med-assets/pull/109) merged on 2026-10-29.
