---
description: Retire eligible cold Blender masters and superseded Gallery GLBs from live Git LFS after verifying their recovery and readers.
scope: Gallery transport and exact asset recovery
status: stable
last_update: 2026-11-30
document_class: work_record
work_id: AG-GAL-035
work_status: done
work_kind: build
added: 2026-11-30
tags: gallery, transport, repository
depends_on: AG-GAL-034
---

# AG-GAL-035 — Retire cold masters from Gallery LFS

## Scope

Audit the seven tracked Blender masters, the pre-economy breast and muscle
GLBs, and the FDI31 interface-locked comparison GLB. Keep any exact payload
still required by a maintained recipe or accepted teaching task. Record the
specific reader and its required identity in the decision.

## Acceptance

1. Verify full-byte on-demand recovery from the pinned Gallery index or the
   approved archive catalog before removing a tracked payload.
2. Migrate affected Library, Compare and tooling readers and verify exact
   downloads with the original tracked path absent. Keep the accepted tasks,
   source evidence and supported offline behavior intact.
3. Remove retired entries from the LFS exemptions. Record the paths, bytes,
   retained dependencies and recovery commands. Pass the repository and
   Gallery gates on the follow-up PR.

## Outcome

Retired one 26,524,356-byte LFS path. The interface-locked FDI31 research
candidate still has its [Compare entry](https://med-assets-model-survey.landy123007.chatgpt.site/#/compare/fdi31-interface-locked),
Library revision, four review witnesses and exact [recovery command](../../../reviews/swirendo_fdi31/2026-10-27-interface-locked/README.md#download-and-verification).
The Balanced model remains the default. The Git-pinned Gallery check fetched
all five historical files and verified the GLB's four labelled layers and
1,328,980 triangles. No R2 upload was needed.

| Held in Git LFS | Active exact use |
| --- | --- |
| `Anatomy_Workshop.blend` and `Anatomy_Workshop_compact.blend` | Workshop learner task, exact before/after review and compact rebuild. |
| `Breathing_Assembly.blend` and `Breathing_Dome.blend` | Breathing teaching task, editable animation source and dome rebuild. |
| `Cardiac_Atlas.blend` and `Cardiac_Atlas_Animated_Source.blend` | Static and animated authoring and replay recipes with native texture, rig and control inputs. |
| `blood-cell-authored-study-r05-public.blend` | Authored blood-cell study and compact rebuild. |
| `breasts_hra/exports/source-candidate-02` and `muscle/exports/z-anatomy-r02` GLBs | Exact accepted teaching comparison and rebuild inputs. Body Systems also pins the muscle source. |

Audit command: `uv run python tools/verify.py retained <path>`. The FDI31 GLB is
outside the maintained rebuild graph. The exact source pins on the nine held
paths remain load-bearing.

The offline candidate bootstrapped with both the original FDI31 file and its
recovery cache absent. Loopback tests verified missing and corrupt responses
and exact recovery. The hydrated gate verified the remaining 1,981 LFS paths
and 1,123,411,089 bytes. The Library and v10 verification commits were recovered
from the private Git bundle into local recovery refs after the branch cleanup.
