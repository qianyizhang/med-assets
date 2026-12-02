"""Decimate the exact decoded 20-week body using only surviving source vertices."""
import argparse
from collections import defaultdict
import itertools
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from cap_guard import cap_rings, clean_stock, historical_support
from delivery import decode_mesh
from prepare_scenes import mesh_bytes
from source_replay import HERE, STOCK, identity, write_json


def area_vectors(vertices, faces):
    triangles = vertices[faces]
    return np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])


def collapse_pass(vertices, faces, locked, wanted, maximum_edge, minimum_dot):
    incident = defaultdict(set)
    neighbors = defaultdict(set)
    for i, (a, b, c) in enumerate(faces.tolist()):
        incident[a].add(i)
        incident[b].add(i)
        incident[c].add(i)
        neighbors[a].update((b, c))
        neighbors[b].update((a, c))
        neighbors[c].update((a, b))
    edges = np.asarray([(a, b) for a in sorted(neighbors) for b in sorted(neighbors[a]) if a < b and not (locked[a] or locked[b])])
    if not len(edges):
        return faces, 0
    lengths = np.linalg.norm(vertices[edges[:, 0]] - vertices[edges[:, 1]], axis=1)
    originals = area_vectors(vertices, faces)
    lengths_original = np.linalg.norm(originals, axis=1)
    mapping = np.arange(len(vertices))
    used = set()
    collapsed = 0
    for edge_idx in np.argsort(lengths, kind='stable'):
        if lengths[edge_idx] > maximum_edge:
            break
        a, b = map(int, edges[edge_idx])
        if a in used or b in used:
            continue
        joined = incident[a] & incident[b]
        if len(joined) != 2 or (neighbors[a] & neighbors[b]) != (set(faces[list(joined)].flat) - {a, b}):
            continue
        for keep, remove in ((a, b), (b, a)):
            remaining = np.array(sorted(incident[remove] - joined))
            before = faces[remaining]
            after = area_vectors(vertices, np.where(before == remove, keep, before))
            after_length = np.linalg.norm(after, axis=1)
            if np.any(after_length < 1e-12):
                continue
            projected = np.einsum('ij,ij->i', originals[remaining], after)
            if np.any(projected < minimum_dot * lengths_original[remaining] * after_length):
                continue
            mapping[remove] = keep
            used.update(neighbors[a] | neighbors[b] | {a, b})
            collapsed += 1
            break
        if collapsed == wanted:
            break
    result = mapping[faces]
    a, b, c = result.T
    result = result[(a != b) & (a != c) & (b != c)]
    assert len(result) == len(faces) - 2 * collapsed
    return result, collapsed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output')
    output = HERE / parser.parse_args().output
    assert output.parent == HERE
    plan = json.loads((HERE/'frozen-plan.json').read_bytes())
    assert identity(Path(__file__).read_bytes()) == plan['implementation']['reduce.py']
    assert identity((HERE/'cap_guard.py').read_bytes()) == plan['implementation']['cap_guard.py']
    stock = (HERE/'stock.mesh').read_bytes()
    assert identity(stock)['sha256'] == STOCK == plan['stock']['sha256']
    raw_vertices, raw_faces = decode_mesh(stock, 'exact stock')
    vertices, faces = clean_stock(raw_vertices, raw_faces)
    controls = plan['decimation']
    scale = plan['mmPerSceneUnit']
    locked, details = cap_rings(vertices, faces, controls['strictCapPlanesMm'], scale,
                                controls['capCoplanarToleranceMm'])
    caps = [detail[0] for detail in details]
    assert caps == plan['capComponents']
    fixed, history = historical_support(raw_vertices,raw_faces,vertices,faces,plan['r1AboveLimitWitnesses'])
    assert all(history[key]==plan['historicalSupport'][key] for key in history)
    locked[fixed]=True
    paths = plan['poseJson']
    centers = []
    for path, mark in paths.items():
        raw = (HERE/path).read_bytes()
        assert identity(raw) == mark
        centers.extend(frame['contact'] for frame in json.loads(raw))
    locked |= cKDTree(np.asarray(centers)).query(vertices)[0] * scale <= controls['keepWithinContactMm']
    for axis, operation in itertools.product(range(3), (np.argmin, np.argmax)):
        locked[operation(vertices[:,axis])] = True
    protected_faces = faces[locked[faces].all(axis=1)]
    starting_faces = len(faces)
    steps = []
    target = controls['targetTriangles']
    normal_dot = np.cos(np.deg2rad(controls['maximumNormalTurnPerCollapseDeg']))
    for _ in range(controls['maximumPasses']):
        if len(faces) <= target:
            break
        faces, count = collapse_pass(vertices.astype(float), faces, locked, (len(faces)-target)//2,
                                     controls['maximumEdgeMm'] / scale, normal_dot)
        steps.append(count)
        if not count:
            break
    oriented = lambda face: tuple(np.roll(face, -np.argmin(face)))
    represented = {oriented(face) for face in faces}
    assert all(oriented(face) in represented for face in protected_faces)
    used, remapped = np.unique(faces, return_inverse=True)
    result = mesh_bytes(vertices[used], remapped.reshape(-1, 3))
    output.mkdir(exist_ok=False)
    (output/'torso.mesh').write_bytes(result)
    info = {'body':identity(result), 'triangles':len(faces), 'vertices':len(used),
            'afterExactCoincidentWeldTriangles': starting_faces,
            'exactLockedCapComponents':caps, 'retainedProtectedFaces':len(protected_faces), 'lockedVertices':int(locked.sum()),
            'collapsesByPass':steps, 'allVerticesFromStock':True, 'stock':identity(stock)}
    write_json(output/'receipt.json', info)
    print(json.dumps(info, indent=2))


if __name__ == '__main__':
    main()
