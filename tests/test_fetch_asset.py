from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'transport/tools'))
import fetch_asset as fetch
from med_assets.gallery_recovery import replay_input


class Response(io.BytesIO):
    status = 200
    headers = {}


class FetchAssetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.cache = Path(self.temp.name).resolve() / 'cache'
        self.payload = b'glTF-test-public-payload'
        self.digest = hashlib.sha256(self.payload).hexdigest()

    def download(self, data=None, **kwargs):
        return fetch.fetch_asset(self.cache, 'models/example.glb', self.digest, len(self.payload),
                                 open_url=lambda *a, **k: Response(self.payload if data is None else data), **kwargs)

    def test_verified_download_and_cache_reuse(self):
        target = self.download()
        self.assertEqual(target.read_bytes(), self.payload)
        unexpected_network = Mock(side_effect=AssertionError('Cached file must avoid network'))
        self.assertEqual(fetch.fetch_asset(self.cache, 'models/example.glb', self.digest,
                                          len(self.payload), open_url=unexpected_network), target)

    def test_corruption_and_truncation_leave_no_cache_entry_or_partial_file(self):
        for body in [b'x' * len(self.payload), self.payload[:-1], self.payload + b'x']:
            with self.subTest(body=body), self.assertRaises(ValueError):
                self.download(body)
            self.assertEqual(list(self.cache.iterdir()), [])

    def test_compressed_checkout_restores_exact_bytes_and_preserves_edits(self):
        import gzip
        destination = self.cache.parent / 'geometry.json'
        packed = destination.with_suffix('.json.gz')
        packed.write_bytes(gzip.compress(self.payload))
        with self.assertRaises(ValueError):
            fetch.restore_compressed(destination, '0' * 64, len(self.payload))
        self.assertFalse(destination.exists())
        self.assertTrue(fetch.restore_compressed(destination, self.digest, len(self.payload)))
        self.assertEqual(destination.read_bytes(), self.payload)
        destination.write_bytes(b'edited')
        self.assertFalse(fetch.restore_compressed(destination, self.digest, len(self.payload)))
        self.assertEqual(destination.read_bytes(), b'edited')

    def test_corrupt_cache_is_not_silently_overwritten(self):
        target = self.download()
        target.write_bytes(b'x' * len(self.payload))
        with self.assertRaisesRegex(ValueError, 'checksum'):
            self.download()
        self.assertEqual(target.read_bytes(), b'x' * len(self.payload))

    def test_cache_symlinks_are_refused(self):
        self.cache.mkdir()
        outside = self.cache.parent / 'outside'
        outside.write_bytes(self.payload)
        (self.cache / self.digest).symlink_to(outside)
        with self.assertRaises(OSError):
            self.download()
        self.assertEqual(outside.read_bytes(), self.payload)

    def test_cache_directory_symlink_is_refused(self):
        outside = self.cache.parent / 'outside'
        outside.mkdir()
        self.cache.symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'symlink'):
            self.download()

    def test_redirect_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'redirect'):
            fetch.NoRedirect().redirect_request(None, None, 302, '', {}, 'https://example.org')

    def test_error_status_and_encoding_are_refused(self):
        for status, headers in [(404, {}), (200, {'Content-Encoding': 'gzip'})]:
            response = Response(self.payload)
            response.status, response.headers = status, headers
            with self.subTest(status=status, headers=headers), self.assertRaises(ValueError):
                fetch.fetch_asset(self.cache, 'x.glb', self.digest, len(self.payload),
                                  open_url=lambda *a, **k: response)

    def test_disappearing_concurrent_cache_entry_does_not_report_success(self):
        with patch.object(fetch.os, 'link', side_effect=FileExistsError):
            with self.assertRaisesRegex(ValueError, 'disappeared'):
                self.download()
        self.assertEqual(list(self.cache.iterdir()), [])

    def test_published_alias_is_selected_only_for_matching_identity(self):
        root=self.cache.parent/'repo'
        manifest=root/'sites/anatomy-gallery/app/src/content/assets/delivery-index.json'
        manifest.parent.mkdir(parents=True)
        import json
        manifest.write_text(json.dumps({'assets':[{'sha256':self.digest,'bytes':len(self.payload),'name':'safe_name.glb'}]}))
        self.assertEqual(fetch.route_name(root,self.digest,len(self.payload),'old name.glb'),'safe_name.glb')
        with self.assertRaises(ValueError):fetch.route_name(root,'0'*64,len(self.payload),'old name.glb')

    def test_hydration_restores_only_exact_pointer_and_preserves_other_work(self):
        root=self.cache.parent/'repo';root.mkdir()
        path=root/'model.glb'
        pointer=f'version https://git-lfs.github.com/spec/v1\noid sha256:{self.digest}\nsize {len(self.payload)}\n'.encode()
        path.write_bytes(pointer);path.chmod(0o640);cached=self.download()
        self.assertEqual(fetch.hydrate(root,'model.glb',cached,self.digest,len(self.payload)),path)
        self.assertEqual(path.read_bytes(),self.payload)
        self.assertEqual(path.stat().st_mode & 0o777,0o640)
        path.write_text('user edits')
        with self.assertRaises(ValueError):fetch.hydrate(root,'model.glb',cached,self.digest,len(self.payload))
        self.assertEqual(path.read_text(),'user edits')
        path.write_bytes(pointer)
        original_copy=fetch.shutil.copyfileobj
        def changed_during_copy(source,output,*args):
            original_copy(source,output,*args);path.write_text('new user edits')
        with patch.object(fetch.shutil,'copyfileobj',side_effect=changed_during_copy):
            with self.assertRaisesRegex(ValueError,'changed during'):fetch.hydrate(root,'model.glb',cached,self.digest,len(self.payload))
        self.assertEqual(path.read_text(),'new user edits')
        self.assertFalse(list(root.glob('.hydrate-*')))

    def test_hydrate_cli_identifies_local_edits_before_delivery_lookup(self):
        root = self.cache.parent
        target = root / 'model.glb'
        for edit in (b'local edit', b'x' * len(self.payload)):
            with self.subTest(size=len(edit)):
                target.write_bytes(edit)
                stderr = io.StringIO()
                with (
                    patch.object(fetch, 'ROOT', root),
                    patch.object(sys, 'argv', ['fetch_asset.py', 'model.glb', '--hydrate']),
                    patch.object(fetch, 'pinned_asset', return_value=(self.digest, len(self.payload))),
                    patch.object(fetch, 'route_name') as lookup,
                    patch.object(fetch, 'fetch_asset') as download,
                    redirect_stderr(stderr),
                    self.assertRaises(SystemExit) as stopped,
                ):
                    fetch.main()
                self.assertEqual(stopped.exception.code, 1)
                self.assertIn('preserving local contents', stderr.getvalue())
                lookup.assert_not_called()
                download.assert_not_called()
                self.assertEqual(target.read_bytes(), edit)

    def test_declared_gallery_recovery_feeds_replay_without_the_original(self):
        root = self.cache.parent
        name = 'models/example/exports/r01/model.glb'
        pin = {'path': name, 'sha256': self.digest, 'bytes': len(self.payload)}
        filename = 'issued-model.glb'
        owner = root / 'models/example/asset.record.json'
        owner.parent.mkdir(parents=True)
        owner.write_text(json.dumps({'schemaVersion': 2, 'assets': [{'revisions': [{'exports': [{
            'localPath': 'exports/r01/model.glb', 'sha256': self.digest, 'bytes': len(self.payload),
            'recovery': {'kind': 'gallery', 'route': f'/assets/{self.digest}/{filename}'},
        }]}]}]}))
        index = root / fetch.DELIVERY_INDEX
        index.parent.mkdir(parents=True)
        published = pin | {'name': filename, 'path': 'former/package/model.glb'}
        index.write_text(json.dumps({'assets': [published]}))

        with self.assertRaisesRegex(ValueError, 'Fetch the exact Gallery control'):
            replay_input(root, pin)
        opener = Mock(return_value=Response(self.payload))
        with (
            patch.object(fetch, 'ROOT', root),
            patch.object(sys, 'argv', ['fetch_asset.py', '--recovery', name]),
            patch.object(fetch.urllib.request, 'build_opener', return_value=Mock(open=opener)),
            redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(fetch.main(), 0)
        self.assertEqual(opener.call_args.args[0].full_url,
                         f'{fetch.ASSET_ORIGIN}/assets/{self.digest}/{filename}')
        cached = replay_input(root, pin)
        self.assertEqual(cached, root / fetch.DELIVERY_CACHE / self.digest)
        self.assertEqual(cached.read_bytes(), self.payload)
        self.assertFalse((root / name).exists())

        index.write_text(json.dumps({'assets': [published, published | {'path': name}]}))
        with self.assertRaisesRegex(ValueError, 'ambiguous public Gallery recovery route'):
            replay_input(root, pin)
        index.write_text(json.dumps({'assets': [published]}))
        cached.write_bytes(b'x' * len(self.payload))
        with self.assertRaisesRegex(ValueError, 'size or SHA-256'):
            replay_input(root, pin)
        self.assertEqual(cached.read_bytes(), b'x' * len(self.payload))
        index.write_text(json.dumps({'assets': [pin | {'name': filename, 'private': True}]}))
        with self.assertRaisesRegex(ValueError, 'differs from the published identity'):
            replay_input(root, pin)

    def test_path_traversal_is_refused_before_git(self):
        for name in ['../x.glb', '/x.glb', './x.glb', 'x/../y.glb', 'x\\y.glb']:
            with self.subTest(name=name), self.assertRaises(ValueError):
                fetch.pinned_asset(self.cache, 'HEAD', name)


if __name__ == '__main__':
    unittest.main()
