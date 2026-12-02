"""Bind the local RGC-007 standalone pilot after the issued Worked player is assembled."""

import json
from pathlib import Path

from med_assets.artifacts import repo_file, verify_bytes
from med_assets.ultrasound.player import PLAYER_PREFIX

from assetkit.ultrasound.receipts import identity
from assetkit.ultrasound.runtime import runtime_file


def prepare_exterior_pilot(repo, public, route_index, fields):
    routes = json.loads(route_index.read_bytes())
    record = repo / 'models/breast_ultrasound/recipes/exterior-bindings/bindings.json'
    bindings = json.loads(record.read_bytes())
    (public / 'exteriors').mkdir()

    def emit(name, raw, media_type, immutable=False):
        path = public / name
        path.write_bytes(raw)
        routes[PLAYER_PREFIX + name] = dict(**identity(path), name=Path(name).name,
                                             mediaType=media_type, immutable=immutable, inline=True)

    for uses in bindings.values():
        for binding in uses.values():
            for key in ('base', 'result'):
                digest = binding[key]
                if routes[PLAYER_PREFIX + f'geometry/{digest}.mesh']['sha256'] != digest:
                    raise ValueError(f'Unresolved exterior export: {digest}')
            if 'field' not in binding:
                continue
            name = binding['field'] + '.raw'
            claim = dict(path=name, sha256=binding['field'], bytes=binding['bytes'])
            raw = verify_bytes(repo_file(fields, name).read_bytes(), claim)
            emit('exteriors/' + name, raw, 'application/octet-stream', immutable=True)
    js = 'text/javascript'
    emit('scene-native.js', (public / 'scene.js').read_bytes(), js)
    emit('scene.js', runtime_file(repo, 'exterior-scene.js').read_bytes(), js)
    emit('exterior-binding.js', runtime_file(repo, 'exterior-binding.js').read_bytes(), js)
    emit('exterior-uses.js', ('export const exteriorBindings = ' +
         json.dumps(bindings, separators=(',', ':')) + ';\n').encode(), js)
    route_index.write_text(json.dumps(routes, separators=(',', ':')) + '\n')
