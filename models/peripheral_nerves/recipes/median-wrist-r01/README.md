# Median wrist/hand replay and checks

The [right-arm recipe](../../../joints/recipes/z-right-arm/README.md) evaluates the shared bones once. This single-study entry point uses the same selection and still produces its source receipt.

Python 3.11+, Pillow, Blender 4.3.2 with glTF I/O, DejaVu Sans and Noto Sans CJK
at the paths in `compose.py` are required. The exact source is external; use the
[pinned provenance](../../../../sources/datasets/z-anatomy/median-wrist/provenance.json).
No source add-on or embedded script is executed. All output locations must be new.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
  --python models/peripheral_nerves/recipes/median-wrist-r01/build.py -- \
  --source /path/to/verified/Startup.blend --out /tmp/median-wrist-new

blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
  --python models/peripheral_nerves/recipes/median-wrist-r01/check_source.py -- \
  --source /path/to/verified/Startup.blend \
  --glb /tmp/median-wrist-new/median-wrist-v1.glb \
  --sha256 "$(shasum -a 256 /tmp/median-wrist-new/median-wrist-v1.glb | cut -d' ' -f1)" \
  --out /tmp/median-source-check-new.json

python3 models/peripheral_nerves/recipes/median-wrist-r01/test_package.py
python3 tools/verify.py offline
```

Retained assessed GLB: **834,404 bytes**, SHA-256
`6094265d2263f3b501f4e487ff7f859b83205bde99bca9312d48c26f29680c50`.
The individual source check binds the actual replay output. Its hash alone cannot qualify a new delivery. Use the shared verifier to compare the retained assessment against cross-platform float differences.
V2 is a teaching-composition change; final GLB bytes are identical to V1.
The six scoped tests are **separate from ordinary offline CI**. They check
the actual GLB, six visible targets, teaching image and source/output guards.
The source check compares all 33 evaluated vertex clouds, surface triangles and
effective world matrices. Its `1e-6` tolerance is for float32 export precision,
not anatomy. Read the receipt's result; Blender's default Python-exception exit
behavior is not a pass, so use `--python-exit-code 1`.

`render.py -- --glb FILE --sha256 HASH --out NEW_DIRECTORY` runs through Blender
with the same startup/exit flags. It captures full subset, palmar hand and oblique
wrist views from an exact clean GLB reimport. Camera, lights, sampling and hashes
are recorded. Current source uses the corrected visible scaphoid point.

Use the fresh capture directory as `--renders` for `compose.py` and a new `--out` directory. The [historical camera views](https://github.com/qianyizhang/med-assets/pull/165/artifacts/1) are kept with the review.

The current `render.py` already uses the corrected scaphoid point. The one-off
V1 rebinding script and duplicate original captures are retired; source and
annotation findings remain in the review README.

`check_locators.py -- --glb FILE --bindings FILE --out NEW_FILE` checks six
leaders against exact reimport vertices and the first visible source object.
An original scaphoid point was hidden by the trapezium; the finding is summarized
in the review README. The final point is visible in both labelled views.
Ray hits establish surface targeting, not semantic anatomy; independent image
review remains required. No geometry, rerouting, fusion or source-master edits.

No browser, animation, physical-scale, complete territory or tunnel validation.
The source soft-tissue relationship screen remains unresolved and excluded.
