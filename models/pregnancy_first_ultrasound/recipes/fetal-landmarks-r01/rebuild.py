"""Replay the exact authored 12-week fetal bladder mesh."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
from struct import unpack_from

from pregnancy_anatomy import FIELDS, VOXEL_MM, mesh_for
from prepare_scenes import mesh_bytes

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def claim(data):
    return {'sha256': sha256(data).hexdigest(), 'bytes': len(data)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    output = parser.parse_args().output
    plan = json.loads((HERE / 'inputs.json').read_bytes())
    for path, identity in plan['inputs'].items():
        if claim((ROOT / path).read_bytes()) != identity:
            raise ValueError(f'Frozen source changed: {path}')
    part = plan['slot']
    field, lo, hi, pitch = FIELDS[part]
    if [field.__name__, list(lo), list(hi), pitch] != plan['sampling'] or VOXEL_MM != plan['millimetresPerUnit']:
        raise ValueError('The authored field sampling or scene scale changed')
    body = mesh_bytes(*mesh_for(part))
    payload = claim(body) | {'triangles': unpack_from('<2I', body)[1]}
    if payload != plan['export']:
        raise ValueError(f'Unexpected replay: {payload}')
    output.mkdir(parents=True)
    (output / 'fetal-bladder.mesh').write_bytes(body)
    print(payload)


if __name__ == '__main__':
    main()
