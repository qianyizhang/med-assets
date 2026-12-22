# Retained kidney locator comparisons

Public comparison evidence for [PR #177](https://github.com/qianyizhang/med-assets/pull/177),
published on 2026-10-31 from the original 2026-10-30 Chromium captures of
`158f919e8305a656870f98d24d0eb97d5e47ec21`. These PNGs are copied byte-for-byte;
no recapture, re-encoding or new render was performed. The [original prototype](https://github.com/qianyizhang/med-assets/tree/470bbfe4c5cadde2954a7f9d920600e84323c57a/lessons/kidney-location) and [checks](https://github.com/qianyizhang/med-assets/tree/470bbfe4c5cadde2954a7f9d920600e84323c57a/models/kidney_left/recipes/location) are retired. The outline was not adopted.

All three images use Chromium 154.0.8037.57, a 1100 × 1000 viewport, device scale
1 and the same retained source tiles. The [original browser recipe](https://github.com/qianyizhang/med-assets/blob/470bbfe4c5cadde2954a7f9d920600e84323c57a/models/kidney_left/recipes/location/browser_check.py) records
the controls used to reach each captured state.

| Capture | Meaning | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [Original](https://med-assets-model-survey.landy123007.chatgpt.site/assets/77caf2159bf88c96a03d4e2eb6ba855a1f14c6926717231a6d21fd3ea6156129/original-en.png) | Internal view, outline off; unchanged source pixels | 140016 | `77caf2159bf88c96a03d4e2eb6ba855a1f14c6926717231a6d21fd3ea6156129` |
| [Updated](updated-en.png) | Same internal view with the editorial exterior locator | 149407 | `db0fc6c2dc84717407c9ebc15e0c42cc55dfd378bb64eac284d8f9a0779ee93c` |
| [Simpler paired control](https://med-assets-model-survey.landy123007.chatgpt.site/assets/fd764bd3456f8bfd481b91941177de67990a4d92d621f81ddc5e9642fff70d50/paired-en.png) | Exterior and internal views together at equal scale | 172388 | `fd764bd3456f8bfd481b91941177de67990a4d92d621f81ddc5e9642fff70d50` |

The outline supplies **2D editorial positional context**. It is not an anatomical
boundary, measured depth or a cutaway. The historical contact compositor is
unavailable; alignment was corroborated, not fully replayed. Source-labeled tip
surfaces are not a complete collecting system. PR #7's rejected columns+medulla
mode remains excluded. See the unchanged
[source proof, checks and scope](https://github.com/qianyizhang/med-assets/blob/470bbfe4c5cadde2954a7f9d920600e84323c57a/lessons/kidney-location/README.md).

Retain these three PNGs (461,811 bytes total) as immutable PR evidence. The updated capture is tracked. [Restore the other two](#restore-archived-figures) from the review archive. Original local and Space review evidence
remains preserved; no extra crop, alternate encoding, source image or GLB copy is
added here. Original browser results apply only to the reviewed revision. Publication pointer/offline checks and remote readback are recorded
in PR #177, separately from the original browser checks.

Source credit: Kristen Browne and Heidi Schlehlein (2024), HRA / HuBMAP female left
kidney v1.3, [DOI](https://doi.org/10.48539/HBM449.JPXL.964), CC BY 4.0.
The existing [attribution](../../../models/kidney_left/ATTRIBUTION.md) and source
records are unchanged. No clinical/anatomical approval or endorsement is claimed.

## Restore archived figures

From the repository root, run `uv run python transport/tools/restore_collection.py historical-reviews-2026-01` to restore the archived figures to their original paths. The [archive catalog](../../../transport/collection-archives.json) pins the ZIP and its member manifest.
