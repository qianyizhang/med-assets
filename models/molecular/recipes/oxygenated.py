"""Rebuild binding-site coordinates and the aligned oxygenated pose."""

import hashlib
import json
from pathlib import Path

import numpy as np
from inputs import LOCAL_SOURCE


def oxygenated():
    # 2DN1 biological assembly 1, REMARK 350. Match the existing deoxy chains by least squares.
    deposit = (LOCAL_SOURCE / "2DN1.pdb").read_bytes()
    if (
        hashlib.sha256(deposit).hexdigest()
        != "4251fa525fb3378c87094495d39e449fb2368aad40d94c3ee8f2e61c130e44e1"
    ):
        raise ValueError("Review 2DN1 assembly and atom correspondence")
    lines = deposit.decode("ascii").splitlines()
    base = json.loads((Path("2hhb.json")).read_text())
    pairs = {}
    for name, src in zip("ABCD", "ABAB", strict=True):

        def positions(residue, atom=None, src=src, name=name):
            points = []
            for line in lines:
                if (
                    not line.startswith(("ATOM  ", "HETATM"))
                    or line[21] != src
                    or line[16] not in (" ", "A")
                ):
                    continue
                if residue and line[17:20] != residue or atom and line[12:16].strip() != atom:
                    continue
                x, y, z = [float(line[i : i + 8]) for i in (30, 38, 46)]
                points.append([x, y, z] if name in "AB" else [y, x, -z])
            return np.array(points)

        pairs[name] = [positions(None, "CA"), positions("HEM"), positions("OXY")]
    # The second symmetry mate can have a different chain naming order in another deposition.
    x = np.vstack([p[0] for p in pairs.values()])
    y = np.vstack([base[k][0][1:] for k in "ABCD"])
    assert len(x) == len(y) == 570
    u, _, vh = np.linalg.svd((x - x.mean(0)).T @ (y - y.mean(0)))
    r = u @ np.diag([1, 1, np.linalg.det(u @ vh)]) @ vh

    def align(p):
        return (p - x.mean(0)) @ r + y.mean(0)

    rms = np.sqrt(np.mean(np.sum((align(x) - y) ** 2, axis=1)))
    print("Paired backbone RMS in angstroms", rms)
    assert rms < 4
    for k, (ca, h, o) in pairs.items():
        assert len(o) == 2 and len(h) == 43
        assert 1.6 < np.linalg.norm(h[-1] - o[0]) < 2.1
        pairs[k] = [np.round(align(v), 3).tolist() for v in [ca, h, o]]
    return pairs


if __name__ == "__main__":
    with Path("2dn1.json").open("x") as dest:
        json.dump(oxygenated(), dest, separators=(",", ":"))
