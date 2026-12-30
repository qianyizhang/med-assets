"""Reduced display envelopes of deposited molecules, in angstroms."""

import hashlib
import json
from pathlib import Path

import gemmi
import numpy as np
from inputs import SOURCE
from packed_surface import packed_surface
from scipy.ndimage import gaussian_filter
from skimage.measure import marching_cubes


def points(chain):
    return np.array(
        [a.pos.tolist() for r in chain if r.name != "HOH" for a in r if a.altloc in ("\0", "A")]
    )


def surface(x, step, sigma):
    origin = x.min(0) - sigma * 5
    image = np.zeros(np.ceil((x.max(0) - origin + 5 * sigma) / step).astype(int))
    np.add.at(image, tuple(np.rint((x - origin) / step).astype(int).T), 1 / step**3)
    verts, faces, _, _ = marching_cubes(gaussian_filter(image, sigma / step), 0.012)
    return packed_surface(np.rint((origin + verts * step) * 100), faces[:, ::-1])


def main():
    hb = gemmi.read_structure(str(SOURCE / "2hhb.pdb"))[0]
    base = json.loads((Path.cwd() / "2hhb.json").read_text())
    center = np.array(hb["A"][0]["CA"][0].pos.tolist()) - base["A"][0][0]
    globins = {c.name: surface(points(c) - center, 2.2, 2.5) for c in hb}
    (Path.cwd() / "globin-shells.json").write_text(json.dumps(globins, separators=(",", ":")))
    source = SOURCE / "3V83.pdb.gz"
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if digest != "f0f52d9cdac522e6a3a5f2bd4915f1e5876be6b4662e0fde52280ce89711190e":
        raise ValueError("Review changed 3V83 deposit before extraction")
    chain = gemmi.read_structure(str(source))[0]["A"]
    x = points(chain)
    iron = np.array([a.pos.tolist() for r in chain for a in r if a.element.name == "Fe"])
    assert len(iron) == 2
    xaxis = iron[1] - iron[0]
    xaxis /= np.linalg.norm(xaxis)
    zaxis = np.cross(xaxis, [0, 0, 1])
    zaxis /= np.linalg.norm(zaxis)
    frame = np.stack((xaxis, np.cross(zaxis, xaxis), zaxis)).T
    xyz = (x - iron.mean(0)) @ frame
    xyz_iron = (iron - iron.mean(0)) @ frame
    tf = {
        "source": "3V83 chain A",
        "sha256": digest,
        "surface": surface(xyz, 2.1, 2.6),
        "sites": xyz_iron.tolist(),
    }
    (Path.cwd() / "transferrin.json").write_text(json.dumps(tf, separators=(",", ":")))


if __name__ == "__main__":
    main()
