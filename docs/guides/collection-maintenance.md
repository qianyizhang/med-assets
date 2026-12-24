# Maintain teaching collections and reusable 3D assets

[Body Systems](../gallery/use-cases/body-systems.md) and the local [Ultrasound Anatomy candidate](../ultrasound/README.md) are the maintained teaching collections. Their owners maintain the lesson sequence, exact asset bindings, learner checks and evidence. The [Asset Library](../gallery/asset-library.md) is the discovery surface for independently reusable assets, including 3D models used by either collection.

## Teaching use and asset reuse

A collection includes an asset revision when it supports a named learner action. Its lesson pins the revision, export and relevant parts. The same model may support several collections or remain useful on its own. Its package owns the editable source, revision history, exports and attribution. A Library listing establishes where an asset can be found for reuse. The lesson record establishes where and how learners use it.

For example, the [Body Systems pelvic exercise](../gallery/use-cases/body-systems.md#linked-lessons) uses an HRA export to show the ureteral entries. Its lesson owns the sequence and visible neighbors. The [bladder package](../../models/bladder/exports/pelvic-base-r01/README.md) provides the exact export and links its assessment. Record a lesson change against the exact file and repeat the affected [teaching check](teaching-assessments.md) before adopting a replacement.

## Revisions and editable masters

- **Active revision.** Default to one maintained revision per model lineage. Use one active revision for each purpose. A single revision can supply several exports for viewing, editing and teaching. The package identifies the maintained revision and the Library recommends the starting file.
- **Alternatives.** For each additional revision, name the distinct purpose or consumer, the exact inputs it needs and what would allow retirement. Examples include a pinned lesson, a failing regression control, a required rebuild or a designated rollback. Keep the justification with the package or release. Once readers migrate, verify recovery and retire the superseded copy under [retention](../WORKFLOW.md#retention).
- **Editable masters.** An owner may offer the exact editable master as an on-demand download where rights permit. Keep its source, attribution, recovery instructions and byte identity with the asset. Confirm a fresh restore matches that identity before relying on archived recovery. The normal teaching view uses its reviewed delivery export. Public master downloads follow the [transport policy](../../transport/README.md#public-r2-downloads).

## Idle experiments

When a public experiment has no ongoing teaching, review or named user need, follow the [retention and route checks](../WORKFLOW.md#retention). Record the question, result, limits and reason for retirement in the owning package. Link the original revision for a closed trial. Preserve evidence and rollback needed by active readers. When a local archive serves that need, record its location, SHA-256 and byte count and verify a restore.

A public page or download requires its own admission under the [storage and delivery policy](../../transport/README.md#storage-policy). Keep restricted and local-only material in the approved local or private storage described there.
