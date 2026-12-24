"""Preview authoring is local, opt-in and restricted to candidate captures."""

import http.client
import json
import sys
import threading
import unittest
from functools import partial
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(ROOT), *sys.path]):
    from sites.workbench.qualification import Handler, Workbench, main
    from sites.workbench.serve import WorkbenchServer


class AuthoringTest(unittest.TestCase):
    def setUp(self):
        self.store = Mock()
        self.store.submit.return_value = {"identity": "a" * 64, "iteration": "regional-" + "a" * 64}
        self.app = Workbench({}, None, {}, preview=lambda: self.store)
        self.server = self.enterContext(
            WorkbenchServer(("127.0.0.1", 0), partial(Handler, workbench=self.app))
        )
        thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(self.server.shutdown)

    def post(self, path="/api/volumetric/candidate", body=b"{}", **headers):
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=3)
        try:
            conn.request(
                "POST",
                path,
                body=body,
                headers={
                    "Origin": f"http://127.0.0.1:{self.server.server_port}",
                    "Content-Type": "application/json",
                    **headers,
                },
            )
            res = conn.getresponse()
            return res.status, res.read()
        finally:
            conn.close()

    def test_origin_and_endpoint(self):
        for headers in [
            {"Origin": "null"},
            {"Origin": "http://wrong.test"},
            {"Host": "wrong.test"},
        ]:
            self.assertEqual(self.post(**headers)[0], 403)
        self.assertEqual(self.post("/api/ruling")[0], 403)
        self.assertEqual(self.post(**{"Content-Type": "text/plain"})[0], 415)
        self.assertEqual(self.post(**{"Content-Length": "1000001"})[0], 413)
        self.assertEqual(self.post(body=b'{"a":1,"a":2}')[0], 409)
        self.store.submit.assert_not_called()

    def test_only_the_explicit_preview_accepts_saves(self):
        code, body = self.post()
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(body), self.store.submit.return_value)
        self.store.submit.side_effect = ValueError("Stale selection")
        self.assertEqual(self.post()[0], 409)
        self.app.preview = None
        self.assertEqual(self.post()[0], 403)

    def test_authoring_requires_fork(self):
        with (
            patch.object(
                sys,
                "argv",
                ["qualification", "serve", "--inputs", ".", "--baseline", ".", "--author"],
            ),
            self.assertRaises(SystemExit) as error,
        ):
            main()
        self.assertEqual(error.exception.code, 2)
