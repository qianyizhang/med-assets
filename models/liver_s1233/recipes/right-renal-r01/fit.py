"""Build one prospective right renal sweep liver export from the frozen s1233 mask."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes

from build_study import AFFINE, volume
from freeze import samples

HERE = Path(__file__).resolve().parent
EXPORT_SHA = "dbc37a521596be69b95474308c2bdef400117b9d4a6f8b9ad61e2b6bdde014e0"
FREEZE_SHA = "89ab0e524fe5e77fe7cb2a0d37393a7cc9519af4620af62b8df2937d29bed31c"


def ease(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def reconstruct(raw, frozen, right_kidney):
    params = frozen["fitParameters"]
    full = params["protectionFullRadiusMm"]
    fade = params["protectionFadeRadiusMm"]
    spacing = AFFINE[0, 0]
    indices = np.argwhere(raw)
    lo, hi = indices.min(axis=0) - 6, indices.max(axis=0) + 7
    crop = raw[tuple(slice(a, b) for a, b in zip(lo, hi, strict=True))].astype(np.float32)
    source_cut = np.concatenate([
        samples(np.asarray(part["segmentsRasMm"]), 0.25)
        for stop in frozen["frameSections"].values() for part in stop["native"]
    ])
    renal_v, renal_f = right_kidney
    renal_triangles = renal_v[renal_f]
    renal_points = np.concatenate([renal_v, renal_triangles.mean(axis=1)])
    upper = renal_points[renal_points[:, 2] >= renal_v[:, 2].min() + 0.6 * np.ptp(renal_v[:, 2])]

    # Native occupancy has its exact half-label at 0.5. Blend the signed
    # difference, not the geometry, so the transition has a closed field.
    base = ndimage.gaussian_filter(crop, np.array(params["baseGaussianSigmaMm"]) / spacing)
    base -= params["nominalOccupancyContour"]
    axes = [(np.arange(limit) + start) * spacing + shift for limit, start, shift in
            zip(crop.shape, lo, AFFINE[:3, 3], strict=True)]
    xyz = np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1)
    first = xyz.reshape(-1, 3)
    source_distance = cKDTree(source_cut).query(first, distance_upper_bound=fade)[0].reshape(crop.shape)
    renal_distance = cKDTree(upper).query(first, distance_upper_bound=12)[0].reshape(crop.shape)
    strong = ease((fade - source_distance) / (fade - full))
    renal = 0.45 * ease((12 - renal_distance) / 8)
    combined = np.maximum(strong, renal).astype(np.float32)
    field = base + combined * ((crop - 0.5) - base)

    vertices, faces, _, _ = marching_cubes(field, 0, gradient_direction="ascent", allow_degenerate=False)
    ras = (vertices.astype(np.float64) + lo) * spacing + AFFINE[:3, 3]
    faces = np.asarray(faces, dtype=np.int32)
    a, b, c = (ras[faces] - ras.mean(axis=0)).transpose(1, 0, 2)
    if np.einsum("ij,ij->", a, np.cross(b, c)) < 0:
        faces = faces[:, ::-1].copy()
    nearest = cKDTree(source_cut).query(ras, distance_upper_bound=fade)[0]
    renal_nearest = cKDTree(upper).query(ras, distance_upper_bound=12)[0]
    weights = np.maximum(ease((fade - nearest) / (fade - full)), 0.45 * ease((12 - renal_nearest) / 8))
    return ras, faces, weights


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--blender", type=Path, required=True)
    parser.add_argument("--recipe-root", type=Path, default=HERE)
    parser.add_argument("--renal-context", type=Path, required=True)
    parser.add_argument("--dense-evidence", type=Path)
    args = parser.parse_args()
    freeze = (args.recipe_root / "frozen.json").read_bytes()
    assert sha256(freeze).hexdigest() == FREEZE_SHA
    frozen = json.loads(freeze)
    tour = frozen["tour"]
    liver = volume(args.case / "segmentations/liver.nii.gz", frozen["liverMask"]["sha256"], "u1")
    volume(args.case / "segmentations/kidney_right.nii.gz", frozen["renalMaskSha256"], "u1")
    from delivery import decode_mesh
    renal_body = args.renal_context.read_bytes()
    assert sha256(renal_body).hexdigest() == tour["meshSha256"]["kidney_right"]
    kidney, faces = decode_mesh(renal_body, "B5 renal neighbor")
    kidney_ras = np.einsum("...j,ij->...i", kidney.astype(np.float64), AFFINE[:3, :3]) + AFFINE[:3, 3]
    points, faces, weights = reconstruct(liver, frozen, (kidney_ras, faces))
    if args.output.exists():
        parser.error("Choose a fresh candidate output")
    print(f"Frozen source guides applied to the pre-reduction shape. {len(faces)} triangles; "
          f"{np.count_nonzero(weights >= .999)} fully protected vertices.", flush=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as temp:
        dense = Path(temp) / "dense.npz"
        with dense.open("xb") as stream:
            np.savez(stream, vertices=points, faces=faces, affine=AFFINE, weights=weights,
                     triangles=frozen["fitParameters"]["meshTriangleTarget"])
        if args.dense_evidence:
            with args.dense_evidence.open("xb") as stream:
                stream.write(dense.read_bytes())
        built = Path(temp) / "liver.mesh"
        subprocess.run([
            str(args.blender), "--background", "--factory-startup", "--disable-autoexec",
            "--python-exit-code", "1", "--python", str(args.recipe_root / "retopology.py"),
            "--", str(dense), str(built.resolve()),
        ], check=True)
        exact = built.read_bytes()
        if sha256(exact).hexdigest() != EXPORT_SHA or len(exact) != 756032:
            raise ValueError("Liver replay differs from the exact authorized Q11 fit")
        with args.output.open("xb") as stream:
            stream.write(exact)


if __name__ == "__main__":
    main()

