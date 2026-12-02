"""Verify tracked copies of ZIP-internal manifests for public collections."""

import json
import re

from .artifacts import claim_identity, repo_file, source_path, unique_keys, verify_bytes

COLLECTION_NAMESPACE = 'library/med-assets/collections/'
COLLECTION_ID_PATTERN = r'[a-z0-9](?:[a-z0-9-]{0,78}[a-z0-9])?'


def member_manifest_pin(entry):
    pins = [entry[key] for key in ('membersManifest', 'reviewMembers') if key in entry]
    if any(not isinstance(pin, dict) or set(pin) != {'path', 'sha256', 'bytes'} for pin in pins):
        raise ValueError('Invalid collection member manifest pin')
    if len(pins) == 2 and pins[0] != pins[1]:
        raise ValueError('Conflicting collection member manifest pins')
    return pins[0] if pins else None


def collection_members(repo, collection, entry):
    if not isinstance(collection, str) or not re.fullmatch(COLLECTION_ID_PATTERN, collection):
        raise ValueError(f'Invalid recovery collection ID: {collection}')
    filename = f'{collection}.zip'
    digest, size = claim_identity(entry | {'path': filename})
    if (entry['file'] != filename or size < 1
            or entry['key'] != f'{COLLECTION_NAMESPACE}{digest}--{filename}'):
        raise ValueError(f'Invalid recovery collection ZIP identity: {collection}')
    pin = member_manifest_pin(entry)
    if pin is None:
        raise ValueError(f'Recovery collection lacks a pinned member manifest: {collection}')
    raw = verify_bytes(repo_file(repo, pin['path']).read_bytes(), pin)
    members = json.loads(raw, object_pairs_hook=unique_keys)
    if (not isinstance(members, dict) or type(entry['payloads']) is not int
            or len(members) != entry['payloads']):
        raise ValueError(f'Invalid recovery collection member count: {collection}')
    total = 0
    for name, member in members.items():
        source_path(name)
        if not isinstance(member, dict) or member.get('role') != 'payload':
            raise ValueError(f'Invalid recovery collection member: {name}')
        _, size = claim_identity(member | {'path': name})
        total += size
    if type(entry['payloadBytes']) is not int or total != entry['payloadBytes']:
        raise ValueError(f'Invalid recovery collection member sizes: {collection}')
    return members
