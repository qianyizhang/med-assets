"""Replay the four frozen authored 12-week fetal detail surfaces."""
import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import subprocess
from struct import unpack_from

import numpy as np

from delivery import decode_mesh
import pregnancy_anatomy
from prepare_scenes import mesh_bytes

D = Path(__file__).resolve().parent
TREE = D.parents[3]


def claim(data):
    return {'sha256': sha256(data).hexdigest(), 'bytes': len(data)}


def packed(data):
    return claim(data) | {'triangles': unpack_from('<2I', data)[1]}


def metrics(wave):
    path = TREE / f'records/campaigns/ultrasound-refinement/{wave}/measure.py'
    spec = importlib.util.spec_from_file_location('frozen_measurement', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--blender', required=True)
    parser.add_argument('--plan', action='store_true')
    args = parser.parse_args()
    freeze = (D / 'inputs.json').read_bytes()
    doc = json.loads(freeze)
    for path, expected in doc['inputs'].items():
        assert claim((TREE / path).read_bytes()) == expected, path
    if args.plan:
        print('Verified source inputs and frozen role recipes:', ', '.join(doc['roles']))
        return
    args.output.mkdir(parents=True)
    scale = doc['frame']['sceneMillimetresPerUnit']
    assert pregnancy_anatomy.VOXEL_MM == scale
    kernel = metrics('wave-1')
    report = {}
    for slot, spec in doc['roles'].items():
        body = mesh_bytes(*pregnancy_anatomy.mesh_for(slot))
        assert packed(body) == spec['stock'], slot
        (args.output / f'{slot}-stock.mesh').write_bytes(body)
        source = body
        (args.output / f'{slot}-input.mesh').write_bytes(source)
        vertices, faces = decode_mesh(source, slot)
        vertices = vertices.astype(float) * scale
        edges = faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
        n, labels = kernel.connectivity(edges)
        assert n == spec['expectedComponents'], slot
        np.savez(args.output / f'{slot}-input.npz', vertices=vertices, faces=faces, labels=labels)
        report[slot] = {'stock': packed(body), 'reducerInput': packed(source)}
    subprocess.run([args.blender, '--background', '--factory-startup', '--disable-autoexec', '--threads', '2',
                    '--python-exit-code', '1', '--python', str(D / 'blender-collapse.py'), '--', str(args.output.resolve())],
                   check=True)
    for slot, identities in report.items():
        body = (args.output / f'{slot}.mesh').read_bytes()
        identities['trial'] = packed(body)
        if identities['trial'] != doc['roles'][slot]['expectedTrial']:
            raise ValueError(f'Unexpected exact replay: {slot}: {identities["trial"]}')
        print(slot, identities['trial'], flush=True)
    (args.output / 'identities.json').write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
