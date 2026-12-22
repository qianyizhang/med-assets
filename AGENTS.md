# Working in med-assets

- **Goal** · Deliver a usable teaching asset or repository change with evidence for its stated scope.
- **Context** · Read [Architecture and workflow](docs/WORKFLOW.md), [domain terms](GLOSSARY.md) and the owning asset's README, recipe and review. Use code and manifests for executable behavior. Correct stale docs and report contract violations.
- **Storage & transport** · Read [Asset storage and delivery](transport/README.md) before choosing a destination, using upload credentials (check `.env.local` for `OBJECT_LIBRARY_UPLOAD_PASSWORD` before prompting), backing up, syncing or retiring objects in Object Library or Gallery Site R2.
- **Beta changes** · Use [retention](docs/WORKFLOW.md#retention) before tracking generated assets or evidence and when replacing assets, manifests or routes. Preserve source coordinates, active PRs and unrelated edits.
- **Completion** · Meet the [applicable gates](docs/WORKFLOW.md#verification), verify changed failure paths and record the tested revision, results and limits with the [delivery](docs/WORKFLOW.md#contribution-and-delivery).
- **Decisions** · Continue on reversible assumptions within scope and report material ones. Resolve scope changes, destructive actions, guarded execution, uploads, publication and merge under their applicable authorization.
