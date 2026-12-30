# Bio OS admission ledger

**Maintain the reusable geometry in med-assets. Keep film direction in Bio OS.**
Use the [shared standard](../../docs/guides/biological-assets.md) and
[Studio handoff](https://github.com/qianyizhang/bio-os/blob/9d56f4385e3a3e7ee117e7cf6dd736c7f947a530/docs/shared-models.md).
[Matched views](pilot.webp) · [Review and exceptions](review.md) · [Choices and alternatives](choices.md)

## 27 Dec 2026 · First admission

The [selection](selection.json) pins **35 prepared inputs** across 30 of
32 film bundles. Five preparation readers also use ten distinct upstream
exports through twelve bindings. Two exports serve both roles. AssetKit
shows 43 unique exports, including one retained heart input. The torso and
atlas also read twelve raw Workshop members between them, and the atlas
reads 2DN1 directly. All 35 new uses are provisional.
Gallery routes and accepted teaching assessments stay unchanged.

| Batch | Decision | Lesson for the next admission |
| --- | --- | --- |
| [Seven-part abdomen](../../assemblies/s1233-abdomen/) | Keep the common frame and the existing pancreas orientation limit. Align the islet transition. | Test a vessel end during the approach and dissolve, even when the final pose looks right. |
| [Mitochondrion](../../models/cell_forms/#mitochondrion) | Close both poles. Retain two rim edges and separate detail levels. | Recheck the closest view after simplifying repeated copies. |
| [ATP synthase](../../models/molecular/#backbone-traces) | Keep both reference poses and one explicit rotary map. | Check real shaft, ring and support vertices. A moving marker can hide a stationary part. |
| [Three other cellular forms](../../models/cell_forms/) | Share profiles, contact fits and membrane sections. Keep motion local. | Preserve task-specific variants when a shared look would hide the action. |
| [Remaining 27 molecular inputs](../../models/molecular/) | Reproduce from deposits. Remove 13 unsupported trace bridges and repair 871 flat triangles. | Check continuity and winding **after** rounding. Follow derived readers and previews too. |

## Refresh or roll back

1. Identify the exact export in `uv run assetkit serve` under **Products → Bio OS**.
   Check its [owner record](../../src/assetkit/README.md) and run
   `uv run assetkit impact anatomy:pdb:6zpo@r01:traces` with the chosen key.
   Record the task, control and reopening condition before changing the master.
2. Replay the owner in fresh space. Update its revision, recipe evidence,
   export pin, saved inspection pair and provisional adoption together.
   Update the selection. Each display row names its destination. Six gzip
   exports also pin their decoded JSON. Recipe rows never write into Bio OS.
3. From a hydrated med-assets checkout run the following with a new stage path.

```sh
uv run python tools/bio_os.py --stage .artifacts/bio-models-next
diff -ru ../bio-os/journeys/source/assets/prepared .artifacts/bio-models-next/journeys/source/assets/prepared
```

4. Review code, bytes and removed names. Copy the reviewed set and
   `med-assets.lock.json` together into Bio OS. Run
   `uv run python tools/bio_os.py --check ../bio-os` here, then follow the
   Studio handoff for affected shots, offline builds, previews and rollback.
   Run both repositories' gates and add one row for a new lesson or exception.
5. Restore the previous selection, matched working set, adapters and rebuilt
   outputs together if the action regresses. A source, fit, task, framing or
   scale change reopens its review. Ordinary playback needs neither checkout
   beside the viewing files.
