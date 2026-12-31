# ADR 0007 · Package lifecycle and inspection

Status: Accepted (2026-12-12)

A [muscle plate](../../models/muscle/README.md) still depends on the original surface. Its retained revision has a Gallery recovery route. The compact revision is the maintained default. A catalog listing alone establishes neither active use nor local availability.

## Ownership

A package owns its stable IDs, exact export identities and revision decisions. Every maintained 3D consumer resolves an asset, revision and export. Teaching selections bind those IDs to exact bytes and a signed task assessment. Issued paths stay with historical evidence and routes. [Assessment promotion](../guides/teaching-assessments.md) resolves the selected file from its package.

| Revision status | Meaning | Change |
| --- | --- | --- |
| `draft` | Development or undecided | Record the intended use before accepting maintenance. |
| `maintained` | Supported for a named use | Name one `defaultRevision` per maintained lineage and give each additional maintenance commitment a `retentionReason`. |
| `retained` | Needed for replay, comparison, recovery or historical delivery | Record the reason. Restore maintenance before selecting it for teaching. |
| `retired` | Withdrawn | Migrate live readers first and follow [retention](../WORKFLOW.md#retention) before removing files. |

Asset status follows the first present state in this order — maintained, draft, retained, retired. Without a maintained revision omit the default. The first explicit asset release after this decision starts [versioning](../WORKFLOW.md#asset-releases). Review scores, adoption, Gallery recommendation, delivery, and local storage have independent owners.

## Migration and checks

Use `uv run assetkit find <term>` to search declared assets and other files. Only declared exports can satisfy a reader pin. Run `uv run assetkit validate --strict` and `uv run assetkit review check` to verify package identities, readers, and exact teaching selections.

The recovery on main carries over the maintained defaults from the branch where the corresponding revisions exist. New experimental fits stay drafts. The [Worked geometry index](../../experiments/ultrasound-sweep/gallery-worked/README.md) identifies historical byte matches. Its original receipt pins the producers of the frozen catalog.
