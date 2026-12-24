"""Exercise the read-only Workbench on loopback with disposable evidence."""

import http.client
import json
import sys
import threading
import unittest
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from med_assets.ultrasound.qualification.ledger import digest

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(ROOT), *sys.path]):
    from sites.workbench.frontend_bundle import compiled_app, file_hashes
    from sites.workbench.qualification import Handler, Workbench
    from sites.workbench.serve import WorkbenchServer


class WorkbenchQualificationTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()

    def test_bundle_receipt_and_renderer(self):
        marker = "assets/volumetric-renderer.txt"
        app = {"index.html": b"page", marker: b"a" * 64}
        (self.root / "assets").mkdir()
        for name, data in app.items():
            (self.root / name).write_bytes(data)
        (self.root / ".bundle-sha256.json").write_text(json.dumps(file_hashes(app)))
        self.assertEqual(compiled_app(self.root), app)
        volume = Mock(manifest={"renderer": "b" * 64})
        with self.assertRaisesRegex(ValueError, "Mounted renderer"):
            Workbench.mount(self.root, self.root, b"{}", {}, volume)
        (self.root / marker).write_bytes(b"b" * 64)
        with self.assertRaisesRegex(ValueError, "build receipt"):
            compiled_app(self.root)

    def test_loopback_only_pinned_evidence_and_no_writes(self):
        image = self.root / "example.svg"
        data = b"<svg/>"
        pin = digest(data)
        image.write_bytes(data)
        app = Workbench({"index.html": b"page", "api/qualification": b"{}"}, None, {pin: image})
        server = self.enterContext(
            WorkbenchServer(("127.0.0.1", 0), partial(Handler, workbench=app))
        )
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02})
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)

        def request(method, path, status, **headers):
            conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=3)
            try:
                conn.request(method, path, headers=headers)
                res = conn.getresponse()
                self.assertEqual(res.status, status)
                return res.headers, res.read()
            finally:
                conn.close()

        url = "/selected/" + pin
        headers, payload = request("GET", url + "?retry=1", 200)
        self.assertEqual(payload, data)
        self.assertEqual(headers["Content-Type"], "image/svg+xml")
        self.assertIn("sandbox", headers["Content-Security-Policy"])
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertEqual(request("HEAD", url, 200)[1], b"")
        self.assertEqual(request("GET", "/api/qualification", 200)[1], b"{}")
        request("GET", "/", 403, Host="untrusted.test")
        request("GET", "/selected/example.svg", 404)
        request("GET", "/%2e%2e/example.svg", 404)
        for endpoint in ("/api/ruling", "/api/volumetric/candidate"):
            request("POST", endpoint, 403)
        image.write_bytes(b"replacement")
        request("GET", url, 409)
        image.unlink()
        request("GET", url, 404)
