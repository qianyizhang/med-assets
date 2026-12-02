"""Replay the authorized exact-corner repair and one unchanged per-shell reduction."""
import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
from struct import unpack_from
import subprocess

import numpy as np
from delivery import decode_mesh
import pregnancy_anatomy
from prepare_scenes import mesh_bytes

HERE = Path(__file__).resolve().parent
FREEZE_SHA = 'c6ab5757a6aa3b26fccf6011ff27e3e551555ed1aadd8397cd51141f27bedb67'
DEFECTS = ('openEdges', 'nonmanifoldEdges', 'misorientedSharedEdges', 'degenerateTriangles', 'intersectingNonincidentPairs')


def ident(body):
    return {'sha256': sha256(body).hexdigest(), 'bytes': len(body)}


def packed(body):
    return ident(body) | {'triangles': unpack_from('<2I', body)[1]}


def load_module(path):
    spec = spec_from_file_location(path.stem, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def topology(kernel, vertices, faces):
    data = kernel.topology(vertices, faces)
    edges = faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    n, labels = kernel.connectivity(edges)
    a, b, c = vertices[faces].transpose(1, 0, 2)
    sums = np.bincount(labels[faces[:, 0]], weights=kernel.dot(a, np.cross(b, c)) / 6)
    data['componentsByX'] = []
    for index in range(n):
        cloud = vertices[labels == index]
        data['componentsByX'].append({'min': cloud.min(0).tolist(), 'max': cloud.max(0).tolist(),
                                      'volumeMm3': float(sums[index]), 'triangles': int((labels[faces[:, 0]] == index).sum())})
    data['componentsByX'].sort(key=lambda x: x['min'][0])
    return data, labels


def clean(data):
    first, second = data['componentsByX']
    return (data['components'] == 2 and data['euler'] == 4 and not any(data[key] for key in DEFECTS)
            and first['max'][0] < 0 < second['min'][0] and all(x['volumeMm3'] > 0 for x in (first, second)))


def repair(body, spec, kernel, scale):
    vertices, faces = decode_mesh(body, 'choroid_plexus stock')
    before, labels = topology(kernel, vertices.astype(float) * scale, faces)
    corner = np.asarray([int(x, 16) for x in spec['cornerPackedXYZFloat32Bits']], dtype='<u4')
    ids = np.flatnonzero(np.all(vertices.view('<u4') == corner, axis=1))
    assert ids.tolist() == spec['expectedCoincidentVertexIds']
    keep, remove = ids.tolist()
    assert keep == spec['canonicalVertexId'] and labels[keep] == labels[remove]
    assert np.flatnonzero(np.isin(faces, ids).any(axis=1)).tolist() == spec['expectedIncidentFaceIds']
    mapped = faces.copy()
    mapped[mapped == remove] = keep
    collapsed = (np.diff(np.sort(mapped, axis=1), axis=1) == 0).any(axis=1)
    assert np.flatnonzero(collapsed).tolist() == spec['removeOnlyFacesDegeneratedByTheRemap']
    next_faces = mapped[~collapsed]
    next_faces[next_faces > remove] -= 1
    next_vertices = np.delete(vertices, remove, axis=0)
    assert np.array_equal(vertices[faces[~collapsed]], next_vertices[next_faces])
    after, new_labels = topology(kernel, next_vertices.astype(float) * scale, next_faces)
    if not clean(after):
        raise ValueError(f'Localized repair fails the pre-collapse topology gate: {after}')
    return next_vertices, next_faces, new_labels, {'stock': before, 'afterSingleWeld': after,
                                                  'removedVertex': remove, 'canonicalVertex': keep,
                                                  'removedFaces': np.flatnonzero(collapsed).tolist(),
                                                  'survivingTriangleCoordinatesByteExact': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--blender', required=True)
    args = parser.parse_args()
    package = not (HERE / 'freeze.json').exists()
    root = HERE.parents[3] if package else HERE / 'tree'
    plan_bytes = (HERE / ('inputs.json' if package else 'freeze.json')).read_bytes()
    if not package:
        assert ident(plan_bytes)['sha256'] == FREEZE_SHA
    plan = json.loads(plan_bytes)
    for path, expected in plan['inputs'].items():
        assert ident((root / path).read_bytes()) == expected, path
    scale = plan['frame']['sceneMillimetresPerUnit']
    assert scale == pregnancy_anatomy.VOXEL_MM
    assert pregnancy_anatomy.FIELDS['choroid_plexus'][3] == plan['source']['fieldPitchMm']
    stock = mesh_bytes(*pregnancy_anatomy.mesh_for('choroid_plexus'))
    assert packed(stock) == plan['source']['stock']
    kernel = load_module(root / 'records/campaigns/ultrasound-refinement/wave-1/measure.py')
    args.output.mkdir(parents=True)
    (args.output / 'stock.mesh').write_bytes(stock)
    vertices, faces, labels, report = repair(stock, plan['repair'], kernel, scale)
    repaired = mesh_bytes(vertices, faces)
    (args.output / 'after-weld.mesh').write_bytes(repaired)
    np.savez(args.output / 'reducer-input.npz', vertices=vertices.astype(float) * scale, faces=faces, labels=labels)
    subprocess.run([args.blender, '--background', '--factory-startup', '--disable-autoexec', '--threads', '2',
                    '--python-exit-code', '1', '--python', str(HERE / 'collapse.py'), '--',
                    str(args.output.resolve()), str(root)], check=True)
    output = args.output / 'choroid-plexus.mesh'
    body = output.read_bytes()
    v, f = decode_mesh(body, output)
    result, _ = topology(kernel, v.astype(float) * scale, f)
    gates = {'packedTopology': clean(result), 'trianglesAtOrBelowBudget': len(f) <= plan['repair']['budget']}
    report.update({'stockIdentity': packed(stock), 'repairIdentity': packed(repaired), 'candidateIdentity': packed(body),
                   'candidateTopology': result, 'gates': gates})
    (args.output / 'repair.json').write_text(json.dumps(report, indent=2) + '\n')
    if package and packed(body) != plan['expectedTrial']:
        raise ValueError('The package replay differs from the approved exact trial bytes')
    print(packed(body), gates)


if __name__ == '__main__':
    main()
