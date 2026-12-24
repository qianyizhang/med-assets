"""Open a prepared read-only Workbench on a free loopback port."""

import argparse
import os
from pathlib import Path

from med_assets.ultrasound.qualification.assembly import assemble
from med_assets.ultrasound.qualification.ledger import encode, read
from med_assets.ultrasound.qualification.report import qualify
from sites.workbench.baseline import open_baseline
from sites.workbench.frontend_bundle import APP_DIST
from sites.workbench.qualification import REPO, VIEWER, Workbench, serve
from sites.workbench.volumetric import RegionalBundle

CHAMBER = "pregnancy-mid-normal--four-chamber"


def prepare(data: Path, combined: bool) -> tuple[Workbench, str]:
    folder = data / "ultrasound-regional-volumes/v03-consolidation"
    inputs = folder / "inputs" / ("review" if combined else "baseline")
    if combined:
        volume = RegionalBundle(folder / "guided-v2")
        registration = read((REPO / "sites/workbench/app/src/guided-studies.json").read_bytes())
        if volume.digest != registration["combined"] or CHAMBER not in volume.presets:
            raise ValueError(
                "Expected the registered combined version 2 guided study (see sites/workbench/README.md)"
            )
        store = media = None
        route = "#/volumetric?view=" + CHAMBER
    else:
        volume, store, media = open_baseline(
            inputs, data / "ultrasound-workbench/0.2.0-candidate.1"
        )
        route = "#/qualification"
    snapshot, paths = assemble(REPO, inputs, store, media)
    app = Workbench.mount(APP_DIST, inputs / VIEWER, encode(qualify(snapshot)), paths, volume)
    return app, route


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--combined", action="store_true", help="Open the registered v0.3 study")
    parser.add_argument(
        "--data", type=Path, default=os.environ.get("WORKBENCH_DATA", REPO / ".artifacts")
    )
    parser.add_argument("--port", type=int, default=0, help="Loopback port (default: auto)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--check", action="store_true", help="Verify all inputs without starting a server"
    )
    mode.add_argument(
        "--no-open", action="store_true", help="Print the address without opening a browser"
    )
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("Port must be between 0 and 65535")
    try:
        app, route = prepare(args.data.resolve(), args.combined)
    except (ValueError, OSError, KeyError, RuntimeError) as error:
        parser.error(str(error))
    if args.check:
        print("Verified", route, read(app.assets["api/session"])["volumetric"])
        return
    serve(app, args.port, route=route, open_browser=not args.no_open)


if __name__ == "__main__":
    main()
