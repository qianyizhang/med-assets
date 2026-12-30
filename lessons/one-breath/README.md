# One Breath / 一次呼吸

Use the [storyboard and exchange diagrams](review/README.md) to follow inhalation, the airway route and gas exchange. For the three-dimensional details, see the [V7 tracheal cutaway](../../models/trachea/exports/open-airway-r06/README.md), [nasal-to-alveolar route](airway-r01/README.md) and [terminal airspaces](terminal-airspaces/README.md).

## Historical player

The local three-stage player, server and capture tools retired. The [asset manifest](assets.json) still supplies the airway recipe with route geometry and identifies the cutaway used by the Gallery.

To inspect the original player, use [the historical checkout](https://github.com/qianyizhang/med-assets/tree/1a081e6c8bf46d869ad2780a2997f549f134c354/lessons/one-breath) in a separate directory with Git LFS. Before running its preparation script, restore the left lung with `uv run python transport/tools/restore_collection.py gallery-replay-and-wave5a-04` and the route from the [Body Systems backup](../body-systems/README.md#restore-the-media). Git LFS alone cannot supply the archived left lung. Use the original controls and phase checks only in that checkout.

## Sources and limitations

[Attribution and licenses](licenses/ATTRIBUTION.md) and [exact asset identities](assets.json)
document the original prototype. Source-derived display surfaces are not a healthy atlas.
The retained lung morphs and the diaphragm/rib guides are illustrative. Tracheal
thickness, interior and cuts are authored, not measured specimen wall. Neutral
teaching materials replace source texture display in memory; source GLBs are intact.
No quantitative physiology, biomechanics, CFD, histology or clinical validation.

[OpenStax 22.3](https://openstax.org/books/anatomy-and-physiology-2e/pages/22-3-the-process-of-breathing)
supports diaphragm/chest expansion drawing air in and passive recoil during quiet
expiration. [OpenStax 22.4](https://openstax.org/books/anatomy-and-physiology-2e/pages/22-4-gas-exchange)
supports opposite O₂/CO₂ movement across the alveolar–capillary barrier. The
schematic omits tissue layers and measurements; no reference artwork was copied.
