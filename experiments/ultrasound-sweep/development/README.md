# Ultrasound review evidence

For current asset decisions use the [Library selection](../../../reviews/ultrasound/README.md)
and mesh-bound `reviews.json` files. The four older case families below used
a different player recipe. Their findings retain agent judgments, incomplete
ratings, evidence hashes and licensing limits. They confer no current qualification.

| Historical task | Findings | Images at e1a025ab |
| --- | ---: | ---: |
| [Carotid cut planes and blood pools](https://github.com/qianyizhang/med-assets/blob/eed6ba363f311c3c174aa8b9a89660e1f0bfe80c/experiments/ultrasound-sweep/development/asset-reviews/vascular/findings.json) | 8 | 37 |
| [Organ surfaces and comparison limits](https://github.com/qianyizhang/med-assets/blob/eed6ba363f311c3c174aa8b9a89660e1f0bfe80c/experiments/ultrasound-sweep/development/asset-reviews/organs/findings.json) | 27 | 89 |
| [Pregnancy surfaces and fluid boundary](https://github.com/qianyizhang/med-assets/blob/eed6ba363f311c3c174aa8b9a89660e1f0bfe80c/experiments/ultrasound-sweep/development/asset-reviews/pregnancy/findings.json) | 3 | 32 |
| [Aortic valve cusp](https://github.com/qianyizhang/med-assets/blob/eed6ba363f311c3c174aa8b9a89660e1f0bfe80c/experiments/ultrasound-sweep/development/asset-reviews/echo/findings.json) | 1 | 9 |

The [organ rights record](asset-reviews/organs/findings.json) stays local because the archive tool uses its license decisions and hashes to exclude restricted images. Read its measurement links at the revision above. The 67 current review packages keep their own source and evidence bindings.

## Recover the earlier images

The December 30 retirement removed 167 historical images and eight
[illustrative placeholders](https://github.com/qianyizhang/med-assets/tree/e1a025ab/experiments/ultrasound-sweep/development/illustrations)
from the checkout. A fresh Git LFS fetch matched all 175 original pointers.
The comparison paths in the findings are relative to this directory **at the
recorded revision**. The four evidence maps use image basenames within each family.

In a separate full clone, check out the historical revision and hydrate only
the relevant family. For example, to inspect the vessel cut ends:

```sh
GIT_LFS_SKIP_SMUDGE=1 git switch --detach e1a025ab8534e97a2350877a251b9b10c1a751b5
git lfs pull --include='experiments/ultrasound-sweep/development/asset-reviews/vascular/*.webp'
```

Check the recovered image against its `evidenceSha256` entry. Keep source
terms with each comparison. Independent acquired subjects have their own
scale and rights. The [earlier PR comparisons](https://github.com/qianyizhang/med-assets/pull/263/artifacts)
are supporting copies. The asset and transport checks still use the retained records.

## Retained comparisons

The [trachea](asset-reviews/trachea-wave-2b/measurements.json) and
[vessel context](asset-reviews/vessel-context-wave-5a/measurements.json)
summaries keep the worst maximum and 95th percentile for each direction,
including the plane or frame and offset that produced each extreme. The
samples and coordinates belong to the maximum. The two extremes can come
from different planes. The records also keep the failed trial, negative
control, grazing-section exception and replay limits. Each `originalRecord`
identifies the full diagnostics by revision, byte count and SHA-256.

## Restore the reviewed figures

The [collection manifest](../../../transport/collection-members/ultrasound-review-figures.json)
pins 249 figures across 37 packages. The review records and their original
paths remain here. From the repository root, restore the figures into
AssetKit's local preview cache.

```sh
uv run python transport/tools/restore_collection.py ultrasound-review-figures \
  --output .artifacts/ultrasound-review-cache
uv run python -m assetkit.ultrasound.gallery
```

The Library check verifies the bindings even when images are absent.
[AssetKit](../../../sites/assetkit/README.md) shows a preview only after
checking the local bytes against the recorded figure. A matching image
does not confer teaching approval.
