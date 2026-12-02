"""Apply the frozen even allocation and owning quadric reducer to each closed component."""
import importlib.util
import json
from pathlib import Path
import struct
import sys

import bpy
import numpy as np

D = Path(__file__).resolve().parent


def allocate(counts, target):
    """Divide the even face budget by source face count, reserving small components."""
    slots = counts // 2
    limits = np.minimum(slots, 4)
    weight = np.where(slots > limits, counts, 0)
    quota = (target // 2 - limits.sum()) * weight / weight.sum()
    result = np.minimum(slots, limits + np.floor(quota).astype(int))
    order = np.argsort(-(quota - np.floor(quota)), kind='stable')
    while result.sum() < target // 2:
        for index in order:
            if result[index] < slots[index] and result.sum() < target // 2:
                result[index] += 1
    return 2 * result


def main():
    output = Path(sys.argv[sys.argv.index('--') + 1])
    frozen = json.loads((D / 'inputs.json').read_bytes())
    assert bpy.app.build_hash.decode() == frozen['methods']['blender']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    path = D.parents[1] / 'retopology.py'
    source = importlib.util.spec_from_file_location('owning_qem', path)
    module = importlib.util.module_from_spec(source)
    source.loader.exec_module(module)
    allocations = {}
    for slot in frozen['roles']:
        with np.load(output / f'{slot}-input.npz', allow_pickle=False) as data:
            vertices, faces, labels = [data[key] for key in ('vertices', 'faces', 'labels')]
        face_component = labels[faces[:, 0]]
        counts = np.bincount(face_component)
        target = allocate(counts, frozen['methods']['targetTrianglesEach'])
        out_v, out_f, stats = [], [], []
        offset = 0
        for number, goal in enumerate(target):
            raw_f = faces[face_component == number]
            pick, indices = np.unique(raw_f.reshape(-1), return_inverse=True)
            v, f = vertices[pick], indices.reshape(-1, 3)
            if goal < len(f):
                v, f = module.reduce(v, f, int(goal))
            out_v.append(v)
            out_f.append(f + offset)
            offset += len(v)
            stats.append({'sourceTriangles': int(counts[number]), 'target': int(goal), 'actual': len(f)})
        v, f = np.concatenate(out_v), np.concatenate(out_f)
        scale = frozen['frame']['sceneMillimetresPerUnit']
        data = struct.pack('<2I', len(v), len(f)) + (v / scale).astype('<f4').tobytes() + f.astype('<u4').tobytes()
        (output / f'{slot}.mesh').write_bytes(data)
        allocations[slot] = stats
    (output / 'allocations.json').write_text(json.dumps(allocations, indent=2) + '\n')


if __name__ == '__main__':
    main()
