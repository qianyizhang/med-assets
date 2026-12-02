"""Check the localized left-foot repair against its donor and saved views."""

import argparse
import json
from pathlib import Path

import numpy as np
import pymeshlab
import trimesh
from delivery import decode_mesh
from prepare_scenes import mesh_bytes
from verify_mesh_slicer import contour_error

import build


def load(path):
    raw = path.read_bytes()
    return (*decode_mesh(raw, path), build.claim(raw))


def intersections(vertices, faces, scale):
    meshes = pymeshlab.MeshSet()
    meshes.add_mesh(pymeshlab.Mesh(vertices.astype(float) * scale, faces.astype(np.int32)))
    meshes.compute_selection_by_self_intersections_per_face()
    return np.flatnonzero(meshes.current_mesh().face_selection_array()).tolist()


def validate_locality(left_path):
    donor_path = build.fit.NATIVE / build.fit.DIGIT_DONORS['foot']
    donor_vertices, donor_faces, donor_pin = load(donor_path)
    left_side = build.fit.local(donor_vertices * build.fit.VOXEL_MM)[:, 0] < 0
    subset = donor_faces[left_side[donor_faces].all(axis=1)]
    indices, remap = np.unique(subset, return_inverse=True)
    before_vertices, before_faces = donor_vertices[indices], remap.reshape(-1, 3)
    after_vertices, after_faces, after_pin = load(left_path)
    old_ids = np.delete(np.arange(len(before_vertices)), 2735)
    replacement = [2734, 2774, 2776]
    removed = np.array([5515, 5516, 5517])
    remapped_faces = old_ids[after_faces]
    if not np.array_equal(after_vertices, before_vertices[old_ids]):
        raise ValueError('A retained vertex moved during the repair')
    if not np.array_equal(remapped_faces[:-1], np.delete(before_faces, removed, axis=0)):
        raise ValueError('A face outside the reported toe fan changed')
    if not np.array_equal(remapped_faces[-1], replacement):
        raise ValueError('The replacement does not close the original oriented boundary')
    old_intersections = {str(scale): intersections(before_vertices, before_faces, scale) for scale in (1, 1.5)}
    new_intersections = {str(scale): intersections(after_vertices, after_faces, scale) for scale in (1, 1.5)}
    if not all(old_intersections.values()) or any(new_intersections.values()):
        raise ValueError('The donor defect or repaired final intersection witness did not reproduce')
    old = trimesh.Trimesh(before_vertices, before_faces, process=False)
    new = trimesh.Trimesh(after_vertices, after_faces, process=False)
    if not new.is_watertight or not new.is_winding_consistent or old.euler_number != new.euler_number:
        raise ValueError('Repair changed the enclosing topology')
    if len(old.split(only_watertight=False)) != len(new.split(only_watertight=False)):
        raise ValueError('Repair changed distal component count')
    # Only the old fan and replacement differ. Each old triangle has two points
    # on the new triangle, so the convex point-to-triangle distance is bounded
    # by the discarded apex. The reverse direction is sampled with a covering
    # bound using the longest edge and a barycentric triangular lattice.
    mm = build.fit.VOXEL_MM
    triangle = before_vertices[replacement].astype(float) * mm
    apex = before_vertices[2735].astype(float) * mm
    closest = trimesh.triangles.closest_point(triangle[None, ...], apex[None, ...])[0]
    forward = float(np.linalg.norm(apex - closest))
    old_patch = trimesh.Trimesh(before_vertices.astype(float) * mm, before_faces[removed], process=False)
    step = 64
    uv = np.array([[i/step, j/step] for i in range(step+1) for j in range(step+1-i)])
    lattice = triangle[0] + uv[:, 0, None] * (triangle[1]-triangle[0]) + uv[:, 1, None] * (triangle[2]-triangle[0])
    _, distances, _ = trimesh.proximity.closest_point_naive(old_patch, lattice)
    cover = max(np.linalg.norm(triangle - np.roll(triangle, 1, axis=0), axis=1)) / step
    reverse = float(distances.max() + cover)
    if max(forward, reverse) > build.LIMIT:
        raise ValueError('Local surface displacement exceeds the authored budget')
    return {'donor': donor_pin, 'unrepairedLeft': build.claim(mesh_bytes(before_vertices, before_faces)),
            'repairedLeft': after_pin, 'intersectionFacesBefore': old_intersections, 'intersectionFacesAfter': new_intersections,
            'unchangedRetainedVertices': len(after_vertices), 'removedFaces': removed.tolist(),
            'replacementOriginalVertexIds': replacement, 'componentCount': len(new.split(only_watertight=False)),
            'localOldToNewMaxMm': forward, 'localNewToOldUpperBoundMm': reverse}


def validate_sections(batch, left, path):
    oracle = build.fields('normal')['left-foot']
    requests = []
    for kind in build.fit.CASES:
        bases = json.loads((batch / 'frozen' / f'{kind}-poses.json').read_text())
        chapter = bases['chapters']['left-foot']
        table = chapter['poseTimeline']
        for frame in range(6, 11):
            pose = chapter['pose'] | dict(zip(table['fields'], table['rows'][frame], strict=True))
            requests.append({'id': f'{kind}-{frame}', 'pose': pose, 'parts': [left['id']]})
    checked = build.prior.runtime_cuts(requests, {left['id']: path}, {left['id']: left}, build.STUDY, build.REPO,
                                       batch / 'biometry/left-foot-repair-cut-request.json')
    evidence = {}
    for probe in requests:
        key, pose = probe['id'], probe['pose']
        section = checked[key]['sections'][left['id']]
        expected = np.concatenate(build.prior.source_loops(oracle, pose))
        observed = build.prior.runtime_edges(section['loops'], pose)
        witness = contour_error(expected[build.prior.in_field(expected, pose)], observed, build.LIMIT)
        if section['status'] != 'section' or not witness['pass']:
            raise ValueError(f'Repaired left foot loses an authored section: {key}')
        evidence[key] = witness
    return evidence


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('batch', type=Path)
    args = parser.parse_args()
    left, path = build.load_port('left-foot', 'normal')
    result = {'locality': validate_locality(path), 'cuts': validate_sections(args.batch, left, path)}
    target = args.batch / 'biometry/left-foot-repair.json'
    target.write_text(json.dumps(result, indent=2) + '\n')
    print(f"Verified local-only intersection repair and {len(result['cuts'])} saved and adjacent authored cuts")
