"""Offline checks for the five-file FDI31 Gallery readback."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    'fdi31_source', ROOT / 'tests/source_checks/verify_fdi31_source.py'
)
source = importlib.util.module_from_spec(spec)
spec.loader.exec_module(source)


class SourceOnlyTests(unittest.TestCase):
    def test_changed_evidence_stops_before_network(self):
        with patch.object(source, 'fetch_asset') as fetch:
            with self.assertRaisesRegex(ValueError, 'evidence digest differs'):
                source.verify(source.EVIDENCE.read_bytes() + b' ')
            fetch.assert_not_called()

    def test_fixed_evidence_scope_resolves_all_five_gallery_routes(self):
        claims = [source.claim_for(row) for row in json.loads(source.EVIDENCE.read_text())['media']]
        self.assertEqual(len(claims), 5)
        self.assertEqual(sum(claim['bytes'] for claim in claims), 27593900)
        for claim in claims:
            self.assertEqual(
                source.route_name(ROOT, claim['sha256'], claim['bytes'], claim['path']),
                Path(claim['path']).name,
            )

    def test_missing_gallery_identity_stops_before_network(self):
        claim = source.claim_for(json.loads(source.EVIDENCE.read_text())['media'][0])
        with patch.object(source, 'fetch_asset') as fetch:
            with self.assertRaisesRegex(ValueError, 'no unambiguous published R2 delivery'):
                source.download({**claim, 'bytes': claim['bytes'] + 1}, Path('.'))
            fetch.assert_not_called()

    def test_existing_output_is_refused_before_network(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(source, 'fetch_asset') as fetch:
            with self.assertRaisesRegex(ValueError, 'fresh directory'):
                source.verify(source.EVIDENCE.read_bytes(), Path(directory))
            fetch.assert_not_called()

    def test_corrupt_bytes_leave_no_output(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            corrupt = path / 'corrupt'
            corrupt.write_bytes(b'bad bytes')
            with (
                patch.object(source, 'fetch_asset', return_value=corrupt),
                self.assertRaisesRegex(ValueError, 'recorded size or SHA-256'),
            ):
                source.verify(source.EVIDENCE.read_bytes(), path / 'new')
            self.assertFalse((path / 'new').exists())

    def test_consumer_failure_removes_new_output(self):
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.object(source, 'download', return_value=b'fixture'),
            patch.object(source, 'consume', side_effect=ValueError('parse failed')),
        ):
            output = Path(directory) / 'new'
            with self.assertRaisesRegex(ValueError, 'parse failed'):
                source.verify(source.EVIDENCE.read_bytes(), output)
            self.assertFalse(output.exists())
