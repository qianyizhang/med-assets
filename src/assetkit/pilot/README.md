# AssetKit Phase 1 Pilot (Abdomen / Liver + Ultrasound)

Self-contained pilot demonstrating native `concepts.json`, `asset.record.json`, and `consumer.json` with three consumer examples. Its s1233 exports have declared sizes and part weights. This metadata-only fixture uses zero digest sentinels for absent synthetic test files. Use the repository root for strict verification.

## Try It

```sh
# 1. Validate polyhierarchical concept DAG, assets, provenance, and consumer pins
uv run assetkit --repo src/assetkit/pilot validate

# 2. Check delivery economy using declared weights and three uses of anatomy:fixture:liver-s1233
uv run assetkit --repo src/assetkit/pilot economy

# 3. Inspect the planned loads and missing payloads for the focal-lesion ultrasound case
uv run assetkit --repo src/assetkit/pilot bundle ultrasound:case:abdomen:focal-lesion

# 4. List open anatomy gaps
uv run assetkit --repo src/assetkit/pilot gaps --prefix ultrasound:

# 5. Trace impact before editing anatomy:fixture:liver-s1233
uv run assetkit --repo src/assetkit/pilot impact anatomy:fixture:liver-s1233

# 6. Resolve candidates for a consumer requirement
uv run assetkit --repo src/assetkit/pilot resolve ultrasound:sweep:abdomen:liver
```
