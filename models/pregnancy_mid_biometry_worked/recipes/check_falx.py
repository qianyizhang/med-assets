"""Replay the three calibrated falx ports and exercise one disposable donor edit."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

OWNER = Path(__file__).resolve().parents[1]
ROOT = OWNER.parents[1]
sys.path[:0] = [str(OWNER), str(ROOT / "experiments/ultrasound-sweep"), str(ROOT / "src")]
import rebuild  # noqa: E402

from med_assets.artifacts import verify_bytes  # noqa: E402


def check():
    record = rebuild.load_recipe_asset(OWNER / "asset.record.json")
    source = rebuild.NATIVE / rebuild.HEAD_DONORS["falx"]
    claim = next(s for s in record["sources"] if ROOT / s["path"] == source)
    vertices, faces = rebuild.decode_mesh(verify_bytes(source.read_bytes(), claim), source)
    changed = vertices.copy()
    changed[0, 0] += 0.1 / rebuild.VOXEL_MM
    with TemporaryDirectory() as folder:
        path = Path(folder) / "falx.mesh"
        path.write_bytes(rebuild.mesh_bytes(changed, faces))
        for case in rebuild.CASES:
            head, _, _ = rebuild.shape(case)
            params = (rebuild.HEAD, head, rebuild.HEAD_NATIVE)
            output = next(
                item for item in record["revisions"][0]["exports"] if item["id"] == f"{case}-falx"
            )
            original = rebuild.fit_donor(source, *params)
            assert original == verify_bytes((ROOT / output["path"]).read_bytes(), output)
            before, old_faces = rebuild.decode_mesh(original, source)
            after, new_faces = rebuild.decode_mesh(rebuild.fit_donor(path, *params), path)
            assert np.array_equal(old_faces, new_faces) and np.array_equal(faces, new_faces)
            assert np.array_equal(before[1:], after[1:])
            # Transform a vector (no translation) through the case's two fitted axes.
            scale = np.r_[head / rebuild.HEAD_NATIVE, 1.0]
            predicted = rebuild.ROTATION @ (scale * (rebuild.ROTATION.T @ [0.1, 0, 0]))
            measured = (after[0] - before[0]) * rebuild.VOXEL_MM
            assert np.allclose(measured, predicted, atol=2e-5, rtol=0), case
            print(
                f"PASS {case}: exact replay, one donor vertex moved, {len(faces)} unchanged faces"
            )
        path.write_bytes(path.read_bytes()[:-1])
        try:
            rebuild.fit_donor(path, *params)
        except ValueError as exc:
            if "Invalid packed mesh" not in str(exc):
                raise
        else:
            raise AssertionError("Truncated falx donor was accepted")


if __name__ == "__main__":
    check()
