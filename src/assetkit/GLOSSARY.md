# AssetKit glossary

Use **revision status** to find what the package owner supports. Follow the
**export key** to check who uses it, which task was reviewed and where to get
the bytes. Each question has its own record.

[Lifecycle](#lifecycle) · [Identity](#identity) · [Dependencies](#dependencies) · [Review and selection](#review-and-selection) · [Gallery](#gallery) · [Storage and recovery](#storage-and-recovery) · [Similarity](#similarity)

## Lifecycle

**Revision status** records the maintenance decision for one revision. Every
export of that revision shares its status. [ADR 0007](../../docs/adr/0007-assetkit-lifecycle.md#ownership)
defines the policy and the [registry](registry.py) checks package declarations.

| Status | Commitment | Consequence |
| --- | --- | --- |
| `maintained` | The owner supports a named use. | Eligible for a maintained teaching selection. The task still needs its own accepted assessment. |
| `draft` | Development or a decision about support is pending. | A consumer may already use it. Record the intended use before accepting maintenance. |
| `retained` | A specific replay, comparison, recovery or historical delivery still needs it. | Preserve that dependency. Restore maintenance before selecting it for teaching. |
| `retired` | The owner has withdrawn the revision. | Migrate live readers first. File removal requires a separate [retention check](../../docs/WORKFLOW.md#retention). |

**Asset status** summarizes the lineage. The first status present in this
order wins — `maintained`, `draft`, `retained`, `retired`. In the [local library](../../sites/assetkit/README.md#find-the-right-records),
filter by **Asset status** = Maintained and **Revision status** = Draft to
find experiments in supported assets.

**Default revision** (`defaultRevision`) is the maintained revision the
local library opens first. Choose exactly one if the asset has any maintained
revisions. Otherwise omit the field. A **retention reason**
(`retentionReason`) names the distinct purpose of each additional maintained
revision and the continuing need for each retained revision.

For example, the [muscle atlas](../../models/muscle/asset.record.json) is
**maintained**. Its compact `teaching-economy-r02` is the default. The original
`z-anatomy-r02` is **retained** because the [whole-body plate](../../models/muscle/README.md)
still needs it for replay. Changing the default leaves that dependency intact.

## Identity

The [repository glossary](../../GLOSSARY.md#gallery-and-surfaces) defines the
shared asset, family, part and pose vocabulary. AssetKit resolves these
[identities](entities.py) within a [package](README.md#package-format).

| Term | What it identifies |
| --- | --- |
| Package | The owning directory and its `asset.record.json`. One record can declare several assets. |
| Asset ID | One reusable work across its lineage. A family can group several asset IDs. |
| Revision ID | One iteration within that asset. A [release version](../../docs/WORKFLOW.md#asset-releases) describes compatibility when that revision is issued. |
| Export ID | One representation within a revision. The same ID can recur in another revision. |
| Export key | The complete reference `<assetId>@<revisionId>:<exportId>`. For example, `anatomy:z-anatomy:muscle@teaching-economy-r02:muscle`. |
| Byte pin | SHA-256 and byte count together. Different export keys can identify identical bytes. |
| Locator | A package-relative path or recovery reference used to find the bytes. An export can have both. |
| Part selector | The documented mapping from a named part to content in a particular export. Check it against that export before reuse. |
| Geometry variant | A stored shape change tied to a base export, the affected parts and the teaching gap. A [pose](../../GLOSSARY.md#anatomy-and-spatial-alignment) changes configuration without storing a separate shape. |

## Dependencies

| Term | Meaning |
| --- | --- |
| Consumer | A lesson, scene, recipe or delivery surface that needs an input. |
| Requirement | A statement of what the input must provide. A candidate found by concept still needs an exact binding. |
| Binding or consumer pin | A reference from a consumer to an exact export. A pin can narrow the use to parts and carry a pose, transform or limits. |
| Dependency | A consumer’s reliance on an input, directly or through a derived revision. |
| Stage | The role an input plays in a dependency. A catalog entry, recipe input or replay reference alone cannot establish what the learner sees. |
| Adoption | The owner's recorded use of an export by a specific consumer. Its status is `provisional`, `qualified`, `deprecated` or `retired`. A provisional use can already be active. |

Use [`impact`](README.md#quickstart) to trace pins. For example, [Guides](../../reviews/ultrasound/README.md#trace-guides-inputs)
can use a draft directly as regional geometry, a display mesh or a contact
surface. Other drafts appear only as upstream or acquisition references.

## Review and selection

| Term | Decision and scope |
| --- | --- |
| Review | Dated evidence and findings for an exact export or part. A [teaching assessment](../../GLOSSARY.md#gallery-and-surfaces) applies the teaching rubric to a named learner task. |
| Acceptance | The [accepted catalog](../../reviews/teaching-assessments/current-assessments.json) pins the owner assessment for an export and task. An accepted alternative can remain unselected. |
| Exemption | Permission to use a below-target result for a specified task. Keep the actual score, evidence, limits and [condition for reopening](../../docs/guides/asset-quality.md#resolve-the-teaching-target). |
| Qualification | An explicit decision for a scope, potentially limited to a task, use or parts. The decision can be `qualified`, `provisional`, `blocked` or `rejected`. |
| Maintained teaching selection | The [chosen starting export and task](../../docs/gallery/maintained-selections.json) for a collection entry. [Promotion](../../docs/guides/teaching-assessments.md) binds it to the accepted assessment. |

In [curation](curation.py), **qualified** means at least one matching
qualification decision says `qualified`. An export overview can include a
decision about just one part. Check the task, use and parts before applying
it elsewhere. An accepted review or an adoption marked `qualified` alone
cannot establish that result.

## Gallery

**Listing** means the Gallery Library includes an export on a revision route.
**Recommended** identifies the [route Gallery selects](../../docs/gallery/asset-library.md#making-a-release-selection)
for a family. AssetKit reports the [route roles](../../sites/anatomy-gallery/tools/compile_library.mjs)
`recommended-revision`, `listed-revision` (other revision routes) and
`family-media` (media for the family). A recommended route can include a
retained export.

**Admission** records which files and routes may participate in a
[candidate Library build](../../sites/anatomy-gallery/README.md#candidate-library-admission).
**Publication** makes a release available on a target. **Availability**
asks whether the particular file can be obtained there now. Check the
[delivery records](../../GLOSSARY.md#storage-delivery-and-recovery) and the
actual target separately from the listing.

## Storage and recovery

| Term | Evidence |
| --- | --- |
| Hydrated | The local file contains payload bytes. **Verified** means those bytes also match the expected byte pin. |
| Pointer | The checkout holds Git LFS metadata. A **pointer match** verifies the declared digest and size in that metadata only. |
| Recovery locator | An immutable collection member or Gallery route for retrieving pinned bytes. A **recovery-only** inventory entry has a locator but lacks the local payload. |
| Retention | A decision about what to preserve for a continuing need, regardless of revision status. An archive can preserve exact inputs outside the checkout. |
| Recovery | Restoring the required bytes and checking their identity. Exercise the reader before relying on the restored copy. |
| Reproducibility | A fresh build from recorded inputs and a recipe passes the owner's stated check. Geometry or pixel agreement alone cannot establish byte identity. |

See [file checks](blobs.py), [inventory groups](inventory.py) and the
[retention procedure](../../docs/WORKFLOW.md#retention).

## Similarity

Compare two export keys. Record file identity, geometry and shared inputs
separately before choosing a [maintenance strategy](../../reviews/asset-similarity/README.md#choose-a-maintenance-strategy).

| Relationship | Meaning |
| --- | --- |
| Shared file | Multiple references resolve to one path. |
| Duplicate file | Different paths contain identical payload bytes. |
| Equivalent geometry | All starting surfaces match under one alignment. Materials, placement and motion can differ. |
| Geometric subset | Every surface of one export matches part of the other, which has additional surfaces. |
| Partial overlap | At least one component matches and each export has additional or differing components. |
| Near-duplicate geometry | Two single surfaces pass the exploratory comparison threshold but fail strict correspondence. Review the difference before reuse. |
| Shared source | A verified common input justifies coordinated maintenance even when strict correspondence fails. In that case geometry remains **Unconfirmed**. |

An unconfirmed match leaves equivalence unresolved. Shared source alone
cannot justify replacing an export. See the [comparison limits](../../reviews/asset-similarity/README.md#audit-and-reopen).
