"""Stage the registered 3D view in an existing gallbladder sweep build."""

import argparse
import json
import struct
from pathlib import Path

import numpy as np
from abdomen_tracks import read_tracks
from delivery import decode_mesh, read_poses, sweep_files, write_manifest
from display_body import check_contacts, fitted_surface, load_body_atlas
from geometry import (
    LENS_RADIUS_MM,
    PIP_POSITION,
    PIP_SCALE,
    PROBE_RINGS,
    SECTOR_DEPTH_MM,
    SECTOR_HALF_ANGLE_DEG,
    VOXEL_MM,
    probe_geometry,
)
from scene_assets import scene_assets



def mesh_bytes(vertices, triangles):
    """Write counts followed by XYZ positions and triangle indices, all little endian."""
    positions = np.ascontiguousarray(vertices, dtype='<f4')
    indices = np.ascontiguousarray(triangles, dtype='<u4')
    if (not len(positions) or positions.ndim != 2 or positions.shape[1] != 3
            or not np.isfinite(positions).all() or indices.ndim != 2 or indices.shape[1] != 3
            or not len(indices) or np.max(indices) >= len(positions)):
        raise ValueError('Invalid scene mesh positions or triangle indices')
    return struct.pack('<2I', len(positions), len(indices)) + positions.tobytes() + indices.tobytes()


def shared_geometry():
    files = {}
    for name, rings in PROBE_RINGS.items():
        positions, faces = probe_geometry(rings)
        triangles = [(face[0], face[i], face[i + 1]) for face in faces for i in range(1, len(face) - 1)]
        files[f'scenes/{name}.mesh'] = mesh_bytes(positions, triangles)
    files['scenes/geometry.json'] = json.dumps({
        'voxelMm': VOXEL_MM,
        'lensRadiusMm': LENS_RADIUS_MM,
        'sectorDepthMm': SECTOR_DEPTH_MM,
        'sectorHalfAngleDeg': SECTOR_HALF_ANGLE_DEG,
        'pipPosition': PIP_POSITION,
        'pipScale': PIP_SCALE,
    }).encode()
    return files


def stage(output):
    poses = read_poses(output / 'sweep.js')
    contacts = np.array([frame['contact'] for frame in poses])
    track, = [track for track in read_tracks() if track['id'] == 'gallbladder']
    governed = scene_assets(track)
    files = {}
    for name in ('liver', 'ribs', 'gallbladder'):
        if name in governed:
            files[f'scenes/{name}.mesh'] = governed[name]
            continue
        with np.load(output / f'{name}.npz') as mesh:
            # Marching cubes and the GLB atlas use opposite windings.
            files[f'scenes/{name}.mesh'] = mesh_bytes(mesh['vertices'], mesh['faces'][:, ::-1])
    source = load_body_atlas()
    torso_mesh = governed.get('torso')
    if torso_mesh is None:
        with np.load(output / 'torso.npz') as torso, np.load(output / 'ribs.npz') as ribs:
            vertices, faces = fitted_surface(torso['vertices'], ribs['vertices'], contacts, source)
        torso_mesh = mesh_bytes(vertices, faces)
    else:
        vertices, faces = decode_mesh(torso_mesh, 'gallbladder/torso')
    check_contacts(vertices, faces, contacts, np.array([frame['beam'] for frame in poses]))
    files['scenes/torso.mesh'] = torso_mesh
    files['verification.json'] = (json.dumps(source.source_digests(), indent=2) + '\n').encode()
    files.update(shared_geometry())
    for relative, raw in files.items():
        path = output / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    write_manifest(output, sweep_files(('torso', 'liver', 'ribs', 'gallbladder')) +
                   ['media/acquired-long.webp', 'media/acquired-short.webp', 'verification.json'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='Existing study output containing the four NPZ meshes')
    args = parser.parse_args()
    stage(args.output)


if __name__ == '__main__':
    main()
