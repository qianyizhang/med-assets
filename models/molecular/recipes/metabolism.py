"""Refresh the small, offline teaching meshes. Run only when changing a source.

See the molecular model guide for pinned dependencies. Molecular frames are in
angstroms. Alignment is for visual comparison and is not a binding calculation.
"""

from __future__ import annotations

import json
from pathlib import Path

import gemmi
import numpy as np
from inputs import SOURCE
from surfaces import surface

# PDB archive entries, selected polymer chains, density grid and smoothing.
# One of the four symmetry-related Kir/SUR pairs is enough for the channel.
SELECTIONS = {
    "1HNY": ("A", 2.0, 2.1),
    "7WMV": ("AB", 2.1, 2.3),
    "1V4S": ("A", 2.0, 2.1),
    "1TRZ": ("AB", 1.05, 1.55),
    "6C3P": ("AE", 3.2, 3.1),
    "4PYP": ("A", 2.0, 2.2),
    "6PXV": ("ACDEFG", 3.0, 3.1),
    "7WSN": ("A", 2.3, 2.3),
    "6X18": ("RPABG", 2.2, 2.3),
    "7KI0": ("RP", 2.2, 2.3),
    "1NU8": ("AB", 2.7, 2.6),
    "1E7H": ("A", 2.1, 2.2),
}


def write(key: str, value: dict) -> None:
    (Path.cwd() / f"{key}.json").write_text(
        json.dumps(value, separators=(",", ":"), allow_nan=False)
    )


def axes(y: list[float]) -> np.ndarray:
    normal = np.array(y) / np.linalg.norm(y)
    vertical = np.cross([0, 1, 0], normal)
    vertical /= np.linalg.norm(vertical)
    return np.stack((np.cross(normal, vertical), normal, vertical), axis=1)


def alpha(chain: gemmi.Chain) -> dict[int, list[float]]:
    return {r.seqid.num: r.get_ca().pos.tolist() for r in chain.get_polymer() if r.get_ca()}


def align(model: gemmi.Model, reference: gemmi.Model) -> tuple[np.ndarray, np.ndarray]:
    a, b = alpha(model["R"]), alpha(reference["R"])
    # Common transmembrane core. Exclude mobile extracellular and distal regions.
    ids = sorted(i for i in a.keys() & b.keys() if 137 <= i <= 405)
    p, q = [np.array([chain[i] for i in ids]) for chain in (a, b)]
    u, _, vt = np.linalg.svd(np.einsum("ni,nj->ij", p - p.mean(0), q - q.mean(0)))
    rot = u @ vt
    if np.linalg.det(rot) < 0:
        raise ValueError("Reflected receptor alignment")
    return rot, q.mean(0) - p.mean(0) @ rot


def proteins(folder: Path) -> None:
    def read(pdb: str) -> gemmi.Structure:
        entry = gemmi.read_structure(str(folder / f"{pdb}.cif.gz"))
        if entry.name.upper() != pdb:
            raise ValueError(f"Wrong deposit for {pdb}")
        return entry

    native = read("6X18")
    for pdb, (names, step, sigma) in SELECTIONS.items():
        entry = read(pdb)
        model = entry[0]
        rot, offset = np.eye(3), np.zeros(3)
        center = np.mean([p for c in names for p in alpha(model[c]).values()], axis=0)
        # Local +Y points to the outside in the membrane plates. The bilayer
        # position is a graphic fit to the transmembrane spans.
        if pdb in ("6X18", "7KI0"):
            center = [108, 125, 108]
            if pdb == "7KI0":
                rot, offset = align(model, native[0])
        elif pdb == "6C3P":
            center = [195, 195, 216]
            rot = axes([0, 0, 1])
        elif pdb == "4PYP":
            center = [584, -33, 201]
            rot = axes([0.15, -0.86, -0.49])
        elif pdb == "6PXV":
            center = [160.5, 160.5, 245]
            rot = axes([0, 0, -1])
        elif pdb == "7WMV":
            center = [111, 110, 111]
            rot = axes([-0.836, -0.169, -0.523])
        elif pdb == "7WSN":
            center = [104, 103, 105]
            rot = axes([0.956, -0.134, -0.260])

        if pdb not in ("6X18", "7KI0"):
            center = np.asarray(center) @ rot

        def transform(
            pts: list[list[float]], rot=rot, offset=offset, center=center, pdb=pdb
        ) -> np.ndarray:
            result = np.einsum("ij,jk->ik", pts, rot) + offset - center
            if not np.isfinite(result).all():
                raise ValueError(f"Invalid location in {pdb}")
            return result

        chains = {}
        for name in names:
            chain = model[name]
            ca = alpha(chain)
            xyz = transform(list(ca.values()))
            cloud = transform(
                [
                    a.pos.tolist()
                    for r in chain.get_polymer()
                    for a in r
                    if not a.is_hydrogen() and a.altloc in ("\0", "A")
                ]
            )
            # Never bridge unresolved stretches with a synthetic ribbon.
            breaks = (
                np.where(
                    (np.diff(list(ca)) != 1) | (np.linalg.norm(np.diff(xyz, axis=0), axis=1) > 4.7)
                )[0]
                + 1
            )
            runs = [
                [int(list(ca)[run[0]]), xyz[run].round(2).tolist()]
                for run in np.split(np.arange(len(xyz)), breaks)
                if len(run) > 1
            ]
            helices = [
                [h.start.res_id.seqid.num, h.end.res_id.seqid.num]
                for h in entry.helices
                if h.start.chain_name == name
            ]
            chains[name] = {
                "runs": runs,
                "helices": helices,
                "surface": surface(
                    cloud, step if len(ca) > 60 else 1.2, sigma if len(ca) > 60 else 1.6
                ),
            }
        if pdb == "6C3P":
            atp = next(r for r in model["A"] if r.name == "ATP")
            chains["A"]["atp"] = transform([a.pos.tolist() for a in atp]).mean(0).round(3).tolist()
        if pdb == "1TRZ":
            for name in names:
                chains[name]["sulfur"] = {
                    str(r.seqid.num): transform([r["SG"][0].pos.tolist()])[0].round(3).tolist()
                    for r in model[name].get_polymer()
                    if r.name == "CYS"
                }
        if pdb in ("6X18", "7KI0"):
            chains["P"]["sequence"] = [r.name for r in model["P"].get_polymer()]
        write(pdb, chains)


if __name__ == "__main__":
    proteins(SOURCE)
