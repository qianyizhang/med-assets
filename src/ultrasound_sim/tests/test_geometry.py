import struct

import numpy as np

from ultrasound_sim.geometry import load_packed_mesh, rasterize_mesh_section


def _write_cube(path):
    vertices = np.asarray(
        [
            [-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
            [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1],
        ],
        dtype="<f4",
    )
    faces = np.asarray(
        [
            [0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7],
            [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5],
            [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7],
        ],
        dtype="<u4",
    )
    path.write_bytes(
        struct.pack("<2I", len(vertices), len(faces))
        + vertices.tobytes()
        + faces.tobytes()
    )


def test_packed_mesh_affine_and_plane_rasterization(tmp_path):
    path = tmp_path / "cube.mesh"
    _write_cube(path)
    affine = [
        [1.5, 0, 0, -10],
        [0, 1.5, 0, 20],
        [0, 0, 1.5, 30],
        [0, 0, 0, 1],
    ]
    mesh = load_packed_mesh(path, ras_mm_from_voxel=affine)
    assert np.allclose(mesh.vertices_ras_mm.min(axis=0), [-11.5, 18.5, 28.5])
    assert np.allclose(mesh.vertices_ras_mm.max(axis=0), [-8.5, 21.5, 31.5])

    mask, surface_y = rasterize_mesh_section(
        mesh,
        plane_x_ras_mm=-10,
        lateral_center_ras_z_mm=30,
        width_mm=4,
        depth_mm=4,
        pixel_mm=0.2,
    )
    assert mask.shape == (20, 20)
    assert mask.sum() > 100
    assert surface_y == 21.5


def test_mesh_section_rejects_non_intersecting_plane(tmp_path):
    path = tmp_path / "cube.mesh"
    _write_cube(path)
    mesh = load_packed_mesh(
        path,
        ras_mm_from_voxel=[
            [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]
        ],
    )
    with np.testing.assert_raises(ValueError):
        rasterize_mesh_section(
            mesh,
            plane_x_ras_mm=4,
            lateral_center_ras_z_mm=0,
            width_mm=4,
            depth_mm=4,
            pixel_mm=0.2,
        )
