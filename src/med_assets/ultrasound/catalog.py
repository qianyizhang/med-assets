"""Read geometry identities from the last sealed Worked playback catalog."""

import json
from pathlib import Path

from ..artifacts import repo_file, unique_keys, verify_bytes


def encode(value):
    return (json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',', ':')) + '\n').encode()


def frozen_geometry(package: Path):
    """Keep exact archive matches for model exports without carrying the player route table."""
    pin = {
        'path': 'geometry.json',
        'bytes': 106379,
        'sha256': "1a81332e172a2dddc33b69ccc777fe8424b75efdc747e4a43b546b723a950ec1",
    }
    raw = verify_bytes(repo_file(package, pin['path']).read_bytes(), pin)
    return json.loads(raw, object_pairs_hook=unique_keys)
