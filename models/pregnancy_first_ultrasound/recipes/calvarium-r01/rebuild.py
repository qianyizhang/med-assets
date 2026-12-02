"""Replay the frozen exact-grid first-trimester calvarium collapse."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from struct import unpack_from
import subprocess

import numpy as np
import pregnancy_anatomy
from prepare_scenes import mesh_bytes

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]

def identity(data):
    return {'sha256': sha256(data).hexdigest(), 'bytes': len(data)}


def packed_claim(data):
    return identity(data) | {'triangles': unpack_from('<2I', data)[1]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--blender', default=os.environ.get('BLENDER', 'blender'))
    args = parser.parse_args()
    plan = json.loads((HERE / 'inputs.json').read_bytes())
    for path, recorded in plan['inputs'].items():
        if identity((ROOT / path).read_bytes()) != recorded:
            raise ValueError(f'Frozen source changed: {path}')
    field, lo, hi, pitch = pregnancy_anatomy.FIELDS[plan['slot']]
    if [field.__name__, list(lo), list(hi), pitch] != plan['sampling'] or pregnancy_anatomy.VOXEL_MM != plan['millimetresPerUnit']:
        raise ValueError('The authored field sampling or scene scale changed')
    v, f = pregnancy_anatomy.mesh_for(plan['slot'])
    stock = mesh_bytes(v, f)
    if packed_claim(stock) != plan['referenceStock']:
        raise ValueError('The exact stock field replay changed')
    args.output.mkdir(parents=True)
    (args.output / 'stock.mesh').write_bytes(stock)
    v = np.frombuffer(stock, '<f4', v.size, 8).reshape(-1, 3).astype(float)
    f = np.frombuffer(stock, '<u4', f.size, 8 + v.size * 4).reshape(-1, 3)
    np.savez(args.output / 'source.npz', vertices=v * plan['millimetresPerUnit'], faces=f)
    subprocess.run([
        args.blender, '--background', '--factory-startup', '--disable-autoexec', '--threads', '2',
        '--python-exit-code', '1', '--python', str(HERE / 'blender-collapse.py'), '--', str(args.output.resolve()),
    ], check=True)
    chosen = packed_claim((args.output / 'calvarium.mesh').read_bytes())
    if chosen != plan['export']:
        raise ValueError(f'Unexpected replay: {chosen}')
    print('stock', plan['referenceStock'], flush=True)
    print('candidate', chosen, flush=True)


if __name__ == '__main__':
    main()
