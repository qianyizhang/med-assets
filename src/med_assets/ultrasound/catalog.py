"""Verify and assemble Worked catalog sections from compact JSON files."""

import json
import re
from hashlib import sha256

from ..artifacts import repo_file, unique_keys, verify_bytes

MAX_SHARD_BYTES = 240_000
SECTIONS = {'objects': 'objects', 'standaloneRoutes': 'standalone-routes'}


def encode(value):
    return (json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',', ':')) + '\n').encode()


def checked_json(package, name, identity):
    raw = verify_bytes(repo_file(package, name).read_bytes(), {'path': name, **identity})
    return json.loads(raw, object_pairs_hook=unique_keys)


def load_catalog(package, receipt=None):
    if receipt is None:
        receipt = json.loads(repo_file(package, 'receipt.json').read_bytes(), object_pairs_hook=unique_keys)
    catalog = checked_json(package, 'catalog.json', receipt['catalog'])
    if 'catalogShards' not in catalog:
        return catalog
    sections = catalog.pop('catalogShards')
    if sections.keys() != SECTIONS.keys() or sections.keys() & catalog.keys():
        raise ValueError('Sharded Worked catalog requires one backing for each declared section.')
    for section, files in sections.items():
        if not files:
            raise ValueError(f'Missing Worked catalog shards: {section}')
        rows = {}
        for filename, identity in files.items():
            if not re.fullmatch(rf'catalog-{SECTIONS[section]}-[0-9]+\.json', filename):
                raise ValueError(f'Invalid Worked catalog shard name: {filename}')
            part = checked_json(package, filename, identity)
            if rows.keys() & part.keys():
                raise ValueError(f'Duplicate Worked catalog entry: {filename}')
            rows.update(part)
        catalog[section] = rows
    return catalog


def verify_worked_files(catalog, player_files):
    """Match the complete Worked file set and byte pins to the sealed catalog.

    Player file claims use player-relative paths. Callers omit directory aliases.
    """
    expected = {}
    for digest, item in catalog['objects'].items():
        for path in item['paths']:
            name = f'worked/{path}'
            if name in expected:
                raise ValueError(f'Duplicate Worked catalog file: {name}')
            expected[name] = (digest, item['bytes'])
    actual = {path for path in player_files if path.startswith('worked/')}
    missing = sorted(expected.keys() - actual)
    new = sorted(actual - expected.keys())
    if missing or new:
        raise ValueError(f'Worked player release files: missing {missing}; new {new}')
    for path, pin in expected.items():
        claim = player_files[path]
        if pin != (claim['sha256'], claim['bytes']):
            raise ValueError(f'Release file differs from its worked catalog binding: {path}')


def write_shards(package, stem, rows):
    files = {}
    entries = {}
    size = len(encode(entries))

    def write(entries):
        raw = encode(entries)
        path = package / f'catalog-{stem}-{len(files) + 1:02}.json'
        path.write_bytes(raw)
        files[path.name] = {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}

    empty_size = size
    for key, value in rows.items():
        pair_bytes = len(encode({key: value})) - empty_size
        if pair_bytes + empty_size > MAX_SHARD_BYTES:
            raise ValueError(f'Worked catalog entry exceeds the shard size: {key}')
        if size + pair_bytes + bool(entries) > MAX_SHARD_BYTES:
            write(entries)
            entries = {}
            size = empty_size
        size += pair_bytes + bool(entries)
        entries[key] = value
    write(entries)
    return files


def write_catalog(package, catalog):
    index = dict(catalog)
    index['catalogShards'] = {
        section: write_shards(package, stem, index.pop(section))
        for section, stem in SECTIONS.items()
    }
    (package / 'catalog.json').write_bytes(encode(index))
