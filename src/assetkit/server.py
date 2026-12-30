"""Loopback viewer. Only explicit similarity decisions are writable."""

from __future__ import annotations

import json
import mimetypes
import threading
from contextlib import suppress
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from med_assets.artifacts import unique_keys
from med_assets.viewer import VIEWER, viewer_lock

from .blobs import DigestCache, indexing, read_verified
from .errors import AssetKitError
from .library import Media, Row, dashboard, inspect_library
from .similarity import Entry, Submission, detail, entries, queue, save

STATIC = (
    "inspection.js",
    "pair-filters.js",
    "similar.js",
    "similar.css",
    "index.html",
    "app.js",
    "catalog.js",
    "widgets.js",
    "inventory.js",
    "maintenance.js",
    "dashboard.js",
    "dashboard.css",
    "viewer.js",
    "style.css",
)
MIME = {
    "glb": "model/gltf-binary",
    "mesh": "application/octet-stream",
    "webp": "image/webp",
    "png": "image/png",
    "svg": "image/svg+xml",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
}


class Library:
    def __init__(self, repo: Path):
        # The CLI accepts "." by default. Pin the same absolute checkout for
        # snapshot, refresh, source ownership and decision requests.
        self.repo = repo.resolve()
        self.digests: DigestCache = {}
        self.lock = threading.RLock()
        self.index: dict[str, Entry] | None = None
        self.checks: dict[tuple[str, str], Row] = {}
        self.media: dict[str, Media] = {}
        self.payload = b""
        self.vendor = {"/" + r["path"]: r for r in viewer_lock(self.repo)["resources"]}

    def snapshot(self, refresh: bool = False) -> bytes:
        with self.lock:
            if self.payload and not refresh:
                return self.payload
            with indexing(self.digests):
                result = dashboard(self.repo, presentations=True)
            media = {}

            def bind(row: Row) -> None:
                fmt = row.get("format") or Path(row["path"]).suffix[1:]
                if fmt in MIME and row.get("sha256") and row.get("bytes"):
                    path = "/media/" + row["sha256"] + "." + fmt
                    media[path] = Media(
                        row.get("checkoutPath", row["path"]), row["sha256"], row["bytes"], fmt
                    )
                    row["url"] = path

            for item in result["items"]:
                for row in item["exports"]:
                    if row["storage"] in {"verified", "hydrated"}:
                        bind(row)
                    if row.get("inspection"):
                        bind(row["inspection"])
                    for review in row["reviews"]:
                        for view in review["views"]:
                            preview = view.get("preview")
                            if preview:
                                bind(preview)
                                if "url" in preview:
                                    view["url"] = preview["url"]
                # Some editable masters have only a companion GLB or an
                # assessment on a separate revision. Label that distinction.
                related = next(
                    (
                        v
                        for e in item["exports"]
                        for r in e["reviews"]
                        for v in r["views"]
                        if "url" in v
                    ),
                    None,
                )
                for row in item["exports"]:
                    if row["format"] == "blend" and not row["reviews"] and related:
                        row["relatedView"] = related
            self.media = media
            self.payload = json.dumps(result, ensure_ascii=False).encode()
            self.index = None
            self.checks.clear()
            return self.payload

    def similar(self, params: dict[str, list[str]]) -> bytes:
        with self.lock:
            if self.index is None:
                self.index = entries(self.repo, json.loads(self.snapshot()), screen=True)
            verify = params == {"verify": ["shortlist"]}
            if params and not verify:
                if set(params) != {"left", "right"} or any(len(v) != 1 for v in params.values()):
                    raise ValueError("Expected exactly two keys")
                data = detail(self.repo, self.index, params["left"][0], params["right"][0])
            else:
                data = queue(self.repo, self.index, verify=verify, cache=self.checks)
            return json.dumps(data, allow_nan=False).encode()

    def decide(self, body: bytes) -> bytes:
        request = Submission.model_validate(json.loads(body, object_pairs_hook=unique_keys))
        with self.lock:
            # Re-check current bytes, owner data and readers, even on a warm dashboard.
            current = entries(self.repo, inspect_library(self.repo), screen=False)
            result = save(self.repo, current, request)
            # Regenerate summary badges and verified presets on the next page load.
            self.payload = b""
            self.index = None
            self.checks.clear()
            return result.to_json().encode()

    def resource(self, path: str) -> tuple[str, bytes]:
        if path in {"/library.json", "/refresh.json"}:
            return "application/json", self.snapshot(path == "/refresh.json")
        if path in self.media:
            m = self.media[path]
            return MIME[m.format], read_verified(self.repo, m.path, m.digest, m.size)
        if path in self.vendor:
            r = self.vendor[path]
            return "text/javascript", read_verified(
                self.repo, VIEWER.as_posix() + "/" + r["path"], r["sha256"], r["bytes"]
            )
        if path == "/mesh.js":
            return "text/javascript", (
                self.repo / "packages/ultrasound-runtime/volumetric/mesh.js"
            ).read_bytes()
        name = "index.html" if path == "/" else path.removeprefix("/")
        if name not in STATIC:
            raise FileNotFoundError
        return mimetypes.guess_type(name)[0] or "text/plain", (
            self.repo / "sites/assetkit" / name
        ).read_bytes()


def server(repo: Path, port: int) -> ThreadingHTTPServer:
    index = Library(repo)

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            host = f"127.0.0.1:{http.server_port}"
            if (
                self.path != "/similarity/decision"
                or self.headers.get("Host") != host
                or self.headers.get("Origin") != "http://" + host
                or self.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin"
                or self.headers.get_content_type() != "application/json"
                or self.headers.get("X-AssetKit-Action") != "review"
                or "Transfer-Encoding" in self.headers
            ):
                self.send_error(403)
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 16384:
                    self.send_error(413)
                    return
                data = index.decide(self.rfile.read(size))
            except (ValueError, KeyError, TypeError, OSError, AssetKitError):
                self.send_error(409, "Decision rejected. Check the fields and refresh the pair.")
                return
            self.reply("application/json", data)

        def do_GET(self) -> None:
            if (
                self.headers.get("Host") != f"127.0.0.1:{http.server_port}"
                or self.headers.get("Sec-Fetch-Site") == "cross-site"
            ):
                self.send_error(403)
                return
            path = urlsplit(self.path).path
            try:
                if path == "/similarity.json":
                    mime = "application/json"
                    data = index.similar(
                        parse_qs(urlsplit(self.path).query, keep_blank_values=True)
                    )
                else:
                    mime, data = index.resource(path)
            except FileNotFoundError:
                self.send_error(404)
                return
            except (ValueError, KeyError, AssetKitError, OSError):
                self.send_error(409, "Local record or media identity changed")
                return
            self.reply(mime, data)

        def reply(self, mime: str, data: bytes) -> None:
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            policy = (
                "default-src 'none'; sandbox"
                if mime == "image/svg+xml"
                else "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; connect-src 'self' blob: data:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"
            )
            self.send_header("Content-Security-Policy", policy)
            self.end_headers()

            with suppress(BrokenPipeError, ConnectionResetError):
                self.wfile.write(data)

    http = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    return http


def serve(repo: Path, port: int) -> None:
    with server(repo, port) as http:
        print(f"AssetKit · http://127.0.0.1:{http.server_port}/", flush=True)
        if not (repo / VIEWER / "vendor/build/three.module.js").is_file():
            print(
                "3D viewer unavailable. Restore the pinned Gallery viewer inputs to enable 3D.",
                flush=True,
            )
        http.serve_forever()
