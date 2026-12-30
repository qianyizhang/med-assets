# Lymph routes in regional context

![Original and revised contours in English](comparison-en.png)
![原始与修订的人体轮廓](comparison-zh.png)

The English and Chinese plates compare revised body contours against the same seven source routes and 372 triangles. The head, neck, shoulders, limbs, hands and feet provide illustrative context. The source caps and routes have not moved. Contrast changes help the reader identify the thoracic duct.

The Gallery can highlight this route from its lower cap to its upper cap. The other six stay static. The highlight shows direction only. It cannot establish flow speed, a continuous lumen or a verified connection to a vein.

## Check the retained plates

Run these commands from this directory with the two LFS images hydrated.

```sh
python3 check_binding.py
python3 test_binding.py
```

The check compares both PNGs to their accepted hashes and derives the five ring centers in each view from [the source projection](projection.json). It verifies both panel paths and camera anchors against [the binding](projection-binding.json). To regenerate the binding, run `python3 build.py`. The plate recipe in [plate.py](plate.py) uses the adjacent source-context-r01 package, Pillow, NumPy, SciPy and Noto Sans CJK Regular and Bold at its specified Linux paths. [Contour evidence](retention-proof.json) records the matched cameras and cap positions.

## Historical review

The [standalone lesson](https://github.com/qianyizhang/med-assets/tree/1a081e6c8bf46d869ad2780a2997f549f134c354/models/lymph-collecting-routes/source-context-refined-r01) and Inkscape phase renderer retired after the Gallery adopted the plates. Use that revision for offline HTML and controls. The original review covered both static plates and illustrative phases, with 19 simulated control assertions. The [November 21 Gallery review](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/records/work-items/items/AG-GAL-016-integrate-retained-teaching.md#legacy-teaching-supplements) checked overlays, masks, language and reduced motion. That browser result applies to the reviewed version only.

## References and limits

[OpenStax §1.6/Fig1.12](https://openstax.org/books/anatomy-and-physiology-2e/pages/1-6-anatomical-terminology) informs qualitative regional relationships, not population proportions. [§21.1/Fig21.4](https://openstax.org/books/anatomy-and-physiology-2e/pages/21-1-anatomy-of-the-lymphatic-and-immune-systems) supports typical thoracic drainage toward the left venous angle and the right-upper-region exception. Source names/caps do not prove these anatomical endpoints. Original artwork; no source illustrations copied. Current reference notice CC BY-NC-SA4.0; no blanket license inferred for commissioned geometry.
