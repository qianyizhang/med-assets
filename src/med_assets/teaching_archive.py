"""Read exact members of the legacy teaching-media backup."""

from .artifacts import HEX64, claim_identity, repo_file, source_path, verify_bytes


def checksum_members(repo, row):
    """Read the exact external SHA256SUMS used by recovery and film assembly."""
    record = row['checksumList']
    raw = verify_bytes(repo_file(repo, record['path']).read_bytes(), record)
    members = {}
    for line in raw.decode().splitlines():
        digest, name = line.split('  ', 1)
        source_path(name)
        if name in members or not HEX64.fullmatch(digest):
            raise ValueError(f'Invalid or duplicate archive checksum: {name}')
        members[name] = {'path': name, 'sha256': digest, 'role': 'payload'}
    if len(members) != row['payloads']:
        raise ValueError('Archive checksum list count differs')
    media = row.get('mediaBytes', {})
    recovery = row.get('recoveryMemberBytes', {})
    if media.keys() & recovery.keys():
        raise ValueError('A local-only media member cannot supply public recovery')
    for name, size in (media | recovery).items():
        if name not in members or type(size) is not int or size < 0:
            raise ValueError(f'Invalid archive member size pin: {name}')
        members[name]['bytes'] = size
    return members


def teaching_archive_member(repo, collection, entry, name):
    """Read one teaching-archive member with both identity fields pinned."""
    filename = source_path(entry['file'])
    key = source_path(entry['key'])
    _, size = claim_identity(entry | {'path': filename})
    if (
        collection != 'teaching-media'
        or '/' in filename
        or size < 1
        or key.rpartition('/')[0] != 'library/med-assets/teaching'
        or not key.rpartition('/')[2].removesuffix('--' + filename)
        or not key.endswith('--' + filename)
    ):
        raise ValueError(f'Invalid teaching collection ZIP identity: {collection}')
    members = checksum_members(repo, entry)
    member = members.get(name)
    if member is not None:
        if any(members[local]['sha256'] == member['sha256'] for local in entry.get('mediaBytes', {})):
            raise ValueError(f'Cannot use local-only media for public recovery: {name}')
        if 'bytes' not in member:
            raise ValueError(f'Missing archived member byte count: {name}')
        claim_identity(member)
    return member
