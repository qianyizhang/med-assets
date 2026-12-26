"""Verified regional viewer and read-only loopback transport shared by both screens."""

import json
import mimetypes
import os
import webbrowser
from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

from med_assets.artifacts import repo_file, unique_keys, verify_bytes
from med_assets.contracts import validate
from med_assets.viewer import VIEWER as VIEWER
from med_assets.viewer import viewer_lock
from sites.workbench.frontend_bundle import compiled_app
from sites.workbench.loopback import WorkbenchServer
from sites.workbench.volumetric import RegionalBundle

REPO = Path(__file__).resolve().parents[2]

REGIONAL = REPO / "packages/ultrasound-runtime/regional"
SELECTION = json.loads(
    (REGIONAL / "guided-studies.json").read_bytes(), object_pairs_hook=unique_keys
)


def selected_study(study: Path) -> RegionalBundle:
    volume = RegionalBundle(study)
    if (
        volume.digest != SELECTION["cardiac"]
        or volume.manifest["renderer"] != SELECTION["renderer"]
    ):
        raise ValueError("Use the registered version 2 cardiac study")
    return volume


def viewer_files(viewer: Path) -> dict[str, bytes]:
    lock = viewer_lock(REPO)
    return {
        item["path"]: verify_bytes(repo_file(viewer, item["path"]).read_bytes(), item)
        for item in lock["resources"]
        if item["path"].startswith("vendor/build/")
    }


def image_type(raw: bytes) -> str:
    if raw.startswith(b"RIFF"):
        return "image/webp"
    if raw.startswith(b"GIF"):
        return "image/gif"
    if raw.startswith(b"\xff\xd8"):
        return "image/jpeg"
    return "image/png"


def player_assets(
    app: Path,
    viewer: Path,
    volume: RegionalBundle | None,
    *,
    guides_only: bool = False,
) -> dict[str, bytes]:
    assets = compiled_app(app, guides_only=guides_only)
    marker = "assets/volumetric-renderer.txt"
    if volume and volume.manifest.get("fidelity") == 3:
        assets[marker] = assets["assets/fidelity-renderer.txt"]
    renderer = assets[marker].decode()
    session = dict(
        mode="standalone",
        player=renderer,
        sandbox=None,
        family=None,
        writable=False,
    )
    if volume:
        if volume.manifest["renderer"] != renderer:
            raise ValueError("Mounted renderer differs from this Workbench build")
        session["volumetric"] = volume.digest
        assets["api/volumetric"] = repo_file(volume.root, "manifest.json").read_bytes()
        if sha256(assets["api/volumetric"]).hexdigest() != volume.digest:
            raise ValueError("Regional manifest changed during mount")
    validate("WorkbenchSession", session)
    assets["api/session"] = json.dumps(session).encode()
    for name, data in viewer_files(viewer).items():
        assets["viewer/" + name] = data
    return assets


@dataclass
class Player:
    assets: dict[str, bytes]
    volume: RegionalBundle | None

    def resource(self, name: str) -> tuple[str, bytes]:
        if name.startswith("volumetric/") and self.volume:
            raw = self.volume.read(name.removeprefix("volumetric/"))
        else:
            raw = self.assets[name]
        mime = "application/json" if name.startswith("api/") else mimetypes.guess_type(name)[0]
        return mime or "application/octet-stream", raw


def check_live(app: Player, port: int) -> None:
    """Compare the verified frontend as mounted, including the active renderer marker."""
    pages = {"index.html": "/", "scanner/index.html": "/scanner/"}
    for name, expected in app.assets.items():
        if name not in pages and name != "api/session" and not name.startswith("assets/"):
            continue
        route = pages.get(name, "/" + quote(name))
        connection = HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            connection.request("GET", route)
            response = connection.getresponse()
            if response.status != 200 or response.read(len(expected) + 1) != expected:
                raise ValueError(
                    f"Live Workbench mismatch on port {port} at {route} (HTTP {response.status}). "
                    "Check the build and study, restart the preview and rerun --check-live."
                )
        except (OSError, HTTPException) as error:
            raise ValueError(
                f"Cannot check Workbench on port {port} at {route}: {error}"
            ) from error
        finally:
            connection.close()


class PlayerHandler[T: Player](BaseHTTPRequestHandler):
    def log_request(self, code: int | str = "-", size: int | str = "-") -> None:
        if code == 200 and os.environ.get("WORKBENCH_LOG_REQUESTS") == "errors":
            return
        super().log_request(code, size)

    def __init__(self, *args, workbench: T, **kwargs):
        self.workbench = workbench
        super().__init__(*args, **kwargs)

    def do_GET(self):
        if self.headers.get("Host") != f"127.0.0.1:{self.connection.getsockname()[1]}":
            self.send_error(403)
            return
        try:
            name = unquote(urlsplit(self.path).path).removeprefix("/") or "index.html"
            if name == "scanner/":
                name = "scanner/index.html"
            mime, raw = self.workbench.resource(name)
        except (KeyError, OSError):
            self.send_error(404)
            return
        except ValueError:
            self.send_error(409, "Evidence changed. Restart the Workbench.")
            return
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        if mime.startswith("image/"):
            self.send_header("Content-Security-Policy", "default-src 'none'; sandbox")
        self.end_headers()
        if self.command == "GET":
            self.wfile.write(raw)

    do_HEAD = do_GET

    def do_POST(self):
        self.send_error(403, "Read-only player")


def serve(
    app: Player,
    port: int = 0,
    *,
    handler: type[PlayerHandler] = PlayerHandler,
    route: str = "",
    open_browser: bool = False,
):
    with WorkbenchServer(("127.0.0.1", port), partial(handler, workbench=app)) as server:
        url = f"http://127.0.0.1:{server.server_port}/{route}"
        print(url, flush=True)
        if open_browser:
            webbrowser.open(url)
        server.serve_forever()
