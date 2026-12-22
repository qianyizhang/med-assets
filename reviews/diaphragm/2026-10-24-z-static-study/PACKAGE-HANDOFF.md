# Diaphragm static source study — bounded handoff

Two unchanged GLBs and two metadata-free PNGs remain in the package. The [original PR inspection](https://github.com/qianyizhang/med-assets/pull/31/artifacts/1) holds the six additional views. Accepted only for gross static shape/regional localization; baseline stays needs-revision. See reviews/diaphragm/2026-10-24-z-static-study/LIMITS.md. The later package approval is recorded in [the study record](record.json).

No scene, source archive or cached OBJ copied; original build scripts depend on local workspace inputs and are deliberately excluded. This is a verified payload handoff, not a portable rebuild kit. Existing source archive pin is reused from retained Achilles provenance without a fresh fetch. Public primary reference is linked in LIMITS.md, no textbook image copied.

Verifier requires Python 3 and Pillow (available in the checked environment; not vendored). Run `python models/diaphragm/recipes/verify_payload.py` from repository root to verify declared payload hashes and PNG metadata. This does not recreate medical or render evidence or establish runtime quality.
