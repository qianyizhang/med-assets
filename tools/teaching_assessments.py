"""Collect approved recipe-built candidates."""
import hashlib
from pathlib import Path

from med_assets.artifacts import install_verified_bytes, verify_payload
from med_assets.teaching import CurrentTeaching


def collect_candidates(repo, directories):
    """Install only reviewed recipe outputs for a Gallery source build."""
    repo = repo.resolve()
    current = CurrentTeaching(repo)
    maintained = current.maintained_exports()
    wanted = {}
    for assessment in current.gallery():
        item = assessment.row.get('refinement', {}).get('candidate')
        if (item and item.get('download') and item['path'].startswith('.artifacts/teaching-refinements/candidates/')
                and (item['sha256'], item['bytes']) not in maintained):
            wanted[item['sha256']] = item
    if not wanted:
        return 0, []
    destination = repo / '.artifacts/teaching-refinements/candidates'
    if destination.resolve() != destination:
        raise ValueError(f'Linked candidate directory: {destination}')
    destination.mkdir(parents=True, exist_ok=True)
    pending = set(wanted)
    for digest, claim in wanted.items():
        target = destination / (digest + '.glb')
        if target.exists() or target.is_symlink():
            try:
                verify_payload(target, claim)
            except ValueError as error:
                raise ValueError(f'Existing candidate differs: {target}') from error
            pending.remove(digest)
    for folder in directories:
        for path in folder.rglob('*.glb') if folder.is_dir() else [folder]:
            if path.is_symlink() or not path.is_file():
                continue
            raw = path.read_bytes()
            digest = hashlib.sha256(raw).hexdigest()
            if digest not in pending:
                continue
            target = destination / (digest + '.glb')
            if len(raw) != wanted[digest]['bytes']:
                raise ValueError(f'Candidate size differs: {path}')
            try:
                install_verified_bytes(raw, target, wanted[digest])
            except ValueError as error:
                raise ValueError(f'Existing candidate differs: {target}') from error
            pending.remove(digest)
    return len(wanted) - len(pending), sorted(pending)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Collect verified recipe-built GLBs for the local Gallery.')
    parser.add_argument('outputs', type=Path, nargs='+', help='Review recipe output directories or individual GLBs')
    args = parser.parse_args()
    count, missing = collect_candidates(Path(__file__).resolve().parents[1], args.outputs)
    print(f'{count} approved candidates available. {len(missing)} have not been rebuilt.')
