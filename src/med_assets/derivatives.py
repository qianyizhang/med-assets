"""Declared source and display bindings for assessment evidence."""
import json
from pathlib import Path

from .artifacts import (
    claim_identity,
    declared_identity,
    repo_file,
    source_path,
    unique_keys,
    verify_payload,
)

from .delivery_catalog import DELIVERY_CACHE
from .gallery_recovery import gallery_claim

DISPLAY_DERIVATIVES = 'sources/display-derivatives.json'


def display_derivatives(repo: Path) -> dict:
    """Load exact sources, display identities and recipes without publication data."""
    path = repo_file(repo, DISPLAY_DERIVATIVES, exists=False)
    if not path.exists():
        return {}
    document = json.loads(path.read_text(), object_pairs_hook=unique_keys)
    if type(document['schemaVersion']) is not int or document['schemaVersion'] != 1:
        raise ValueError('Unsupported display derivative schema')
    derivatives = {}
    tracked_sources = set()
    for record in document['derivatives']:
        source, output = record['source'], record['output']
        source_name, output_name = source_path(source['path']), source_path(output['path'])
        claim_identity(source)
        claim_identity(output)
        tracked = record.get('outputTracked', False)
        if type(tracked) is not bool:
            raise ValueError(f'Invalid tracked display flag: {output_name}')
        if tracked:
            if source_name in tracked_sources:
                raise ValueError(f'Multiple tracked displays for source: {source_name}')
            tracked_sources.add(source_name)
        if (source_name == output_name or output_name in derivatives
                or not isinstance(record['recipe'], str) or not record['recipe'].strip()):
            raise ValueError(f'Invalid display derivative: {output_name}')
        derivatives[output_name] = record
    if any(record['source']['path'] in derivatives for record in derivatives.values()):
        raise ValueError('Display derivatives require a canonical source file')
    return derivatives


def tracked_display_identity(repo: Path, output):
    """Check the identity of a tracked LFS pointer or hydrated display file."""
    actual = declared_identity(repo, output['path'])
    if actual != claim_identity(output):
        raise ValueError(f"Tracked display identity mismatch for {output['path']}")
    return actual


def verified_review_source(repo: Path, claim) -> Path:
    """Resolve exact historical evidence from the checkout or verified delivery cache."""
    path = repo_file(repo, claim['path'], exists=False)
    if path.exists():
        return verify_payload(path, claim)
    expected = claim_identity(claim)
    for binding in display_derivatives(repo).values():
        source = binding['source']
        if binding.get('outputTracked') and source['path'] == claim['path']:
            if claim_identity(source) != expected:
                raise ValueError(f"Historical review source identity differs: {claim['path']}")
            cached = repo_file(repo, f'{DELIVERY_CACHE}/{expected[0]}', exists=False)
            if not cached.exists():
                raise ValueError(f"Restore the original review PNG to the Gallery delivery cache: {claim['path']}")
            return verify_payload(cached, claim)
    raise ValueError(f"Missing artifact file: {claim['path']}")


class AssessmentIdentities:
    def __init__(self, repo: Path, *, checkout_paths=None):
        self.repo = repo.resolve()
        self.checkout_paths = {} if checkout_paths is None else checkout_paths
        self.displays = display_derivatives(self.repo)
        self.retained_sources = {
            binding['source']['path']: binding
            for binding in self.displays.values() if binding.get('outputTracked')
        }

    def check(self, claim):
        """Validate a review claim from a file declaration or explicit display binding."""
        path = claim['path']
        binding = self.displays.get(path)
        if historical := self.retained_sources.get(path):
            tracked_display_identity(self.repo, historical['output'])
            digest, size = claim_identity(historical['source'])
            if repo_file(self.repo, path, exists=False).exists() and declared_identity(
                self.repo, path
            ) != (digest, size):
                raise ValueError(f'Display source identity mismatch for {path}')
        elif binding and binding.get('outputTracked'):
            digest, size = tracked_display_identity(self.repo, binding['output'])
        elif binding:
            source = binding['source']
            if declared_identity(self.repo, source['path']) != claim_identity(source):
                raise ValueError(f"Display source identity mismatch for {source['path']}")
            digest, size = claim_identity(binding['output'])
        else:
            checkout_path = self.checkout_paths.get(path, path)
            local = repo_file(self.repo, checkout_path, exists=False)
            recovery = gallery_claim(self.repo, checkout_path) if not local.exists() else None
            digest, size = (claim_identity(recovery) if recovery is not None
                            else declared_identity(self.repo, checkout_path))
        if digest != claim.get('sha256') or (claim.get('bytes') is not None and size != claim['bytes']):
            raise ValueError(f'Identity mismatch for {path}')
        return digest, size
