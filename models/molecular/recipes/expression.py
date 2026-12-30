"""Rebuild the portable molecular meshes from the local PDB deposits."""

import json

import gemmi as g
import numpy as np
from inputs import SOURCE
from packed_surface import packed_surface
from scipy.ndimage import gaussian_filter, map_coordinates
from skimage.measure import marching_cubes


def read(name):
    return g.read_structure(str(SOURCE / (name + ".cif.gz")))[0]


def pos(a):
    return np.array(list(a.pos))


def atoms(c):
    return np.array(
        [
            pos(a)
            for r in c
            for a in r
            if r.name != "HOH" and a.element.name not in ["MG", "ZN", "MN"]
        ]
    )


def norm(x):
    return x / np.linalg.norm(x)


def axes(y, x):
    y = norm(y)
    z = norm(np.cross(x, y))
    return np.stack([np.cross(y, z), y, z]).T


data = {}


def surface(key, xyz, step, sig, level, unit=1):
    lo = xyz.min(0) - 7 * sig
    grid = np.zeros(np.ceil((xyz.max(0) - lo + 7 * sig) / step).astype(int), np.float32)
    np.add.at(grid, tuple(np.round((xyz - lo) / step).astype(int).T), 1 / step**3)
    d = gaussian_filter(grid, sig / step)
    v, f, n, _ = marching_cubes(d, level)
    occl = map_coordinates(gaussian_filter(d, 3 * sig / step), (v + n * sig / step * 2).T, order=1)
    pts = v * step + lo
    print(
        key,
        len(v),
        np.round(np.ptp(pts, 0), 2),
        np.round(pts.mean(0), 2),
        np.percentile(occl, [5, 95]),
    )
    assert len(v) < 65536
    coordinates = np.round(pts * 100 / unit)
    assert np.abs(coordinates).max() <= 32767
    data[key] = packed_surface(
        coordinates, f[:, ::-1], np.clip(255 - occl * 10700, 70, 255).astype("u1")
    )


def pore_and_release():
    # One asymmetric unit spans a sector. Average its eight assembly
    # transforms to locate the central axis, keeping the model in its
    # deposited orientation. Pack this larger object in nm.
    npc = g.read_structure(str(SOURCE / "7TBJ.cif.gz"))
    sector = np.concatenate([atoms(c) for c in npc[0]])
    targets = npc.assemblies[0].generators[0].operators
    assert len(targets) == 8
    middle = g.Position(*sector.mean(0))
    center = np.mean([list(op.transform.apply(middle)) for op in targets], 0)
    surface("spoke", sector - center, 12.5, 13.8, 0.006, unit=10)
    surface("pore", sector - center, 22, 24, 0.0045, unit=10)

    # Orient the isolated factor between the codon and peptide ends.
    # This only establishes a local frame for the open display.
    factor = read("1DT9")["A"]
    body = atoms(factor.get_polymer())

    def loop(first, last):
        return np.mean([pos(a) for r in factor if first <= r.seqid.num <= last for a in r], 0)

    foot = loop(61, 64)
    frame = axes(loop(183, 185) - foot, body.mean(0) - foot)
    surface("release", (body - foot) @ frame, 2.15, 2.52, 0.012)


def nucleotides(tr):
    # Use the ribose as the connection to the schematic message.
    # These are individual shapes, not the sequence of the source tRNA.
    for base, tip in zip("ACGU", ("N6", "N4", "O6", "O4"), strict=True):
        r = next(residue for residue in tr if residue.name == base)
        xyz = np.array([pos(a) for a in r if a.name not in {"P", "OP1", "OP2", "OP3"}])
        anchor = pos(r["C4'"][0])
        basis = axes(pos(r[tip][0]) - anchor, pos(r["C2"][0]) - pos(r["C6"][0]))
        surface("base" + base, (xyz - anchor) @ basis, 0.81, 0.87, 0.026)


def nucleosome():
    # Use a G–C and an A–T pair in the nucleosome, expressed in a
    # common frame. The sequence in the film comes from V00499.1.
    core = g.read_structure(str(SOURCE / "2CV5.pdb.gz"))[0]
    left, right = (core[key].get_polymer() for key in "IJ")
    assert len(left) == len(right) == 146
    # Reuse the center of the traces in core.mjs so the DNA wraps
    # around the low-resolution histone surface in the same frame.
    histones = [core[key].get_polymer() for key in "ABCDEFGH"]
    trace = [pos(r["CA"][0]) for chain in histones for r in chain]
    trace.extend(pos(r["C1'"][0]) for chain in (left, right) for r in chain)
    body = np.concatenate([atoms(chain) for chain in histones])
    surface("octamer", body - np.mean(trace, 0), 3.4, 4.1, 0.012)

    def center(i):
        return (pos(left[i]["C1'"][0]) + pos(right[145 - i]["C1'"][0])) / 2

    # Preserve the paired atoms in the same frame as their surfaces.
    contacts = {
        "G": ["O6", "N1", "N2"],
        "C": ["N4", "N3", "O2"],
        "A": ["N6", "N1"],
        "T": ["O4", "N3"],
    }

    def sites(residue):
        return np.array([pos(residue[key][0]) for key in contacts[residue.name[1]]])

    data["contacts"] = {}
    for i, pair in [(70, "GC"), (71, "AT")]:
        a, b = left[i], right[145 - i]
        distances = np.linalg.norm(sites(a) - sites(b), axis=1)
        assert np.all((distances > 2.6) & (distances < 3.2))
        across = pos(b["C1'"][0]) - pos(a["C1'"][0])
        along = center(i + 1) - center(i - 1)
        # Opposite strands run in opposite directions. Keep handedness
        # by reversing the pairing axis and the helix axis together.
        basis = axes(across, np.cross(across, along))
        for j, residue in enumerate((a, b)):
            assert residue.name == "D" + pair[j]
            # The continuous backbone already represents the sugars.
            xyz = np.array(
                [
                    pos(t)
                    for t in residue
                    if "'" not in t.name and t.name not in {"P", "OP1", "OP2", "OP3"}
                ]
            )
            frame = basis.copy()
            if j:
                frame[:, 1:] *= -1
            origin = pos(residue["C1'"][0])
            data["contacts"][pair[j]] = np.round((sites(residue) - origin) @ frame, 2).tolist()
            surface(residue.name, (xyz - origin) @ frame, 0.42, 0.68, 0.068)


def cap_analog():
    # Only the ligand from the human cap-binding complex. Point the
    # unmodified end toward the RNA. The first base is illustrative.
    cap = next(r for r in read("1N52")["B"] if r.name == "GTG")
    end = pos(cap["O3E"][0])
    xyz = np.array([pos(a) for a in cap])
    frame = axes(pos(cap["O6A"][0]) - end, pos(cap["PB"][0]) - end)
    surface("cap", (xyz - end) @ frame, 0.64, 0.87, 0.035)


def main():
    nucleosome()
    cap_analog()
    pore_and_release()
    rib = read("6QZP")
    L, S = [
        np.concatenate([atoms(c) for c in rib if c.name.startswith(tag) and c.name != "S6"])
        for tag in "LS"
    ]
    cen = (L.mean(0) + S.mean(0)) / 2
    y = L.mean(0) - S.mean(0)
    x = cen - atoms(rib["S6"]).mean(0)
    rot = axes(y, x)
    for k, a in zip(["large", "small"], [L, S], strict=True):
        local = (a - cen) @ rot
        surface(k, local, 3.75, 3.55, 0.013)
        surface(k + "Cell", local, 11, 11, 0.010)
    # Same landmarks at the overview scale, without loading the close-up
    # meshes (or their per-vertex occlusion) in the lifecycle film.
    reduced = {key: data.pop(key)[:2] for key in ["pore", "largeCell", "smallCell"]}
    with open("precursor.json", "x") as f:
        json.dump(reduced, f, separators=(",", ":"))
    p = read("8XRJ")
    pol = np.concatenate([atoms(p[n]) for n in "ABCDEFGHIJKL"])
    r = atoms(p["P"])
    cen = pol.mean(0)
    rot = axes(r[:15].mean(0) - cen, atoms(p["T"])[:100].mean(0) - cen)
    surface("pol", (pol - cen) @ rot, 2.05, 2.55, 0.013)
    tr = read("1EHZ")["A"]
    nucleotides(tr)
    anti = np.mean([pos(a) for i in [33, 34, 35] for a in tr[i]], 0)
    accept = pos(tr[75].find_atom("O3'", "*"))
    rot = axes(accept - anti, np.mean(atoms(tr), 0) - anti)
    surface("trna", (atoms(list(tr)[:76]) - anti) @ rot, 1.45, 1.98, 0.014)
    hb = g.read_structure(str(SOURCE / "2hhb.pdb"))[0]

    def rounded(x):
        return np.round(x, 2).tolist()

    cen = np.mean(np.concatenate([atoms(c) for c in hb]), 0)
    for c in hb:
        ca = np.array([pos(a) for r in c for a in r if a.name == "CA"]) - cen
        heme = [[*rounded(pos(a) - cen), a.element.name] for r in c if r.name == "HEM" for a in r]
        data[c.name] = [rounded(ca), heme]
        print(c.name, ca.shape, ca.mean(0), len(heme), np.ptp(ca, 0))
    print(np.ptp(np.concatenate([atoms(c) for c in hb]), 0))
    with open("2hhb.json", "x") as output:
        json.dump({key: data.pop(key) for key in "ABCD"}, output, separators=(",", ":"))
    with open("models.json", "x") as output:
        json.dump(data, output, separators=(",", ":"))


if __name__ == "__main__":
    main()
