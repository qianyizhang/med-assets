# HRA lymph-node tissue layers

Compare the capsule outline with the exposed follicles, paracortex and medulla from the same angle. The [teaching plate](../../../../reviews/teaching-assessments/2026-11-22-lymph-node-tissue-layers/plates/tissue-layers.webp) pairs those selections, with an alternate oblique view below. The local Anatomy Gallery now uses the [compact four-tissue edition](../tissue-color-pack-r02/README.md) for the same capsule, combined tissue and individual selections.

| Export | Bytes | SHA-256 |
| --- | ---: | --- |
| `lymph-node-tissue-layers.glb` | 2,984,704 | `bf4ffa85c96459f2666949196915244697f3f5e33ebf485482c8223ba1fcb23e` |

The derivative retains the four named source tissue meshes and their parent, exact geometry, vertex colors, normals, materials, hierarchy placement and provider metadata. It carries 114,498 of the original 254,663 triangles in four primitives. The change saves 4,429,196 bytes and 140,165 triangles by omitting three nodes.

| Omitted source node | Reason |
| --- | --- |
| `Yao_afferent_lymphatic_vessel` | Source-named vessel outside the tissue-layer task. |
| `Yao_efferent_lymph_node` | Source-named vessel outside the tissue-layer task. |
| `Yao_blood_vasculature` | The node name and provider extras conflict. The mesh identity remains unresolved. |

The [unchanged HRA v1.2 export](https://github.com/qianyizhang/med-assets/blob/470bbfe4c5cadde2954a7f9d920600e84323c57a/models/lymph_node/exports/hra-v1.2/NIH_M_Lymph_Node.glb) is the exact source and stays available through Library history and its published link. The [label decision](../../../../reviews/lymph_node/2026-10-27-editorial-window-r03/LABEL-DECISION.md) documents the unresolved source annotations. The retained capsule apertures and irregular interior surfaces remain visible. The projections illustrate regional placement. Layer contacts, histological identification of the individual surfaces and physiological flow remain unverified.

The [later target review](../../../../reviews/teaching-assessments/target-risk/README.md) compared simpler medulla trials. The existing tissue edition retains its form and economy limits. The [dated review](../../../../reviews/teaching-assessments/2026-11-22-lymph-node-tissue-layers/README.md) owns replay, matched views and assessment. Credit Kristen Browne and Heidi Schlehlein, 2022, *3D Reference Organ for Lymph Node, Male v1.2*, HuBMAP. The derivative selects tissues from the original model and retains the [CC BY 4.0 terms](https://creativecommons.org/licenses/by/4.0/). [DOI 10.48539/HBM299.VVXH.634](https://doi.org/10.48539/HBM299.VVXH.634) · [Original attribution and source metadata](../../ATTRIBUTION.md).
