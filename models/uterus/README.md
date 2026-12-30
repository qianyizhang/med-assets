# Uterus exterior-only study

HRA Female Uterus v1.1 derivative: two overlapping anterior/posterior wall solids are omitted. The [source record](../../sources/datasets/hra/uterus-v1.1/source.json) pins the separately stored original. See the [attribution caveat](ATTRIBUTION.md) before using this alongside the United Female pelvic group.

- Retained exterior patches keep source frame and materials. No cavity is created.
- No full tubes, ovaries, complete reproductive system, clinical or runtime claim.
- Visual acceptance is exterior-only; anatomy reference-screened, not complete; runtime unverified.
- Original annotated patches can remain open.

## Reproduce

Obtain the [original HRA GLB](https://cdn.humanatlas.io/hra-releases/v1.2/models/VH_F_Uterus.glb) or use the archived original. The recipe verifies its SHA-256 before creating the output. With Blender 4.3.2 on PATH, run from the repository root.

```sh
uv run python models/uterus/recipes/replay.py --source /path/to/VH_F_Uterus.glb --output /tmp/uterus-exterior-replay
uv run assetkit similar --maintenance --verify
```

The output must be new. Replay rebuilds the exact export, renders 7 offline views, checks every retained world-coordinate set rounded to 0.1 micrometre and triangle counts, and records exact-coordinate edge incidence. This is not byte-identical coordinate comparison or an automatic anatomy/runtime pass.

The 2 WebPs are lossy display derivatives. The contact retains its historical UNREVIEWED header; later personal review accepted only the documented static exterior scope on 2026-10-23. Original pixels are not rewritten. Native PNGs/scenes and broader failures remain deferred, not claimed as uploaded.
