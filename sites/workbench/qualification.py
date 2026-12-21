"""Read one verified qualification snapshot or inspect it in the local Workbench."""

import argparse
import mimetypes
import webbrowser
from dataclasses import dataclass
from functools import partial
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import unquote, urlsplit

from med_assets.artifacts import repo_file, verify_bytes
from med_assets.contracts import validate
from med_assets.ultrasound.qualification.assembly import assemble
from med_assets.ultrasound.qualification.ledger import digest, encode, read
from med_assets.ultrasound.qualification.report import qualify
from sites.workbench.baseline import open_baseline
from sites.workbench.frontend_bundle import APP_DIST, compiled_app
from sites.workbench.serve import WorkbenchServer
from sites.workbench.volumetric import RegionalBundle

REPO = Path(__file__).resolve().parents[2]
VIEWER = Path("sites/anatomy-gallery/.local/recovery/viewer-inputs")


def viewer_files(viewer: Path) -> dict[str, bytes]:
    lock = read(repo_file(REPO, "sites/anatomy-gallery/viewer.lock.json").read_bytes())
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


@dataclass
class Workbench:
    assets: dict[str, bytes]
    paths: dict[str, Path]
    volume: RegionalBundle | None

    @classmethod
    def mount(
        cls,
        app: Path,
        viewer: Path,
        report: bytes,
        paths: dict[str, Path],
        volume: RegionalBundle | None,
    ) -> "Workbench":
        assets = compiled_app(app)
        marker = "assets/volumetric-renderer.txt"
        if volume and volume.manifest.get("fidelity") == 3:
            assets[marker] = assets["assets/fidelity-renderer.txt"]
        renderer = assets[marker].decode()
        session = dict(
            mode="qualification", player=renderer, sandbox=None, family=None, writable=False
        )
        if volume:
            if volume.manifest["renderer"] != renderer:
                raise ValueError("Mounted renderer differs from this Workbench build")
            session["volumetric"] = volume.digest
            assets["api/volumetric"] = repo_file(volume.root, "manifest.json").read_bytes()
            if digest(assets["api/volumetric"]) != volume.digest:
                raise ValueError("Regional manifest changed during mount")
        validate("WorkbenchSession", session)
        assets["api/session"] = encode(session)
        assets["api/qualification"] = assets["api/export"] = report
        for name, data in viewer_files(viewer).items():
            assets["viewer/" + name] = data
        return cls(assets, paths, volume)

    def resource(self, name: str) -> tuple[str, bytes]:
        if name.startswith("selected/"):
            pin = name.removeprefix("selected/")
            path = self.paths[pin]
            raw = path.read_bytes()
            if digest(raw) != pin:
                raise ValueError("Selected evidence changed")
            return ("image/svg+xml" if path.suffix == ".svg" else image_type(raw)), raw
        if name.startswith("volumetric/") and self.volume:
            raw = self.volume.read(name.removeprefix("volumetric/"))
        else:
            raw = self.assets[name]
        mime = "application/json" if name.startswith("api/") else mimetypes.guess_type(name)[0]
        return mime or "application/octet-stream", raw


class Handler(BaseHTTPRequestHandler):
    def __init__(self, *args, workbench: Workbench, **kwargs):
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
        self.send_error(403, "Read-only Workbench")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("report", "serve"))
    parser.add_argument(
        "--inputs",
        type=Path,
        required=True,
        help="Prepared input directory or local lesson checkout",
    )
    mount = parser.add_mutually_exclusive_group()
    mount.add_argument("--baseline", type=Path, help="Adopted installation")
    mount.add_argument("--volume", type=Path, help="Read-only study for the scanner")
    parser.add_argument("--view", help="Report only this view or its historical alias")
    parser.add_argument("--port", type=int, default=0)
    args = parser.parse_args()
    if args.action == "serve" and args.view:
        parser.error("--view applies to reports only")
    if args.action == "report" and args.volume:
        parser.error("--volume supplies the scanner only. Use --baseline for a mounted report.")
    inputs = args.inputs.resolve()
    store = media = volume = None
    try:
        if args.baseline:
            volume, store, media = open_baseline(inputs, args.baseline.resolve())
        elif args.volume:
            volume = RegionalBundle(args.volume)
        snapshot, paths = assemble(REPO, inputs, store, media)
        report = encode(qualify(snapshot, view_id=args.view))
        if args.action == "report":
            print(report.decode())
            return
        app = Workbench.mount(
            APP_DIST,
            inputs / VIEWER,
            report,
            paths,
            volume,
        )
    except (ValueError, OSError, KeyError, RuntimeError) as error:
        parser.error(str(error))
    serve(app, args.port)


def serve(app: Workbench, port: int = 0, *, route: str = "", open_browser: bool = False):
    with WorkbenchServer(("127.0.0.1", port), partial(Handler, workbench=app)) as server:
        url = f"http://127.0.0.1:{server.server_port}/{route}"
        print(url, flush=True)
        if open_browser:
            webbrowser.open(url)
        server.serve_forever()


if __name__ == "__main__":
    main()
