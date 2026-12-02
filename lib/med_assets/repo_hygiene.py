"""Validate repository growth against the Git index and grandfathered limits."""

import io
import json
from pathlib import PurePosixPath

from .artifacts import unique_keys

MAX_DATA_BYTES = 250_000
MAX_DATA_LINES = 2_500
DATA_SUFFIXES = frozenset({'.csv', '.json', '.jsonl', '.ndjson', '.tsv', '.txt', '.yaml', '.yml'})
JPEG_SUFFIXES = frozenset({'.jpg', '.jpeg'})
REVIEW_ROOTS = ('reviews/', 'experiments/ultrasound-sweep/development/')
POLICY_PATH = b'transport/repo-hygiene.json'
LEGACY_KEYS = ('legacyText', 'legacySvg', 'legacyRecordsPython', 'legacyReviewPng', 'legacyJpeg')


def blob_metadata(root, git, entries):
    queries = b''.join(oid + b'\n' for oid in entries.values())
    if not queries:
        return {}
    rows = git(root, 'cat-file', '--batch-check=%(objecttype) %(objectsize)', data=queries).splitlines()
    sizes = {}
    for (name, _oid), row in zip(entries.items(), rows, strict=True):
        kind, length = row.split()
        if kind != b'blob':
            raise ValueError(f'Expected indexed blob for repository hygiene: {name}')
        sizes[name] = int(length)
    return sizes


def count_lines(root, git, entries):
    if not entries:
        return {}
    queries = b''.join(oid + b'\n' for oid in entries.values())
    stream = io.BytesIO(git(root, 'cat-file', '--batch', data=queries))
    counts = {}
    for name in entries:
        _oid, kind, length = stream.readline().split()
        size = int(length)
        data = stream.read(size)
        if kind != b'blob' or len(data) != size or stream.read(1) != b'\n':
            raise ValueError(f'Incomplete indexed text blob: {name}')
        counts[name] = data.count(b'\n') + int(bool(data) and not data.endswith(b'\n'))
    return counts


def check_legacy(actual, approved, category):
    for name, limit in actual.items():
        if name not in approved:
            raise ValueError(f'{category} requires changing the indexed file: {name}')
        old = approved[name]
        if old == limit:
            continue
        if isinstance(limit, dict):
            grew = any(limit[key] > old[key] for key in limit)
        elif type(limit) is int:
            grew = limit > old
        else:
            raise ValueError(f'Legacy indexed bytes changed for {category}: {name}')
        if grew:
            raise ValueError(f'Legacy limit exceeded for {category}: {name}')
        raise ValueError(f'Tighten the legacy limit for {category}: {name}')
    for name in approved.keys() - actual.keys():
        raise ValueError(f'Stale legacy entry for {category}: {name}')


def validate_repo_hygiene(root, git, entries, pointers):
    """Use staged bytes and LFS pointer sizes so shallow pointer-only CI can verify."""
    if POLICY_PATH not in entries:
        raise ValueError(f'Missing repository hygiene policy in Git index: {POLICY_PATH.decode()}')
    policy = json.loads(git(root, 'cat-file', 'blob', entries[POLICY_PATH][1].decode()),
                        object_pairs_hook=unique_keys)
    if policy.get('schemaVersion') != 1 or any(key not in policy for key in LEGACY_KEYS):
        raise ValueError('Invalid repository hygiene policy')
    text, svg, scripts, png, jpeg = {}, {}, {}, {}, {}
    for raw_name, (mode, oid) in entries.items():
        name = raw_name.decode()
        suffix = PurePosixPath(name).suffix.lower()
        if name.startswith('records/') and suffix == '.py':
            scripts[name] = True
        if name.startswith(REVIEW_ROOTS) and suffix == '.png':
            if name not in pointers:
                raise ValueError(f'Review PNG must use WebP or a pinned archive: {name}')
            png[name] = pointers[name][1]
        if suffix in JPEG_SUFFIXES and name not in pointers:
            jpeg[name] = oid.decode()
        if not mode.startswith(b'100'):
            continue
        if suffix in DATA_SUFFIXES:
            if name in pointers:
                raise ValueError(f'Text data must have an indexed line count or a pinned archive: {name}')
            text[name] = oid
        if suffix == '.svg' and name not in pointers:
            svg[name] = oid
    sizes = blob_metadata(root, git, text | svg)
    lines = count_lines(root, git, {name: oid for name, oid in text.items() if sizes[name] > MAX_DATA_LINES})
    oversized = {
        name: {'maxBytes': max(sizes[name], MAX_DATA_BYTES), 'maxLines': max(count, MAX_DATA_LINES)}
        for name, count in lines.items()
        if sizes[name] > MAX_DATA_BYTES or count > MAX_DATA_LINES
    }
    check_legacy(oversized, policy['legacyText'], 'text data over 250,000 bytes or 2,500 lines')
    check_legacy({name: sizes[name] for name in svg if sizes[name] > MAX_DATA_BYTES},
                 policy['legacySvg'], 'plain-Git SVG over 250,000 bytes')
    check_legacy(scripts, dict.fromkeys(policy['legacyRecordsPython'], True), 'new Python under records/')
    check_legacy(png, policy['legacyReviewPng'], 'review PNG (use WebP or a pinned archive)')
    check_legacy(jpeg, policy['legacyJpeg'], 'plain-Git JPEG (track new JPEGs in LFS)')
