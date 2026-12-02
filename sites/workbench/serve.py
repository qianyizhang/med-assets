"""Serve verified Development builds on loopback, pinning each page and its imports together."""

import argparse
import functools
import json
import re
import subprocess
import sys
import threading
from contextlib import contextmanager
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit, urlunsplit

from sites.workbench.checkpoint import CHECKPOINT_URL, committed_checkpoint

REPO = Path(__file__).resolve().parents[2]
OUTPUT = REPO / ".artifacts/ultrasound-development"
PREFIX = "/_preview/"
BUILD_NAME = re.compile(r"build-[a-zA-Z0-9_-]+")


class DashboardHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, output, selected=None, **kwargs):
        self.output = output
        self.selected = selected
        super().__init__(*args, directory=output / "current", **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        if urlsplit(self.path).path != CHECKPOINT_URL:
            return super().do_GET()
        try:
            payload = json.dumps(committed_checkpoint(REPO)).encode()
        except (OSError, subprocess.CalledProcessError):
            self.send_error(HTTPStatus.SERVICE_UNAVAILABLE, "Checkpoint status unavailable")
            return
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def send_head(self):
        request = urlsplit(self.path)
        current = self.selected or (self.output / "current").resolve()
        build = current.parent.parent
        if (
            build.parent != self.output
            or not BUILD_NAME.fullmatch(build.name)
            or current != build / "portable/ultrasound-player"
            or not current.is_dir()
        ):
            self.send_error(HTTPStatus.SERVICE_UNAVAILABLE, "No verified Development build")
            return None

        path = request.path
        versioned = path.startswith(PREFIX)
        if versioned:
            version, _, relative = path[len(PREFIX) :].partition("/")
            if not BUILD_NAME.fullmatch(version):
                self.send_error(HTTPStatus.NOT_FOUND)
                return None
            path = "/" + relative
        # Reloading a bookmarked page follows the current build. Imports and subframes
        # already in flight continue to load the build that owns their parent document.
        if not versioned or (
            self.headers.get("Sec-Fetch-Dest") == "document" and version != build.name
        ):
            if path in ("/development", "/development/"):
                params = parse_qs(request.query, keep_blank_values=True)
                reviews = {"panel", "batch", "status", "search", "compare"}
                playback = {"view", "sweep", "region", "renders"}
                path = "/development/" + (
                    "index.html"
                    if playback.intersection(params) and not reviews.intersection(params)
                    else "assets.html"
                )
            location = urlunsplit(("", "", PREFIX + build.name + path, request.query, ""))
            self.send_response(HTTPStatus.TEMPORARY_REDIRECT)
            self.send_header("Location", location)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None

        root = self.output / version
        if (
            root.is_symlink()
            or not (root / "source.json").is_file()
            or not (root / "portable/ultrasound-player").is_dir()
        ):
            self.send_error(HTTPStatus.NOT_FOUND, "Preview build unavailable")
            return None
        self.directory = str(root / "portable/ultrasound-player")
        return super().send_head()

    def translate_path(self, path):
        # Keep the public URL on the request so directory redirects retain its prefix.
        relative = path[len(PREFIX) :].partition("/")[2]
        return super().translate_path("/" + relative)


class WorkbenchServer(ThreadingHTTPServer):
    request_queue_size = 32

    def handle_error(self, request, client_address):
        # A browser can cancel an in-flight asset when its document reloads.
        if not isinstance(sys.exception(), (BrokenPipeError, ConnectionResetError)):
            super().handle_error(request, client_address)


class StagingHandler(DashboardHandler):
    def log_message(self, format, *args):
        pass


@contextmanager
def staging_server(output, player):
    handler = functools.partial(StagingHandler, output=output, selected=player)
    with WorkbenchServer(("127.0.0.1", 0), handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--port", type=int, default=8874)
    args = parser.parse_args()
    handler = functools.partial(DashboardHandler, output=args.output.resolve())
    with WorkbenchServer(("127.0.0.1", args.port), handler) as server:
        server.serve_forever()
