# Ultrasound review contracts

Edit the [review](schemas/ultrasound-review-v1.json) and [sweep](schemas/workbench-sweeps-v1.json) schemas, then regenerate the Python and TypeScript bindings from the repository root. The generator rejects unsupported schema keywords.

```sh
uv run python tools/generate_workbench_contracts.py
npm ci
uv run --offline --no-sync python tools/verify.py offline
```

The offline check rejects stale bindings and runs the same [positive and negative fixtures](fixtures.json) through both validators. Use the repository's Node 24 and locked Python environment.
