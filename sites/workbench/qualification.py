"""Read one verified qualification snapshot or inspect it in the local Workbench."""

import argparse
import csv
import sys
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path

from med_assets.contracts import validate
from med_assets.contracts.generated import QualificationReport, QualificationView
from med_assets.ultrasound.qualification.assembly import assemble
from med_assets.ultrasound.qualification.captures import CaptureStore
from med_assets.ultrasound.qualification.checks import list_checks
from med_assets.ultrasound.qualification.ledger import digest, encode, read
from med_assets.ultrasound.qualification.report import qualify
from sites.workbench.baseline import open_baseline
from sites.workbench.frontend_bundle import APP_DIST
from sites.workbench.preview import fork, open_preview, preview_path
from sites.workbench.regional_player import (
    REPO,
    VIEWER,
    Player,
    PlayerHandler,
    image_type,
    player_assets,
)
from sites.workbench.regional_player import serve as serve_player
from sites.workbench.volumetric import RegionalBundle


@dataclass
class Workbench(Player):
    paths: dict[str, Path]
    preview: Callable[[], CaptureStore] | None = None
    inputs: Path | None = None
    media: Path | None = None

    @classmethod
    def mount(
        cls,
        app: Path,
        viewer: Path,
        report: bytes,
        paths: dict[str, Path],
        volume: RegionalBundle | None,
        *,
        preview: Callable[[], CaptureStore] | None = None,
        inputs: Path | None = None,
        media: Path | None = None,
    ) -> "Workbench":
        if preview and (
            not inputs
            or not media
            or not volume
            or volume.manifest.get("fidelity") == 3
            or read(report)["profile"] != "preview"
        ):
            raise ValueError("Authoring requires a baseline preview")
        assets = player_assets(
            app, viewer, volume, qualification=True, writable=preview is not None
        )
        assets["api/qualification"] = assets["api/export"] = report
        return cls(assets, volume, paths, preview, inputs, media)

    def resource(self, name: str) -> tuple[str, bytes]:
        if self.preview and name in ("api/qualification", "api/export"):
            assert self.inputs is not None
            snapshot, paths = assemble(REPO, self.inputs, self.preview(), self.media)
            raw = encode(qualify(snapshot))
            self.paths = paths
            return "application/json", raw
        if name.startswith("selected/"):
            pin = name.removeprefix("selected/")
            path = self.paths[pin]
            raw = path.read_bytes()
            if digest(raw) != pin:
                raise ValueError("Selected evidence changed")
            return ("image/svg+xml" if path.suffix == ".svg" else image_type(raw)), raw
        return super().resource(name)


class Handler(PlayerHandler[Workbench]):
    def do_POST(self):
        host = f"127.0.0.1:{self.connection.getsockname()[1]}"
        if (
            not self.workbench.preview
            or self.path != "/api/volumetric/candidate"
            or self.headers.get_all("Host") != [host]
            or self.headers.get_all("Origin") != ["http://" + host]
        ):
            self.send_error(403, "Candidate saves require a same-origin authoring preview")
            return
        if self.headers.get_content_type() != "application/json" or self.headers.get(
            "Transfer-Encoding"
        ):
            self.send_error(415, "Expected a JSON capture")
            return
        sizes = self.headers.get_all("Content-Length", [])
        if (
            len(sizes) != 1
            or not sizes[0].isascii()
            or not sizes[0].isdecimal()
            or len(sizes[0]) > 7
            or not 0 < int(sizes[0]) <= 1_000_000
        ):
            self.send_error(413, "Invalid capture size")
            return
        try:
            data = read(self.rfile.read(int(sizes[0])))
            result = self.workbench.preview().submit(data)
            validate("VolumetricSaved", result)
            raw = encode(result)
        except (
            KeyError,
            OSError,
            ValueError,
            RuntimeError,
            TypeError,
            RecursionError,
            OverflowError,
        ):
            self.send_error(409, "Check the scan and reload the latest selection before saving")
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)


def print_report(
    report: QualificationReport, *, gate: str | None, only_blocking: bool, as_csv: bool
) -> bool:
    """Filter observations after evaluation. Keep the original snapshot and gate outcomes."""
    rows: list[QualificationView] = []
    blocked = False
    for row in report["views"]:
        checks = [c for c in row["checks"] if not gate or c["gate"] == gate]
        problems = [c for c in checks if c["status"] not in ("PASS", "NA", "EXEMPT")]
        blocked |= bool(problems)
        if not only_blocking or problems:
            rows.append({**row, "checks": problems if only_blocking else checks})
    if as_csv:
        columns = ("gate", "id", "status", "observation", "action")
        writer = csv.writer(sys.stdout)
        writer.writerow(("snapshot", "profile", "viewId", "chapter", "scope", "capture", *columns))
        for row in rows:
            for check in row["checks"]:
                writer.writerow(
                    (
                        report["snapshot"],
                        report["profile"],
                        row["viewId"],
                        row["chapter"],
                        row["scope"],
                        row["selection"]["identity"],
                        *(check[k] for k in columns),
                    )
                )
    else:
        print(encode(dict(report, views=rows)).decode())
    return blocked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("report", "serve", "fork"))
    parser.add_argument(
        "--inputs",
        type=Path,
        help="Prepared input directory or local lesson checkout",
    )
    mount = parser.add_mutually_exclusive_group()
    mount.add_argument("--baseline", type=Path, help="Adopted installation")
    mount.add_argument("--volume", type=Path, help="Read-only study for the scanner")
    parser.add_argument("--preview", type=Path, help="Local fork of the adopted selection")
    parser.add_argument(
        "--author", action="store_true", help="Allow saves only in an explicit local preview"
    )
    parser.add_argument("--view", help="Report only this view or its historical alias")
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--gate", choices=sorted({c.gate for c in list_checks()}))
    parser.add_argument("--only-blocking", action="store_true")
    parser.add_argument("--strict", action="store_true", help="Exit 1 on unresolved checks")
    parser.add_argument("--csv", action="store_true")
    parser.add_argument("--list-checks", action="store_true")
    args = parser.parse_args()
    if args.author and (args.action != "serve" or not args.preview):
        parser.error("--author requires serve with --preview and --baseline")
    if args.list_checks:
        if args.action != "report" or any(
            (
                args.baseline,
                args.volume,
                args.preview,
                args.view,
                args.csv,
                args.strict,
                args.only_blocking,
            )
        ):
            parser.error("--list-checks describes requirements without a mounted report")
        print(
            encode(
                [asdict(c) for c in list_checks() if not args.gate or args.gate == c.gate]
            ).decode()
        )
        return
    if not args.inputs:
        parser.error("--inputs is required")

    if args.action != "report" and any(
        (args.view, args.gate, args.only_blocking, args.strict, args.csv)
    ):
        parser.error("Check filters and CSV apply to reports only")
    if args.action == "fork" and not args.preview:
        parser.error("fork requires --preview")
    if args.preview and not args.baseline:
        parser.error("--preview requires --baseline")
    if args.action == "report" and args.volume:
        parser.error("--volume supplies the scanner only. Use --baseline for a mounted report.")
    inputs = args.inputs.resolve()
    store = media = volume = editor = None
    try:
        if args.baseline:
            volume, store, media = open_baseline(inputs, args.baseline.resolve())
            if args.preview:
                target = preview_path(REPO, args.preview, inputs, args.baseline)
                if args.action == "fork":
                    fork(store, target)
                    print(target)
                    return
                baseline_store = store

                def reopen():
                    path = preview_path(REPO, target, inputs, args.baseline)
                    return open_preview(baseline_store, inputs, path)

                store = reopen()
                if args.author:
                    editor = reopen
        elif args.volume:
            volume = RegionalBundle(args.volume)
        snapshot, paths = assemble(REPO, inputs, store, media)
        report = qualify(snapshot, view_id=args.view)
        if args.action == "report":
            blocked = print_report(
                report, gate=args.gate, only_blocking=args.only_blocking, as_csv=args.csv
            )
            if args.strict and blocked:
                raise SystemExit(1)
            return
        app = Workbench.mount(
            APP_DIST,
            inputs / VIEWER,
            encode(report),
            paths,
            volume,
            preview=editor,
            inputs=inputs,
            media=media,
        )
    except (ValueError, OSError, KeyError, RuntimeError) as error:
        parser.error(str(error))
    serve(app, args.port)


def serve(app: Workbench, port: int = 0, *, route: str = "", open_browser: bool = False):
    serve_player(app, port, handler=Handler, route=route, open_browser=open_browser)


if __name__ == "__main__":
    main()
