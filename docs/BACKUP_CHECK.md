# Offline backup verification

Compare one exact Git commit with a local tree or ZIP that uses the same
repository-relative paths. The check verifies regular file bytes, including
hydrated Git LFS objects. Use Git 2.45+ and a stable local copy.

```sh
commit=$(git rev-parse HEAD)
uv run python transport/tools/backup_check.py --commit "$commit" --inventory
uv run python transport/tools/backup_check.py --commit "$commit" --backup-tree /path/to/tree
uv run python transport/tools/backup_check.py --commit "$commit" --backup-zip /path/to/backup.zip
```

| Mode | Result |
| --- | --- |
| `--inventory` | Expected paths, Git and LFS identities, sizes and unique-byte totals. |
| `--backup-tree`, `--backup-zip` | Per-file byte status, missing or conflicting bytes, and `completeCurrentTree`. |

Exit 0 means the inventory completed or all required backup bytes matched.
Exit 1 means the backup has gaps. Exit 2 means invalid input or a check error.
Pointer stubs, missing files, mismatches and unverifiable files fail coverage.
The checker rejects unsafe ZIP members, source symlinks and submodules, and
local Git attribute overrides. It disables remote Git transport.

The report covers the selected commit. Ignored files, other branches, Git
history and remote availability require their own records. Keep private
reports outside Git. For earlier import archives, use the
[original import checksums](WORKFLOW.md#import-and-source-integrity).
