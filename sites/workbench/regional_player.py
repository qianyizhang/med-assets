"""Verified regional viewer and read-only loopback transport shared by both screens."""

import json
import mimetypes
import webbrowser
from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import unquote, urlsplit

from med_assets.artifacts import repo_file, unique_keys, verify_bytes
from med_assets.contracts import validate
from sites.workbench.frontend_bundle import compiled_app
from sites.workbench.serve import WorkbenchServer
from sites.workbench.volumetric import RegionalBundle

REPO = Path(__file__).resolve().parents[2]
VIEWER = Path("sites/anatomy-gallery/.local/recovery/viewer-inputs")


def viewer_files(viewer: Path) -> dict[str, bytes]:
    lock = json.loads(
        repo_file(REPO, "sites/anatomy-gallery/viewer.lock.json").read_bytes(),
        object_pairs_hook=unique_keys,
    )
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
    qualification: bool = False,
    writable: bool = False,
) -> dict[str, bytes]:
    if writable and not qualification:
        raise ValueError("Standalone players are read-only")
    assets = compiled_app(app)
    marker = "assets/volumetric-renderer.txt"
    if volume and volume.manifest.get("fidelity") == 3:
        assets[marker] = assets["assets/fidelity-renderer.txt"]
    renderer = assets[marker].decode()
    session = dict(
        mode="qualification" if qualification else "standalone",
        player=renderer,
        sandbox=None,
        family=None,
        writable=writable,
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


class PlayerHandler[T: Player](BaseHTTPRequestHandler):
    def __init__(self, *args, workbench: T, **kwargs):
        self.workbench = workbench
        super().__init__(*args, **kwargs)

    def do_GET(self):
        if self.headers.get("Host") != f"127.0.0.1:{self.connection.getsockname()[1]}":
            self.send_error(403)
            return
        try:
            name = unquote(urlsplit(self.path).path).removeprefix("/") or "index.html"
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
