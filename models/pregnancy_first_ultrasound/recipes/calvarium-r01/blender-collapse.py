"""Apply the existing owning reducer once on the exact stock field extraction."""
import importlib.util
import json
from pathlib import Path
import struct
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent


def main():
    output = Path(sys.argv[sys.argv.index('--') + 1])
    frozen = json.loads((HERE / 'inputs.json').read_bytes())
    recipe = frozen['reducer']
    assert bpy.app.build_hash.decode() == recipe['blenderBuild']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    path = HERE.parents[1] / 'retopology.py'
    reducer = importlib.util.spec_from_file_location('owning_qem', path)
    module = importlib.util.module_from_spec(reducer)
    reducer.loader.exec_module(module)
    with np.load(output / 'source.npz', allow_pickle=False) as stock:
        v, f = module.reduce(stock['vertices'], stock['faces'], recipe['targetTriangles'])
    scale = frozen['millimetresPerUnit']
    body = struct.pack('<2I', len(v), len(f)) + (v / scale).astype('<f4').tobytes() + f.astype('<u4').tobytes()
    with (output / 'calvarium.mesh').open('xb') as stream:
        stream.write(body)


if __name__ == '__main__':
    main()
