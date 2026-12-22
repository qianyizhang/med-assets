# Maintain teaching collections and reusable 3D assets

[Body Systems](../gallery/use-cases/body-systems.md) and [Ultrasound Anatomy](../gallery/use-cases/ultrasound-anatomy.md) are the maintained teaching collections. Their owners maintain the lesson sequence, exact asset bindings, learner checks and evidence. The [Asset Library](../gallery/asset-library.md) is the discovery surface for independently reusable assets, including 3D models used by either collection.

## Teaching use and asset reuse

A collection includes an asset revision when it supports a named learner action. Its lesson pins the revision, export and relevant parts. The same model may support several collections or remain useful on its own. Its package owns the editable source, revision history, exports and attribution. A Library listing establishes where an asset can be found for reuse. The lesson record establishes where and how learners use it.

For example, the [Body Systems pelvic exercise](../gallery/use-cases/body-systems.md#linked-lessons) uses an HRA export to show the ureteral entries. Its lesson owns the sequence and visible neighbors. The [bladder package](../../models/bladder/exports/pelvic-base-r01/README.md) provides the exact export and links its assessment. Record a lesson change against the exact file and repeat the affected [teaching check](teaching-assessments.md) before adopting a replacement.

## Revisions and editable masters

- **Active revision.** Default to one maintained revision per model lineage. Use one active revision for each purpose. A single revision can supply several exports for viewing, editing and teaching. The package identifies the maintained revision and the Library recommends the starting file.
- **Alternatives.** For each additional revision, name the distinct purpose or consumer, the exact inputs it needs and what would allow retirement. Examples include a pinned lesson, a failing regression control, a required rebuild or a designated rollback. Keep the justification with the package or release. Once readers migrate, verify recovery and retire the superseded copy under [retention](../WORKFLOW.md#retention).
- **Editable masters.** An owner may offer the exact editable master as an on-demand download where rights permit. Keep its source, attribution, recovery instructions and byte identity with the asset. Confirm a fresh restore matches that identity before relying on archived recovery. The normal teaching view uses its reviewed delivery export. Public master downloads follow the [transport policy](../../transport/README.md#public-r2-downloads).

## Idle experiments

When a public experiment has no ongoing teaching, review or named user need, its owner may retire the public page after following the repository’s route and retention checks. Leave a short note in Git at the experiment’s owning package. Record the question, result and limits, why the page retired, and the local artifact’s recovery location, SHA-256 and byte count. Verify the local artifact by restoring or opening the retained copy. Preserve any evidence or rollback needed by an active reader.

The Git note supports discovery of the result. The verified local archive supports recovery. A public page or download requires its own admission under the [storage and delivery policy](../../transport/README.md#storage-policy). Keep restricted and local-only material in the approved local or private storage described there.
